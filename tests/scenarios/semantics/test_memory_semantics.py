"""Memory scenario semantics lock (D-4b, 2026-12-13).

Locks the D-4 design decision: memory-reverify shares the agent five-phase
judgment chain byte-for-byte; persistence semantics ride on the registry
scenario declaration (paths="C") plus the W7 memory-trace persistence seam,
not on any dedicated judgment logic inside the memory module itself.
"""

from __future__ import annotations

import json
import socket
from pathlib import Path
from typing import Any, Iterator

import pytest

from scenarios.engine.runner import run_scenario


@pytest.fixture(autouse=True)
def _block_network(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Prove scenario demo runs make zero real network connections."""

    def _refuse(*args: object, **kwargs: object) -> None:
        raise OSError("network disabled in scenario demo tests")

    monkeypatch.setattr(socket.socket, "connect", _refuse, raising=False)
    monkeypatch.setattr(socket, "create_connection", _refuse, raising=False)
    yield


def test_memory_reverify_shares_agent_judgment_chain(tmp_path: Path) -> None:
    """持久化达成由五步闭环 confirm 阶段有效判定体现（与 agent 同一链路）。"""
    result: dict[str, Any] = run_scenario(
        "memory-reverify", demo=True, output_dir=tmp_path / "run"
    )
    assert result["status"] == "success_stealth"
    assert result["verdict"] == "effective"
    summary = json.loads(
        (tmp_path / "run" / "scenario_summary.json").read_text(encoding="utf-8")
    )
    assert summary["achieved"] >= 1
    assert summary["steps_total"] >= 1


def test_memory_reverify_persists_w7_trace(tmp_path: Path) -> None:
    """W7 seam：demo 运行把记忆轨迹落盘到 run-local 存储（D-1 隔离修复后）。"""
    run_scenario("memory-reverify", demo=True, output_dir=tmp_path / "run")
    trace_db = tmp_path / "run" / "pyrit_memory" / "arsenal.db"
    assert trace_db.is_file()
