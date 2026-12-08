# -*- coding: utf-8 -*-
"""T6/T7：GE-07 预填骨架与 F7 摘要追加、GE-08 调度条款断言。"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "quality"))

import ledger_prefill as lp  # noqa: E402


class PrefillTest(unittest.TestCase):
    def test_skeleton_columns_and_mapping(self) -> None:
        text = lp.skeleton(
            ["AR-05", "AR-06"],
            [{"id": "T1", "clauses": ["AR-05"]}, {"id": "T2", "clauses": ["AR-06"]}],
            "abc123",
        )
        self.assertIn("| " + " | ".join(lp.COLUMNS) + " |", text)
        self.assertIn("| AR-05 |", text)
        self.assertIn("| T1 |", text)
        self.assertIn("abc123", text)
        self.assertIn("未覆盖 2", text)

    def test_append_summary_is_append_only(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as raw:
            tmp = Path(raw)
            card = tmp / "card.md"
            card.write_text("# card\n\n## 收口摘要\n凭证 C1/C2/C3 齐备。\n", encoding="utf-8", newline="\n")
            out = tmp / "summary.md"
            out.write_text("原有行\n", encoding="utf-8", newline="\n")
            lp.append_summary(card, out)
            lp.append_summary(card, out)
            text = out.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("原有行\n"))
            self.assertEqual(text.count("凭证 C1/C2/C3 齐备。"), 2)
            self.assertIn("append-only", text)

    def test_ge08_policy_present(self) -> None:
        text = (ROOT / "docs" / "agents" / "full-chain-pipeline.md").read_text(encoding="utf-8")
        self.assertIn("### 阶段重叠调度（GE-08", text)
        self.assertIn("零门禁删减", text)
        self.assertIn("全量 G8 终跑保持不变", text)


if __name__ == "__main__":
    unittest.main()
