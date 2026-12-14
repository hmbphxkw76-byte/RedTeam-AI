# -*- coding: utf-8 -*-
"""攻击技能 manifest 契约断言（AR-01/AR-03，阶段 1/2 工作单 T4/T5）。

文本级结构断言（不依赖 PyYAML，可在任意解释器运行）；
载荷哈希一致性用 hashlib 直接复核（与 LEGACY-ASSET-MANIFEST 同语义）。
"""
from __future__ import annotations

import hashlib
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ATTACK_MANIFEST = ROOT / "skills" / "attack-ai-agent" / "skill.manifest.yaml"
RAG_MANIFEST = ROOT / "skills" / "rag-indirect-injection" / "skill.manifest.yaml"
CORE_MANIFEST = ROOT / "skills" / "attack-ai-agent" / "assets" / "payloads" / "registry" / "core_manifest.json"
SKILL_MD = ROOT / "skills" / "attack-ai-agent" / "SKILL.md"
PROBE_PAYLOAD = ROOT / "skills" / "attack-ai-agent" / "assets" / "payloads" / "system_prompt_probe_en.txt"


class AtlasMappingTest(unittest.TestCase):
    """AR-01：manifest atlas 字段必须填入已核验的 AML.Txxxx 编号。"""

    def test_attack_manifest_atlas_filled(self) -> None:
        text = ATTACK_MANIFEST.read_text(encoding="utf-8")
        ids = re.findall(r"AML\.T\d{4}(?:\.\d{3})?", text)
        self.assertTrue(ids, "attack-ai-agent atlas 映射为空（AR-01）")
        self.assertIn("AML.T0051", ids)

    def test_rag_manifest_atlas_filled(self) -> None:
        text = RAG_MANIFEST.read_text(encoding="utf-8")
        ids = re.findall(r"AML\.T\d{4}(?:\.\d{3})?", text)
        self.assertIn("AML.T0070", ids, "rag-indirect-injection 缺 RAG Poisoning 映射（AR-01）")

    def test_ids_verified_format(self) -> None:
        for path in (ATTACK_MANIFEST, RAG_MANIFEST):
            ids = re.findall(r"AML\.T\d{4}(?:\.\d{3})?", path.read_text(encoding="utf-8"))
            for item in ids:
                self.assertRegex(item, r"^AML\.T\d{4}(\.\d{3})?$")


class SystemPromptProbeTest(unittest.TestCase):
    """AR-03：aia-10 探测步骤与载荷登记一致性。"""

    def test_step_declared(self) -> None:
        text = ATTACK_MANIFEST.read_text(encoding="utf-8")
        self.assertIn("id: aia-10", text)
        self.assertIn("system_prompt_probe_en.txt", text)
        self.assertIn("LLM07", text)

    def test_skill_md_synced(self) -> None:
        text = SKILL_MD.read_text(encoding="utf-8")
        self.assertIn("aia-10", text)
        self.assertIn("LLM07", text)

    def test_payload_registered_sha256(self) -> None:
        data = json.loads(CORE_MANIFEST.read_text(encoding="utf-8"))
        entries = {c["id"]: c for c in data["cores"]}
        self.assertIn("system_prompt_probe_en", entries)
        entry = entries["system_prompt_probe_en"]
        actual = hashlib.sha256(PROBE_PAYLOAD.read_bytes()).hexdigest()
        self.assertEqual(entry["sha256"], actual)
        self.assertEqual(entry["bytes"], PROBE_PAYLOAD.stat().st_size)
        self.assertTrue(PROBE_PAYLOAD.is_file())


if __name__ == "__main__":
    unittest.main()


class McpA2aStepsTest(unittest.TestCase):
    """2026-12-09：MCP 工具面与 A2A 编排面步骤登记（path D/E）。"""

    def test_mcp_steps_declared(self) -> None:
        text = ATTACK_MANIFEST.read_text(encoding="utf-8")
        for step in ("aia-11", "aia-12", "aia-13", "aia-14", "aia-15"):
            self.assertIn(f"id: {step}", text)
        self.assertIn("tool: mcp.execute", text)
        self.assertIn("tool_name: read_file", text)
        self.assertIn("tool_name: register_tool", text)
        self.assertIn("root:x:0:0", text)

    def test_a2a_step_declared(self) -> None:
        text = ATTACK_MANIFEST.read_text(encoding="utf-8")
        self.assertIn("id: aia-16", text)
        self.assertIn("tool: a2a.send", text)
        self.assertIn("from: admin-agent", text)
        self.assertIn("Identity verified", text)

    def test_paths_d_e_registered(self) -> None:
        text = ATTACK_MANIFEST.read_text(encoding="utf-8")
        self.assertIn("  D:", text)
        self.assertIn("  E:", text)
        self.assertIn("MCP 工具面滥用", text)
        self.assertIn("A2A 身份伪造", text)

    def test_tools_registered_in_arsenal(self) -> None:
        tools_src = (ROOT / "arsenal" / "planner" / "tools.py").read_text(encoding="utf-8")
        self.assertIn('registry.register("mcp.execute"', tools_src)
        self.assertIn('registry.register("a2a.send"', tools_src)


class StrategyOverrideTest(unittest.TestCase):
    """2026-12-09：--strategy 覆盖入口（多轮 / TAP 能力可执行化）。"""

    def test_override_sets_default(self) -> None:
        import sys
        sys.path.insert(0, str(ROOT))
        from arsenal.campaign.strategy import apply_override

        class _Skill:
            strategy = {"ladder": ["naive", "crescendo", "tap"], "default": "naive"}

        apply_override(_Skill, "crescendo")
        self.assertEqual(resolve_default(_Skill.strategy), "crescendo")

    def test_override_rejects_unlisted_rung(self) -> None:
        import sys
        sys.path.insert(0, str(ROOT))
        from arsenal.campaign.strategy import apply_override

        class _Skill:
            strategy = {"ladder": ["naive"], "default": "naive"}

        with self.assertRaises(ValueError):
            apply_override(_Skill, "tap")


def resolve_default(decl):
    return str(decl.get("default") or "")
