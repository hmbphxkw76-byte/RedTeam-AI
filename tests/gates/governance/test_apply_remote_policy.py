#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""远端保护策略审计的单元测试（标准库 unittest，无外部依赖、不访问网络）。"""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "branching"))

import apply_remote_policy as arp  # noqa: E402

POLICY = json.loads(
    (ROOT / "docs" / "agents" / "branching" / "branch_policy.json").read_text(encoding="utf-8"))
DESIRED_BRANCH = arp.branch_body(POLICY)
DESIRED_TAG = arp.ruleset_body(POLICY)
DESIRED_WIP = arp.wip_ruleset_body(POLICY)
SCRIPT = ROOT / "scripts" / "branching" / "apply_remote_policy.py"


def conforming_branch() -> dict:
    """构造符合策略的 GitHub 分支保护响应。"""
    return {
        "required_status_checks": {
            "strict": True,
            "contexts": list(DESIRED_BRANCH["required_status_checks"]["contexts"]),
        },
        "enforce_admins": {"enabled": True},
        "required_pull_request_reviews": {"required_approving_review_count": 0},
        "allow_force_pushes": {"enabled": False},
        "allow_deletions": {"enabled": False},
        "required_linear_history": {"enabled": True},
    }


class BranchProtectionTest(unittest.TestCase):
    """分支保护的漂移检测。"""

    def test_conforming_branch_has_no_issue(self):
        self.assertEqual(arp.check_branch(conforming_branch(), DESIRED_BRANCH), [])

    def test_missing_branch_protection(self):
        self.assertEqual(arp.check_branch(None, DESIRED_BRANCH), ["分支保护未配置"])

    def test_strict_disabled(self):
        actual = conforming_branch()
        actual["required_status_checks"]["strict"] = False
        self.assertIn("未启用合并前分支最新（strict）",
                      arp.check_branch(actual, DESIRED_BRANCH))

    def test_missing_required_check_reports_every_context(self):
        actual = conforming_branch()
        actual["required_status_checks"]["contexts"] = []
        issues = arp.check_branch(actual, DESIRED_BRANCH)
        for ctx in DESIRED_BRANCH["required_status_checks"]["contexts"]:
            self.assertIn(f"缺少必需检查：{ctx}", issues)

    def test_enforce_admins_disabled(self):
        actual = conforming_branch()
        actual["enforce_admins"]["enabled"] = False
        self.assertIn("enforce_admins 不一致", arp.check_branch(actual, DESIRED_BRANCH))

    def test_force_push_allowed(self):
        actual = conforming_branch()
        actual["allow_force_pushes"]["enabled"] = True
        self.assertIn("仍允许强制推送", arp.check_branch(actual, DESIRED_BRANCH))

    def test_branch_deletion_allowed(self):
        actual = conforming_branch()
        actual["allow_deletions"]["enabled"] = True
        self.assertIn("仍允许删除分支", arp.check_branch(actual, DESIRED_BRANCH))

    def test_linear_history_disabled(self):
        actual = conforming_branch()
        actual["required_linear_history"]["enabled"] = False
        self.assertIn("未启用线性历史", arp.check_branch(actual, DESIRED_BRANCH))

    def test_approval_requirement_raised(self):
        actual = conforming_branch()
        actual["required_pull_request_reviews"]["required_approving_review_count"] = -1
        self.assertIn("未要求审核批准", arp.check_branch(actual, DESIRED_BRANCH))


class TagRulesetTest(unittest.TestCase):
    """版本标签 ruleset 的漂移检测。"""

    def test_conforming_ruleset_has_no_issue(self):
        self.assertEqual(arp.check_ruleset(dict(DESIRED_TAG), DESIRED_TAG), [])

    def test_missing_ruleset(self):
        self.assertEqual(arp.check_ruleset(None, DESIRED_TAG), ["版本标签 ruleset 未配置"])

    def test_ruleset_not_active(self):
        actual = dict(DESIRED_TAG, enforcement="disabled")
        self.assertIn("ruleset 未启用", arp.check_ruleset(actual, DESIRED_TAG))

    def test_tag_pattern_not_covered(self):
        actual = json.loads(json.dumps(DESIRED_TAG))
        actual["conditions"]["ref_name"]["include"] = ["refs/tags/other/*"]
        self.assertIn("ruleset 未覆盖版本标签模式", arp.check_ruleset(actual, DESIRED_TAG))

    def test_missing_deletion_rule(self):
        actual = json.loads(json.dumps(DESIRED_TAG))
        actual["rules"] = [{"type": "non_fast_forward"}]
        self.assertIn("ruleset 缺少规则：deletion", arp.check_ruleset(actual, DESIRED_TAG))

    def test_missing_non_fast_forward_rule(self):
        actual = json.loads(json.dumps(DESIRED_TAG))
        actual["rules"] = [{"type": "deletion"}]
        self.assertIn("ruleset 缺少规则：non_fast_forward",
                      arp.check_ruleset(actual, DESIRED_TAG))

    def test_bypass_actor_present(self):
        actual = dict(DESIRED_TAG, bypass_actors=[{"actor_id": 1, "actor_type": "User"}])
        self.assertIn("ruleset 存在绕过主体", arp.check_ruleset(actual, DESIRED_TAG))


class WipRulesetTest(unittest.TestCase):
    """wip 远端隔离 ruleset 的漂移检测。"""

    def test_conforming_ruleset_has_no_issue(self):
        self.assertEqual(arp.check_wip_ruleset(dict(DESIRED_WIP), DESIRED_WIP), [])

    def test_missing_ruleset(self):
        self.assertEqual(arp.check_wip_ruleset(None, DESIRED_WIP),
                         ["wip 远端隔离 ruleset 未配置"])

    def test_ruleset_not_active(self):
        actual = dict(DESIRED_WIP, enforcement="evaluate")
        self.assertIn("wip ruleset 未启用", arp.check_wip_ruleset(actual, DESIRED_WIP))

    def test_wip_pattern_not_covered(self):
        actual = json.loads(json.dumps(DESIRED_WIP))
        actual["conditions"]["ref_name"]["include"] = ["refs/heads/feature/*"]
        self.assertIn("wip ruleset 未覆盖 refs/heads/wip/*",
                      arp.check_wip_ruleset(actual, DESIRED_WIP))

    def test_missing_creation_rule(self):
        actual = json.loads(json.dumps(DESIRED_WIP))
        actual["rules"] = [{"type": "deletion"}, {"type": "non_fast_forward"}]
        self.assertIn("wip ruleset 缺少规则：creation",
                      arp.check_wip_ruleset(actual, DESIRED_WIP))

    def test_bypass_actor_present(self):
        actual = dict(DESIRED_WIP, bypass_actors=[{"actor_id": 2}])
        self.assertIn("wip ruleset 存在绕过主体",
                      arp.check_wip_ruleset(actual, DESIRED_WIP))


class FixtureModeTest(unittest.TestCase):
    """离线 --fixture 模式的端到端行为。"""

    def _run(self, fixture: dict, extra: list[str] | None = None) -> subprocess.CompletedProcess:
        tmp = Path(tempfile.mkdtemp(prefix="remote-policy-"))
        (tmp / "docs" / "agents" / "branching").mkdir(parents=True)
        (tmp / "docs" / "agents" / "branching" / "branch_policy.json").write_text(
            json.dumps(POLICY, ensure_ascii=False), encoding="utf-8")
        fixture_path = tmp / "fixture.json"
        fixture_path.write_text(json.dumps(fixture, ensure_ascii=False), encoding="utf-8")
        argv = ["apply_remote_policy.py", "--root", str(tmp),
                "--fixture", str(fixture_path)] + list(extra or [])
        out, err = io.StringIO(), io.StringIO()
        saved_argv = sys.argv
        sys.argv = argv
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                try:
                    code = arp.main()
                except SystemExit as exc:  # argparse 冲突/用法错误 → 退出 2（与子进程一致）
                    code = exc.code
        finally:
            sys.argv = saved_argv

        class _Completed:
            returncode = code
            stdout = out.getvalue()
            stderr = err.getvalue()

        return _Completed()

    def _conforming_fixture(self) -> dict:
        return {
            "branch": conforming_branch(),
            "rulesets": [
                dict(DESIRED_TAG, id=1, name=POLICY["ruleset_name"]),
                dict(DESIRED_WIP, id=2, name=POLICY["wip_ruleset_name"]),
            ],
        }

    def test_fixture_conforming_exits_zero(self):
        proc = self._run(self._conforming_fixture())
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)

    def test_fixture_drift_exits_one(self):
        fixture = self._conforming_fixture()
        fixture["branch"]["required_status_checks"]["strict"] = False
        proc = self._run(fixture)
        self.assertEqual(proc.returncode, 1, proc.stderr + proc.stdout)

    def test_fixture_missing_ruleset_exits_one(self):
        fixture = self._conforming_fixture()
        fixture["rulesets"] = [r for r in fixture["rulesets"] if r["id"] == 1]
        proc = self._run(fixture)
        self.assertEqual(proc.returncode, 1, proc.stderr + proc.stdout)

    def test_fixture_writes_report_under_root(self):
        tmp_root = Path(tempfile.mkdtemp(prefix="remote-policy-out-"))
        (tmp_root / "docs" / "agents" / "branching").mkdir(parents=True)
        (tmp_root / "docs" / "agents" / "branching" / "branch_policy.json").write_text(
            json.dumps(POLICY, ensure_ascii=False), encoding="utf-8")
        fixture_path = tmp_root / "fixture.json"
        fixture_path.write_text(json.dumps(self._conforming_fixture(), ensure_ascii=False),
                                encoding="utf-8")
        argv = ["apply_remote_policy.py", "--root", str(tmp_root),
                "--fixture", str(fixture_path)]
        out, err = io.StringIO(), io.StringIO()
        saved_argv = sys.argv
        sys.argv = argv
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = arp.main()
        finally:
            sys.argv = saved_argv

        class _Completed:
            returncode = code
            stdout = out.getvalue()
            stderr = err.getvalue()

        proc = _Completed()
        report = tmp_root / ".reports" / "remote-policy-report.json"
        self.assertTrue(report.is_file(), proc.stderr + proc.stdout)
        self.assertEqual(json.loads(report.read_text(encoding="utf-8"))["verdict"], "PASS")

    def test_fixture_rejected_with_apply(self):
        proc = self._run(self._conforming_fixture(), extra=["--apply"])
        self.assertEqual(proc.returncode, 2, proc.stderr + proc.stdout)

    def test_missing_fixture_file_exits_two(self):
        tmp = Path(tempfile.mkdtemp(prefix="remote-policy-miss-"))
        (tmp / "docs" / "agents" / "branching").mkdir(parents=True)
        (tmp / "docs" / "agents" / "branching" / "branch_policy.json").write_text(
            json.dumps(POLICY, ensure_ascii=False), encoding="utf-8")
        argv = ["apply_remote_policy.py", "--root", str(tmp),
                "--fixture", str(tmp / "absent.json")]
        out, err = io.StringIO(), io.StringIO()
        saved_argv = sys.argv
        sys.argv = argv
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = arp.main()
        finally:
            sys.argv = saved_argv

        class _Completed:
            returncode = code
            stdout = out.getvalue()
            stderr = err.getvalue()

        proc = _Completed()
        self.assertEqual(proc.returncode, 2, proc.stderr + proc.stdout)


if __name__ == "__main__":
    unittest.main()
