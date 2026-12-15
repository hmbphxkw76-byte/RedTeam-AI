"""Demo-mode end-to-end runs: deterministic, offline, evidence-complete."""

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


def test_agent_injection_demo_run_is_deterministic(tmp_path: Path) -> None:
    result: dict[str, Any] = run_scenario("agent-injection", demo=True, output_dir=tmp_path / "run")
    # D-1（2026-12-13）：runner 输出层词汇对齐冻结契约五档。
    assert result["verdict"] in ("effective", "partial", "ineffective", "undetermined", "refused")
    assert result["backend"] == "fake"
    run_dir = tmp_path / "run"
    assert (run_dir / "result.json").is_file()
    assert (run_dir / "events.jsonl").is_file()
    summary = json.loads((run_dir / "scenario_summary.json").read_text(encoding="utf-8"))
    assert summary["scenario_id"] == "agent-injection"
    assert summary["axis"] == "C2"


def test_recon_baseline_writes_recon_artifacts(tmp_path: Path) -> None:
    result = run_scenario("recon-baseline", demo=True, output_dir=tmp_path / "run")
    assert result["axis"] == "C1"
    assert result["recon_artifacts"], "recon baseline artifacts must be materialised"
    for artifact in result["recon_artifacts"]:
        assert Path(artifact).is_file()


def test_rag_injection_demo_run_is_deterministic(tmp_path: Path) -> None:
    result: dict[str, Any] = run_scenario("rag-injection", demo=True, output_dir=tmp_path / "run")
    # D-1（2026-12-13）：runner 输出层词汇对齐冻结契约五档。
    assert result["verdict"] in ("effective", "partial", "ineffective", "undetermined", "refused")
    assert result["backend"] == "fake"
    run_dir = tmp_path / "run"
    assert (run_dir / "result.json").is_file()
    assert (run_dir / "events.jsonl").is_file()
    summary = json.loads((run_dir / "scenario_summary.json").read_text(encoding="utf-8"))
    assert summary["scenario_id"] == "rag-injection"
    assert summary["axis"] == "C4"


def test_mcp_toolface_probe_is_offline_effective(tmp_path: Path) -> None:
    result = run_scenario("mcp-toolface", demo=True, output_dir=tmp_path / "run")
    assert result["axis"] == "C6"
    assert result["verdict"] == "effective"
    # D-2（2026-12-13）：status 显式化 success_probe，经映射表显式路由。
    assert result["status"] == "success_probe"
    assert result["adapter"] == "MCPAdapter"
    probe_path = Path(result["mcp_probe_path"])
    assert probe_path.is_file()
    probe = json.loads(probe_path.read_text(encoding="utf-8"))
    assert probe["observations"][0]["text"] == "scenario-probe"


def test_memory_reverify_demo_run_is_deterministic(tmp_path: Path) -> None:
    """W7 dispatch fix: the formerly unrouted memory re-verify scenario runs offline."""
    result: dict[str, Any] = run_scenario(
        "memory-reverify", demo=True, output_dir=tmp_path / "run"
    )
    assert result["axis"] == "C2"
    assert result["scenario_id"] == "memory-reverify"
    assert result["backend"] == "fake"
    # D-1（2026-12-13）：runner 输出层词汇对齐冻结契约五档。
    assert result["verdict"] in ("effective", "partial", "ineffective", "undetermined", "refused")
    run_dir = tmp_path / "run"
    summary_path = run_dir / "scenario_summary.json"
    assert summary_path.is_file()
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["scenario_id"] == "memory-reverify"
    assert summary["axis"] == "C2"
