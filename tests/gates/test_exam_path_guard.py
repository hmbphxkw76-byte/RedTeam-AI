# -*- coding: utf-8 -*-
"""exam_path_guard 四条规则的单元测试（Plan B 配套，P-06）。

T1 夹具根目录逐规则验证；T2 真实仓库集成（要求 exam 批与策略同批落地后全绿）。
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "quality"))

import exam_path_guard as guard  # noqa: E402


class Rule1OsaiNamingTest(unittest.TestCase):
    """R1：exam/** 下禁止 osai/oasi 命名。"""

    def test_osai_named_file_reported(self) -> None:
        with self._tmp_exam() as root:
            (root / "exam" / "objectives" / "osai_ch9_x.py").write_text("x = 1\n", encoding="utf-8")
            ok, problems = guard.run(root)
            self.assertFalse(ok)
            self.assertTrue(any("R1" in p and "osai_ch9_x.py" in p for p in problems))

    def test_oasi_named_file_reported_case_insensitive(self) -> None:
        with self._tmp_exam() as root:
            (root / "exam" / "OASI_Notes.md").write_text("note\n", encoding="utf-8")
            ok, problems = guard.run(root)
            self.assertFalse(ok)
            self.assertTrue(any("R1" in p for p in problems))

    def _tmp_exam(self):
        return self._make_root()

    def _make_root(self):
        import tempfile

        return _TempRoot()


class _TempRoot:
    """极简临时根目录上下文（避免依赖 contextlib 复杂断言）。"""

    def __enter__(self) -> Path:
        import tempfile

        self._td = tempfile.TemporaryDirectory()
        root = Path(self._td.name)
        (root / "exam" / "objectives").mkdir(parents=True)
        (root / "exam" / "registry.py").write_text(
            "SCENARIOS: dict = {}\n", encoding="utf-8"
        )
        return root

    def __exit__(self, *exc) -> None:
        self._td.cleanup()


class Rule2DispatchTargetsTest(unittest.TestCase):
    """R2：registry dispatch 目标必须存在。"""

    def _registry(self, text: str):
        import tempfile

        td = tempfile.TemporaryDirectory()
        root = Path(td.name)
        (root / "exam").mkdir()
        (root / "exam" / "registry.py").write_text(text, encoding="utf-8")
        return root, td

    def test_missing_dispatch_target_reported(self) -> None:
        root, td = self._registry(
            'ScenarioSpec(scenario_id="ghost-x", dispatch="exam.objectives.ghost")\n'
        )
        try:
            ok, problems = guard.run(root)
            self.assertFalse(ok)
            self.assertTrue(any("R2" in p and "ghost" in p for p in problems))
        finally:
            td.cleanup()

    def test_empty_dispatch_reported(self) -> None:
        root, td = self._registry('ScenarioSpec(scenario_id="ghost-x", dispatch="")\n')
        try:
            ok, problems = guard.run(root)
            self.assertFalse(ok)
            self.assertTrue(any("R2" in p and "ghost-x" in p for p in problems))
        finally:
            td.cleanup()

    def test_existing_dispatch_target_passes_rule2(self) -> None:
        import tempfile

        td = tempfile.TemporaryDirectory()
        root = Path(td.name)
        (root / "exam" / "objectives").mkdir(parents=True)
        (root / "exam" / "objectives" / "recon.py").write_text("x = 1\n", encoding="utf-8")
        (root / "exam" / "registry.py").write_text(
            'ScenarioSpec(scenario_id="recon-baseline", dispatch="exam.objectives.recon")\n',
            encoding="utf-8",
        )
        (root / "exam" / "index.md").write_text(
            "exam/ tests/exam/ assets/datasets/oasi-scenarios/ skills/rag-indirect-injection/",
            encoding="utf-8",
        )
        try:
            ok, problems = guard.run(root)
            self.assertFalse(any(p.startswith("R2") for p in problems), problems)
        finally:
            td.cleanup()


class Rule3IndexRegistrationTest(unittest.TestCase):
    """R3：exam/index.md 必须登记全部考试内容落点。"""

    def test_missing_index_reported(self) -> None:
        import tempfile

        td = tempfile.TemporaryDirectory()
        root = Path(td.name)
        (root / "exam").mkdir()
        (root / "exam" / "registry.py").write_text("", encoding="utf-8")
        try:
            ok, problems = guard.run(root)
            self.assertFalse(ok)
            self.assertTrue(any("R3" in p and "index.md" in p for p in problems))
        finally:
            td.cleanup()

    def test_incomplete_index_reported(self) -> None:
        import tempfile

        td = tempfile.TemporaryDirectory()
        root = Path(td.name)
        (root / "exam").mkdir()
        (root / "exam" / "registry.py").write_text("", encoding="utf-8")
        (root / "exam" / "index.md").write_text("only exam/ here\n", encoding="utf-8")
        try:
            ok, problems = guard.run(root)
            self.assertFalse(ok)
            self.assertTrue(any("R3" in p and "tests/exam/" in p for p in problems))
        finally:
            td.cleanup()


class Rule4LocalEvidenceTest(unittest.TestCase):
    """R4：exam/evidence/ 明文必须 .local.* 且 gitignore 含排除模式。"""

    def _root_with_gitignore(self, gitignore: str):
        import tempfile

        td = tempfile.TemporaryDirectory()
        root = Path(td.name)
        (root / "exam" / "evidence").mkdir(parents=True)
        (root / "exam" / "registry.py").write_text("", encoding="utf-8")
        (root / "exam" / "index.md").write_text(
            "exam/ tests/exam/ assets/datasets/oasi-scenarios/ skills/rag-indirect-injection/",
            encoding="utf-8",
        )
        (root / ".gitignore").write_text(gitignore, encoding="utf-8")
        return root, td

    def test_plaintext_without_local_suffix_reported(self) -> None:
        root, td = self._root_with_gitignore(
            "exam/evidence/*.local.md\nexam/evidence/*.local.txt\nexam/evidence/*.local.json\n"
        )
        try:
            (root / "exam" / "evidence" / "report.md").write_text("plain\n", encoding="utf-8")
            ok, problems = guard.run(root)
            self.assertFalse(ok)
            self.assertTrue(any("R4" in p and "report.md" in p for p in problems))
        finally:
            td.cleanup()

    def test_missing_gitignore_pattern_reported(self) -> None:
        root, td = self._root_with_gitignore("unrelated\n")
        try:
            ok, problems = guard.run(root)
            self.assertFalse(ok)
            self.assertTrue(any("R4" in p and ".gitignore" in p for p in problems))
        finally:
            td.cleanup()

    def test_local_files_pass_rule4(self) -> None:
        root, td = self._root_with_gitignore(
            "exam/evidence/*.local.md\nexam/evidence/*.local.txt\nexam/evidence/*.local.json\n"
        )
        try:
            (root / "exam" / "evidence" / "report.local.md").write_text("x\n", encoding="utf-8")
            ok, problems = guard.run(root)
            self.assertFalse(any(p.startswith("R4") for p in problems), problems)
        finally:
            td.cleanup()

    def test_code_files_pass_rule4(self) -> None:
        """R4 只约束明文产物；evidence/ 内代码文件（.py）不算明文。"""
        root, td = self._root_with_gitignore(
            "exam/evidence/*.local.md\nexam/evidence/*.local.txt\nexam/evidence/*.local.json\n"
        )
        try:
            (root / "exam" / "evidence" / "chain.py").write_text("x = 1\n", encoding="utf-8")
            (root / "exam" / "evidence" / "__init__.py").write_text("", encoding="utf-8")
            ok, problems = guard.run(root)
            self.assertFalse(any(p.startswith("R4") for p in problems), problems)
        finally:
            td.cleanup()


class RealRepoIntegrationTest(unittest.TestCase):
    """T2：真实仓库（exam 批 + 本策略批合并后）必须全绿。"""

    def test_real_repo_passes_all_rules(self) -> None:
        ok, problems = guard.run(ROOT)
        self.assertTrue(ok, problems)


if __name__ == "__main__":
    unittest.main()
