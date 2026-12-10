#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""提交信息格式强制校验（Conventional Commits）。

规则来源：docs/agents/branching/branch_policy.json
退出码：0=通过；1=格式违规；2=用法/配置错误。

子命令：
  message --file PATH        校验 commit-msg 钩子收到的消息文件
  range --base REF --head REF  校验待推送/待合并提交区间
  audit --base REF [--head REF] 同 range，但输出完整报告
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
REPORT_DIR = ".reports"
NO_REPORT = False


def now_iso() -> str:
    return datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()


def load_policy(root: Path) -> dict:
    try:
        return json.loads((root / POLICY_REL).read_text(encoding="utf-8"))
    except Exception as exc:
        raise SystemExit(f"[commit-guard] 策略读取失败：{exc}")


def git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *args],
                          text=True, encoding="utf-8", errors="replace", capture_output=True)


def subject_from_file(path: Path) -> str:
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        text = line.strip()
        if not text or text.startswith("#"):
            continue
        return text
    return ""


def check_subject(subject: str, policy: dict) -> list[str]:
    errors: list[str] = []
    if not subject:
        return ["提交信息为空"]
    # GitHub squash 合并自动追加的 (#NNN) 后缀非作者撰写内容（2026-12-10
    # 治理决策，方案 B 归一化）：格式与长度校验只测作者撰写部分，避免平台
    # 产物误判（实测 #288=77 / #291=71 / #296=76 均因后缀超限）。
    authored = re.sub(r" \(#\d+\)$", "", subject)
    working = authored
    if policy.get("allow_fixup_commits", True) and working.startswith(("fixup! ", "squash! ")):
        working = working.split(" ", 1)[1]
    if not re.fullmatch(policy["commit_message_pattern"], working):
        types = "|".join(policy["commit_types"])
        errors.append(
            f"'{subject}' 不符合格式；应为 {types}(scope)!: 简述（scope 可省略，最多 "
            f"{policy['commit_subject_max']} 字）")
    if len(authored) > policy["commit_subject_max"]:
        errors.append(f"提交主题长度 {len(authored)} 超限")
    if authored.endswith("."):
        errors.append("提交主题不应以句点结尾")
    return errors


def emit(root: Path, kind: str, verdict: str, checks: list[dict]) -> None:
    if NO_REPORT:
        return
    out = root / REPORT_DIR
    out.mkdir(parents=True, exist_ok=True)
    payload = {"generated_at": now_iso(), "kind": kind, "verdict": verdict, "checks": checks}
    (out / "commit-guard-report.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# 提交格式守卫报告", "", f"- 时间：{payload['generated_at']}",
             f"- 终判：{verdict}", "", "| 结果 | 提交 | 说明 |", "|---|---|---|"]
    lines += [f"| {'PASS' if c['ok'] else 'FAIL'} | {c['name']} | {c['detail']} |" for c in checks]
    (out / "commit-guard-report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    global NO_REPORT
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".", help="仓库根目录")
    ap.add_argument("--no-report", action="store_true", help="钩子模式：不写报告文件")
    sub = ap.add_subparsers(dest="cmd", required=True)

    pm = sub.add_parser("message")
    pm.add_argument("--file", required=True)

    pr = sub.add_parser("range")
    pr.add_argument("--base", required=True)
    pr.add_argument("--head", default="HEAD")

    pa = sub.add_parser("audit")
    pa.add_argument("--base", required=True)
    pa.add_argument("--head", default="HEAD")

    args = ap.parse_args()
    NO_REPORT = args.no_report
    root = Path(args.root).resolve()
    policy = load_policy(root)
    checks: list[dict] = []

    if args.cmd == "message":
        msg_file = Path(args.file)
        if not msg_file.exists():
            print("[commit-guard] 提交消息文件不存在", file=sys.stderr)
            return 2
        subject = subject_from_file(msg_file)
        errors = check_subject(subject, policy)
        checks.append({"name": subject[:100], "ok": not errors,
                       "detail": "；".join(errors) or "格式合规"})
    else:
        proc = git(root, "log", "--format=%H%x1f%P%x1f%s", f"{args.base}..{args.head}")
        if proc.returncode != 0:
            print(f"[commit-guard] 区间解析失败：{proc.stderr.strip()}", file=sys.stderr)
            return 2
        for line in proc.stdout.splitlines():
            if not line.strip():
                continue
            parts = line.split("\x1f")
            sha, parents, subject = parts[0][:10], parts[1].split(), parts[2]
            errors = check_subject(subject, policy)
            if len(parents) > 1 and not policy.get("allow_merge_commits", False):
                errors.append("合并提交违反线性历史要求；请使用 squash/rebase 或快进合并")
            checks.append({"name": f"{sha} {subject[:80]}", "ok": not errors,
                           "detail": "；".join(errors) or "格式合规"})

    bad = sum(1 for c in checks if not c["ok"])
    emit(root, args.cmd, "BLOCK" if bad else "PASS", checks)
    for c in checks:
        if not c["ok"]:
            print(f"[commit-guard] {c['name']}: {c['detail']}", file=sys.stderr)
    print(f"[commit-guard] 校验 {len(checks)} 条提交，违规 {bad} 条")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
