# -*- coding: utf-8 -*-
"""文档退役脚本（document_retirement）的单元测试。

覆盖：类型分类、判定维度（阈值命中/未命中/unknown）、豁免组与外部治理域拦截、
处置计划校验（无计划/缺确认证据/设计域拒绝/删除前置与锚点）、审计日志 9 要素与
指纹完整性、归档登记簿行核验、deprecate -> archive -> delete 全生命周期流程。
"""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts/quality"))

import document_retirement as dr  # noqa: E402


def _minimal_policy(**overrides) -> dict:
    policy = {
        "version": "1.0.0",
        "scope": {"include": ["docs/**/*.md", "*.md"], "exclude": [".git/**", "docs/archive/**"]},
        "reference_scan": {"sources": ["docs/**/*.md", "*.md"]},
        "grace_periods_days": {"deprecate_to_archive": 90, "archive_to_delete": 90},
        "dispositions": {},
        "audit_log": {"path": "docs/archive/retirement-audit.jsonl",
                      "required_fields": list(dr.AUDIT_REQUIRED_FIELDS),
                      "dispositions_enum": ["deprecate", "archive", "delete"]},
        "decommission_registry": {"entries": {}},
        "types": [
            {"id": "T0", "name": "evergreen", "match": ["AGENTS.md"], "retire_when": None,
             "allowed_dispositions": [], "forbidden_dispositions": ["deprecate", "archive", "delete"]},
            {"id": "T2", "name": "standard", "match": ["docs/agents/*.md"],
             "retire_when": {"all": [
                 {"dimension": "superseded", "condition": "successor_active_and_self_historical"},
                 {"dimension": "age_days_since_update", "gte": 365},
                 {"dimension": "inbound_refs", "eq": 0}]},
             "allowed_dispositions": ["deprecate", "archive", "delete"],
             "forbidden_dispositions": []},
            {"id": "T6", "name": "design", "match": ["docs/design/*.md"],
             "retire_when": {"all": [{"dimension": "system_decommissioned_days", "gte": 180}]},
             "allowed_dispositions": ["deprecate", "archive", "delete"],
             "forbidden_dispositions": []},
            {"id": "T7", "name": "findings", "match": ["docs/research/*.md"], "retire_when": None,
             "allowed_dispositions": ["deprecate"], "forbidden_dispositions": ["delete", "archive"]},
            {"id": "TA", "name": "archived-copy", "match": ["docs/archive/**"], "retire_when": None,
             "allowed_dispositions": ["delete"], "forbidden_dispositions": ["deprecate", "archive"]},
        ],
    }
    policy.update(overrides)
    return policy


def _entry(path: str, status: str = "active", **kw) -> dict:
    base = {"path": path, "role": "engineering-standard", "authority": "L1", "status": status,
            "owner": "architecture", "summary": "", "source_of_truth_for": ""}
    base.update(kw)
    return base


def _write(root: Path, rel: str, text: str) -> None:
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")


def _setup(root: Path, policy: dict, documents: list[dict], files: dict[str, str]) -> None:
    _write(root, dr.POLICY_REL, json.dumps(policy, ensure_ascii=False) + "\n")
    _write(root, dr.REGISTRY_REL,
           json.dumps({"version": "1.0.0", "documents": documents}, ensure_ascii=False) + "\n")
    for rel, text in files.items():
        _write(root, rel, text)


def _backdate_audit(root: Path, days: int) -> None:
    path = root / "docs/archive/retirement-audit.jsonl"
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    for record in records:
        then = datetime.fromisoformat(record["ts"]) - timedelta(days=days)
        record["ts"] = then.isoformat(timespec="seconds")
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records),
                    encoding="utf-8", newline="\n")


class ClassificationAndCriteriaTest(unittest.TestCase):
    """类型分类与判定维度的纯函数行为。"""

    def test_classify_follows_declaration_order(self) -> None:
        types = _minimal_policy()["types"]
        self.assertEqual(dr.classify("AGENTS.md", types)["id"], "T0")
        self.assertEqual(dr.classify("docs/agents/foo.md", types)["id"], "T2")
        self.assertEqual(dr.classify("docs/design/x.md", types)["id"], "T6")
        self.assertIsNone(dr.classify("docs/other/x.md", types))

    def test_dimension_gte_eq_unknown(self) -> None:
        ok, detail = dr.evaluate_dimension({"dimension": "age_days_since_update", "gte": 365},
                                           {"age_days_since_update": 400})
        self.assertTrue(ok)
        ok, detail = dr.evaluate_dimension({"dimension": "age_days_since_update", "gte": 365},
                                           {"age_days_since_update": 100})
        self.assertFalse(ok)
        ok, detail = dr.evaluate_dimension({"dimension": "age_days_since_update", "gte": 365}, {})
        self.assertFalse(ok)
        self.assertIn("unknown", detail)

    def test_rule_requires_all_dimensions(self) -> None:
        rule = {"all": [{"dimension": "age_days_since_update", "gte": 365},
                        {"dimension": "inbound_refs", "eq": 0}]}
        hit, failed = dr.evaluate_rule(rule, {"age_days_since_update": 400, "inbound_refs": 2})
        self.assertFalse(hit)
        self.assertEqual(len(failed), 1)
        hit, failed = dr.evaluate_rule(rule, {"age_days_since_update": 400, "inbound_refs": 0})
        self.assertTrue(hit)
        self.assertEqual(failed, [])

    def test_condition_evaluators(self) -> None:
        hit, _ = dr.evaluate_rule({"all": [{"dimension": "superseded",
                                            "condition": "successor_active_and_self_historical"}]},
                                  {"registry_status": "historical", "superseded_by": "docs/x.md"})
        self.assertTrue(hit)
        hit, detail = dr.evaluate_rule({"all": [{"dimension": "superseded",
                                                 "condition": "claims_fully_landed_in_design_ssot"}]}, {})
        self.assertFalse(hit)
        self.assertTrue(any("unknown" in item for item in detail), detail)

    def test_fingerprint_is_stable_sha_prefix(self) -> None:
        self.assertEqual(dr.fingerprint("T2", "docs/a.md", "delete"),
                         dr.fingerprint("T2", "docs/a.md", "delete"))
        self.assertNotEqual(dr.fingerprint("T2", "docs/a.md", "delete"),
                            dr.fingerprint("T2", "docs/a.md", "archive"))


class ScanTest(unittest.TestCase):
    """只读扫描：候选判定、豁免清单与报告落盘。"""

    def _root(self) -> tuple[Any, Path]:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        policy = _minimal_policy()
        files = {
            "AGENTS.md": "> **状态**：active（L0，现行）｜**主题**：代理入口\n",
            "docs/agents/foo.md": "> **状态**：active（L1，现行）｜**主题**：示例\n\n正文。\n",
            "docs/agents/bar.md": "> **状态**：active（L1，现行）｜**主题**：继任\n\n正文。\n",
        }
        documents = [_entry("AGENTS.md", role="root-contract", authority="L0"),
                     _entry("docs/agents/foo.md"), _entry("docs/agents/bar.md")]
        _setup(root, policy, documents, files)
        return tmp, root

    def test_fresh_repo_has_zero_candidates(self) -> None:
        _tmp, root = self._root()
        code = dr.cmd_scan(root, dr.REPORT_JSON_REL, dr.REPORT_MD_REL)
        self.assertEqual(code, 0)
        payload = json.loads((root / dr.REPORT_JSON_REL).read_text(encoding="utf-8"))
        self.assertEqual(payload["verdict"], "ZERO-CANDIDATES")
        self.assertEqual(payload["candidates"], [])
        report = (root / dr.REPORT_MD_REL).read_text(encoding="utf-8")
        self.assertTrue(report.endswith("\n"))
        self.assertNotIn("\r", report)

    def test_superseded_stale_unreferenced_doc_becomes_candidate(self) -> None:
        _tmp, root = self._root()
        target = root / "docs/agents/foo.md"
        stale = datetime.now().timestamp() - 400 * 86400
        os.utime(target, (stale, stale))
        registry_path = root / dr.REGISTRY_REL
        data = json.loads(registry_path.read_text(encoding="utf-8"))
        for entry in data["documents"]:
            if entry["path"] == "docs/agents/foo.md":
                entry["status"] = "historical"
                entry["superseded_by"] = "docs/agents/bar.md"
        registry_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8", newline="\n")
        policy = json.loads((root / dr.POLICY_REL).read_text(encoding="utf-8"))
        audit = dr.load_audit(root, policy)
        counters = dr.reference_counters(root, dr.walk_scope(root, policy), policy)
        sources = dr._source_files(root, policy)
        signals = dr.build_signals(root, "docs/agents/foo.md",
                                   {"status": "historical", "superseded_by": "docs/agents/bar.md"},
                                   counters, sources, policy, audit)
        hit, failed = dr.evaluate_rule(
            dr.classify("docs/agents/foo.md", policy["types"])["retire_when"], signals)
        self.assertTrue(hit, failed)

    def test_exempt_types_listed_with_reason(self) -> None:
        _tmp, root = self._root()
        dr.cmd_scan(root, dr.REPORT_JSON_REL, dr.REPORT_MD_REL)
        payload = json.loads((root / dr.REPORT_JSON_REL).read_text(encoding="utf-8"))
        exempt_ids = {item["type"] for item in payload["exempt"]}
        self.assertIn("T0", exempt_ids)


class ApplyPolicyRefusalTest(unittest.TestCase):
    """处置计划校验：缺证据、豁免组、设计域、删除前置与锚点。"""

    def _root_with_doc(self) -> tuple[Any, Path]:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        policy = _minimal_policy()
        header = "> **状态**：active（L1，现行）｜**主题**：示例规范\n"
        _setup(root, policy,
               [_entry("AGENTS.md", role="root-contract", authority="L0"),
                _entry("docs/agents/foo.md"), _entry("docs/research/findings.md")],
               {"docs/agents/foo.md": header + "\n正文。\n",
                "docs/research/findings.md": "# findings\n"})
        return tmp, root

    def _plan(self, items: list[dict]) -> dict:
        return {"plan_id": "retire-test-01", "approval_evidence": "issue #99 确认记录",
                "items": items}

    def test_missing_plan_file_is_usage_error(self) -> None:
        _tmp, root = self._root_with_doc()
        self.assertEqual(dr.cmd_apply(root, "", False, "tester"), 2)

    def test_missing_approval_evidence_is_refused(self) -> None:
        _tmp, root = self._root_with_doc()
        plan = {"plan_id": "p1", "approval_evidence": "", "items": [
            {"path": "docs/agents/foo.md", "disposition": "deprecate"}]}
        _write(root, "plans/p1.json", json.dumps(plan, ensure_ascii=False))
        code = dr.cmd_apply(root, "plans/p1.json", False, "tester")
        self.assertEqual(code, 1)
        self.assertEqual(dr.load_audit(root, _minimal_policy()), [])

    def test_delete_on_protected_type_is_refused(self) -> None:
        _tmp, root = self._root_with_doc()
        plan = self._plan([{"path": "docs/research/findings.md", "disposition": "delete",
                            "anchor": {"kind": "git-tag", "ref": "archive/x"}}])
        _write(root, "plans/p2.json", json.dumps(plan, ensure_ascii=False))
        code = dr.cmd_apply(root, "plans/p2.json", False, "tester")
        self.assertEqual(code, 1)

    def test_design_domain_refers_to_design_guard(self) -> None:
        _tmp, root = self._root_with_doc()
        _write(root, "docs/design/skill.md", "# design\n")
        plan = self._plan([{"path": "docs/design/skill.md", "disposition": "archive"}])
        _write(root, "plans/p3.json", json.dumps(plan, ensure_ascii=False))
        code = dr.cmd_apply(root, "plans/p3.json", False, "tester")
        self.assertEqual(code, 1)

    def test_delete_without_prior_record_or_anchor_is_refused(self) -> None:
        _tmp, root = self._root_with_doc()
        plan = self._plan([{"path": "docs/agents/foo.md", "disposition": "delete"}])
        _write(root, "plans/p4.json", json.dumps(plan, ensure_ascii=False))
        code = dr.cmd_apply(root, "plans/p4.json", False, "tester")
        self.assertEqual(code, 1)

    def test_special_case_delete_with_anchor_passes_dry_run(self) -> None:
        _tmp, root = self._root_with_doc()
        _write(root, "docs/archive/general/docs/agents/foo.md", "archived\n")
        plan = self._plan([{"path": "docs/agents/foo.md", "disposition": "delete",
                            "special_case_evidence": "空文件误入库，已核验零引用",
                            "anchor": {"kind": "docs-archive"}}])
        _write(root, "plans/p5.json", json.dumps(plan, ensure_ascii=False))
        code = dr.cmd_apply(root, "plans/p5.json", False, "tester")
        self.assertEqual(code, 0)
        self.assertTrue((root / "docs/agents/foo.md").is_file())


class LifecycleFlowTest(unittest.TestCase):
    """deprecate -> archive -> delete 全流程：registry、存根、登记簿与审计联动。"""

    def _root(self) -> tuple[Any, Path]:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        policy = _minimal_policy()
        header = "> **状态**：active（L1，现行）｜**主题**：示例规范\n"
        _setup(root, policy, [_entry("docs/agents/foo.md")],
               {"docs/agents/foo.md": header + "\n正文内容。\n"})
        return tmp, root

    def test_full_lifecycle(self) -> None:
        _tmp, root = self._root()
        plans = [
            ("plans/d1.json", {"plan_id": "d1", "approval_evidence": "issue #1",
                               "items": [{"path": "docs/agents/foo.md", "disposition": "deprecate",
                                          "superseded_by": "docs/agents/bar.md"}]}),
            ("plans/d2.json", {"plan_id": "d2", "approval_evidence": "issue #2",
                               "items": [{"path": "docs/agents/foo.md", "disposition": "archive",
                                          "category": "general"}]}),
        ]
        for rel, plan in plans:
            _write(root, rel, json.dumps(plan, ensure_ascii=False))
        self.assertEqual(dr.cmd_apply(root, "plans/d1.json", True, "tester"), 0)
        registry = json.loads((root / dr.REGISTRY_REL).read_text(encoding="utf-8"))
        entry = next(e for e in registry["documents"] if e["path"] == "docs/agents/foo.md")
        self.assertEqual(entry["status"], "historical")
        self.assertEqual(entry.get("superseded_by"), "docs/agents/bar.md")
        doc_text = (root / "docs/agents/foo.md").read_text(encoding="utf-8")
        self.assertIn("historical", doc_text.splitlines()[0])
        policy = json.loads((root / dr.POLICY_REL).read_text(encoding="utf-8"))
        self.assertEqual(len(dr.load_audit(root, policy)), 1)

        _backdate_audit(root, 100)
        self.assertEqual(dr.cmd_apply(root, "plans/d2.json", True, "tester"), 0)
        archive_rel = "docs/archive/general/docs/agents/foo.md"
        self.assertTrue((root / archive_rel).is_file())
        stub = (root / "docs/agents/foo.md").read_text(encoding="utf-8")
        self.assertIn("已并入", stub)
        registry = json.loads((root / dr.REGISTRY_REL).read_text(encoding="utf-8"))
        paths = {e["path"]: e["status"] for e in registry["documents"]}
        self.assertEqual(paths["docs/agents/foo.md"], "redirect")
        self.assertEqual(paths[archive_rel], "historical")
        reg_md = (root / dr.ARCHIVE_REGISTRY_REL).read_text(encoding="utf-8")
        self.assertIn(archive_rel, reg_md)
        self.assertEqual(len(dr.load_audit(root, policy)), 2)

        _backdate_audit(root, 100)
        _write(root, "plans/d3.json", json.dumps(
            {"plan_id": "d3", "approval_evidence": "issue #3",
             "items": [{"path": archive_rel, "disposition": "delete",
                        "anchor": {"kind": "docs-archive"}}]}, ensure_ascii=False))
        self.assertEqual(dr.cmd_apply(root, "plans/d3.json", True, "tester"), 0)
        self.assertFalse((root / archive_rel).exists())
        registry = json.loads((root / dr.REGISTRY_REL).read_text(encoding="utf-8"))
        self.assertNotIn(archive_rel, {e["path"] for e in registry["documents"]})
        reg_md = (root / dr.ARCHIVE_REGISTRY_REL).read_text(encoding="utf-8")
        self.assertIn("已删除", reg_md)
        self.assertEqual(len(dr.load_audit(root, policy)), 3)
        self.assertEqual(dr.cmd_verify(root, quiet=False), 0)


class VerifyAuditTest(unittest.TestCase):
    """verify 子命令：审计日志完整性、时间序、指纹与归档登记簿。"""

    def _root_with_audit(self, lines: list[str]) -> tuple[Any, Path]:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        _setup(root, _minimal_policy(), [], {})
        record = dr.make_record("tester", "docs/agents/foo.md", "deprecate", "T2",
                                "issue #1", "abc1234", "git history", "dead" * 16)
        good = json.dumps(record, ensure_ascii=False)
        _write(root, "docs/archive/retirement-audit.jsonl",
               "".join(line + "\n" for line in (lines if lines else [good])))
        _write(root, dr.ARCHIVE_REGISTRY_REL,
               "# 文档归档登记簿\n\n| 原路径 | 归档路径 | 日期 | 处置 | 说明 | superseded_by |\n"
               "|---|---|---|---|---|---|\n")
        return tmp, root

    def test_intact_log_passes(self) -> None:
        _tmp, root = self._root_with_audit([])
        self.assertEqual(dr.cmd_verify(root, quiet=False), 0)

    def test_fingerprint_mismatch_is_blocked(self) -> None:
        record = dr.make_record("tester", "docs/a.md", "deprecate", "T2", "ev", "h", "r", "s")
        record["fingerprint"] = "deadbeef0000"
        _tmp, root = self._root_with_audit([json.dumps(record, ensure_ascii=False)])
        self.assertEqual(dr.cmd_verify(root, quiet=False), 1)

    def test_backwards_ts_is_blocked(self) -> None:
        r1 = dr.make_record("t", "docs/a.md", "deprecate", "T2", "ev", "h", "r", "s")
        r2 = dr.make_record("t", "docs/b.md", "archive", "T2", "ev", "h", "r", "s")
        r2["ts"] = "2000-01-01T00:00:00+00:00"
        _tmp, root = self._root_with_audit(
            [json.dumps(r1, ensure_ascii=False), json.dumps(r2, ensure_ascii=False)])
        self.assertEqual(dr.cmd_verify(root, quiet=False), 1)

    def test_missing_required_field_is_blocked(self) -> None:
        record = dr.make_record("t", "docs/a.md", "deprecate", "T2", "ev", "h", "r", "s")
        record.pop("blob_sha_before")
        _tmp, root = self._root_with_audit([json.dumps(record, ensure_ascii=False)])
        self.assertEqual(dr.cmd_verify(root, quiet=False), 1)

    def test_archive_row_with_missing_target_is_blocked(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        _setup(root, _minimal_policy(), [], {})
        _write(root, dr.ARCHIVE_REGISTRY_REL,
               "# 文档归档登记簿\n\n| 原路径 | 归档路径 | 日期 | 处置 | 说明 | superseded_by |\n"
               "|---|---|---|---|---|---|\n"
               "| docs/a.md | docs/archive/general/docs/a.md | 2026-12-04 | archive(T2) | - | - |\n")
        self.assertEqual(dr.cmd_verify(root, quiet=False), 1)


class PolicyShapeTest(unittest.TestCase):
    """仓库正式策略 JSON 的结构与类型覆盖。"""

    def test_repository_policy_passes_verify(self) -> None:
        policy = dr.load_policy(ROOT)
        self.assertEqual(dr.verify_policy(policy), [])
        type_ids = {t["id"] for t in policy["types"]}
        self.assertTrue({"T0", "T1", "T2", "T4", "T5", "T6", "T7", "T10"} <= type_ids)
        for entry in policy["types"]:
            if entry.get("retire_when") is None:
                continue
            for spec in entry["retire_when"]["all"]:
                ok, _ = dr.evaluate_dimension(spec, {})
                known = (spec["dimension"] in dr.REF_DIMENSION_MAP
                         or spec["dimension"] in {"age_days_since_update", "age_days",
                                                  "superseded_duration_days", "line_number_refs",
                                                  "system_decommissioned_days", "version_eol_days",
                                                  "feature_decommissioned_days"}
                         or "condition" in spec)
                self.assertTrue(known, f"unknown dimension in {entry['id']}: {spec}")


if __name__ == "__main__":
    unittest.main()
