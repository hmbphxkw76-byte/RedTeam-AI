"""Scenario registry integrity: ids, axis mapping, dispatch and immutability."""

from __future__ import annotations

import dataclasses
import importlib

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


EXPECTED_DISPATCH = {
    "ch2-recon": "exam.objectives.recon",
    "ch3-agent": "exam.objectives.agent",
    "ch5-rag": "exam.objectives.rag",
    "ch7-mcp": "exam.objectives.mcp",
    "ch3-memory-reverify": "exam.objectives.memory",
}


def test_dispatch_values_match_capability_modules() -> None:
    for scenario_id, expected in EXPECTED_DISPATCH.items():
        assert SCENARIOS[scenario_id].dispatch == expected


def test_every_scenario_has_dispatch() -> None:
    for scenario_id, spec in SCENARIOS.items():
        assert spec.dispatch, f"scenario missing dispatch: {scenario_id}"
        assert importlib.import_module(spec.dispatch) is not None
