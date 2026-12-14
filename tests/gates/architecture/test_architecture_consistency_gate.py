# -*- coding: utf-8 -*-
"""架构一致性门禁的纯函数与负向用例。"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.quality import architecture_consistency_gate as gate


class PureFunctionTest(unittest.TestCase):
    """不依赖真实仓库结构的纯函数测试。"""

    def test_dot_get(self) -> None:
        self.assertEqual(gate.dot_get({"a": {"b": 1}}, "a.b"), 1)
        self.assertIsNone(gate.dot_get({"a": {}}, "a.b.c"))

    def test_build_report_verdict(self) -> None:
        checks = [gate.result("OK", "PASS", "ok"), gate.result("BAD", "FAIL", "bad")]
        report = gate.build_report("policy.json", checks)
        self.assertEqual(report["verdict"], "BLOCK")
        self.assertEqual(report["counts"]["fail"], 1)

    def test_result_shape(self) -> None:
        row = gate.result("R", "PASS", "d")
        self.assertEqual(set(row), {"rule", "status", "detail"})


class ContractTest(unittest.TestCase):
    """契约与不变量在临时工作区的行为。"""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def base_policy(self) -> dict:
        return {
            "version": "1.0.0",
            "scope": {"alert_owner": "architecture", "alert_sla_days": 3},
            "best_practices": [{"id": "BP-01", "title": "one", "principle": "one source"}],
            "contracts": [{
                "id": "AC-1", "phase": "landed", "artifact": "a.txt",
                "markers": ["alpha"], "best_practice": "BP-01", "severity": "BLOCK",
            }],
            "invariants": [],
        }

    def test_landed_contract_passes(self) -> None:
        self.write("a.txt", "alpha beta")
        results = gate.check_contracts(self.root, self.base_policy())
        self.assertEqual(results[0]["status"], "PASS")

    def test_missing_marker_blocks(self) -> None:
        self.write("a.txt", "beta")
        results = gate.check_contracts(self.root, self.base_policy())
        self.assertEqual(results[0]["status"], "FAIL")
        self.assertIn("alpha", results[0]["detail"])

    def test_missing_artifact_blocks(self) -> None:
        results = gate.check_contracts(self.root, self.base_policy())
        self.assertEqual(results[0]["status"], "FAIL")

    def test_deferred_contract_is_informational(self) -> None:
        policy = self.base_policy()
        policy["contracts"][0]["phase"] = "external"
        policy["contracts"][0]["rationale"] = "外部实现"
        results = gate.check_contracts(self.root, policy)
        self.assertEqual(results[0]["status"], "DEFERRED")

    def test_json_equals_invariant(self) -> None:
        self.write("p.json", json.dumps({"a": {"b": True}}))
        ok, detail = gate.inv_json_equals(self.root, {
            "artifact": "p.json", "path": "a.b", "value": True})
        self.assertTrue(ok)
        self.assertIn("True", detail)

    def test_workflow_jobs_invariant(self) -> None:
        self.write("p.json", json.dumps({"required_checks": ["ci / verify"]}))
        self.write(".github/workflows/ci.yml", "jobs:\n  verify:\n    runs-on: ubuntu-latest\n")
        ok, _ = gate.inv_workflow_jobs(self.root, {
            "artifact": "p.json", "path": "required_checks"})
        self.assertTrue(ok)
        self.write("p.json", json.dumps({"required_checks": ["ci / missing"]}))
        ok, detail = gate.inv_workflow_jobs(self.root, {
            "artifact": "p.json", "path": "required_checks"})
        self.assertFalse(ok)
        self.assertIn("missing", detail)

    def test_best_practice_coverage_gap(self) -> None:
        policy = self.base_policy()
        policy["best_practices"].append({"id": "BP-02", "title": "two", "principle": "audit"})
        results = gate.check_best_practices(policy)
        self.assertEqual(results[1]["status"], "FAIL")

    def test_alert_dedup_and_closure(self) -> None:
        self.write("alerts.jsonl", "")
        failures = [gate.result("AC-1", "FAIL", "marker missing")]
        policy = self.base_policy()
        self.assertEqual(gate.append_alerts(self.root, "alerts.jsonl", failures, policy), 1)
        self.assertEqual(gate.append_alerts(self.root, "alerts.jsonl", failures, policy), 0)
        lines = (self.root / "alerts.jsonl").read_text(encoding="utf-8").splitlines()
        row = json.loads(lines[0])
        self.assertEqual(row["status"], "open")
        self.assertEqual(row["rule"], "AC-1")
        row["status"] = "closed"
        (self.root / "alerts.jsonl").write_text(json.dumps(row, ensure_ascii=False) + "\n",
                                                encoding="utf-8")
        self.assertEqual(gate.append_alerts(self.root, "alerts.jsonl", failures, policy), 1)

    def test_load_policy_rejects_missing_key(self) -> None:
        self.write("bad.json", "{}")
        with self.assertRaises(ValueError):
            gate.load_policy(self.root, "bad.json")


class WorkflowCommandInvariantTest(unittest.TestCase):
    """H-02：手动门必须使用 pytest 且不得残留 unittest discover。"""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def params(self) -> dict:
        return {
            "artifact": "workflow.yml",
            "required_markers": ["python -m pytest"],
            "forbidden_markers": ["unittest discover"],
        }

    def test_pytest_command_passes(self) -> None:
        (self.root / "workflow.yml").write_text("run: python -m pytest\n", encoding="utf-8")
        ok, detail = gate.inv_workflow_excludes(self.root, self.params())
        self.assertTrue(ok, detail)

    def test_unittest_command_blocks(self) -> None:
        (self.root / "workflow.yml").write_text(
            "run: python -m unittest discover -s tests\n", encoding="utf-8")
        ok, detail = gate.inv_workflow_excludes(self.root, self.params())
        self.assertFalse(ok)
        self.assertIn("unittest discover", detail)

    def test_missing_pytest_blocks(self) -> None:
        (self.root / "workflow.yml").write_text("run: echo skip\n", encoding="utf-8")
        ok, detail = gate.inv_workflow_excludes(self.root, self.params())
        self.assertFalse(ok)
        self.assertIn("python -m pytest", detail)


if __name__ == "__main__":
    unittest.main()
