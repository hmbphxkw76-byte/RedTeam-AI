# -*- coding: utf-8 -*-
"""AR-04: skills/ 分层登记机校验测试。"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "quality"))

import skill_layer_gate as gate  # noqa: E402


class SkillLayerTest(unittest.TestCase):
    def test_real_repo_layer_covers_all_dirs(self) -> None:
        violations = gate.check(ROOT)
        self.assertEqual(violations, [], msg="\n".join(violations))

    def test_missing_row_detected(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as raw:
            tmp = Path(raw)
            (tmp / "skills").mkdir()
            (tmp / "skills" / "alpha").mkdir()
            (tmp / "skills" / "README.md").write_text(
                "# skills\n\n| 目录 | 类别 | 可执行声明 | 验证入口 | 排队状态 |\n"
                "|---|---|---|---|---|\n"
                "| beta | capability-doc | 无 | SKILL.md | 待评估 |\n",
                encoding="utf-8", newline="\n",
            )
            violations = gate.check(tmp)
            self.assertTrue(any("alpha" in v for v in violations))

    def test_capability_doc_with_manifest_is_blocked(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as raw:
            tmp = Path(raw)
            d = tmp / "skills" / "alpha"
            d.mkdir(parents=True)
            (d / "skill.manifest.yaml").write_text("name: alpha\n", encoding="utf-8", newline="\n")
            (tmp / "skills" / "README.md").write_text(
                "# skills\n\n| 目录 | 类别 | 可执行声明 | 验证入口 | 排队状态 |\n"
                "|---|---|---|---|---|\n"
                "| alpha | capability-doc | skill.manifest.yaml | SKILL.md | 待评估 |\n",
                encoding="utf-8", newline="\n",
            )
            violations = gate.check(tmp)
            self.assertTrue(any("capability-doc" in v and "manifest" in v for v in violations))


if __name__ == "__main__":
    unittest.main()
