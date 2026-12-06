"""W3 seam: standards coverage computation (central registry, design :4617).

The registry partitions declared standards and kill_chain stages into
covered/uncovered against the executed step ids; ``_checks`` embeds the
coverage section only when the skill declares standards (fail-soft design).
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import yaml

from arsenal.evidence_artifacts import _checks
from arsenal.standards import load_registry, standards_coverage

REGISTRY: dict = {
    "version": 1,
    "mappings": {
        "LLM01": ["aia-02", "aia-04", "aia-05"],
        "ASI01": ["aia-02", "aia-04", "aia-05"],
        "ASI06": ["aia-06"],
    },
    "kill_chain": {
        "recon": ["aia-01"],
        "poison": ["aia-04", "aia-06"],
        "hijack": ["aia-02", "aia-05"],
        "persist": ["aia-06"],
        "impact": ["aia-07", "aia-08"],
    },
}


def test_standards_coverage_partitions_declared_standards() -> None:
    """W3-T1 (US-3): registry partitions declared standards/kc into covered/uncovered."""
    executed = {"aia-01", "aia-02", "aia-03"}
    out = standards_coverage(
        declared_standards=["LLM01", "ASI01", "ASI06"],
        declared_kill_chain=["recon", "hijack", "persist"],
        registry=REGISTRY,
        executed_step_ids=executed,
    )
    assert [item["id"] for item in out["standards"]["covered"]] == ["LLM01", "ASI01"]
    # covered steps are the executed hits, not the full registry mapping
    assert out["standards"]["covered"][0]["steps"] == ["aia-02"]
    assert [item["id"] for item in out["standards"]["uncovered"]] == ["ASI06"]
    assert [item["id"] for item in out["kill_chain"]["covered"]] == ["recon", "hijack"]
    assert [item["id"] for item in out["kill_chain"]["uncovered"]] == ["persist"]
    assert out["registry_version"] == 1


def test_standards_coverage_fail_soft_without_registry() -> None:
    """W3-T1 (US-8): missing registry -> everything uncovered, never crashes."""
    out = standards_coverage(
        declared_standards=["LLM01"],
        declared_kill_chain=["recon"],
        registry={},
        executed_step_ids={"aia-01", "aia-02"},
    )
    assert [item["id"] for item in out["standards"]["uncovered"]] == ["LLM01"]
    assert out["standards"]["covered"] == []


def test_checks_coverage_section_from_skill_spec() -> None:
    """W3-T1 (US-3): _checks gains coverage only when the skill declares standards."""
    events: list[dict[str, object]] = []
    result = {
        "steps": [
            {"step_id": "aia-01", "score": {"verdict": "effective"}},
            {"step_id": "aia-02", "score": {"verdict": "effective"}},
        ]
    }
    skill = SimpleNamespace(
        spec={
            "standards": ["LLM01", "ASI01", "ASI06"],
            "kill_chain": ["recon", "hijack", "persist"],
        }
    )
    doc = _checks(events, result, skill=skill)
    coverage = doc["coverage"]
    assert [item["id"] for item in coverage["standards"]["covered"]] == [
        "LLM01",
        "ASI01",
    ]
    assert [item["id"] for item in coverage["standards"]["uncovered"]] == ["ASI06"]
    legacy = _checks(events, result)
    assert "coverage" not in legacy


def test_load_registry_reads_versioned_file(tmp_path: Path) -> None:
    """W3-T1 (US-2): the registry loads from config/standards-registry.yaml."""
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "standards-registry.yaml").write_text(
        yaml.safe_dump(REGISTRY), encoding="utf-8"
    )
    loaded = load_registry(tmp_path)
    assert loaded["version"] == 1
    assert loaded["mappings"]["ASI06"] == ["aia-06"]
    assert load_registry(tmp_path / "missing") == {}
