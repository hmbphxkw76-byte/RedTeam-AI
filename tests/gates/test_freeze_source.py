# -*- coding: utf-8 -*-
"""freeze_source 一键冻结封装单元测试（GE-04，阶段 1/2 工作单 T2）。"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "quality"))

import freeze_source as fs  # noqa: E402


class FreezeTest(unittest.TestCase):
    """freeze() 字节级复制与报告字段。"""

    def test_freeze_byte_equal_and_report(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "source.md"
            src.write_text("# spec\nD-01 alpha\nD-02 beta\n", encoding="utf-8", newline="\n")
            out = Path(tmp) / "out"
            verdict, report = fs.freeze(src, out, patterns={"ID-D": r"\bD-\d{2}\b"})
            self.assertEqual(verdict, "PASS")
            copy = out / "source.md"
            self.assertTrue(copy.is_file())
            self.assertEqual(copy.read_bytes(), src.read_bytes())
            self.assertTrue(report["byte_equal"])
            self.assertEqual(report["clauses"]["ID-D"]["count"], 2)
            self.assertEqual(report["clauses"]["ID-D"]["ids"], ["D-01", "D-02"])
            self.assertEqual(len(report["source_sha256"]), 64)

    def test_verify_detects_tampered_copy(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "source.md"
            src.write_text("line\n", encoding="utf-8", newline="\n")
            copy = Path(tmp) / "copy.md"
            copy.write_text("tampered\n", encoding="utf-8", newline="\n")
            verdict, report = fs.verify_copy(src, copy)
            self.assertEqual(verdict, "BLOCK")
            self.assertFalse(report["byte_equal"])

    def test_expect_count_mismatch_blocks(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "source.md"
            src.write_text("D-01\n", encoding="utf-8", newline="\n")
            verdict, report = fs.freeze(
                src, Path(tmp) / "out", patterns={"ID-D": r"\bD-\d{2}\b"}, expect_counts={"ID-D": 5}
            )
            self.assertEqual(verdict, "BLOCK")
            self.assertIn("ID-D", report.get("block_reason", ""))

    def test_main_json_written(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "s.md"
            src.write_text("B-01\n", encoding="utf-8", newline="\n")
            rc = fs.main([
                "--source", str(src),
                "--output-dir", str(Path(tmp) / "o"),
                "--pattern", "ID-B=\\bB-\\d{2}\\b",
            ])
            self.assertEqual(rc, 0)
            payload = json.loads((Path(tmp) / "o" / "s.freeze-report.json").read_text(encoding="utf-8"))
            self.assertEqual(payload["verdict"], "PASS")


if __name__ == "__main__":
    unittest.main()
