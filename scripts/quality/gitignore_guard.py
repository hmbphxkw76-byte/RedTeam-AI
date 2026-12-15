#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gitignore 关键条目完整性门（LEGACY-GITIGNORE-GUARD）。

防止 .gitignore 中承载安全与隔离语义的关键条目被误删或反选：
靶机凭据（config/targets*.local*）、环境变量（.env*）、场景明文
（scenarios/evidence/*.local.* 与封存指纹）、规划产物隔离区（.planning/）、
门禁报告区（.reports/）与工作区记忆日志（.workbuddy/memory/）。
必需清单由 docs/agents/quality/commit_gate_policy.json 的
``gitignore_required`` 数组声明（策略权威，脚本不内置第二清单）。

退出码：0 = 全部在位；1 = 缺失或被反选；2 = 结构错误（文件/策略缺失）。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DEFAULT_POLICY = "docs/agents/quality/commit_gate_policy.json"


def load_required(root: Path, policy: str | None) -> list[str]:
    """从策略 JSON 读取必需条目清单；缺失或为空视为结构错误。"""
    path = root / (policy or DEFAULT_POLICY)
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = data.get("gitignore_required")
    if not isinstance(entries, list) or not entries:
        raise ValueError(f"gitignore_required 缺失或为空：{path}")
    return [str(entry) for entry in entries]


def active_lines(text: str) -> list[str]:
    """提取 .gitignore 生效行（去空白、去注释），保留通配符与原始写法。"""
    lines: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        lines.append(line)
    return lines


def missing_entries(
    required: list[str], active: list[str]
) -> tuple[list[str], list[str]]:
    """返回 (缺失条目, 被反选条目)；两者任一非空即 FAIL。"""
    missing = [entry for entry in required if entry not in active]
    negated = [entry for entry in required if ("!" + entry) in active]
    return missing, negated


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="gitignore 关键条目完整性门")
    parser.add_argument("--root", default=".", help="仓库根目录")
    parser.add_argument(
        "--policy",
        default=None,
        help="相对 root 的策略 JSON 路径（默认 docs/agents/quality/commit_gate_policy.json）",
    )
    parser.add_argument("--quiet", action="store_true", help="通过时不输出明细")
    args = parser.parse_args(argv)
    root = Path(args.root)
    try:
        required = load_required(root, args.policy)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"[gitignore-guard] 结构错误：{exc}")
        return 2
    gitignore = root / ".gitignore"
    if not gitignore.is_file():
        print("[gitignore-guard] 结构错误：.gitignore 不存在")
        return 2
    active = active_lines(gitignore.read_text(encoding="utf-8"))
    missing, negated = missing_entries(required, active)
    if missing or negated:
        for entry in missing:
            print(f"[gitignore-guard] 缺失关键条目：{entry}")
        for entry in negated:
            print(f"[gitignore-guard] 关键条目被反选：!{entry}")
        print(
            f"[gitignore-guard] FAIL：缺失 {len(missing)} 条、反选 {len(negated)} 条"
            f"（共 {len(required)} 条）；按 commit_gate_policy.json gitignore_required 恢复"
        )
        return 1
    if not args.quiet:
        print(f"[gitignore-guard] PASS：{len(required)} 条关键条目全部在位")
    return 0


if __name__ == "__main__":
    sys.exit(main())
