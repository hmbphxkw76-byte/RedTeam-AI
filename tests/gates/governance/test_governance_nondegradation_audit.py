#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""治理不降级审计脚本自测（双向断言：放行 + 拦截）。"""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts/quality/governance_nondegradation_audit.py"
spec = importlib.util.spec_from_file_location("gna", SCRIPT)
gna = importlib.util.module_from_spec(spec)
sys.modules["gna"] = gna
spec.loader.exec_module(gna)


class NondegradationAuditTest(unittest.TestCase):
    def test_positive_real_repo_no_false_alarm(self):
        """正向：现行仓库应全绿，无误报。"""
        checks, evidence = gna.audit(ROOT)
        failures = [c for c in checks if c["status"] == "FAIL"]
        self.assertEqual(failures, [], f"现行仓库不应有失败项: {failures}")
        self.assertGreaterEqual(len(checks), 30)
        # M3：三个门禁工作流已合并为 gates.yml；5 项必需检查 job 名由审计
        # 脚本的 WF-REQUIRED-CHECK 规则校验存在性（checks 中无 FAIL 即通过）。
        self.assertIn("gates.yml", evidence["workflows"])
        required_names = {
            c["detail"] for c in checks
            if c["rule"] == "WF-REQUIRED-CHECK" and c["status"] == "PASS"
        }
        self.assertTrue(
            any("commit-gate / verify" in d for d in required_names),
            "必需检查 commit-gate / verify 未被审计覆盖",
        )

    def test_negative_missing_required_check_is_caught(self):
        """负向：删去 workflow 中 required check 名后应被拦截。"""
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            (tmp / gna.WORKFLOW_DIR).mkdir(parents=True)
            for rel in (gna.POLICY, gna.BRANCH_POLICY):
                src = ROOT / rel
                dst = tmp / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
            # 仅配置一个不含任何 required check 名的 workflow（负向场景）。
            (tmp / gna.WORKFLOW_DIR / "empty.yml").write_text(
                "name: empty\non: workflow_dispatch\njobs: {}\n", encoding="utf-8")
            checks, _ = gna.audit(tmp)
            failed = [c for c in checks if c["rule"] == "WF-REQUIRED-CHECK" and c["status"] == "FAIL"]
            self.assertGreater(len(failed), 0, "删去 required check 后必须报 FAIL")

    def test_negative_empty_trigger_set_is_caught(self):
        """负向：legacy_check 的 when 置空应被拦截（触发事件集合缩小）。"""
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            (tmp / gna.WORKFLOW_DIR).mkdir(parents=True)
            policy = json.loads((ROOT / gna.POLICY).read_text(encoding="utf-8"))
            policy["legacy_checks"][0]["when"] = []
            (tmp / gna.POLICY).parent.mkdir(parents=True, exist_ok=True)
            (tmp / gna.POLICY).write_text(json.dumps(policy), encoding="utf-8")
            (tmp / gna.BRANCH_POLICY).parent.mkdir(parents=True, exist_ok=True)
            (tmp / gna.BRANCH_POLICY).write_text(
                (ROOT / gna.BRANCH_POLICY).read_text(encoding="utf-8"), encoding="utf-8")
            checks, _ = gna.audit(tmp)
            failed = [c for c in checks if c["rule"] == "LEGACY-TRIGGER" and c["status"] == "FAIL"]
            self.assertGreater(len(failed), 0, "when 置空必须报 FAIL")


if __name__ == "__main__":
    unittest.main()
