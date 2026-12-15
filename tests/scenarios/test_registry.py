"""Scenario registry integrity: ids, axis mapping, dispatch and immutability."""

from __future__ import annotations

import dataclasses
import importlib
import re

import pytest

from scenarios.registry import SCENARIOS

# R-P01 alignment: capability modules carry no course-chapter naming; the
# chapter axis survives only as ScenarioSpec.axis metadata.
_CHAPTER_LABEL = re.compile(r"ch\d|OASI\s*Ch", re.IGNORECASE)


def test_eight_scenarios_with_unique_ids() -> None:
    # W7 (P1-7): memory re-verify joins (issue #182); AR-07 adds the offline
    # supply-chain surface; N3 (2026-12-12): e2e-drill joins; N1: defense-verify.
    assert set(SCENARIOS) == {
        "recon-baseline",
        "agent-injection",
        "rag-injection",
        "mcp-toolface",
        "memory-reverify",
        "supply-chain-surface",
        "e2e-drill",
        "defense-verify",
        "enterprise-rag-audit",
        "enterprise-agent-redteam",
        "enterprise-supply-chain-audit",
    }


def test_axis_mapping_matches_plan_matrix() -> None:
    assert SCENARIOS["recon-baseline"].axis == "C1"
    assert SCENARIOS["agent-injection"].axis == "C2"
    assert SCENARIOS["rag-injection"].axis == "C4"
    assert SCENARIOS["mcp-toolface"].axis == "C6"


def test_specs_are_frozen() -> None:
    spec = SCENARIOS["agent-injection"]
    with pytest.raises(dataclasses.FrozenInstanceError):
        spec.axis = "C9"  # type: ignore[misc]


def test_runtime_scenarios_use_owned_skill() -> None:
    for scenario_id in ("recon-baseline", "agent-injection"):
        assert SCENARIOS[scenario_id].kind == "runtime"
        assert SCENARIOS[scenario_id].skill == "attack-ai-agent"
    assert SCENARIOS["mcp-toolface"].kind == "adapter"


def test_rag_scenario_binds_rag_skill() -> None:
    """P1-1 fix: the RAG capability scenario must drive the rag skill bundle."""
    spec = SCENARIOS["rag-injection"]
    assert spec.kind == "runtime"
    assert spec.skill == "rag-indirect-injection"


def test_no_chapter_labels_in_registry() -> None:
    """Chapter identifiers are prep-time references only, never registry labels."""
    for scenario_id, spec in SCENARIOS.items():
        assert not _CHAPTER_LABEL.search(scenario_id), scenario_id
        assert not _CHAPTER_LABEL.search(spec.title), scenario_id
        assert not _CHAPTER_LABEL.search(spec.objective_text), scenario_id


EXPECTED_DISPATCH = {
    "recon-baseline": "scenarios.objectives.recon",
    "agent-injection": "scenarios.objectives.agent",
    "rag-injection": "scenarios.objectives.rag",
    "mcp-toolface": "scenarios.objectives.mcp",
    "memory-reverify": "scenarios.objectives.memory",
}


def test_dispatch_values_match_capability_modules() -> None:
    for scenario_id, expected in EXPECTED_DISPATCH.items():
        assert SCENARIOS[scenario_id].dispatch == expected


def test_every_scenario_has_dispatch() -> None:
    for scenario_id, spec in SCENARIOS.items():
        assert spec.dispatch, f"scenario missing dispatch: {scenario_id}"
        assert importlib.import_module(spec.dispatch) is not None
