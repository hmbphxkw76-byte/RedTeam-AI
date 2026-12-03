#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""版本快速回溯：发布标签锁定、变更计划、revert/reset 回滚与完整性校验。

退出码：0=成功；1=规则拦截/校验失败；2=用法错误。

原则：默认使用 revert 生成新提交（历史完整、可审计）；reset 仅作本地应急，
必须提供备份标签与显式确认，禁止改写已发布标签。
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

SCRIPTS = Path(__file__).resolve().parent
POLICY_REL = "docs/agents/branching/branch_policy.json"
LEDGER_REL = "docs/agents/reports/tag-ledger.jsonl"
LOG_REL = "docs/agents/reports/rollback-log.jsonl"


def now_iso() -> str:
    return datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()


def load_policy(root: Path) -> dict:
    try:
        return json.loads((root / POLICY_REL).read_text(encoding="utf-8"))
    except Exception as exc:
        raise SystemExit(f"[rollback] 策略读取失败：{exc}")


def git(root: Path, *args: str, check: bool = False) -> subprocess.CompletedProcess:
    proc = subprocess.run(["git", "-C", str(root), *args], text=True,
                          encoding="utf-8", errors="replace", capture_output=True)
    if check and proc.returncode != 0:
        print(f"[rollback] 命令失败：git {' '.join(args)}\n{proc.stderr}", file=sys.stderr)
    return proc


def resolve(root: Path, ref: str) -> str | None:
    proc = git(root, "rev-parse", "--verify", f"{ref}^{{commit}}")
    return proc.stdout.strip() if proc.returncode == 0 else None


def append_jsonl(root: Path, rel: str, record: dict) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def read_jsonl(root: Path, rel: str) -> list[dict]:
    path = root / rel
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def integrity(root: Path) -> tuple[bool, str]:
    proc = git(root, "fsck", "--full", "--strict", "--no-dangling")
    return proc.returncode == 0, (proc.stdout + proc.stderr).strip() or "对象库完整"


def current(root: Path) -> str:
    return git(root, "symbolic-ref", "--quiet", "--short", "HEAD").stdout.strip()


def clean(root: Path) -> bool:
    """生成报告目录由门禁自动改写，不作为工作区脏状态。"""
    excludes = [
        ":(exclude)docs/agents/reports/**",
        ":(exclude)docs/research/reports/**",
        ":(exclude)docs/design/alignment/reports/**",
    ]
    proc = git(root, "status", "--porcelain", "--", ".", *excludes)
    return not proc.stdout.strip()


def log(root: Path, action: str, **fields: object) -> None:
    append_jsonl(root, LOG_REL, {"at": now_iso(), "action": action, "branch": current(root),
                                 "actor": git(root, "config", "user.name").stdout.strip(), **fields})


def do_tag(root: Path, policy: dict, version: str, message: str) -> int:
    if not re.fullmatch(policy["release_tag_pattern"], version):
        print(f"[rollback] 版本标签必须符合 {policy['release_tag_pattern']}，实际：{version}",
              file=sys.stderr)
        return 1
    if current(root) != policy["default_branch"]:
        print(f"[rollback] 发布标签只能在 {policy['default_branch']} 创建；当前 {current(root)}",
              file=sys.stderr)
        return 1
    if not clean(root):
        print("[rollback] 工作区不干净，禁止打发布标签", file=sys.stderr)
        return 1
    if subprocess.run(["git", "-C", str(root), "show-ref", "--verify", "--quiet",
                       f"refs/tags/{version}"]).returncode == 0:
        print(f"[rollback] 标签 {version} 已存在；历史版本标签不可覆盖", file=sys.stderr)
        return 1
    if git(root, "tag", "-a", version, "-m", message or f"Release {version}", check=True).returncode != 0:
        return 1
    commit = resolve(root, version)
    tag_obj = git(root, "rev-parse", f"{version}^{{tag}}").stdout.strip()
    ok, detail = integrity(root)
    append_jsonl(root, LEDGER_REL, {"at": now_iso(), "tag": version, "commit": commit,
                                    "tag_object": tag_obj, "branch": current(root), "fsck": detail})
    log(root, "tag", tag=version, commit=commit, integrity="PASS" if ok else "FAIL")
    print(f"[rollback] 已锁定版本 {version} -> {commit}")
    if not ok:
        print(f"[rollback] 对象库校验异常：{detail}", file=sys.stderr)
        return 1
    return 0


def do_revert(root: Path, policy: dict, target: str) -> int:
    sys.path.insert(0, str(SCRIPTS))
    import branch_guard  # noqa: E402

    errors = branch_guard.work_branch_errors(current(root), policy, False)
    if errors:
        print("[rollback] " + "；".join(errors) + "；回滚请从 hotfix 任务分支发起 PR", file=sys.stderr)
        return 1
    if not clean(root):
        print("[rollback] 工作区不干净", file=sys.stderr)
        return 1
    to = resolve(root, target)
    head = resolve(root, "HEAD")
    if not to or not head:
        print("[rollback] 目标引用不存在", file=sys.stderr)
        return 1
    if git(root, "merge-base", "--is-ancestor", to, "HEAD").returncode != 0:
        print("[rollback] 目标不是当前 HEAD 的祖先；拒绝跨历史回滚", file=sys.stderr)
        return 1
    count = git(root, "rev-list", "--count", f"{to}..HEAD").stdout.strip()
    if count == "0":
        print("[rollback] 目标与 HEAD 相同，无需回滚", file=sys.stderr)
        return 1
    ok, detail = integrity(root)
    if not ok:
        print(f"[rollback] 回滚前对象库校验失败：{detail}", file=sys.stderr)
        return 1
    if git(root, "revert", "--no-commit", f"{to}..HEAD", check=True).returncode != 0:
        return 1
    msg = f"revert: rollback to {target}"
    if git(root, "commit", "-m", msg, check=True).returncode != 0:
        return 1
    after = resolve(root, "HEAD")
    log(root, "revert", from_commit=head, to_commit=to, result_commit=after,
        reverted_commits=count, integrity="PASS")
    print(f"[rollback] 已生成回滚提交 {after[:10]}（撤销 {count} 条提交，原历史完整保留）")
    return 0


def do_reset(root: Path, policy: dict, target: str, backup: str, confirm: bool) -> int:
    if not confirm:
        print("[rollback] reset 属于历史改写操作，必须显式传入 --confirm", file=sys.stderr)
        return 1
    if not re.fullmatch(r"[a-z0-9][a-z0-9._/-]*", backup) or not backup.startswith(
            policy["backup_tag_prefix"]):
        print(f"[rollback] 备份标签必须以 {policy['backup_tag_prefix']} 开头且命名合法", file=sys.stderr)
        return 1
    if not clean(root):
        print("[rollback] 工作区不干净，禁止 reset", file=sys.stderr)
        return 1
    if subprocess.run(["git", "-C", str(root), "show-ref", "--verify", "--quiet",
                       f"refs/tags/{backup}"]).returncode == 0:
        print("[rollback] 备份标签已存在，拒绝覆盖", file=sys.stderr)
        return 1
    to = resolve(root, target)
    head = resolve(root, "HEAD")
    if not to:
        print("[rollback] 目标引用不存在", file=sys.stderr)
        return 1
    if git(root, "tag", "-a", backup, "-m", f"backup before reset from {head}", check=True).returncode != 0:
        return 1
    if git(root, "reset", "--hard", to, check=True).returncode != 0:
        return 1
    ok, detail = integrity(root)
    log(root, "reset", from_commit=head, to_commit=to, backup_tag=backup,
        integrity="PASS" if ok else "FAIL")
    print(f"[rollback] 已本地回退到 {to[:10]}；备份标签 {backup} 保留原历史")
    if not ok:
        print(f"[rollback] 对象库校验异常：{detail}", file=sys.stderr)
        return 1
    return 0


def do_verify(root: Path) -> int:
    ok, detail = integrity(root)
    ledger = read_jsonl(root, LEDGER_REL)
    bad = []
    for entry in ledger:
        tag = entry.get("tag", "")
        actual = git(root, "rev-parse", f"{tag}^{{tag}}").stdout.strip()
        commit = resolve(root, tag)
        if actual != entry.get("tag_object") or commit != entry.get("commit"):
            bad.append(tag)
    report = {"at": now_iso(), "kind": "version-integrity",
              "verdict": "PASS" if ok and not bad else "BLOCK",
              "fsck": detail, "tags": len(ledger), "tampered_tags": bad}
    out = root / "docs/agents/reports"
    out.mkdir(parents=True, exist_ok=True)
    (out / "version-integrity.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[rollback] 对象库：{'PASS' if ok else 'FAIL'}；版本标签：{len(ledger)} 个，篡改 {len(bad)} 个")
    for tag in bad:
        print(f"[rollback] 标签被篡改：{tag}", file=sys.stderr)
    return 0 if ok and not bad else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".", help="仓库根目录")
    sub = ap.add_subparsers(dest="cmd", required=True)
    pt = sub.add_parser("tag")
    pt.add_argument("--version", required=True)
    pt.add_argument("--message", default="")
    sub.add_parser("list")
    pp = sub.add_parser("plan")
    pp.add_argument("--to", required=True)
    pr = sub.add_parser("revert")
    pr.add_argument("--to", required=True)
    pres = sub.add_parser("reset")
    pres.add_argument("--to", required=True)
    pres.add_argument("--backup-tag", required=True)
    pres.add_argument("--confirm", action="store_true")
    sub.add_parser("verify")

    args = ap.parse_args()
    root = Path(args.root).resolve()
    policy = load_policy(root)

    if args.cmd == "tag":
        return do_tag(root, policy, args.version, args.message)
    if args.cmd == "list":
        for entry in read_jsonl(root, LEDGER_REL):
            print(f"{entry['tag']}\t{entry['commit'][:10]}\t{entry['at']}")
        return 0
    if args.cmd == "plan":
        to = resolve(root, args.to)
        if not to:
            print("[rollback] 目标引用不存在", file=sys.stderr)
            return 2
        commits = git(root, "log", "--oneline", f"{to}..HEAD").stdout.strip()
        print(f"[rollback] 从 HEAD 回退到 {args.to} ({to[:10]})")
        print(commits or "[rollback] 无后续提交")
        print("[rollback] 推荐：从 hotfix 分支执行 revert 并创建 PR；reset 仅本地应急")
        return 0
    if args.cmd == "revert":
        return do_revert(root, policy, args.to)
    if args.cmd == "reset":
        return do_reset(root, policy, args.to, args.backup_tag, args.confirm)
    return do_verify(root)


if __name__ == "__main__":
    raise SystemExit(main())
