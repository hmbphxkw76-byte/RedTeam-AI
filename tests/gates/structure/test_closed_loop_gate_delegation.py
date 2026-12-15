"""Agent 委托专项校验测试（P3 ST-24 / V-34）.

口径：validate_agent_delegation_closed_loop 独立函数两阶段
（D1 委托链三要素 / D2 D-1 委托场景行覆盖）；无契约文档 NOT_APPLICABLE；
现有单技能 G0–G7 主路径零修改（回归见 test_closed_loop_gate.py）。
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "quality"))

import closed_loop_gate as gate  # noqa: E402


DELEGATION_DOC = """# 委托闭环方案

TaskRequest 九字段契约与 TaskResponse 六字段契约（delegate_gates 三门适配）。
委托链深度上限 4；budget_ref 双池引用。

## 表 D-1

| SUB-1 | 委托链三要素 | 已解决 | D-1 |
| SUB-2 | 委托门阻断 | 待确认 | D-1 |
"""


class DelegationGateTests(unittest.TestCase):
    def test_function_is_callable(self) -> None:
        self.assertTrue(callable(gate.validate_agent_delegation_closed_loop))

    def test_positive_delegation_doc_passes(self) -> None:
        report = gate.validate_agent_delegation_closed_loop(DELEGATION_DOC)
        self.assertEqual(report["verdict"], "PASS")
        self.assertEqual(report["stages_total"], 2)
        self.assertTrue(all(item["status"] == "PASS" for item in report["stages"]))

    def test_missing_chain_element_blocks(self) -> None:
        doc = DELEGATION_DOC.replace("budget_ref 双池引用", "预算引用")
        report = gate.validate_agent_delegation_closed_loop(doc)
        self.assertEqual(report["verdict"], "BLOCK")
        d1 = next(item for item in report["stages"] if item["stage"] == "D1")
        self.assertIn("budget_ref", ";".join(d1["violations"]))

    def test_missing_delegation_rows_blocks(self) -> None:
        doc = DELEGATION_DOC.replace("| SUB-1 | 委托链三要素 | 已解决 | D-1 |\n"
                                    "| SUB-2 | 委托门阻断 | 待确认 | D-1 |", "")
        report = gate.validate_agent_delegation_closed_loop(doc)
        self.assertEqual(report["verdict"], "BLOCK")
        d2 = next(item for item in report["stages"] if item["stage"] == "D2")
        self.assertTrue(any("委托场景行" in v for v in d2["violations"]))

    def test_row_without_status_blocks(self) -> None:
        doc = DELEGATION_DOC.replace("| SUB-2 | 委托门阻断 | 待确认 | D-1 |",
                                    "| SUB-2 | 委托门阻断 | D-1 |")
        report = gate.validate_agent_delegation_closed_loop(doc)
        self.assertEqual(report["verdict"], "BLOCK")

    def test_doc_without_contract_is_not_applicable(self) -> None:
        report = gate.validate_agent_delegation_closed_loop("# 普通方案\n无委托契约。")
        self.assertEqual(report["verdict"], "NOT_APPLICABLE")
        self.assertEqual(report["stages_total"], 1)

    def test_cli_mode_delegation_runs(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "delegation.md"
            target.write_text(DELEGATION_DOC, encoding="utf-8")
            code = gate.main(["--root", str(ROOT), "--target", str(target),
                             "--mode", "delegation"])
        self.assertEqual(code, 0)

    def test_cli_default_mode_unchanged(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "single.md"
            target.write_text("非闭环文档（无占位符）", encoding="utf-8")
            code = gate.main(["--root", str(ROOT), "--target", str(target)])
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
