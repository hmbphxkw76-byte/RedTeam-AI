#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发布说明（CHANGELOG 条目）生成器（R-07，GA-07）。

从 Conventional Commits 提交主题生成分类的发布说明 Markdown。只读 git，
不写仓库、不创建 Release——Release 草稿由 ``release.yml`` 在 CI 中创建
（draft 状态，人工终审后发布；外部写授权见 workflow 注释）。

用法：
  python scripts/release/gen_release_notes.py --base v1.2.2 --head v1.2.3 \
      --output .reports/release-notes-v1.2.3.md
  python scripts/release/gen_release_notes.py --base HEAD~5 --head HEAD --stdout

退出码：0=生成成功；1=区间无提交；2=参数/执行错误。
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

# 分组标题按 Conventional Commits 类型；顺序即输出顺序。
GROUPS: dict[str, str] = {
    "feat": "新功能",
    "fix": "缺陷修复",
    "perf": "性能",
    "refactor": "重构",
    "docs": "文档",
    "test": "测试",
    "build": "构建",
    "ci": "CI",
    "chore": "杂项",
    "style": "风格",
    "revert": "回退",
}
# 未声明类型的提交归入「其他」； breaking（! 或 body 中 BREAKING CHANGE）置顶提示。
OTHER = "其他"
SUBJECT_RE = re.compile(
    r"^(?P<type>[a-zA-Z]+)(?:\((?P<scope>[^)]*)\))?(?P<bang>!)?: (?P<subject>.+)$")


def parse_subject(subject: str) -> tuple[str, str, bool]:
    """返回 (类型, 去类型前缀的主题, 是否 breaking)。解析失败归入「其他」。"""
    match = SUBJECT_RE.match(subject.strip())
    if not match:
        return "", subject.strip(), False
    ctype = match.group("type").lower()
    if ctype not in GROUPS:
        return "", subject.strip(), False
    breaking = bool(match.group("bang"))
    scope = match.group("scope")
    text = match.group("subject").strip()
    body = f"{f'({scope}) ' if scope else ''}{text}"
    return ctype, body, breaking


def render_notes(entries: list[str], base: str, head: str) -> str:
    groups: dict[str, list[str]] = {}
    breaking: list[str] = []
    for entry in entries:
        ctype, body, is_breaking = parse_subject(entry)
        if is_breaking:
            breaking.append(f"- {body}（breaking）")
        groups.setdefault(ctype or "_other", []).append(f"- {body}")

    lines = [f"# 发布说明：{head}", "", f"变更区间：`{base}..{head}`"
             f"（{len(entries)} 个提交）", ""]
    if breaking:
        lines += ["## ⚠️ Breaking Changes", *breaking, ""]
    for ctype, title in GROUPS.items():
        items = groups.pop(ctype, [])
        if items:
            lines += [f"## {title}", *items, ""]
    leftover = groups.pop("_other", [])
    if leftover:
        lines += [f"## {OTHER}", *leftover, ""]
    lines += ["---", "",
              "> 由 scripts/release/gen_release_notes.py 自动生成；"
              "发布草稿须经人工终审（release.yml 以 draft 状态创建）。"]
    return "\n".join(lines) + "\n"


def git_subjects(base: str, head: str, cwd: str | None = None) -> list[str]:
    proc = subprocess.run(
        ["git", "log", "--format=%s", f"{base}..{head}"],
        text=True, encoding="utf-8", errors="replace", capture_output=True, cwd=cwd)
    if proc.returncode != 0:
        raise SystemExit(f"[release-notes] git log 失败：{proc.stderr.strip()}")
    return [line for line in proc.stdout.splitlines() if line.strip()]


def main_with_args(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="release notes generator")
    parser.add_argument("--base", required=True, help="区间起点（tag 或 ref）")
    parser.add_argument("--head", required=True, help="区间终点（tag 或 ref）")
    parser.add_argument("--output", default="", help="输出文件路径（与 --stdout 二选一）")
    parser.add_argument("--stdout", action="store_true", help="打印到 stdout（dry-run）")
    args = parser.parse_args(argv)
    if args.output == "" and not args.stdout:
        print("[release-notes] 必须指定 --output 或 --stdout", file=sys.stderr)
        return 2

    entries = git_subjects(args.base, args.head)
    if not entries:
        print(f"[release-notes] 区间 {args.base}..{args.head} 无提交", file=sys.stderr)
        return 1
    notes = render_notes(entries, args.base, args.head)
    if args.stdout:
        sys.stdout.write(notes)
    else:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(notes, encoding="utf-8", newline="\n")
        print(f"[release-notes] 发布说明已写入 {out}（{len(entries)} 个提交）")
    return 0


def main() -> int:
    return main_with_args(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
