#!/usr/bin/env python3
"""AGENTS.md 变更控制门禁：字面值有意义覆盖 + 清单-计数一致 + 指针有效性。

规格来源：docs/agents/agents-md-change-control.md（§1 变更程序 / §3 标识清单 /
§4 基线计数）与 ADR-009；与 protocol_sync_check.py 同构的确定性校验，数据全部
来自已提交文件，不依赖 .planning/。

校验项：
- G-A 字面值有意义覆盖：§3 清单中每一项须在"有意义正文"（五文件并集，扣除
  agents-md-change-control.md 的 §3 清单与 §4 计数表——两者按构造包含全部字面值，
  属平凡命中）中出现 ≥ 1 次；有意例外由 LIST_ONLY_LITERALS 登记"仅存于保护清单"
  的指针型标签及其语义锚点。
- G-C 清单-计数一致：§3 提取序列与 §4 计数表字面值序列逐项相等（防两处各自漂移；
  有意增删字面值须同提交同步更新 §3 与 §4）。
- G-B 指针有效性：AGENTS.md 全文件中含 "/" 的仓库相对路径 token（花括号组按逗号
  展开）必须存在于磁盘；其中 docs/**.md 须已在 docs_registry.json 注册。
  `.planning/**` 指针豁免：gitignored 本地路径空间按根契约 §4 机器边界不参与扫描
  （与 registry/structure 门禁的 .planning 边界一致）。

Exit codes: 0 = pass, 1 = blocking, 2 = structural error.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

AGENTS_REL = "AGENTS.md"
CHANGE_CONTROL_REL = "docs/agents/agents-md-change-control.md"
REGISTRY_REL = "docs/agents/quality/docs_registry.json"
UNION_FILES: tuple[str, ...] = (
    "AGENTS.md",
    "docs/agents/multi-agent-contract.md",
    "docs/agents/interaction-protocol-examples.md",
    "docs/agents/agents-md-change-control.md",
    "docs/agents/planning-artifacts-policy.md",
)
S3_HEADING = "## 3. 标识与占位符保护清单"
S4_HEADING = "## 4. 字面值基线计数"
S5_HEADING = "## 5. 引用重映射表"
BACKTICK_RE = re.compile(r"`([^`\n]+)`")
COUNT_ROW_RE = re.compile(r"^\|\s*\d+\s*\|\s*`([^`\n]+)`\s*\|\s*\d+\s*\|\s*$", re.MULTILINE)
PATH_TOKEN_RE = re.compile(r"[A-Za-z0-9_./{},-]+\.(?:md|json|yml|yaml|py)")
BRACE_RE = re.compile(r"^(.*)\{([^{}]+)\}(.*)$")

# 仅存于 §3 保护清单的有意例外：指针型标签 + 语义锚点说明。
# 新增例外须附理由并同步更新 tests/gates/governance/test_agents_md_change_control_gate.py。
LIST_ONLY_LITERALS: dict[str, str] = {
    "§2 exemptions": (
        "指针型章节引用标签；语义锚点为根契约 §2.2 Exemptions 小节，"
        "由 protocol_sync_check 的标题锚点机制保护"
    ),
}


def section(text: str, start_heading: str, end_heading: str) -> str:
    """截取 [start_heading, end_heading) 区间；锚点缺失或顺序异常抛 ValueError。"""
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.startswith(start_heading)), None)
    end = next((i for i, line in enumerate(lines) if line.startswith(end_heading)), None)
    if start is None or end is None or end <= start:
        raise ValueError(f"章节锚点缺失或顺序异常: {start_heading!r} -> {end_heading!r}")
    return "\n".join(lines[start:end])


def extract_literals(cc_text: str) -> list[str]:
    """§3 反引号片段提取，去重保序。"""
    literals: list[str] = []
    for match in BACKTICK_RE.finditer(section(cc_text, S3_HEADING, S4_HEADING)):
        if match.group(1) not in literals:
            literals.append(match.group(1))
    return literals


def extract_count_rows(cc_text: str) -> list[str]:
    """§4 计数表字面值序列（保序）。"""
    return [m.group(1) for m in COUNT_ROW_RE.finditer(section(cc_text, S4_HEADING, S5_HEADING))]


def meaningful_texts(root: Path) -> dict[str, str]:
    """五文件正文映射；agents-md-change-control.md 扣除 §3 清单与 §4 计数表。"""
    texts: dict[str, str] = {}
    for rel in UNION_FILES:
        text = (root / rel).read_text(encoding="utf-8")
        if rel == CHANGE_CONTROL_REL:
            text = text.replace(section(text, S3_HEADING, S4_HEADING), "")
            text = text.replace(section(text, S4_HEADING, S5_HEADING), "")
        texts[rel] = text
    return texts


def check_meaningful_coverage(literals: list[str], texts: dict[str, str]) -> list[str]:
    """G-A：每个非例外字面值须在有意义正文中出现 ≥ 1 次。"""
    issues: list[str] = []
    for literal in literals:
        if literal in LIST_ONLY_LITERALS:
            continue
        if not any(literal in text for text in texts.values()):
            issues.append(f"字面值无有意义落点（仅存于保护清单）: {literal}")
    return issues


def check_count_consistency(literals: list[str], rows: list[str]) -> list[str]:
    """G-C：§3 清单序列与 §4 计数表序列逐项相等。"""
    if rows == literals:
        return []
    missing = [item for item in literals if item not in rows]
    extra = [item for item in rows if item not in literals]
    detail = f"清单 {len(literals)} 项 / 表 {len(rows)} 项"
    if missing:
        detail += f"; 表中缺失: {missing[:5]}"
    if extra:
        detail += f"; 表中多余: {extra[:5]}"
    if not missing and not extra:
        detail += "; 顺序不一致"
    return [f"§3 清单与 §4 计数表不一致: {detail}"]


def expand_token(token: str) -> list[str]:
    """花括号组按逗号展开：head{a,b}tail -> [headatail, headbtail]。"""
    match = BRACE_RE.match(token)
    if not match:
        return [token]
    head, body, tail = match.groups()
    return [head + part + tail for part in body.split(",")]


def collect_pointers(agents_text: str) -> list[str]:
    """AGENTS.md 中含 "/" 的仓库相对路径 token（去重；.planning/** 豁免）。"""
    tokens: list[str] = []
    seen: set[str] = set()
    for raw in PATH_TOKEN_RE.findall(agents_text):
        for token in expand_token(raw):
            if "/" not in token or token in seen or token.startswith(".planning/"):
                continue
            seen.add(token)
            tokens.append(token)
    return tokens


def load_registered(root: Path) -> set[str]:
    """docs_registry.json 声明的路径集合（posix 规范化）。"""
    data = json.loads((root / REGISTRY_REL).read_text(encoding="utf-8"))
    return {
        str(entry.get("path", "")).replace("\\", "/")
        for entry in data.get("documents", [])
        if isinstance(entry, dict)
    }


def check_pointers(root: Path, tokens: list[str], registered: set[str]) -> list[str]:
    """G-B：指针必须存在于磁盘；docs/**.md 指针必须已注册。"""
    issues: list[str] = []
    for token in tokens:
        if not (root / token).exists():
            issues.append(f"指针不存在: {token}")
            continue
        if token.startswith("docs/") and token.endswith(".md") and token not in registered:
            issues.append(f"docs 文档未注册: {token}")
    return issues


def main(argv: list[str] | None = None) -> int:
    """运行门禁并返回进程退出码。"""
    parser = argparse.ArgumentParser(description="AGENTS.md 变更控制门禁（字面值/计数/指针）")
    parser.add_argument("--root", default=".", help="仓库根目录")
    parser.add_argument("--quiet", action="store_true", help="仅失败时输出")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    try:
        cc_text = (root / CHANGE_CONTROL_REL).read_text(encoding="utf-8")
        agents_text = (root / AGENTS_REL).read_text(encoding="utf-8")
        texts = meaningful_texts(root)
        literals = extract_literals(cc_text)
        rows = extract_count_rows(cc_text)
        registered = load_registered(root)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"[agents-md-gate] STRUCTURE ERROR: {exc}", file=sys.stderr)
        return 2

    issues: list[str] = []
    issues += check_meaningful_coverage(literals, texts)
    issues += check_count_consistency(literals, rows)
    tokens = collect_pointers(agents_text)
    issues += check_pointers(root, tokens, registered)

    verdict = "PASS" if not issues else "BLOCK"
    if not args.quiet or issues:
        summary = (
            f"literals={len(literals)} list-only={len(LIST_ONLY_LITERALS)} "
            f"pointers={len(tokens)} issues={len(issues)}"
        )
        print(f"[agents-md-gate] {verdict} | {summary}")
        for issue in issues:
            print(f"  - {issue}")
    return 0 if not issues else 1


if __name__ == "__main__":
    sys.exit(main())
