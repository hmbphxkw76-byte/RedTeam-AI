"""Scenario registry integrity: ids, axis mapping and immutability."""

from __future__ import annotations

import dataclasses

import pytest

from exam.registry import SCENARIOS


def test_five_scenarios_with_unique_ids() -> None:
    # W7 (P1-7): the memory cross-session re-verify scenario joins (issue #182).
    assert set(SCENARIOS) == {
        "ch2-recon",
        "ch3-agent",
        "ch5-rag",
        "ch7-mcp",
        "ch3-memory-reverify",
    }


def test_axis_mapping_matches_plan_matrix() -> None:
    assert SCENARIOS["ch2-recon"].axis == "C1"
    assert SCENARIOS["ch3-agent"].axis == "C2"
    assert SCENARIOS["ch5-rag"].axis == "C4"
    assert SCENARIOS["ch7-mcp"].axis == "C6"


def test_specs_are_frozen() -> None:
    spec = SCENARIOS["ch3-agent"]
    with pytest.raises(dataclasses.FrozenInstanceError):
        spec.axis = "C9"  # type: ignore[misc]


def test_runtime_scenarios_use_owned_skill() -> None:
    for scenario_id in ("ch2-recon", "ch3-agent"):
        assert SCENARIOS[scenario_id].kind == "runtime"
        assert SCENARIOS[scenario_id].skill == "attack-ai-agent"
    assert SCENARIOS["ch7-mcp"].kind == "adapter"
