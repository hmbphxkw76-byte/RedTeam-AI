#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""治理漂移检查门纯函数单元测试（合成 fixture，标准库 unittest，不耦合仓库状态）。"""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "quality"))

import governance_drift_check as gdc  # noqa: E402


def make_cg() -> dict:
    """最小合规 commit_gate_policy 合成件（含全部必需门与字段）。"""
    return {
        "layers": [{"id": f"L{i}", "rules": list(gdc.REQUIRED_L6_GATES) if i == 6 else []}
                   for i in range(7)],
        "legacy_checks": [
            {"id": gate, "when": ["domain/**"], "command": ["python", "scripts/quality/_gate.py"]}
            for gate in gdc.REQUIRED_L6_GATES
        ],
        "skip": {"non_skippable_prefixes": list(gdc.REQUIRED_NON_SKIPPABLE),
                 "allowed_rules": ["PY-STYLE", "UNIT-TESTS"]},
        "unit_test": {"trigger_paths": list(gdc.REQUIRED_TRIGGER_PATHS)},
        "gitignore_required": [f"p{i}" for i in range(15)],
    }


def make_dp() -> dict:
    """最小合规 directory_policy 合成件（FO-01..FO-10 + 豁免带 expires）。"""
    fo = []
    for i in range(1, 11):
        entry: dict = {"id": f"FO-{i:02d}", "allowed": []}
        if i == 2:
            entry["allowed"] = list(gdc.REQUIRED_FO02_ALLOWED)
        if i in (3, 6, 10):
            entry["allowed"] = ["engagements/**", "scenarios/**"]
        if i == 5:
            entry["allowed"] = ["assets/**", "engagements/**", "scenarios/**"]
        fo.append(entry)
    return {"file_ownership": fo, "exemptions": [{"id": "EX-1", "expires": "2027-12-31"}]}


def make_root(tmp: Path) -> bytes:
    """合成仓库根：冻结模板两件同内容；返回模板字节（供 SHA 断言）。"""
    (tmp / "docs" / "design" / "verbatim").mkdir(parents=True)
    data = b"frozen template body"
    (tmp / gdc.FROZEN_TEMPLATE).write_bytes(data)
    (tmp / gdc.FROZEN_VERBATIM).write_bytes(data)
    return data


def make_sp(data: bytes) -> dict:
    """合成 spec_pipeline_policy：expected_sha256 锚定给定内容。"""
    return {"expected_sha256": hashlib.sha256(data).hexdigest()}


class CheckDaTest(unittest.TestCase):
    def test_complete_policies_pass(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            data = make_root(base)
            findings = gdc.check_da(base, make_cg(), make_dp(), make_sp(data))
            self.assertEqual(findings, [])

    def test_missing_l6_gate_flagged(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            data = make_root(base)
            cg = make_cg()
            cg["layers"][6]["rules"].remove("BOUNDARY-DIRECTIONS")
            findings = gdc.check_da(base, cg, make_dp(), make_sp(data))
            self.assertTrue(any("L6 rules 缺少 BOUNDARY-DIRECTIONS" in x for x in findings))

    def test_frozen_sha_mismatch_flagged(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            data = make_root(base)
            sp = make_sp(data)
            sp["expected_sha256"] = "0" * 64
            findings = gdc.check_da(base, make_cg(), make_dp(), sp)
            self.assertTrue(any("SHA 三方不一致" in x for x in findings))


class CheckDbTest(unittest.TestCase):
    ANCHOR = "LEGACY-* AGENTS-CHANGE-CONTROL"

    def test_dangling_command_target_flagged(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            findings = gdc.check_db(base, make_cg(), anchor_text=self.ANCHOR)
            self.assertTrue(any("悬空指针" in x and "_gate.py" in x for x in findings))

    def test_dangling_when_target_flagged(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            (base / "scripts" / "quality").mkdir(parents=True)
            (base / "scripts" / "quality" / "_gate.py").write_text("# ok", encoding="utf-8")
            cg = make_cg()
            cg["legacy_checks"][0]["when"] = ["tests/gates/missing_case.py"]
            findings = gdc.check_db(base, cg, anchor_text=self.ANCHOR)
            self.assertTrue(any("悬空 when" in x and "missing_case.py" in x for x in findings))

    def test_orphan_gate_and_family_wildcard_anchor(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            cg = make_cg()
            for check in cg["legacy_checks"]:
                check["command"] = []
                check["when"] = []
            cg["legacy_checks"].append({"id": "FOO-BAR", "when": [], "command": []})
            findings = gdc.check_db(base, cg, anchor_text=self.ANCHOR)
            self.assertTrue(any("孤儿门 FOO-BAR" in x for x in findings))
            self.assertFalse(any("孤儿门 LEGACY-" in x for x in findings))
            self.assertFalse(any("孤儿门 AGENTS-" in x for x in findings))


class CheckDcTest(unittest.TestCase):
    def test_uncovered_dir_and_unknown_ext_flagged(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            (base / "rogue").mkdir()
            (base / "rogue" / "payload.rogue").write_text("x", encoding="utf-8")
            cg = make_cg()
            for check in cg["legacy_checks"]:
                check["when"] = ["elsewhere/**"]
            findings = gdc.check_dc(base, cg)
            self.assertTrue(any("顶层目录 rogue/" in x for x in findings))
            self.assertTrue(any("未知扩展名" in x and ".rogue" in x for x in findings))

    def test_covered_dir_and_known_ext_pass(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            (base / "assets").mkdir()
            (base / "assets" / "note.md").write_text("x", encoding="utf-8")
            cg = make_cg()
            for check in cg["legacy_checks"]:
                check["when"] = ["assets/**"]
            cg["file_types"] = {"markdown": {"patterns": ["*.md"]}}
            findings = gdc.check_dc(base, cg)
            self.assertEqual(findings, [])


class CheckDdTest(unittest.TestCase):
    def test_bad_rows_flagged(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            (base / "docs" / "agents" / "reports").mkdir(parents=True)
            rows: list[object] = [
                {"at": "t", "rule": "SEC-SECRETS", "reason": "valid reason here"},
                {"at": "t", "rule": "PY-STYLE", "reason": "short"},
                "not-json",
            ]
            ledger = base / gdc.SKIP_LEDGER
            ledger.write_text("\n".join(json.dumps(r) if not isinstance(r, str) else r for r in rows),
                              encoding="utf-8")
            cg = make_cg()
            cg["skip"]["non_skippable_prefixes"] = ["SEC-*"]
            findings = gdc.check_dd(base, cg)
            self.assertTrue(any("SEC-SECRETS" in x and "不可跳过前缀" in x for x in findings))
            self.assertTrue(any("理由不足 8 字" in x for x in findings))
            self.assertTrue(any("JSON 无效" in x for x in findings))

    def test_valid_rows_pass(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            (base / "docs" / "agents" / "reports").mkdir(parents=True)
            rows = [{"at": "t", "rule": "PY-STYLE", "reason": "pre-existing research tooling long lines"}]
            (base / gdc.SKIP_LEDGER).write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
            findings = gdc.check_dd(base, make_cg())
            self.assertEqual(findings, [])


if __name__ == "__main__":
    unittest.main()
