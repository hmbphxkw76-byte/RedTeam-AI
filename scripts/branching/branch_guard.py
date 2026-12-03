#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分支命名与工作分支强制校验。

规则来源：docs/agents/branching/branch_policy.json
退出码：0=通过；1=违规；2=用法/配置错误。

子命令：
  branch-name --branch NAME   校验任务分支/本地分支命名
  work-branch [--branch NAME] 校验当前分支是否允许作为提交工作分支
  push --local-ref R --remote-ref R  校验推送目标（公共分支、wip 分支、标签）
  audit                      列出本地分支分类并输出报告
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

POLICY_REL = "docs/agents/branching/branch_policy.json"
REPORT_DIR = "docs/agents/reports"
NO_REPORT = False


def now_iso() -> str:
    return datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()


def load_policy(root: Path) -> dict:
    path = root / POLICY_REL
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise SystemExit(f"[branch-guard] 策略读取失败：{path} -> {exc}")


def git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *args],
                          text=True, encoding="utf-8", errors="replace", capture_output=True)


def current_branch(root: Path) -> str:
    proc = git(root, "symbolic-ref", "--quiet", "--short", "HEAD")
    return proc.stdout.strip() if proc.returncode == 0 else ""


def in_progress(root: Path) -> bool:
    """变基/合并/拣选过程中由 Git 生成提交，不作为绕过公共分支保护的入口。"""
    gitdir = root / ".git"
    for name in ("rebase-merge", "rebase-apply", "MERGE_HEAD", "CHERRY_PICK_HEAD"):
        if (gitdir / name).exists():
            return True
    return False


def protected(name: str, policy: dict) -> bool:
    return name in policy["protected_branches"]


def is_task(name: str, policy: dict) -> bool:
    return bool(re.fullmatch(policy["branch_name_pattern"], name))


def is_wip(name: str, policy: dict) -> bool:
    return bool(re.fullmatch(policy["local_work_pattern"], name))


def branch_errors(name: str, policy: dict) -> list[str]:
    errors: list[str] = []
    if not name:
        return ["分支名为空"]
    if len(name) > policy["branch_max_length"]:
        errors.append(f"分支名长度 {len(name)} 超过上限 {policy['branch_max_length']}")
    if name.startswith("-") or name.endswith(("-", "/", ".")):
        errors.append("分支名不得以 '-' 开头或以 '-'/'/'/'.' 结尾")
    if "//" in name or ".." in name or "@{" in name or " " in name:
        errors.append("分支名不得含连续斜杠、'..'、'@{' 或空格")
    if protected(name, policy):
        errors.append(f"'{name}' 是受保护公共分支，禁止作为开发分支直接提交或推送")
    elif not (is_task(name, policy) or is_wip(name, policy)):
        allowed = ", ".join(policy["task_prefixes"] + policy["local_work_prefixes"])
        errors.append(f"分支名 '{name}' 不符合规范；允许前缀：{allowed}")
    return errors


def work_branch_errors(name: str, policy: dict, allow_transient: bool) -> list[str]:
    if allow_transient:
        return []
    if not name:
        return ["HEAD 处于分离状态；请回到 wip/ 工作分支后再提交"]
    if protected(name, policy):
        return [f"禁止在公共分支 '{name}' 直接修改或提交；请先执行 flow.py start <type>/<slug>"]
    if not is_wip(name, policy):
        return [f"当前分支 '{name}' 不是本地临时工作分支；仅允许在 wip/ 分支提交"]
    return []


def push_errors(local_ref: str, remote_ref: str, policy: dict) -> list[str]:
    errors: list[str] = []
    if not local_ref.startswith("refs/") or not remote_ref.startswith("refs/"):
        return ["推送引用格式非法"]
    remote_name = remote_ref.removeprefix("refs/heads/")
    local_name = local_ref.removeprefix("refs/heads/")

    if remote_ref.startswith("refs/heads/"):
        if protected(remote_name, policy):
            errors.append(f"禁止向受保护分支 '{remote_name}' 直接推送；必须通过已审核 PR 合并")
        if policy.get("block_wip_push", True) and is_wip(local_name, policy):
            errors.append(f"本地临时分支 '{local_name}' 禁止推送到远端")
        if not is_wip(local_name, policy):
            errors.extend(branch_errors(local_name, policy))
    if local_ref.startswith("refs/tags/"):
        tag = local_ref.removeprefix("refs/tags/")
        if not re.fullmatch(policy["release_tag_pattern"], tag) and not tag.startswith(
                policy["backup_tag_prefix"]):
            errors.append(f"标签 '{tag}' 不符合版本标签或备份标签规范")
    return errors


def emit(root: Path, kind: str, verdict: str, checks: list[dict]) -> None:
    if NO_REPORT:
        return
    out = root / REPORT_DIR
    out.mkdir(parents=True, exist_ok=True)
    payload = {"generated_at": now_iso(), "kind": kind, "verdict": verdict, "checks": checks}
    (out / "branch-guard-report.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# 分支守卫报告", "", f"- 时间：{payload['generated_at']}",
             f"- 类型：{kind}", f"- 终判：{verdict}", "", "| 结果 | 项 | 说明 |", "|---|---|---|"]
    lines += [f"| {'PASS' if c['ok'] else 'FAIL'} | {c['name']} | {c['detail']} |" for c in checks]
    (out / "branch-guard-report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    global NO_REPORT
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".", help="仓库根目录")
    ap.add_argument("--no-report", action="store_true", help="钩子模式：不写报告文件")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("branch-name")
    p1.add_argument("--branch", required=True)

    p2 = sub.add_parser("work-branch")
    p2.add_argument("--branch", default="")
    p2.add_argument("--allow-transient", action="store_true")

    p3 = sub.add_parser("push")
    p3.add_argument("--local-ref", required=True)
    p3.add_argument("--remote-ref", required=True)

    sub.add_parser("audit")

    args = ap.parse_args()
    NO_REPORT = args.no_report
    root = Path(args.root).resolve()
    policy = load_policy(root)

    if args.cmd == "branch-name":
        errors = branch_errors(args.branch, policy)
        emit(root, "branch-name", "BLOCK" if errors else "PASS",
             [{"name": args.branch, "ok": not errors, "detail": "；".join(errors) or "命名合规"}])
        for e in errors:
            print(f"[branch-guard] {e}", file=sys.stderr)
        return 1 if errors else 0

    if args.cmd == "work-branch":
        branch = args.branch or current_branch(root)
        errors = work_branch_errors(branch, policy, args.allow_transient)
        emit(root, "work-branch", "BLOCK" if errors else "PASS",
             [{"name": branch or "(detached)", "ok": not errors,
               "detail": "；".join(errors) or "允许提交"}])
        for e in errors:
            print(f"[branch-guard] {e}", file=sys.stderr)
        return 1 if errors else 0

    if args.cmd == "push":
        errors = push_errors(args.local_ref, args.remote_ref, policy)
        emit(root, "push", "BLOCK" if errors else "PASS",
             [{"name": f"{args.local_ref} -> {args.remote_ref}", "ok": not errors,
               "detail": "；".join(errors) or "允许推送"}])
        for e in errors:
            print(f"[branch-guard] {e}", file=sys.stderr)
        return 1 if errors else 0

    proc = git(root, "for-each-ref", "--format=%(refname:short)", "refs/heads/")
    checks = []
    bad = 0
    for name in proc.stdout.splitlines():
        name = name.strip()
        if not name:
            continue
        errs = branch_errors(name, policy) if not protected(name, policy) else []
        kind = "protected" if protected(name, policy) else ("local-work" if is_wip(name, policy)
              else ("task" if is_task(name, policy) else "INVALID"))
        checks.append({"name": f"{name} [{kind}]", "ok": not errs,
                       "detail": "；".join(errs) or "合规"})
        bad += bool(errs)
    emit(root, "audit", "BLOCK" if bad else "PASS", checks)
    for c in checks:
        print(f"[branch-guard] {c['name']}: {'PASS' if c['ok'] else c['detail']}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
