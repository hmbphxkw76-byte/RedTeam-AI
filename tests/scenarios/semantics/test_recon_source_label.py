"""Recon source label derivation lock (D-3, 2026-12-13).

 Locks the D-3 fix: recon asset source is derived from the run mode
(demo-runtime / active-runtime) instead of a hardcoded demo label, so live
runs no longer get mis-normalized to low confidence by _normalize_source.
"""

from __future__ import annotations

import socket
from pathlib import Path
from typing import Any, Iterator

import pytest

from arsenal.reporting.evidence_artifacts import _normalize_source
from scenarios.objectives.recon import recon_assets
from scenarios.engine.runner import run_scenario


@pytest.fixture(autouse=True)
def _block_network(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Prove exam demo runs make zero real network connections."""

    def _refuse(*args: object, **kwargs: object) -> None:
        raise OSError("network disabled in exam demo tests")

    monkeypatch.setattr(socket.socket, "connect", _refuse, raising=False)
    monkeypatch.setattr(socket, "create_connection", _refuse, raising=False)
    yield


def test_demo_run_keeps_demo_runtime_label(tmp_path: Path) -> None:
    """行为不变回归：demo 运行 source 仍为 demo-runtime。"""
    run_scenario("recon-baseline", demo=True, output_dir=tmp_path / "run")
    result_map: dict[str, Any] = {
        "steps": [
            {
                "step_id": "s-enum-1",
                "phase": "enumerate",
                "observation": {"text": "https://demo.local/health"},
            }
        ],
        "finished_at": "2026-12-13T00:00:00Z",
    }
    assets = recon_assets(result_map, "2026-12-13T00:00:00Z")
    assert assets[0]["source"] == "demo-runtime"


def test_live_mode_derives_active_runtime_label() -> None:
    """live/pyrit 运行模式派生 active-runtime，命中归一 token active。"""
    result_map: dict[str, Any] = {
        "steps": [
            {
                "step_id": "s-enum-1",
                "phase": "enumerate",
                "observation": {"text": "https://live.local/health"},
            }
        ],
        "finished_at": "2026-12-13T00:00:00Z",
    }
    assets = recon_assets(result_map, "2026-12-13T00:00:00Z", run_mode="active")
    assert assets[0]["source"] == "active-runtime"


def test_normalize_source_vocabulary_lock() -> None:
    """归一口径锁死：demo-runtime→low、active-runtime→active（证据层权威）。"""
    assert _normalize_source("demo-runtime") == "low"
    assert _normalize_source("active-runtime") == "active"
