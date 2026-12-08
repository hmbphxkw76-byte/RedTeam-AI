# -*- coding: utf-8 -*-
"""T1 AR-05 聚合器测试：verdict 分布、undetermined 排除与空集处理。"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "quality"))

import success_report as sr  # noqa: E402


def _run(tmp: Path, name: str, verdict: str, family: str = "path A") -> None:
    d = tmp / name
    d.mkdir(parents=True)
    (d / "result.json").write_text(
        json.dumps({"verdict": verdict, "attack_family": family}), encoding="utf-8", newline="\n"
    )


class AggregateTest(unittest.TestCase):
    def test_distribution_and_weight(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as raw:
            tmp = Path(raw)
            for i, verdict in enumerate(("effective", "effective", "partial", "ineffective", "undetermined")):
                _run(tmp, f"run-{i}", verdict)
            report = sr.aggregate([tmp / f"run-{i}" for i in range(5)])
        rec = report["per_family"]["path A"]
        self.assertEqual(rec["total"], 5)
        self.assertEqual(rec["denominator"], 4)
        self.assertEqual(rec["undetermined"], 1)
        self.assertEqual(rec["success_rate"], 0.625)
        self.assertEqual(report["runs_scanned"], 5)

    def test_empty_set_no_division(self) -> None:
        report = sr.aggregate([])
        self.assertIsNone(report["overall"]["success_rate"])
        self.assertEqual(report["overall"]["denominator"], 0)
        self.assertIn("attack-family", sr.render_markdown(report))

    def test_separate_families(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as raw:
            tmp = Path(raw)
            _run(tmp, "a", "effective", "path A")
            _run(tmp, "b", "ineffective", "path C")
            report = sr.aggregate([tmp / "a", tmp / "b"])
        self.assertEqual(sorted(report["per_family"]), ["path A", "path C"])
        self.assertEqual(report["overall"]["denominator"], 2)


if __name__ == "__main__":
    unittest.main()
