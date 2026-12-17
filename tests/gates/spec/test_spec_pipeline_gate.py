#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""spec-implementation-pipeline 对齐门纯规则函数的单元测试。"""
from __future__ import annotations

import contextlib
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "quality"))

import spec_pipeline_gate as gate  # noqa: E402


class InventoryTest(unittest.TestCase):
    def test_extract_ids(self):
        text = "D-01 D-02 D-02 BC-01 B-01"
        self.assertEqual(gate.extract_ids(text, r"\bD-\d{2}\b"), ["D-01", "D-02"])
        self.assertEqual(gate.extract_ids(text, r"\bB-\d{2}\b"), ["B-01"])

    def test_sequential(self):
        self.assertTrue(gate.is_sequential(["D-02", "D-01", "D-03"], "D-"))
        self.assertFalse(gate.is_sequential(["D-01", "D-03"], "D-"))

    def test_metrics(self):
        text = "| `{{FOO}}` | x |\n```json\n{}\n```\n├── a\n└── b\n"
        self.assertEqual(gate.count_variables(text), 1)
        self.assertEqual(gate.count_fences(text), 2)
        self.assertEqual(gate.count_tree_entries(text), 2)
        self.assertEqual(gate.metric_value("json_blocks", text), 1)
        self.assertTrue(gate.json_blocks_parse(text))


class LedgerTest(unittest.TestCase):
    def test_stage_parsing_and_order(self):
        text = "| G0 前置 | 已完成 | ok |\n| G1 冻结 | 待执行 | ok |\n| G2 规格 | 已完成 | bad |\n"
        stages = gate.parse_ledger_stages(text)
        self.assertEqual(stages["G0"], "已完成")
        self.assertTrue(gate.stage_order_violations(stages))

    def test_stage_order_accepts_monotonic(self):
        text = "| G0 前置 | 已完成 | ok |\n| G1 冻结 | 已完成 | ok |\n| G2 规格 | 待执行 | ok |\n"
        stages = gate.parse_ledger_stages(text)
        self.assertEqual(gate.stage_order_violations(stages), [])

    def test_coverage_variants(self):
        text = "| A | 未覆盖 |\n| B | 未覆盖(3) |\n| C | 已覆盖-已验证 |\n"
        self.assertEqual(len(gate.ledger_coverage_violations(text)), 2)
        self.assertEqual(gate.ledger_coverage_violations("| D | 已覆盖-待验证 |\n"), [])

    def test_table_column(self):
        text = "## 3. 条款清单\n| 条款族 | 数量 |\n|---|---|\n| 输入变量 | 12 |\n" \
                "## 4. 五联映射\n| 条款族 | spec |\n|---|---|\n| 输入变量（12） | T01 |\n" \
                "## 5. 执行状态\n"
        section3 = gate.parse_table_column(text, "## 3. 条款清单", "## 4. 五联映射")
        section4 = gate.parse_table_column(text, "## 4. 五联映射", "## 5. 执行状态")
        self.assertEqual(section3, {"输入变量"})
        self.assertEqual(section4, {"输入变量（12）"})


class CliBoundaryTest(unittest.TestCase):
    def test_report_path_outside_root_is_rejected(self) -> None:
        files = [
            "docs/agents/quality/spec_pipeline_policy.json",
            "docs/agents/quality/mvp-template-coverage-ledger.md",
            "docs/agents/spec-implementation-pipeline.md",
            "mvp-generation-prompt-template.md",
            "docs/design/verbatim/mvp-generation-prompt-template.md",
        ]
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            for rel in files:
                target = work / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / rel, target)
            outside = work.parent / "outside-spec-report.md"
            argv = ["spec_pipeline_gate.py", "--root", str(work), "--quiet", "--md", str(outside)]
            err = io.StringIO()
            saved_argv = sys.argv
            sys.argv = argv
            try:
                with contextlib.redirect_stderr(err):
                    try:
                        code = gate.main()
                    except SystemExit as exc:  # argparse 用法错误 → 退出 2（与子进程一致）
                        code = exc.code
            finally:
                sys.argv = saved_argv
            self.assertEqual(code, 2)
            self.assertIn("仓库根目录内", err.getvalue())


if __name__ == "__main__":
    unittest.main()
