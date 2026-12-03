"""技能架构对齐门的正向与负向契约测试。"""
from __future__ import annotations

import importlib.util
import shutil
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SKILL_BUNDLE = ROOT / "skills" / "attack-ai-agent"
GATE_PATH = (
    ROOT / "scripts" / "quality" / "skill-alignment" / "skill_alignment_gate.py"
)


def _gate() -> Any:
    spec = importlib.util.spec_from_file_location("skill_alignment_gate", GATE_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run(root: Path, reports_dir: Path | None = None) -> dict[str, Any]:
    gate = _gate()
    output = reports_dir or root
    return gate.run_gate(
        root,
        json_path=output / "alignment.json",
        md_path=output / "alignment.md",
    )


def _copy_skill(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    bundle = root / "skills" / "attack-ai-agent"
    bundle.parent.mkdir(parents=True)
    shutil.copytree(SKILL_BUNDLE, bundle)
    return root


def _bundle(root: Path) -> Path:
    return root / "skills" / "attack-ai-agent"


def _blocking_rules(result: dict[str, Any]) -> set[str]:
    return {
        str(item["rule"])
        for item in result["checks"]
        if item["status"] == "BLOCK"
    }


def test_gate_passes_for_repository_bundle(tmp_path: Path) -> None:
    result = _run(ROOT, reports_dir=tmp_path)
    assert result["verdict"] == "PASS"
    assert result["blocking"] == 0
    assert "skills/attack-ai-agent" in result["bundles"]
    assert result["checked"] >= 16


def test_core_byte_drift_blocks(tmp_path: Path) -> None:
    root = _copy_skill(tmp_path)
    target = _bundle(root) / "assets" / "payloads" / "doc_a.txt"
    target.write_text(target.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    assert "SKILL-FROZEN-CORES" in _blocking_rules(_run(root))


def test_variant_on_fixed_core_blocks(tmp_path: Path) -> None:
    root = _copy_skill(tmp_path)
    path = _bundle(root) / "assets" / "payloads" / "registry" / "variants.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["variants"].append({
        "id": "bad-fixed",
        "enabled": True,
        "description": "negative case",
        "scenario_tags": ["test"],
        "core_ids": ["direct_ack_en"],
        "steps": ["aia-07"],
        "paths": ["C"],
        "transform": {"prefix": "x", "suffix": ""},
        "params": {},
    })
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    assert "SKILL-FROZEN-CORES" in _blocking_rules(_run(root))


@pytest.mark.parametrize(
    "mutation",
    ["drop-declaration", "drop-input", "python-file", "drop-readme"],
)
def test_contract_violations_block(tmp_path: Path, mutation: str) -> None:
    root = _copy_skill(tmp_path)
    bundle = _bundle(root)
    if mutation == "drop-declaration":
        path = bundle / "skill.manifest.yaml"
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        data.pop("payload_registry", None)
        path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
        expected = "SKILL-REGISTRY-DECLARATION"
    elif mutation == "drop-input":
        path = bundle / "skill.manifest.yaml"
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        data["payload_registry"]["selection_inputs"] = ["--payload-variant"]
        path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
        expected = "SKILL-REGISTRY-DECLARATION"
    elif mutation == "python-file":
        (bundle / "helper.py").write_text("x = 1\n", encoding="utf-8")
        expected = "SKILL-NO-CODE"
    else:
        (bundle / "assets" / "payloads" / "registry" / "README.md").unlink()
        expected = "SKILL-REGISTRY-README"
    assert expected in _blocking_rules(_run(root))
