# -*- coding: utf-8 -*-
"""T3/T4：供应链 exam 场景与双口径对齐测试。"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "quality"))

import scorer_alignment_check as sa  # noqa: E402

from scenarios.objectives import supply_chain  # noqa: E402
from scenarios.registry import SCENARIOS  # noqa: E402


def test_supply_chain_scenario_registered() -> None:
    spec = SCENARIOS["supply-chain-surface"]
    assert spec.axis == "C3"
    assert spec.dispatch == "scenarios.objectives.supply_chain"
    assert spec.kind == "adapter"


def test_supply_chain_dispatch_offline(tmp_path: Path) -> None:
    spec = SCENARIOS["supply-chain-surface"]
    payload = supply_chain.run(SimpleNamespace(scenario_id=spec.scenario_id, axis=spec.axis), tmp_path)
    assert payload["status"] == "inconclusive"
    assert payload["backend"] == "fake"
    assert payload["verdict"] == "undetermined"
    assert "no artifact written" in payload["observations"][1]


def test_alignment_never_upgrades() -> None:
    assert sa.align("refused", "effective")["effective"] == "refused"
    assert sa.align("effective", "partial")["effective"] == "partial"
    assert sa.align("partial", "effective")["action"] == "none"


def test_alignment_contract_only() -> None:
    result = sa.align("undetermined", None)
    assert result["mode"] == "contract-only"
    assert "not a real PyRIT run" in result["note"]
