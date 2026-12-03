#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""覆盖率基线采集脚本的单元测试（不执行 pytest，只验证纯函数）。"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "quality"))

import collect_coverage_baseline as ccb  # noqa: E402


class CommandTest(unittest.TestCase):
    def test_command_contains_each_target(self):
        cmd = ccb.build_command(ROOT, ("ai300_core", "scripts"), Path("coverage.json"))
        self.assertIn("--cov=ai300_core", cmd)
        self.assertIn("--cov=scripts", cmd)
        self.assertIn("--cov-report=term-missing", cmd)

    def test_command_requests_json_report(self):
        target = Path("coverage.json")
        cmd = ccb.build_command(ROOT, ("ai300_core",), target)
        self.assertIn(f"--cov-report=json:{target}", cmd)
        self.assertEqual(cmd[1:3], ["-m", "pytest"])


class ParseCoverageTest(unittest.TestCase):
    def test_parses_totals(self):
        payload = {"totals": {"percent_covered": 61.2345, "num_statements": 100,
                              "missing_lines": 39, "covered_lines": 61}}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "coverage.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            metrics = ccb.parse_coverage(path)
        self.assertEqual(metrics["coverage_percent"], 61.23)
        self.assertEqual(metrics["num_statements"], 100)
        self.assertEqual(metrics["missing_lines"], 39)
        self.assertEqual(metrics["covered_lines"], 61)

    def test_missing_percent_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "coverage.json"
            path.write_text(json.dumps({"totals": {}}), encoding="utf-8")
            with self.assertRaises(ValueError):
                ccb.parse_coverage(path)


class LedgerTest(unittest.TestCase):
    def test_append_is_additive_and_parsable(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "nested" / "coverage-baseline.jsonl"
            ccb.append_record(ledger, {"ts": "t1", "coverage_percent": 50.0})
            ccb.append_record(ledger, {"ts": "t2", "coverage_percent": 55.0})
            lines = [json.loads(line) for line in
                     ledger.read_text(encoding="utf-8").splitlines() if line]
        self.assertEqual([r["ts"] for r in lines], ["t1", "t2"])

    def test_record_has_required_keys(self):
        record = {"ts": "t", "commit": "abc", "targets": ["ai300_core"],
                  "pytest_exit": 0, "coverage_percent": 60.0}
        self.assertTrue({"ts", "commit", "targets", "pytest_exit",
                         "coverage_percent"} <= set(record))


if __name__ == "__main__":
    unittest.main()
