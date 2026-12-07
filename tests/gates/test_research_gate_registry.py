# -*- coding: utf-8 -*-
"""research_gate registry-declared 档的契约守护测试（D-14：随 gate 演进同步更新）。

场景：CI fresh checkout 无运行包实体（ADR-008 runs 不入库）时，docs_registry.json
声明的研究文档判 registry-declared（非 OUT-ORPHAN），DOC-MARKER 扫描面保持连续。
"""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
GATE_DIR = HERE.parent.parent / ".workbuddy" / "skills" / "research" / "scripts" / "research"


def _load_gate_module():
    spec = importlib.util.spec_from_file_location("research_gate", GATE_DIR / "research_gate.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("research_gate", mod)
    spec.loader.exec_module(mod)
    return mod


def _make_root(base: Path, declared: bool, doc_body: str) -> Path:
    """构造最小 docs/research 根：可选 docs_registry 声明 + 一个 findings 文档。"""
    root = base / "docs" / "research"
    root.mkdir(parents=True)
    (root / "runs_retired.json").write_text(json.dumps({"packages": []}), encoding="utf-8")
    if declared:
        reg = base / "docs" / "agents" / "quality"
        reg.mkdir(parents=True)
        (reg / "docs_registry.json").write_text(json.dumps({
            "documents": [{"path": "docs/research/sample-research-findings.md",
                           "role": "research-findings"}],
        }, ensure_ascii=False), encoding="utf-8")
    (root / "sample-research-findings.md").write_text(doc_body, encoding="utf-8", newline="\n")
    return root


class RegistryDeclaredTest(unittest.TestCase):
    def test_declared_doc_is_not_orphan(self) -> None:
        mod = _load_gate_module()
        with tempfile.TemporaryDirectory() as tmp:
            root = _make_root(Path(tmp), declared=True, doc_body="# 样例\n\n- 主张 [C001]\n")
            gate = mod.Gate(root, mod.load_verifier())
            result = gate.run()
            self.assertEqual(result["verdict"], "PASS")
            statuses = {o["path"]: o["status"] for o in result["outputs"]}
            self.assertEqual(statuses["sample-research-findings.md"], "registry-declared")

    def test_undeclared_doc_is_still_orphan(self) -> None:
        mod = _load_gate_module()
        with tempfile.TemporaryDirectory() as tmp:
            root = _make_root(Path(tmp), declared=False, doc_body="# 样例\n\n- 主张 [C001]\n")
            gate = mod.Gate(root, mod.load_verifier())
            result = gate.run()
            statuses = {o["path"]: o["status"] for o in result["outputs"]}
            self.assertEqual(statuses["sample-research-findings.md"], "orphan")
            self.assertEqual(result["counts"]["blocked"], 1)

    def test_declared_doc_requires_markers(self) -> None:
        mod = _load_gate_module()
        with tempfile.TemporaryDirectory() as tmp:
            root = _make_root(Path(tmp), declared=True,
                              doc_body="# 样例\n\n- 无标记断言行\n")
            gate = mod.Gate(root, mod.load_verifier())
            result = gate.run()
            rules = {i["rule"] for i in result["issues"] if i["severity"] == "BLOCK"}
            self.assertIn("DOC-MARKER", rules)


if __name__ == "__main__":
    unittest.main()
