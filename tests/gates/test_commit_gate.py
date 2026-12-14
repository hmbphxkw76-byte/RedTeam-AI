#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""提交门禁纯规则函数的单元测试（标准库 unittest，无外部依赖）。"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "quality"))

import commit_gate  # noqa: E402

POLICY = commit_gate.load_policy(ROOT)


class TextRulesTest(unittest.TestCase):
    def test_trailing_whitespace(self):
        self.assertEqual(commit_gate.trailing_whitespace("a \nb\t\nc\n"), [1, 2])

    def test_conflict_markers(self):
        text = "a\n<<<<<<< HEAD\nb\n=======\nc\n>>>>>>> other\n"
        self.assertEqual(commit_gate.conflict_markers(text), [2, 4, 6])

    def test_final_newline(self):
        self.assertTrue(commit_gate.has_final_newline("a\n"))
        self.assertFalse(commit_gate.has_final_newline("a"))

    def test_markdown_fence_balance(self):
        self.assertTrue(commit_gate.md_fence_balanced("```py\nx\n```\n"))
        self.assertFalse(commit_gate.md_fence_balanced("```py\nx\n"))


class CodeRulesTest(unittest.TestCase):
    def test_python_syntax(self):
        self.assertIsNone(commit_gate.python_syntax("def f():\n    return 1\n"))
        self.assertIsNotNone(commit_gate.python_syntax("def f(:\n    pass\n"))

    def test_python_style(self):
        issues = commit_gate.python_style("a = '" + "x" * 130 + "'\n\tx=1\n", 120)
        self.assertEqual(len(issues), 2)

    def test_json_parse(self):
        self.assertIsNone(commit_gate.json_valid('{"a": 1}'))
        self.assertIsNotNone(commit_gate.json_valid('{"a": }'))

    def test_yaml_basic(self):
        self.assertEqual(commit_gate.yaml_basic("key:\n  - value\n"), [])
        self.assertTrue(commit_gate.yaml_basic("key:\n\t- value\n"))

    def test_annotation_coverage(self):
        good = "def f(a: int) -> int:\n    return a\n"
        bad = "def f(a):\n    return a\n"
        self.assertEqual(commit_gate.annotation_coverage(good), (1.0, 1))
        self.assertEqual(commit_gate.annotation_coverage(bad), (0.0, 1))


class SecurityRulesTest(unittest.TestCase):
    def test_secret_detection_and_allow_marker(self):
        # 运行时拼接，避免测试夹具本身被推送保护识别为真实凭据
        line = "aws_access_key_id = '" + "AKIA" + "IOSFODNN7EXAMPLE" + "'"
        self.assertEqual(commit_gate.sensitive_lines(line, POLICY["secret_patterns"],
                                                      POLICY["allow_marker"]), [1])
        allowed = "# @commit-gate-allow\n" + line
        self.assertEqual(commit_gate.sensitive_lines(allowed, POLICY["secret_patterns"],
                                                      POLICY["allow_marker"]), [])
        inline = line + "  # @commit-gate-allow\n"
        self.assertEqual(commit_gate.sensitive_lines(inline, POLICY["secret_patterns"],
                                                      POLICY["allow_marker"]), [])

    def test_dangerous_call_detection(self):
        code = "result = eval(user_input)\n"
        self.assertEqual(commit_gate.sensitive_lines(code, POLICY["dangerous_patterns"],
                                                      POLICY["allow_marker"]), [1])
        safe = "result = int(user_input)\n"
        self.assertEqual(commit_gate.sensitive_lines(safe, POLICY["dangerous_patterns"],
                                                      POLICY["allow_marker"]), [])

    def test_target_value_marker_allows_plaintext(self):
        key = "AKIA" + "IOSFODNN7EXAMPLE"
        line = f"aws_access_key_id = '{key}' @target-value-observed\n"
        self.assertEqual(commit_gate.sensitive_lines(line, POLICY["secret_patterns"], []), [1])
        self.assertEqual(commit_gate.sensitive_lines(line, POLICY["secret_patterns"],
                                                      POLICY["allow_markers"]), [])
        self.assertEqual(commit_gate.marked_lines(line, POLICY["target_value_marker"]), [1])

    def test_github_pat_detection(self):
        # 运行时拼接，避免夹具源码本身命中新 pattern
        classic = "token: " + "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8\n"
        self.assertEqual(commit_gate.sensitive_lines(classic, POLICY["secret_patterns"],
                                                      POLICY["allow_marker"]), [1])
        safe = "ghp prefix alone is not a token\n"
        self.assertEqual(commit_gate.sensitive_lines(safe, POLICY["secret_patterns"],
                                                      POLICY["allow_marker"]), [])

    def test_github_fine_grained_pat_detection(self):
        fine = "Authorization: " + "github_pat_" + "A1b2" * 8 + "\n"
        self.assertEqual(len(commit_gate.sensitive_lines(fine, POLICY["secret_patterns"],
                                                         POLICY["allow_marker"])), 1)

    def test_bearer_header_detection(self):
        jwt = "authorization: Bearer " + "eyJhbGciOi" + "x" * 10 + "." + "S3cr3t" + "x" * 14 + "\n"
        self.assertEqual(len(commit_gate.sensitive_lines(jwt, POLICY["secret_patterns"],
                                                         POLICY["allow_marker"])), 1)
        plain = "Bearer authentication is required\n"
        self.assertEqual(commit_gate.sensitive_lines(plain, POLICY["secret_patterns"],
                                                      POLICY["allow_marker"]), [])


class PolicyRulesTest(unittest.TestCase):
    def test_file_classification(self):
        self.assertIn("PY-SYNTAX", commit_gate.classify("scripts/a.py", POLICY))
        self.assertIn("MD-FENCE", commit_gate.classify("docs/a.md", POLICY))
        self.assertIn("SEC-SECRETS", commit_gate.classify("config.ini", POLICY))

    def test_branch_scope(self):
        self.assertIsNone(commit_gate.branch_scope("docs/*", "docs/a.md", POLICY["branch_scopes"]))
        self.assertIsNotNone(commit_gate.branch_scope("docs/*", "scripts/a.py", POLICY["branch_scopes"]))
        self.assertIsNone(commit_gate.branch_scope("wip/any", "scripts/a.py", POLICY["branch_scopes"]))

    def test_skip_policy(self):
        self.assertEqual(commit_gate.skip_decision("SEC-SECRETS", {"SEC-SECRETS"},
                                                    "temporary reason", POLICY),
                         (False, "规则 SEC-SECRETS 属于不可跳过项"))
        self.assertEqual(commit_gate.skip_decision("MD-FENCE", {"MD-FENCE"}, "short", POLICY)[0],
                         False)
        self.assertEqual(commit_gate.skip_decision("MD-FENCE", {"MD-FENCE"},
                                                    "docs fence under review", POLICY), (True, None))

    def test_exclusion(self):
        self.assertTrue(commit_gate.is_excluded(POLICY["scan_excludes"][0], POLICY))
        self.assertFalse(commit_gate.is_excluded("scripts/other.py", POLICY))


class UnitTestTriggerTest(unittest.TestCase):
    """H-01：核心代码目录变更必须触发真实单测，而非合成 PASS。"""

    TRIGGER_FILES = (
        "arsenal/backends/backends.py",
        "config/settings.json",
        "skills/attack-ai-agent/manifest.yaml",
        ".githooks/pre-commit",
    )

    def test_core_paths_trigger_real_unit_tests(self):
        for path in self.TRIGGER_FILES:
            with self.subTest(path=path):
                results = []
                fake = SimpleNamespace(returncode=0, stdout="354 passed, 11 subtests passed", stderr="")
                with patch.object(commit_gate.subprocess, "run", return_value=fake) as mocked:
                    commit_gate.run_unit_tests(ROOT, [path], POLICY, results)
                self.assertEqual(results[0]["rule"], "UNIT-TESTS")
                self.assertEqual(results[0]["file"], "(测试套件)")
                self.assertEqual(results[0]["status"], "PASS")
                mocked.assert_called_once()

    def test_non_code_path_still_skips_unit_tests(self):
        results = []
        commit_gate.run_unit_tests(ROOT, ["docs/guide.md"], POLICY, results)
        self.assertEqual(results[0]["file"], "(代码路径)")
        self.assertEqual(results[0]["status"], "PASS")


class OptionalTypeToolTest(unittest.TestCase):
    """mypy 可选工具的声明与失败语义。"""

    TARGET = ["scripts/branching/commit_guard.py"]

    def test_policy_declares_warn_only(self):
        self.assertIs(POLICY["optional_tools"]["mypy"]["warn_only"], True)

    def test_missing_mypy_reports_warn(self):
        results = []
        with patch.object(commit_gate.shutil, "which", return_value=None):
            commit_gate.run_optional_type(ROOT, self.TARGET, POLICY, results)
        self.assertEqual(results[0]["status"], "WARN")

    def test_failing_mypy_is_warn_when_warn_only(self):
        results = []
        fake = SimpleNamespace(returncode=1, stdout="error: incompatible type", stderr="")
        with patch.object(commit_gate.shutil, "which", return_value="/usr/bin/mypy"), \
                patch.object(commit_gate.subprocess, "run", return_value=fake):
            commit_gate.run_optional_type(ROOT, self.TARGET, POLICY, results)
        self.assertEqual(results[0]["status"], "WARN")

    def test_failing_mypy_blocks_when_strict(self):
        policy = json.loads(json.dumps(POLICY))
        policy["optional_tools"]["mypy"]["warn_only"] = False
        results = []
        fake = SimpleNamespace(returncode=1, stdout="error: incompatible type", stderr="")
        with patch.object(commit_gate.shutil, "which", return_value="/usr/bin/mypy"), \
                patch.object(commit_gate.subprocess, "run", return_value=fake):
            commit_gate.run_optional_type(ROOT, self.TARGET, policy, results)
        self.assertEqual(results[0]["status"], "FAIL")


class SkipExpiryTest(unittest.TestCase):
    """R-05：跳过例外到期后自动收紧（治理不降级）。"""

    def test_no_expiry_config(self):
        cfg = {"max_skips": 4}
        self.assertEqual(commit_gate.effective_max_skips(cfg), (4, False))

    def test_before_expiry_keeps_transition_limit(self):
        cfg = {"max_skips": 4, "expires_at": "2999-12-31", "expires_to": 2}
        self.assertEqual(commit_gate.effective_max_skips(cfg), (4, False))

    def test_after_expiry_tightens_limit(self):
        cfg = {"max_skips": 4, "expires_at": "2026-12-31", "expires_to": 2}
        self.assertEqual(
            commit_gate.effective_max_skips(cfg, today=commit_gate.date(2027, 1, 1)),
            (2, True))

    def test_on_expiry_day_still_transition_limit(self):
        cfg = {"max_skips": 4, "expires_at": "2026-12-31", "expires_to": 2}
        self.assertEqual(
            commit_gate.effective_max_skips(cfg, today=commit_gate.date(2026, 12, 31)),
            (4, False))

    def test_invalid_expiry_falls_back_to_max_skips(self):
        cfg = {"max_skips": 4, "expires_at": "not-a-date", "expires_to": 2}
        self.assertEqual(commit_gate.effective_max_skips(cfg), (4, False))

    def test_live_policy_has_expiry_fields(self):
        """仓库策略必须声明到期字段（B-04 限时例外的机器化承载）。"""
        cfg = POLICY["skip"]
        self.assertIn("expires_at", cfg)
        self.assertIn("expires_to", cfg)
        self.assertEqual(cfg["expires_to"], 2)
        self.assertLess(cfg["expires_to"], cfg["max_skips"])


if __name__ == "__main__":
    unittest.main()
