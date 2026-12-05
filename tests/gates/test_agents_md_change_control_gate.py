#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AGENTS.md 变更控制门禁的单元测试（标准库 unittest + 临时目录夹具）。"""
from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "quality"))

import agents_md_change_control_gate as gate  # noqa: E402

UNION_DOCS = (gate.UNION_FILES[1], gate.UNION_FILES[2], gate.UNION_FILES[4])


def build_repo(
    tmp: Path,
    *,
    literals: tuple[str, ...] = ("甲", "乙"),
    body: str = "甲乙",
    table_rows: tuple[str, ...] | None = None,
    pointers: tuple[str, ...] = ("docs/agents/alpha.md",),
    registry_paths: tuple[str, ...] = ("docs/agents/alpha.md",),
    created_docs: tuple[str, ...] = ("docs/agents/alpha.md",),
    with_s4: bool = True,
    with_s5: bool = True,
    agents_extra: str = "",
) -> Path:
    """构造最小受控仓库夹具；默认配置为可通过（exit 0）状态。"""
    (tmp / "docs" / "agents" / "quality").mkdir(parents=True, exist_ok=True)
    agent_lines = ["# AGENTS.md", ""]
    for pointer in pointers:
        agent_lines.append(f"见 `{pointer}`。")
    if agents_extra:
        agent_lines.append(agents_extra)
    (tmp / "AGENTS.md").write_text("\n".join(agent_lines) + "\n", encoding="utf-8", newline="\n")

    cc_lines = ["# AGENTS.md 变更控制", "", body, ""]
    cc_lines.append(gate.S3_HEADING)
    cc_lines.append("- " + "、".join(f"`{item}`" for item in literals) + "。")
    if with_s4:
        cc_lines.append("")
        cc_lines.append(gate.S4_HEADING)
        cc_lines.append("| # | 字面值 | 基线 |")
        cc_lines.append("| --- | --- | --- |")
        rows = literals if table_rows is None else table_rows
        for index, item in enumerate(rows, 1):
            cc_lines.append(f"| {index} | `{item}` | 1 |")
    if with_s5:
        cc_lines.append("")
        cc_lines.append(gate.S5_HEADING)
        cc_lines.append("| 原 | 新 |")
        cc_lines.append("| --- | --- |")
    (tmp / gate.CHANGE_CONTROL_REL).write_text("\n".join(cc_lines) + "\n", encoding="utf-8", newline="\n")

    for rel in UNION_DOCS:
        target = tmp / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f"# {rel}\n\n{body}\n", encoding="utf-8", newline="\n")

    for rel in created_docs:
        target = tmp / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("# 占位\n", encoding="utf-8", newline="\n")

    registry = {"version": "1.0.0", "documents": [{"path": p} for p in registry_paths]}
    (tmp / gate.REGISTRY_REL).write_text(
        json.dumps(registry, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    return tmp


def run_gate(tmp: Path) -> tuple[int, str]:
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        code = gate.main(["--root", str(tmp)])
    return code, buffer.getvalue()


class GateTest(unittest.TestCase):
    def tmpdir(self) -> Path:
        """注册进用例清理链的临时目录（enterContext 保证收尾；3.13 返回路径字符串）。"""
        return Path(self.enterContext(tempfile.TemporaryDirectory()))

    def test_pass_on_wellformed_repo(self) -> None:
        code, output = run_gate(build_repo(self.tmpdir()))
        self.assertEqual(code, 0, msg=output)
        self.assertIn("PASS", output)
        self.assertIn("literals=2", output)

    def test_missing_meaningful_literal_blocks(self) -> None:
        code, output = run_gate(build_repo(self.tmpdir(), body="甲"))
        self.assertEqual(code, 1, msg=output)
        self.assertIn("乙", output)
        self.assertIn("无有意义落点", output)

    def test_table_missing_row_blocks(self) -> None:
        code, output = run_gate(build_repo(self.tmpdir(), table_rows=("甲",)))
        self.assertEqual(code, 1, msg=output)
        self.assertIn("§3 清单与 §4 计数表不一致", output)

    def test_table_extra_row_blocks(self) -> None:
        code, output = run_gate(build_repo(self.tmpdir(), table_rows=("甲", "乙", "丙")))
        self.assertEqual(code, 1, msg=output)
        self.assertIn("表中多余", output)

    def test_list_only_allowlist_passes(self) -> None:
        literal = next(iter(gate.LIST_ONLY_LITERALS))
        code, output = run_gate(build_repo(self.tmpdir(), literals=("甲", literal), body="甲"))
        self.assertEqual(code, 0, msg=output)

    def test_dangling_pointer_blocks(self) -> None:
        code, output = run_gate(build_repo(self.tmpdir(), pointers=("docs/agents/ghost.md",)))
        self.assertEqual(code, 1, msg=output)
        self.assertIn("ghost.md", output)

    def test_unregistered_docs_pointer_blocks(self) -> None:
        code, output = run_gate(
            build_repo(
                self.tmpdir(),
                pointers=("docs/agents/beta.md",),
                registry_paths=("docs/agents/alpha.md",),
                created_docs=("docs/agents/beta.md",),
            )
        )
        self.assertEqual(code, 1, msg=output)
        self.assertIn("未注册", output)

    def test_planning_pointer_exempt(self) -> None:
        code, output = run_gate(build_repo(self.tmpdir(), pointers=(".planning/README.md",)))
        self.assertEqual(code, 0, msg=output)

    def test_bare_filename_token_skipped(self) -> None:
        code, output = run_gate(build_repo(self.tmpdir(), pointers=("alpha.md",)))
        self.assertEqual(code, 0, msg=output)

    def test_brace_expansion_and_registration(self) -> None:
        code, output = run_gate(
            build_repo(
                self.tmpdir(),
                pointers=("docs/agents/{alpha,beta}.md",),
                registry_paths=("docs/agents/alpha.md", "docs/agents/beta.md"),
                created_docs=("docs/agents/alpha.md", "docs/agents/beta.md"),
            )
        )
        self.assertEqual(code, 0, msg=output)

    def test_structural_error_without_s4(self) -> None:
        code, output = run_gate(build_repo(self.tmpdir(), with_s4=False))
        self.assertEqual(code, 2, msg=output)


if __name__ == "__main__":
    unittest.main()
