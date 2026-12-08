# -*- coding: utf-8 -*-
"""T2 AR-06 桥接面测试：ladder 状态由注入 resolver 决定（环境无关）。"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "quality"))

import strategy_bridge_check as sb  # noqa: E402


class LadderStatusTest(unittest.TestCase):
    def test_all_unavailable_marks_contract_only(self) -> None:
        report = sb.check_ladder(list(sb.STRATEGIES), lambda name: False)
        self.assertTrue(report["contract_only"])
        self.assertEqual(set(report["ladder_status"].values()), {"unimplemented"})

    def test_available_strategy_keeps_declaration(self) -> None:
        report = sb.check_ladder(["naive", "crescendo"], lambda name: name == "crescendo")
        self.assertEqual(report["ladder_status"]["crescendo"], "available")
        self.assertEqual(report["ladder_status"]["naive"], "unimplemented")
        self.assertFalse(report["contract_only"])
        self.assertIn("no live attack", report["note"])


if __name__ == "__main__":
    unittest.main()
