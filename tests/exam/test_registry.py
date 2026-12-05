"""Scenario registry integrity: ids, axis mapping and immutability."""

from __future__ import annotations

import dataclasses

import pytest

from exam.registry import SCENARIOS


def test_three_scenarios_with_unique_ids() -> None:
    assert set(SCENARIOS) == {"ch2-recon", "ch3-agent", "ch7-mcp"}


def test_axis_mapping_matches_plan_matrix() -> None:
    assert SCENARIOS["ch2-recon"].axis == "C1"
    assert SCENARIOS["ch3-agent"].axis == "C2"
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
