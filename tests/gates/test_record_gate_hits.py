#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""门禁命中台账记录脚本自测（双向断言）。"""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/quality/record_gate_hits.py"
spec = importlib.util.spec_from_file_location("rgh", SCRIPT)
rgh = importlib.util.module_from_spec(spec)
sys.modules["rgh"] = rgh
spec.loader.exec_module(rgh)


class RecordGateHitsTest(unittest.TestCase):
    def test_positive_counts_only_fail_and_warn(self):
        report = {"checks": [
            {"rule": "SEC-SECRETS", "status": "PASS"},
            {"rule": "MD-FENCE", "status": "FAIL"},
            {"rule": "PY-STYLE", "status": "WARN"},
            {"rule": "UNIT-TESTS", "status": "PASS"},
        ]}
        rows = rgh.record(ROOT, "2026-12-09T00:00:00+08:00", "main", report)
        by_rule = {r["rule"]: r["hits"] for r in rows}
        self.assertEqual(by_rule["SEC-SECRETS"], 0)
        self.assertEqual(by_rule["MD-FENCE"], 1)
        self.assertEqual(by_rule["PY-STYLE"], 1)
        self.assertEqual(by_rule["UNIT-TESTS"], 0)

    def test_negative_empty_report_yields_no_rows(self):
        rows = rgh.record(ROOT, "2026-12-09T00:00:00+08:00", "main", {"checks": []})
        self.assertEqual(rows, [])


if __name__ == "__main__":
    unittest.main()
