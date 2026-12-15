#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gitignore 关键条目完整性门的单元测试（标准库 unittest + 临时目录夹具）。"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "quality"))

import gitignore_guard as guard  # noqa: E402

REQUIRED_ALL = [
    "config/targets.local.json",
    "config/targets/*.local.yaml",
    "config/targets/*.local.json",
    "config/targets/local*.yaml",
    ".env",
    ".env.*",
    "evidence/**/captured-values.local.*",
    "evidence/**/captured-values.local.jsonl",
    "scenarios/evidence/*.local.md",
    "scenarios/evidence/*.local.txt",
    "scenarios/evidence/*.local.json",
    "scenarios/evidence/.seal.local.json",
    ".planning/",
    ".reports/",
    ".workbuddy/memory/",
]


def make_root(tmp: Path, required: list[str], gitignore_lines: list[str]) -> Path:
    """构造最小夹具仓库：策略 JSON + .gitignore。"""
    policy_dir = tmp / "docs" / "agents" / "quality"
    policy_dir.mkdir(parents=True, exist_ok=True)
    (policy_dir / "commit_gate_policy.json").write_text(
        json.dumps({"gitignore_required": required}), encoding="utf-8"
    )
    (tmp / ".gitignore").write_text("\n".join(gitignore_lines) + "\n", encoding="utf-8")
    return tmp


class UnitRulesTest(unittest.TestCase):
    def test_active_lines_skips_comments_and_blank(self):
        self.assertEqual(
            guard.active_lines("# 注释\n\n  .env  \n!.env\n"),
            [".env", "!.env"],
        )

    def test_missing_entries_reports_missing_and_negated(self):
        missing, negated = guard.missing_entries(
            [".env", ".planning/", ".reports/"], ["!.planning/"]
        )
        # 正行缺失与被反选是两条独立失败路径：.planning/ 同时落入两者。
        self.assertEqual(missing, [".env", ".planning/", ".reports/"])
        self.assertEqual(negated, [".planning/"])

    def test_load_required_rejects_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs" / "agents" / "quality").mkdir(parents=True)
            (root / "docs" / "agents" / "quality" / "commit_gate_policy.json").write_text(
                json.dumps({}), encoding="utf-8"
            )
            with self.assertRaises(ValueError):
                guard.load_required(root, None)


class CliBehaviourTest(unittest.TestCase):
    def test_pass_when_all_entries_present(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_root(Path(tmp), REQUIRED_ALL, REQUIRED_ALL)
            self.assertEqual(guard.main(["--root", str(root)]), 0)

    def test_fail_on_missing_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            lines = [line for line in REQUIRED_ALL if line != ".reports/"]
            root = make_root(Path(tmp), REQUIRED_ALL, lines)
            self.assertEqual(guard.main(["--root", str(root)]), 1)

    def test_fail_on_negated_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_root(Path(tmp), REQUIRED_ALL, REQUIRED_ALL + ["!.planning/"])
            self.assertEqual(guard.main(["--root", str(root)]), 1)

    def test_structural_error_on_missing_gitignore(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs" / "agents" / "quality").mkdir(parents=True)
            (root / "docs" / "agents" / "quality" / "commit_gate_policy.json").write_text(
                json.dumps({"gitignore_required": [".env"]}), encoding="utf-8"
            )
            self.assertEqual(guard.main(["--root", str(root)]), 2)

    def test_real_repo_passes(self):
        """当前仓库真实 .gitignore + 真实策略必须通过（防误报回归）。"""
        self.assertEqual(guard.main(["--root", str(ROOT), "--quiet"]), 0)


if __name__ == "__main__":
    unittest.main()
