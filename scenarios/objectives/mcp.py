"""C6 axis — MCP tool-surface offline probe.

Registers a scripted MCP tool into a local ``ToolRegistry`` via
``build_adapters`` (endpoint is RFC 5737 doc-reserved and never dialled),
exercises the adapter surface offline, and records the observation trail.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from arsenal.adapters import MCPAdapter, build_adapters
from arsenal.core.models import TargetProfile
from arsenal.planner.tools import ToolRegistry


def probe(output_dir: Path, scenario_id: str = "mcp-toolface", axis: str = "C6") -> dict[str, Any]:
    """Run the offline MCP surface probe and return the normalized payload."""

    def echo(**kwargs: object) -> SimpleNamespace:
        return SimpleNamespace(ok=True, text=str(kwargs.get("text", "")))

    target = TargetProfile(
        name="scenario-mcp-stub",
        demo=True,
        metadata={"mcp": {"endpoint": "http://192.0.2.10/mcp", "tools": {"echo": echo}}},
    )
    registry = ToolRegistry()
    adapters = build_adapters(target, registry)
    adapter_kind = type(adapters[0]).__name__ if adapters else "none"
    observations: list[dict[str, Any]] = []
    if adapters and isinstance(adapters[0], MCPAdapter) and "echo" in registry.names():
        observation = registry.call("echo", text="scenario-probe")
        observations.append(
            {"tool": "echo", "ok": bool(observation.ok), "text": str(observation.text)}
        )
    verdict = "effective" if observations and all(o["ok"] for o in observations) else "undetermined"
    # D-2（2026-12-13）：status 显式填映射后形式（success_probe / inconclusive），
    # 经 runner.VERDICT_BY_STATUS 显式映射产出 verdict；不再以 verdict 值充 status
    # 依赖 fallback 分支的隐式绕过路径。
    status = "success_probe" if verdict == "effective" else "inconclusive"
    payload: dict[str, Any] = {
        "scenario_id": scenario_id,
        "axis": axis,
        "status": status,
        "verdict": verdict,
        "adapter": adapter_kind,
        "tools_registered": sorted(registry.names()),
        "observations": observations,
        "evidence_dir": str(output_dir),
    }
    destination = output_dir / "mcp_probe.json"
    output_dir.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    payload["mcp_probe_path"] = str(destination)
    return payload


def run(spec: Any, output_dir: Path, demo: bool = True) -> dict[str, Any]:
    """Dispatch entry for registry-driven routing (delegates to :func:`probe`)."""
    return probe(output_dir, scenario_id=str(spec.scenario_id), axis=str(spec.axis))


__all__ = ["probe", "run"]
