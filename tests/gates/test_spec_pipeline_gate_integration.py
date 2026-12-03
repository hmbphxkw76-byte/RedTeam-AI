#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对齐门集成测试：负向变异、配置错误与 CLI 边界（标准库 unittest）。"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/quality/spec_pipeline_gate.py"
ARTIFACTS = [
    "docs/agents/quality/spec_pipeline_policy.json",
    "docs/agents/quality/mvp-template-coverage-ledger.md",
    "docs/agents/spec-implementation-pipeline.md",
    "docs/design/mvp-generation-prompt-template.md",
    "docs/design/verbatim/mvp-generation-prompt-template.md",
    "docs/design/mvp-development-instruction-set.md",
    "docs/design/verbatim/mvp-development-instruction-set.md",
    "docs/agents/quality/mvp-development/coverage-ledger.md",
    "docs/agents/reports/ci-cd-governance-assessment-20261203.md",
    "docs/agents/quality/ci-cd-governance-assessment-20261203-frozen.md",
    "docs/agents/quality/ci-cd-governance-assessment-coverage-ledger.md",
]
LEDGER = "docs/agents/quality/mvp-template-coverage-ledger.md"
FROZEN = "docs/design/verbatim/mvp-generation-prompt-template.md"
SOURCE = "docs/design/mvp-generation-prompt-template.md"
PIPELINE = "docs/agents/spec-implementation-pipeline.md"
POLICY = "docs/agents/quality/spec_pipeline_policy.json"


def replace_in(path: str, old: str, new: str) -> Callable[[Path], None]:
    def mutate(root: Path) -> None:
        target = root / path
        target.write_text(target.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    return mutate


def append_newline(path: str) -> Callable[[Path], None]:
    def mutate(root: Path) -> None:
        target = root / path
        target.write_bytes(target.read_bytes() + b"\n")
    return mutate


def run_gate(root: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root), "--quiet", *extra],
        capture_output=True, text=True, encoding="utf-8",
    )


class GateIntegrationTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for rel in ARTIFACTS:
            target = self.root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / rel, target)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def blocked_rules(self) -> list[str]:
        path = self.root / "docs/agents/reports/spec-pipeline-report.json"
        data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        return [item["rule"].split("/")[-1] for item in data["checks"]
                if item["status"] == "BLOCK"]

    def test_default_run_passes(self) -> None:
        proc = run_gate(self.root)
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(len(self.blocked_rules()), 0)

    def test_mutations_are_blocked(self) -> None:
        cases: list[tuple[str, Callable[[Path], None]]] = [
            ("SRC-HASH", append_newline(SOURCE)),
            ("FROZEN-HASH", append_newline(FROZEN)),
            ("BYTE-EQUAL", replace_in(FROZEN, "ai300_core", "ai300_coreX")),
            ("LEDGER-FAMILY", replace_in(LEDGER, "| 模板自检 | 4 项 | `§8` 复选框 | `§8` |\n", "")),
            ("LEDGER-STAGE", replace_in(LEDGER, "| G0 前置配置 | 已完成 |",
                                        "| G0 前置配置 | 待执行 |")),
            ("PIPELINE-STAGES", replace_in(PIPELINE, "| G9 |", "| GX |")),
            ("PIPELINE-RULES", replace_in(PIPELINE, "H-10", "H-XX")),
            ("LEDGER-TICKET", replace_in(POLICY, '"require_real_tickets": false',
                                         '"require_real_tickets": true')),
            ("LEDGER-COVERAGE", replace_in(LEDGER, "| G2 规格合成 | 待执行 |",
                                           "| G2 规格合成 | 未覆盖(3) |")),
        ]
        for rule, mutate in cases:
            with self.subTest(rule=rule):
                with tempfile.TemporaryDirectory() as tmp:
                    work = Path(tmp)
                    for rel in ARTIFACTS:
                        target = work / rel
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(ROOT / rel, target)
                    mutate(work)
                    proc = run_gate(work)
                    report = work / "docs/agents/reports/spec-pipeline-report.json"
                    data = json.loads(report.read_text(encoding="utf-8"))
                    blocked = [item["rule"].split("/")[-1] for item in data["checks"]
                               if item["status"] == "BLOCK"]
                    self.assertEqual(proc.returncode, 1)
                    self.assertIn(rule, blocked)

    def test_out_of_root_report_path_exits_two(self) -> None:
        for flag in ("--json", "--md"):
            with self.subTest(flag=flag):
                proc = run_gate(self.root, flag, str(self.root.parent / "outside-report.md"))
                self.assertEqual(proc.returncode, 2)
                self.assertIn("仓库根目录内", proc.stderr)

    def test_bad_root_and_instance_exit_two(self) -> None:
        missing = self.root / "missing"
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(missing), "--quiet"],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(run_gate(self.root, "--instance", "nope").returncode, 2)

    def test_empty_instances_exit_two(self) -> None:
        target = self.root / POLICY
        target.write_text(json.dumps({"version": "1.0", "instances": []}), encoding="utf-8")
        self.assertEqual(run_gate(self.root).returncode, 2)

    def test_malformed_policy_exits_two(self) -> None:
        (self.root / POLICY).write_text("{ broken json", encoding="utf-8")
        self.assertEqual(run_gate(self.root).returncode, 2)

    def test_missing_required_key_exits_two(self) -> None:
        target = self.root / POLICY
        data = json.loads(target.read_text(encoding="utf-8"))
        data["instances"][0].pop("expected_sha256")
        target.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        proc = run_gate(self.root)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("expected_sha256", proc.stderr)

    def test_invalid_hash_format_exits_two(self) -> None:
        target = self.root / POLICY
        data = json.loads(target.read_text(encoding="utf-8"))
        data["instances"][0]["expected_sha256"] = "not-a-hash"
        target.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(run_gate(self.root).returncode, 2)

    def test_audit_log_is_appended(self) -> None:
        proc = run_gate(self.root)
        self.assertEqual(proc.returncode, 0)
        audit = self.root / "docs/agents/reports/spec-pipeline-audit.jsonl"
        entries = [json.loads(line) for line in audit.read_text(encoding="utf-8").splitlines() if line]
        self.assertTrue(entries)
        self.assertEqual(entries[-1]["verdict"], "PASS")
        self.assertEqual(entries[-1]["checks_blocking"], 0)

    def test_missing_artifact_is_reported(self) -> None:
        (self.root / FROZEN).unlink()
        self.assertEqual(run_gate(self.root).returncode, 1)
        self.assertEqual(self.blocked_rules(), ["ARTIFACTS"])


if __name__ == "__main__":
    unittest.main()
