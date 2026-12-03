# -*- coding: utf-8 -*-
"""目录健康度扫描与整改台账的单元测试。"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/quality"))

from directory import health_gate as hg  # noqa: E402


class DirectoryHealthTest(unittest.TestCase):
    def test_fingerprint_is_deterministic_and_deduped(self):
        first = hg.fingerprint("DIR-DEPTH", "too deep")
        self.assertEqual(first, hg.fingerprint("DIR-DEPTH", "too deep"))
        self.assertNotEqual(first, hg.fingerprint("DIR-DEPTH", "other"))

    def test_dir_cap_identity_is_stable_across_counts(self):
        before = hg.stable_identity("DIR-FILE-CAP-WARN", "目录 tests/ 含 21 个文件，超过软上限 20")
        after = hg.stable_identity("DIR-FILE-CAP-WARN", "目录 tests/ 含 23 个文件，超过软上限 20")
        self.assertEqual(before, after)

    def test_priority_mapping(self):
        self.assertEqual(hg.priority_of("FILE-PLACEMENT", "BLOCK"), "P0")
        self.assertEqual(hg.priority_of("DIR-FILE-CAP-WARN", "WARN"), "P1")
        self.assertEqual(hg.priority_of("FILE-NAMING", "WARN"), "P2")

    def test_ledger_dedup_and_reopen(self):
        issue = {"rule": "DIR-FILE-CAP-WARN", "severity": "WARN",
                 "message": "目录 demo/ 含 25 个文件", "path": "demo/a.py"}
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "directory-remediation.jsonl"
            first = hg.update_ledger(ledger, [issue], "architecture", 90)
            self.assertEqual(first["created"], 1)
            second = hg.update_ledger(ledger, [issue], "architecture", 90)
            self.assertEqual(second["unchanged"], 1)
            rows = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines()]
            rows[0]["status"] = "closed"
            ledger.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                              encoding="utf-8")
            third = hg.update_ledger(ledger, [issue], "architecture", 90)
            self.assertEqual(third["reopened"], 1)
            latest = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines()][0]
            self.assertEqual(latest["status"], "open")
            self.assertEqual(latest["priority"], "P1")
            self.assertTrue(latest["due"])

    def test_ledger_auto_closes_vanished_issue(self):
        issue = {"rule": "DIR-FILE-CAP-WARN", "severity": "WARN",
                 "message": "目录 demo/ 含 25 个文件", "path": "demo/a.py"}
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "directory-remediation.jsonl"
            hg.update_ledger(ledger, [issue], "architecture", 90)
            result = hg.update_ledger(ledger, [], "architecture", 90)
            self.assertEqual(result["closed"], 1)
            row = json.loads(ledger.read_text(encoding="utf-8").splitlines()[0])
            self.assertEqual(row["status"], "closed")
            self.assertTrue(row["closed_at"])
            self.assertEqual(len(row["close_evidence"]), 2)

    def test_compliance_rate_drops_on_block(self):
        policy = {"thresholds": {"compliance_target": 1.0, "remediation_target": 0.9,
                                 "target_months": 3}, "remediation": {}}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report = hg.build_report(root, ["a.py", "b.py"], [], {"total": 0}, policy)
            self.assertEqual(report["compliance_rate"], 1.0)
            blocked = [{"severity": "BLOCK", "rule": "FILE-PLACEMENT",
                        "path": "a.py", "message": "bad"}]
            report = hg.build_report(root, ["a.py", "b.py"], blocked, {"total": 0}, policy)
            self.assertEqual(report["compliance_rate"], 0.5)
            self.assertEqual(report["verdict"], "BLOCK")


if __name__ == "__main__":
    unittest.main()
