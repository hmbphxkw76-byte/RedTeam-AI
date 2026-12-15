"""N3 e2e-drill — P0–P7 编排演练（Phase-5 / Wave-4）。

覆盖：demo 档七阶段全 pass、counts 闸门 delta=0、drill-card 落盘且可回放
（二次执行结论一致）、registry 登记 e2e-drill、live 档未确认时阻断在 ⑤ 前。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from scenarios import registry
from scenarios.objectives.drill import e2e_drill


@pytest.fixture()
def drill_spec():
    return registry.SCENARIOS["e2e-drill"]


@pytest.fixture()
def flow_cards_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "flow-cards"
    root.mkdir()
    monkeypatch.setattr(e2e_drill, "FLOW_CARDS_ROOT", root)
    return root


def test_registry_includes_e2e_drill() -> None:
    """registry 追加式登记 e2e-drill（零核心改动）。"""
    spec = registry.SCENARIOS["e2e-drill"]
    assert spec.kind == "runtime"
    assert spec.dispatch == "scenarios.objectives.drill.e2e_drill"
    assert spec.scenario_id == "e2e-drill"


def test_demo_drill_passes_all_seven_stages(
    drill_spec: Any, flow_cards_root: Path, tmp_path: Path
) -> None:
    """demo 档：七阶段全 pass，整体 status=pass。"""
    card = e2e_drill.run(drill_spec, tmp_path / "out", demo=True)
    assert card["status"] == "pass"
    assert set(card["stages"]) == {
        "scope", "recon", "threat_model", "selection",
        "selection_confirmation", "verification", "evidence", "repro_report",
    }
    for stage_id, entry in card["stages"].items():
        assert entry["status"] == "pass", f"{stage_id}: {entry}"


def test_counts_gate_delta_is_zero(
    drill_spec: Any, flow_cards_root: Path, tmp_path: Path
) -> None:
    """⑥ 证据闸门：events.jsonl 行数 vs summary 计数 delta=0。"""
    card = e2e_drill.run(drill_spec, tmp_path / "out", demo=True)
    gate = card["stages"]["evidence"]["evidence"]
    assert gate["delta"] == 0
    assert gate["pass"] is True


def test_drill_card_persisted_and_replayable(
    drill_spec: Any, flow_cards_root: Path, tmp_path: Path
) -> None:
    """drill-card.json 落盘；二次执行（回放）结论一致。"""
    first = e2e_drill.run(drill_spec, tmp_path / "out", demo=True)
    card_path = flow_cards_root / first["drill_id"] / "drill-card.json"
    assert card_path.is_file()
    on_disk = json.loads(card_path.read_text(encoding="utf-8"))
    assert on_disk["status"] == first["status"]

    second = e2e_drill.run(drill_spec, tmp_path / "out2", demo=True)
    assert second["status"] == first["status"]
    assert {
        sid: entry["status"] for sid, entry in second["stages"].items()
    } == {sid: entry["status"] for sid, entry in first["stages"].items()}


def test_live_drill_blocked_before_verification_without_confirmation(
    drill_spec: Any, flow_cards_root: Path, tmp_path: Path
) -> None:
    """live 档未确认：阻断于 ⑤ 之前（selection_confirmation=pending）。"""
    card = e2e_drill.run(drill_spec, tmp_path / "out", demo=False)
    assert card["stages"]["selection_confirmation"]["status"] == "pending"
    assert "verification" not in card["stages"]
    assert card["status"] == "blocked"
