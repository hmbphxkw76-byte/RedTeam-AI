# -*- coding: utf-8 -*-
"""AR-04: skills/ 分层登记机校验测试。"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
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
class AgentMappingTest(unittest.TestCase):
    """Agent↔skill 迁移对账（台账 §3 ↔ skills 目录 ↔ AGENT_REGISTRY）。"""

    def _root(self, ledger_body: str, skills=("alpha",)):
        import tempfile

        td = tempfile.TemporaryDirectory()
        root = Path(td.name)
        (root / "arsenal").mkdir()
        rows = ["| 目录 | 类别 | 可执行声明 | 验证入口 | 排队状态 |", "|---|---|---|---|---|"]
        for name in skills:
            d = root / "skills" / name
            d.mkdir(parents=True)
            (d / "skill.manifest.yaml").write_text(f"name: {name}\n", encoding="utf-8")
            rows.append(f"| {name} | executable | skill.manifest.yaml | SKILL.md | 已登记 |")
        (root / "skills" / "README.md").write_text(
            "# skills\n\n" + "\n".join(rows) + "\n", encoding="utf-8", newline="\n")
        ledger = root / "docs" / "agents" / "skill-to-agent-migration.md"
        ledger.parent.mkdir(parents=True)
        header = "## 3. 迁移台账\n\n| # | 技能包 | 目标 Agent | 阶段 | 状态 |\n|---|---|---|---|---|\n"
        ledger.write_text(header + ledger_body, encoding="utf-8", newline="\n")
        return root, td

    def test_migrated_requires_registered_agent(self) -> None:
        from unittest import mock

        root, td = self._root("| 1 | alpha | ghost-agent | P0 | migrated |\n")
        try:
            with mock.patch.object(gate, "_registered_agents",
                                    return_value={"attack-agent": "attack"}):
                violations = gate.check(root)
            self.assertTrue(any("ghost-agent" in v for v in violations), violations)
        finally:
            td.cleanup()

    def test_pending_with_registered_agent_is_blocked(self) -> None:
        from unittest import mock

        root, td = self._root("| 1 | alpha | —（待扩容） | P2 | pending |\n")
        try:
            with mock.patch.object(gate, "_registered_agents",
                                    return_value={"alpha-agent": "alpha"}):
                violations = gate.check(root)
            self.assertTrue(any("pending" in v and "contradicts" in v for v in violations),
                            violations)
        finally:
            td.cleanup()

    def test_ledger_covers_every_skill_directory(self) -> None:
        from unittest import mock

        root, td = self._root("| 1 | alpha | alpha-agent | P0 | migrated |\n",
                              skills=("alpha", "beta"))
        try:
            with mock.patch.object(gate, "_registered_agents",
                                    return_value={"alpha-agent": "alpha"}):
                violations = gate.check(root)
            self.assertTrue(any("beta" in v and "migration ledger" in v for v in violations),
                            violations)
        finally:
            td.cleanup()

    def test_pending_without_agent_passes(self) -> None:
        from unittest import mock

        root, td = self._root("| 1 | alpha | —（待扩容） | P2 | pending |\n")
        try:
            with mock.patch.object(gate, "_registered_agents", return_value={}):
                violations = gate.check(root)
            self.assertEqual(violations, [], msg="\n".join(violations))
        finally:
            td.cleanup()


if __name__ == "__main__":
    unittest.main()
