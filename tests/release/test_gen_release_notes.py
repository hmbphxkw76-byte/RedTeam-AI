#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_release_notes.py 的单元测试（纯函数 + git 区间 dry-run）。"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "release"))

import gen_release_notes as grn  # noqa: E402


class ParseSubjectTest(unittest.TestCase):
    def test_parse_subject_types(self):
        """四种 subject 形态（plain / scope / bang / unknown）统一解析。"""
        cases = [
            ("feat: add gate", ("feat", "add gate", False)),
            ("fix(gate): handle expiry", ("fix", "(gate) handle expiry", False)),
            ("feat!: change contract", ("feat", "change contract", True)),
            ("weird: nope", ("", "weird: nope")),
        ]
        for subject, expected in cases:
            with self.subTest(subject=subject):
                if len(expected) == 3:
                    self.assertEqual(grn.parse_subject(subject), expected)
                else:
                    ctype, body = expected
                    self.assertEqual((ctype, body), grn.parse_subject(subject)[:2])


class RenderNotesTest(unittest.TestCase):
    def test_groups_sorted_and_breaking_on_top(self):
        entries = ["chore: tidy", "feat: new gate", "fix!: drop v1 api",
                   "fix: patch bug", "not-conventional"]
        notes = grn.render_notes(entries, "v1.0.0", "v1.1.0")
        self.assertIn("## ⚠️ Breaking Changes", notes)
        self.assertLess(notes.index("⚠️ Breaking Changes"), notes.index("## 新功能"))
        self.assertIn("- (nope) not-conventional" if False else "- not-conventional", notes)
        self.assertIn("变更区间：`v1.0.0..v1.1.0`（5 个提交）", notes)

    def test_empty_groups_omitted(self):
        notes = grn.render_notes(["docs: readme"], "a", "b")
        self.assertNotIn("## 新功能", notes)
        self.assertIn("## 文档", notes)


class MainTest(unittest.TestCase):
    def setUp(self):
        # 钩子环境下 git 会向子进程注入 GIT_DIR/GIT_WORK_TREE 等变量。
        # 主树钩子中 GIT_DIR 为相对值（随子进程 cwd 解析，fixture 不受影响）；
        # worktree 钩子中 GIT_DIR 为绝对路径（cwd 失效，fixture 的 git 命令
        # 会全部重定向到真实仓库，造成提交/tag 污染与断言失败）。
        # 先清空 GIT_* 再运行 fixture，保证测试在任意环境下 hermetic（G1 发现）。
        self._saved_git_env = {k: v for k, v in os.environ.items() if k.startswith("GIT_")}
        for key in self._saved_git_env:
            del os.environ[key]
        os.environ["GIT_TERMINAL_PROMPT"] = "0"
        self.tmp = tempfile.TemporaryDirectory()
        repo = Path(self.tmp.name)
        for cmd in (
            ["git", "init", "-q"],
            ["git", "config", "user.email", "t@t"],
            ["git", "config", "user.name", "t"],
            ["git", "commit", "--allow-empty", "-q", "-m", "feat: initial"],
            ["git", "tag", "v0.1.0"],
            ["git", "commit", "--allow-empty", "-q", "-m", "fix: bug one"],
            ["git", "commit", "--allow-empty", "-q", "-m", "feat: thing two"],
            ["git", "tag", "v0.2.0"],
        ):
            subprocess.run(cmd, cwd=repo, check=True, capture_output=True)
        self.repo = repo
        self.prev_cwd = None
        self._saved_cwd = os.getcwd()
        os.chdir(repo)  # git_subjects 以进程 cwd 运行 git

    def tearDown(self):
        os.chdir(self._saved_cwd)
        self.tmp.cleanup()
        for key in list(os.environ):
            if key.startswith("GIT_"):
                del os.environ[key]
        os.environ.update(self._saved_git_env)

    def test_dry_run_stdout(self):
        code = grn.main_with_args(["--base", "v0.1.0", "--head", "v0.2.0", "--stdout"])
        self.assertEqual(code, 0)

    def test_output_file(self):
        out = self.repo / "notes.md"
        code = grn.main_with_args(
            ["--base", "v0.1.0", "--head", "v0.2.0", "--output", str(out)])
        self.assertEqual(code, 0)
        text = out.read_text(encoding="utf-8")
        self.assertIn("- thing two", text)
        self.assertIn("- bug one", text)

    def test_empty_range_exit_1(self):
        code = grn.main_with_args(["--base", "v0.2.0", "--head", "v0.2.0", "--stdout"])
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
