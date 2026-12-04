# -*- coding: utf-8 -*-
"""目录结构门禁扩展规则的单元测试（unittest，供 L3 与 CI 自动发现）。"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/quality"))

import structure_gate as sg  # noqa: E402
from directory import policy as dp  # noqa: E402


class StructureGateRuleTest(unittest.TestCase):
    def setUp(self):
        self.policy = dp.load_policy(ROOT)

    def test_markdown_naming_is_blocked(self):
        problems = sg.check_path(ROOT, "docs/Bad_Name.md")
        self.assertTrue(any(p["rule"] == "FILE-NAMING" for p in problems))

    def test_source_in_docs_is_blocked_by_ownership(self):
        problems = sg.check_path(ROOT, "docs/evil.py")
        self.assertTrue(any(p["rule"] == "FILE-PLACEMENT" for p in problems))

    def test_root_whitelist_is_not_checked_for_placement(self):
        problems = sg.check_path(ROOT, "requirements.txt")
        self.assertEqual(problems, [])

    def test_registered_exemption_is_honoured(self):
        # 2026-12-04 F2：EX-004 目录级豁免收窄为 EX-004N（仅存 4 份 append-only 台账的 FILE-NAMING）。
        item = dp.exemption_for(self.policy, "docs/agents/reports/commit-gate-skip.jsonl", "FILE-NAMING")
        self.assertIsNotNone(item)
        self.assertEqual(item["id"], "EX-004N")

    def test_cap_warn_and_block_thresholds(self):
        warn = dp.cap_problem(self.policy, "demo", 25, 0)
        block = dp.cap_problem(self.policy, "demo", 51, 0)
        self.assertEqual(warn[0], "DIR-FILE-CAP-WARN")
        self.assertEqual(block[0], "DIR-FILE-CAP")
        self.assertIsNone(dp.cap_problem(self.policy, "demo", 8, 0))

    def test_suggestions_are_normalised(self):
        suggestions = dp.suggest_paths(self.policy, "docs/TestFile.md", "file")
        self.assertTrue(any("test-file.md" in item for item in suggestions))
        self.assertFalse(any("TestFile" in item for item in suggestions))

    def test_directory_suggestion_is_kebab(self):
        suggestions = dp.suggest_paths(self.policy, "Bad_Dir", "dir")
        self.assertTrue(all("bad-dir" in item for item in suggestions))


if __name__ == "__main__":
    unittest.main()
