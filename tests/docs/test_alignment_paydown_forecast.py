#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""alignment_paydown_forecast.py 的单元测试（合成夹具，标准库 unittest）。"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "quality"))

import alignment_paydown_forecast as apf  # noqa: E402

POLICY = {
    "baseline": {"expires_on": "2027-03-01"},
    "paydown_cadence": {"period": "month", "per_period_min": 60, "start_on": "2026-12-01"},
}
BASELINE = {"deviation_count": 574}


def registry_with(deviation: int, aligned: int) -> dict:
    items = [{"evaluation": {"status": "DEVIATION"}} for _ in range(deviation)]
    items += [{"evaluation": {"status": "ALIGNED"}} for _ in range(aligned)]
    return {"items": items}


class MonthsBetweenTest(unittest.TestCase):
    def test_same_month_zero(self):
        self.assertEqual(apf.months_between(date(2026, 12, 1), date(2026, 12, 15)), 0)

    def test_full_month_boundary(self):
        self.assertEqual(apf.months_between(date(2026, 12, 1), date(2027, 1, 1)), 1)
        self.assertEqual(apf.months_between(date(2026, 12, 1), date(2026, 12, 31)), 0)
        self.assertEqual(apf.months_between(date(2026, 12, 1), date(2027, 3, 1)), 3)

    def test_reversed_range_zero(self):
        self.assertEqual(apf.months_between(date(2027, 1, 1), date(2026, 12, 1)), 0)

    def test_months_left_inclusive(self):
        self.assertEqual(apf.months_left_inclusive(date(2027, 3, 1), date(2026, 12, 4)), 4)
        self.assertEqual(apf.months_left_inclusive(date(2027, 3, 1), date(2027, 3, 1)), 1)
        self.assertEqual(apf.months_left_inclusive(date(2027, 3, 1), date(2027, 4, 1)), 0)


class BuildForecastTest(unittest.TestCase):
    def test_no_paydown_start_of_cadence(self):
        registry = registry_with(deviation=574, aligned=193)
        fc = apf.build_forecast(POLICY, BASELINE, registry, date(2026, 12, 4))
        self.assertEqual(fc["initial_debt"], 574)
        self.assertEqual(fc["current_debt"], 574)
        self.assertEqual(fc["paid"], 0)
        self.assertEqual(fc["elapsed_months"], 0)
        self.assertEqual(fc["required_to_date"], 0)
        self.assertTrue(fc["on_track"])

    def test_behind_schedule_flagged(self):
        registry = registry_with(deviation=560, aligned=207)
        fc = apf.build_forecast(POLICY, BASELINE, registry, date(2027, 2, 10))
        # 2026-12-01 → 2027-02-10：2 个完整自然月（日≥起日不减），应偿还 120，实际 14
        self.assertEqual(fc["elapsed_months"], 2)
        self.assertEqual(fc["required_to_date"], 120)
        self.assertEqual(fc["paid"], 14)
        self.assertFalse(fc["on_track"])

    def test_on_schedule(self):
        registry = registry_with(deviation=454, aligned=313)
        fc = apf.build_forecast(POLICY, BASELINE, registry, date(2027, 2, 10))
        self.assertEqual(fc["paid"], 120)
        self.assertTrue(fc["on_track"])

    def test_deadline_gap_projection(self):
        registry = registry_with(deviation=560, aligned=207)
        fc = apf.build_forecast(POLICY, BASELINE, registry, date(2027, 2, 10))
        # 到期前累计应偿还 = 60 × 3（2026-12 起整 3 个月）+ 60（到期当月）= 240
        self.assertEqual(fc["required_total_by_deadline"], 240)
        # 剩余缺口 = 560 − max(240 − 14, 0) = 334
        self.assertEqual(fc["projected_unpayable_gap_at_deadline"], 334)


class MainTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        base = self.root / "docs" / "design" / "alignment"
        base.mkdir(parents=True)
        (base / "policy.json").write_text(
            json.dumps(POLICY, ensure_ascii=False), encoding="utf-8", newline="\n")
        (base / "baseline.json").write_text(
            json.dumps(BASELINE, ensure_ascii=False), encoding="utf-8", newline="\n")
        (base / "registry.json").write_text(
            json.dumps(registry_with(560, 207), ensure_ascii=False), encoding="utf-8", newline="\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_main_writes_report_exit_0(self):
        code = apf.main_with_args([
            "--root", str(self.root), "--today", "2027-02-10"])
        self.assertEqual(code, 0)
        report = json.loads(
            (self.root / ".reports" / "alignment-paydown-forecast.json").read_text(encoding="utf-8"))
        self.assertFalse(report["on_track"])
        self.assertTrue(
            (self.root / ".reports" / "alignment-paydown-forecast.md").is_file())

    def test_main_missing_inputs_exit_2(self):
        empty = self.root / "empty-root"
        empty.mkdir()
        code = apf.main_with_args(["--root", str(empty)])
        self.assertEqual(code, 2)

    def test_main_without_cadence_exit_2(self):
        policy_path = self.root / "docs" / "design" / "alignment" / "policy.json"
        data = json.loads(policy_path.read_text(encoding="utf-8"))
        del data["paydown_cadence"]
        policy_path.write_text(json.dumps(data, ensure_ascii=False),
                               encoding="utf-8", newline="\n")
        code = apf.main_with_args(["--root", str(self.root), "--today", "2027-02-10"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
