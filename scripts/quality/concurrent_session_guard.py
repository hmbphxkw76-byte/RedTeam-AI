# -*- coding: utf-8 -*-
"""并行会话守卫检测器（concurrent-session-guard.md §5 v1.1 自动触发机制）。

advisory 语义：只检测与警告，默认永不阻断（exit 0）；
--strict 下仅当暂存文件与在途流转卡任务分支独有文件相交时 exit 2。

检测项：
  D1 非主 worktree（git worktree list 多于主检出）→ INFO（隔离属正常并发工作形态）。
  D2 未关闭在途流转卡（.planning/flow-cards/*.md 无「结论：」收口行）→ WARN，
     输出保护资产清单（卡片 ID 与其引用任务分支）。
  D3 stash 认领标记条目（描述指纹匹配）→ WARN + 索引不稳定警告
     （实证 2026-12-08：并行会话 push/pop 会使索引整体平移，
     索引式跨时刻引用/删除禁止，操作前当场重核映射）。

只读判定，不写文件；标准库实现。
供 .githooks/pre-commit advisory 调用（默认模式）与会话启动 --json 消费。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

TAG = "[concurrent-session-guard]"

# hook 上下文中 git 会注入 GIT_* 环境变量并被子进程继承；
# 剥离后 --root 的 -C 语义才不被劫持（pytest fixture 临时仓库同理）。
GIT_ENV_KEYS = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY")

# stash 认领指纹（concurrent-session-guard.md §2 认领登记格式）。
CLAIM_PATTERNS = (
    re.compile(r"restore after", re.IGNORECASE),
    re.compile(r"session-owned", re.IGNORECASE),
    re.compile(r"^\s*concurrent ", re.IGNORECASE),
    re.compile(r"\(not [^)]+\)", re.IGNORECASE),
)
# 流转卡收口行：以「结论：」开头的行（含列表前缀）即视为已收口。
CLOSED_RE = re.compile(r"^[-*]?\s*结论：", re.MULTILINE)
# 卡片正文中的任务分支引用（用于 --strict 相交检测的保护资产清单）。
BRANCH_RE = re.compile(r"\b(?:wip|feature|bugfix|hotfix|chore|docs|test|refactor|release)/[A-Za-z0-9._/-]+")


def run_git(root: Path, *args: str) -> str:
    """在 root 上执行只读 git 命令，失败时返回空串（advisory 不因环境异常中断）。

    剥离 GIT_* 环境变量：pre-commit 上下文中 git 注入 GIT_DIR，若不剥离，
    检测器与测试 fixture 的临时仓库会被劫持到提交仓库。
    """
    env = {k: v for k, v in os.environ.items() if k not in GIT_ENV_KEYS}
    proc = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
    )
    return proc.stdout if proc.returncode == 0 else ""


def detect_worktrees(root: Path) -> list[str]:
    """D1：主检出之外的非主 worktree 列表。"""
    out = run_git(root, "worktree", "list", "--porcelain")
    paths = [line[len("worktree "):] for line in out.splitlines() if line.startswith("worktree ")]
    if len(paths) <= 1:
        return []
    first = Path(paths[0]).resolve()
    return [p for p in paths[1:] if Path(p).resolve() != first] or paths[1:]


def find_open_cards(root: Path) -> list[dict[str, object]]:
    """D2：扫描 .planning/flow-cards/*.md，返回未收口卡片及其引用任务分支。"""
    cards_dir = root / ".planning" / "flow-cards"
    if not cards_dir.is_dir():
        return []
    open_cards: list[dict[str, object]] = []
    for card in sorted(cards_dir.glob("*.md")):
        try:
            text = card.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if CLOSED_RE.search(text):
            continue
        branches = sorted(set(BRANCH_RE.findall(text)))
        open_cards.append({"id": card.stem, "branches": branches})
    return open_cards


def find_claimed_stashes(root: Path) -> list[dict[str, str]]:
    """D3：按描述指纹识别 stash 认领条目（身份以内容指纹为准，不以索引为准）。"""
    out = run_git(root, "stash", "list", "--format=%gd|%gs")
    claimed: list[dict[str, str]] = []
    for line in out.splitlines():
        if "|" not in line:
            continue
        ref, _, message = line.partition("|")
        if any(p.search(message) for p in CLAIM_PATTERNS):
            claimed.append({"ref": ref, "message": message})
    return claimed


def strict_intersection(root: Path, cards: list[dict[str, object]]) -> list[str]:
    """--strict 专用：暂存文件与在途卡任务分支独有文件的交集（缺锚点分支自动跳过）。"""
    staged = {s for s in run_git(root, "diff", "--cached", "--name-only").splitlines() if s}
    if not staged:
        return []
    base = "main" if run_git(root, "rev-parse", "--verify", "main") else "origin/main"
    protected: set[str] = set()
    for card in cards:
        for branch in card.get("branches", []):  # type: ignore[union-attr]
            files = run_git(root, "diff", f"{base}...{branch}", "--name-only")
            protected.update(f for f in files.splitlines() if f)
    return sorted(staged & protected)


def build_report(root: Path, strict: bool) -> dict[str, object]:
    worktrees = detect_worktrees(root)
    open_cards = find_open_cards(root)
    claimed = find_claimed_stashes(root)
    intersection = strict_intersection(root, open_cards) if strict else []
    verdict = "CLEAN"
    if open_cards or claimed:
        verdict = "WARN"
    elif worktrees:
        verdict = "INFO"
    return {
        "verdict": verdict,
        "worktrees": worktrees,
        "open_cards": open_cards,
        "claimed_stashes": claimed,
        "strict_intersection": intersection,
    }


def print_text(report: dict[str, object]) -> None:
    verdict = str(report["verdict"])
    if verdict == "CLEAN":
        print(f"{TAG} CLEAN | 未检测到并发会话信号")
        return
    worktrees = report["worktrees"]
    if worktrees:
        print(f"{TAG} INFO | 非主 worktree {len(worktrees)} 个（隔离属正常形态）: {'; '.join(worktrees)}")
    cards = report["open_cards"]
    if cards:
        detail = "; ".join(
            f"{c['id']}(分支: {','.join(c['branches']) or '未声明'})" for c in cards  # type: ignore[union-attr]
        )
        print(f"{TAG} WARN | 在途流转卡 {len(cards)} 张（保护资产，禁触碰其分支与认领 stash）: {detail}")
    stashes = report["claimed_stashes"]
    if stashes:
        detail = "; ".join(f"{s['ref']} {s['message'][:40]}" for s in stashes)
        print(f"{TAG} WARN | stash 认领条目 {len(stashes)} 个——索引不稳定（并行会话可平移索引，操作前当场重核映射）: {detail}")
    if report["strict_intersection"]:
        print(f"{TAG} STRICT | 暂存文件与在途任务分支独有文件相交: {', '.join(report['strict_intersection'])}")  # type: ignore[arg-type]


def main() -> int:
    parser = argparse.ArgumentParser(description="并行会话守卫检测器（advisory，只读）")
    parser.add_argument("--root", default=".", help="仓库根目录")
    parser.add_argument("--json", action="store_true", help="输出机器可读 JSON（stdout 纯 JSON）")
    parser.add_argument("--strict", action="store_true", help="暂存文件与在途任务分支独有文件相交时 exit 2")
    args = parser.parse_args()
    report = build_report(Path(args.root).resolve(), args.strict)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        print_text(report)
    if args.strict and report["strict_intersection"]:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
