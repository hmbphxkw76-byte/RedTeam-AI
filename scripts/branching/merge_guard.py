#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合并冲突自动检测（本地 pre-push 与 CI 共用）。

退出码：0=可无冲突合并；1=存在冲突；2=引用/用法错误。

用法：
  python scripts/branching/merge_guard.py --root . check --ours HEAD --theirs origin/main
  python scripts/branching/merge_guard.py --root . check --ours HEAD --theirs <sha> --name 合并目标
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

REPORT_DIR = "docs/agents/reports"
NO_REPORT = False


def now_iso() -> str:
    return datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()


def git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *args],
                          text=True, encoding="utf-8", errors="replace", capture_output=True)


def resolve(root: Path, ref: str) -> str | None:
    proc = git(root, "rev-parse", "--verify", f"{ref}^{{commit}}")
    return proc.stdout.strip() if proc.returncode == 0 else None


def detect(root: Path, ours: str, theirs: str) -> tuple[bool, list[str], str]:
    """返回 (是否冲突, 冲突文件, 详情)。"""
    a, b = resolve(root, ours), resolve(root, theirs)
    if not a or not b:
        return False, [], f"引用无法解析：{ours}={a}, {theirs}={b}"
    proc = git(root, "merge-tree", "--write-tree", "--name-only", a, b)
    if proc.returncode == 0:
        return False, [], "三方合并无冲突"
    if proc.returncode == 1:
        files = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
        return True, files, "三方合并存在冲突；请先 rebase/合并目标分支并解决冲突"
    # 旧版 Git 回退：三方参数形式输出冲突块标记
    base = git(root, "merge-base", a, b).stdout.strip()
    if not base:
        return False, [], "无法计算共同祖先"
    legacy = git(root, "merge-tree", base, a, b)
    conflicted = any(line.startswith("<<<<<<<") for line in legacy.stdout.splitlines())
    return conflicted, [], ("旧版 merge-tree 检出冲突" if conflicted else "旧版 merge-tree 未检出冲突")


def emit(root: Path, verdict: str, detail: dict) -> None:
    if NO_REPORT:
        return
    out = root / REPORT_DIR
    out.mkdir(parents=True, exist_ok=True)
    payload = {"generated_at": now_iso(), "kind": "merge-conflict",
               "verdict": verdict, **detail}
    (out / "merge-guard-report.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    files = "\n".join(f"- {f}" for f in detail.get("conflict_files", [])) or "- 无"
    (out / "merge-guard-report.md").write_text(
        f"# 合并冲突检测报告\n\n- 时间：{payload['generated_at']}\n"
        f"- 终判：{verdict}\n- 源：{detail.get('ours')}\n- 目标：{detail.get('theirs')}\n"
        f"- 说明：{detail.get('detail')}\n\n## 冲突文件\n\n{files}\n", encoding="utf-8")


def main() -> int:
    global NO_REPORT
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".", help="仓库根目录")
    ap.add_argument("--no-report", action="store_true", help="钩子模式：不写报告文件")
    sub = ap.add_subparsers(dest="cmd", required=True)
    pc = sub.add_parser("check")
    pc.add_argument("--ours", required=True)
    pc.add_argument("--theirs", required=True)
    pc.add_argument("--name", default="", help="可读的目标名，用于报告")
    args = ap.parse_args()
    NO_REPORT = args.no_report

    root = Path(args.root).resolve()
    conflicted, files, detail = detect(root, args.ours, args.theirs)
    verdict = "CONFLICT" if conflicted else ("PASS" if "无法" not in detail else "ERROR")
    emit(root, verdict, {"ours": args.ours, "theirs": args.name or args.theirs,
                         "conflict_files": files, "detail": detail})
    if verdict == "ERROR":
        print(f"[merge-guard] {detail}", file=sys.stderr)
        return 2
    if conflicted:
        print(f"[merge-guard] 检测到合并冲突：{detail}", file=sys.stderr)
        for f in files:
            print(f"[merge-guard]   {f}", file=sys.stderr)
        return 1
    print(f"[merge-guard] {detail}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
