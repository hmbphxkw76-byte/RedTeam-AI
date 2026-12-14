# -*- coding: utf-8 -*-
"""目录治理标准（建议 1–3）单元测试：注册表、语义建议、依赖方向、错位共享、目录登记。"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "quality"))

from scripts.quality import architecture_consistency_gate as arch_gate  # noqa: E402
import structure_gate as struct_gate  # noqa: E402
from directory import policy as dir_policy  # noqa: E402


class RegistryTest(unittest.TestCase):
    """建议 1 数据层：domains 注册表加载与章程完整性。"""

    def setUp(self) -> None:
        self.policy = dir_policy.load_policy(Path(__file__).resolve().parents[3])

    def test_domains_registry_has_arsenal_domains(self) -> None:
        domains = self.policy.get("domains", {})
        for name in ("core", "weapons", "reporting", "governance", "planner",
                    "recon", "backends", "campaign", "infrastructure"):
            self.assertIn(f"arsenal/{name}", domains)

    def test_every_domain_has_charter_and_owner(self) -> None:
        for key, meta in self.policy.get("domains", {}).items():
            self.assertTrue(meta.get("charter"), f"{key} 缺 charter")
            self.assertTrue(meta.get("owner"), f"{key} 缺 owner")


class SuggestPathsTest(unittest.TestCase):
    """建议 1 消费层：语义级落域建议与既有兜底路径。"""

    def setUp(self) -> None:
        self.policy = dir_policy.load_policy(Path(__file__).resolve().parents[3])

    def test_arsenal_file_gets_domain_suggestion_first(self) -> None:
        suggestions = dir_policy.suggest_paths(self.policy, "arsenal/reporting/new_report.py")
        self.assertTrue(suggestions)
        self.assertEqual(suggestions[0], "arsenal/reporting/new_report.py")

    def test_weapon_file_maps_to_weapons_domain(self) -> None:
        suggestions = dir_policy.suggest_paths(self.policy, "arsenal/weapons/new_weapon.py")
        self.assertEqual(suggestions[0], "arsenal/weapons/new_weapon.py")

    def test_non_arsenal_path_keeps_legacy_fallback(self) -> None:
        suggestions = dir_policy.suggest_paths(self.policy, "scripts/quality/new_gate.py")
        self.assertEqual(len(suggestions), 1)
        self.assertIn("scripts/general/new_gate.py", suggestions[0])

    def test_unmatched_stem_falls_back(self) -> None:
        suggestions = dir_policy.suggest_paths(self.policy, "arsenal/core/zzz_unmatched.py")
        # core 关键词兜底命中或既有模板兜底，均不得抛错
        self.assertTrue(suggestions)


class DependencyCheckTest(unittest.TestCase):
    """建议 2：DEP-DIRECTION 检出与组合根豁免。"""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "arsenal/core").mkdir(parents=True)
        (self.root / "arsenal/weapons").mkdir(parents=True)
        (self.root / "arsenal/recon").mkdir(parents=True)
        (self.root / "arsenal/core/models.py").write_text(
            "from arsenal.weapons import payload\n", encoding="utf-8")
        (self.root / "arsenal/core/cli.py").write_text(
            "import arsenal.recon\nimport arsenal.weapons\n", encoding="utf-8")
        (self.root / "arsenal/core/runtime.py").write_text(
            "import arsenal.weapons\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_core_domain_dependency_is_flagged(self) -> None:
        results = arch_gate.check_domain_dependencies(self.root)
        flags = [r for r in results if r["rule"] == "RULE-DEP-DIRECTION"]
        self.assertTrue(any("models.py" in r["detail"] for r in flags))
        # 2026-12-14 ST-6：债务清零后 DEP-DIRECTION 由 WARN 升级为 BLOCK（FAIL）
        self.assertTrue(all(r["status"] == "FAIL" for r in flags))

    def test_composition_root_is_exempt(self) -> None:
        results = arch_gate.check_domain_dependencies(self.root)
        self.assertEqual([r for r in results if "cli.py" in r["detail"]], [])
        self.assertEqual([r for r in results if "runtime.py" in r["detail"]], [])

    def test_clean_tree_has_no_findings(self) -> None:
        (self.root / "arsenal/core/models.py").write_text(
            "from .config import x\n", encoding="utf-8")
        (self.root / "arsenal/core/runtime.py").write_text(
            "from .config import x\n", encoding="utf-8")
        results = arch_gate.check_domain_dependencies(self.root)
        self.assertEqual(
            [r for r in results if r["rule"] == "RULE-DEP-DIRECTION"], [])


class MisplacedCheckTest(unittest.TestCase):
    """建议 2：被多域导入的单域文件检出（core/infrastructure/adapters 豁免）。"""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for domain in ("weapons", "recon", "planner"):
            (self.root / f"arsenal/{domain}").mkdir(parents=True)
        # shared_probe 住在 weapons，却被 recon 与 planner 导入
        (self.root / "arsenal/weapons/shared_probe.py").write_text("", encoding="utf-8")
        (self.root / "arsenal/recon/uses_probe.py").write_text(
            "from arsenal.weapons import shared_probe\n", encoding="utf-8")
        (self.root / "arsenal/planner/uses_probe.py").write_text(
            "from arsenal.weapons import shared_probe\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_misplaced_shared_file_warns(self) -> None:
        results = arch_gate.check_domain_dependencies(self.root)
        flags = [r for r in results if r["rule"] == "RULE-DEP-MISPLACED"]
        self.assertEqual(len(flags), 1)
        self.assertEqual(flags[0]["status"], "WARN")
        self.assertIn("shared_probe", flags[0]["detail"])

    def test_single_importer_not_flagged(self) -> None:
        (self.root / "arsenal/planner/uses_probe.py").write_text(
            "from arsenal.weapons import other_probe\n", encoding="utf-8")
        (self.root / "arsenal/weapons/other_probe.py").write_text("", encoding="utf-8")
        results = arch_gate.check_domain_dependencies(self.root)
        flags = [r for r in results if "other_probe" in r["detail"]]
        self.assertEqual(flags, [])


class DirRegistrationTest(unittest.TestCase):
    """建议 3：arsenal 新域目录未登记章程即 BLOCK。"""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.policy_dir = self.root / "docs" / "agents" / "quality"
        self.policy_dir.mkdir(parents=True)
        self.policy_file = self.policy_dir / "directory_policy.json"
        self.policy_file.write_text(
            '{"domains": {"arsenal/core": {"charter": "基元", "owner": "architecture"}}}',
            encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_unregistered_domain_dir_blocks(self) -> None:
        struct_gate._POLICY_CACHE.clear()
        probe = self.root / "arsenal" / "newdomain" / "probe.py"
        probe.parent.mkdir(parents=True)
        probe.write_text("", encoding="utf-8")
        problems = struct_gate.check_path(self.root, "arsenal/newdomain/probe.py")
        rules = [p["rule"] for p in problems]
        self.assertIn("DIR-REGISTRATION", rules)

    def test_registered_domain_dir_passes(self) -> None:
        struct_gate._POLICY_CACHE.clear()
        data = {"domains": {
            "arsenal/core": {"charter": "基元", "owner": "architecture"},
            "arsenal/newdomain": {"charter": "新域", "owner": "architecture"},
        }}
        self.policy_file.write_text(
            __import__("json").dumps(data), encoding="utf-8")
        problems = struct_gate.check_path(self.root, "arsenal/newdomain/probe.py")
        rules = [p["rule"] for p in problems]
        self.assertNotIn("DIR-REGISTRATION", rules)


if __name__ == "__main__":
    unittest.main()
