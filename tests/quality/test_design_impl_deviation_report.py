#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CONTRACT_NOTES 偏差台账派生与只读偏差报告的单元测试（w10 实例）。

Seam（G2 已确认）：
  - scripts/quality/design_impl_deviation_report.py --derive
    把 CONTRACT_NOTES.md 派生为 .planning/data/contract-notes-deviations.json，
    条目数 = 38 = 32 表格行 + 6 bullet（DEV-19 于 #198 登记）。
  - scripts/quality/design_impl_deviation_report.py（默认模式）
    只读偏差报告：不写任何文件、退出码恒 0。
"""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "quality"))

import design_impl_deviation_report as report  # noqa: E402

REQUIRED_REGISTERED = [
    "D-03",
    "D-07",
    "D-09",
    "D-18",
    "D-19",
    "DEV-02",
    "DEV-03",
]

FIXTURE_NOTES = """# CONTRACT_NOTES — 示例

## 1. D-01～D-02 落点映射

| 条款 ID | 需求短句（证据词） | 具体落点（文件:行号或函数） | 状态 |
|---|---|---|---|
| D-01 | `alpha` `beta` | `arsenal/models.py:1` | 已覆盖-待验证 |
| D-02 | `gamma` | `scripts/quality/x.py:main` | 偏差已登记：示例偏差说明 |

## 2.1 已登记偏差（DEV-01）

- **DEV-01 / 示例偏差**：示例正文。
"""


def make_fixture_root(tmp: Path) -> Path:
    (tmp / "CONTRACT_NOTES.md").write_text(FIXTURE_NOTES, encoding="utf-8", newline="\n")
    return tmp


class DeriveEntriesTest(unittest.TestCase):
    """T1 派生逻辑：解析语义与计数。"""

    def test_fixture_table_rows_parsed_with_status_and_note(self) -> None:
        entries = report.derive_entries(FIXTURE_NOTES)
        rows = [e for e in entries if e["kind"] == "table"]
        self.assertEqual([r["id"] for r in rows], ["D-01", "D-02"])
        self.assertEqual(rows[0]["status"], "已覆盖-待验证")
        self.assertEqual(rows[1]["status"], "偏差已登记")
        self.assertEqual(rows[1]["deviation_note"], "示例偏差说明")

    def test_fixture_bullet_parsed_as_registered_deviation(self) -> None:
        entries = report.derive_entries(FIXTURE_NOTES)
        bullets = [e for e in entries if e["kind"] == "bullet"]
        self.assertEqual(len(bullets), 1)
        self.assertEqual(bullets[0]["id"], "DEV-01")
        self.assertEqual(bullets[0]["status"], "偏差已登记")

    def test_real_contract_notes_derives_38_entries_32_rows_6_bullets(self) -> None:
        text = (ROOT / "CONTRACT_NOTES.md").read_text(encoding="utf-8")
        entries = report.derive_entries(text)
        rows = [e for e in entries if e["kind"] == "table"]
        bullets = [e for e in entries if e["kind"] == "bullet"]
        self.assertEqual(len(entries), 38)
        self.assertEqual(len(rows), 32)
        self.assertEqual(len(bullets), 6)

    def test_real_contract_notes_registered_deviations_cover_required_ids(self) -> None:
        text = (ROOT / "CONTRACT_NOTES.md").read_text(encoding="utf-8")
        entries = report.derive_entries(text)
        registered = [e["id"] for e in entries if e["status"] == "偏差已登记"]
        self.assertGreaterEqual(len(registered), 6)
        for rid in REQUIRED_REGISTERED:
            self.assertIn(rid, registered)


class WriteLedgerTest(unittest.TestCase):
    """T1 落盘：JSON 台账结构与派生计数一致性。"""

    def test_ledger_written_with_counts_matching_entries(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = make_fixture_root(Path(td))
            payload = report.write_ledger(root)
            ledger_path = root / ".planning" / "data" / "contract-notes-deviations.json"
            self.assertTrue(ledger_path.is_file())
            data = json.loads(ledger_path.read_text(encoding="utf-8"))
            self.assertEqual(data["entry_count"], len(data["entries"]))
            self.assertEqual(data["entry_count"], 3)
            self.assertEqual(data["table_rows"], 2)
            self.assertEqual(data["bullets"], 1)
            self.assertEqual(data["source"], "CONTRACT_NOTES.md")
            self.assertTrue(data["source_sha256"])
            self.assertEqual(payload["entry_count"], 3)

    def test_real_ledger_entry_count_equals_table_rows_plus_bullets(self) -> None:
        text = (ROOT / "CONTRACT_NOTES.md").read_text(encoding="utf-8")
        entries = report.derive_entries(text)
        rows = [e for e in entries if e["kind"] == "table"]
        bullets = [e for e in entries if e["kind"] == "bullet"]
        self.assertEqual(len(entries), len(rows) + len(bullets))
        self.assertEqual(len(entries), 38)


class ReadOnlyReportTest(unittest.TestCase):
    """T2 只读报告：不落盘、退出码恒 0。"""

    def test_report_exit_zero_and_mentions_registered_ids(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = make_fixture_root(Path(td))
            report.write_ledger(root)
            buf = io.StringIO()
            code = 0
            with contextlib.redirect_stdout(buf):
                try:
                    code = report.main(["--root", str(root)])
                except SystemExit as exc:  # pragma: no cover - argparse 不应触发
                    code = int(exc.code or 0)
            out = buf.getvalue()
            self.assertEqual(code, 0)
            self.assertIn("D-02", out)
            self.assertIn("DEV-01", out)
            self.assertIn("偏差已登记", out)

    def test_report_writes_no_files(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = make_fixture_root(Path(td))
            report.write_ledger(root)
            snapshot: dict[str, bytes] = {}
            for path in sorted(root.rglob("*")):
                if path.is_file():
                    snapshot[str(path.relative_to(root))] = path.read_bytes()
            with contextlib.redirect_stdout(io.StringIO()):
                code = report.main(["--root", str(root)])
            self.assertEqual(code, 0)
            after: dict[str, bytes] = {}
            for path in sorted(root.rglob("*")):
                if path.is_file():
                    after[str(path.relative_to(root))] = path.read_bytes()
            self.assertEqual(snapshot, after)

    def test_report_exit_zero_even_when_ledger_missing(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = make_fixture_root(Path(td))
            with contextlib.redirect_stderr(io.StringIO()):
                code = report.main(["--root", str(root)])
            self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
