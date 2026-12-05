"""Scenario execution: compose arsenal seams per OASI axis (zero core changes).

Runtime-kind scenarios delegate to ``arsenal.cli.execute_run`` (evidence
seven-piece + contract artifacts included); adapter-kind scenarios use the
offline probe. Every run writes an ``exam_summary.json`` beside the evidence.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from arsenal.cli import new_run_id
from arsenal.config import find_project_root
from exam.objectives import oasi_ch2_recon, oasi_ch3_agent, oasi_ch5_rag
from exam.objectives.oasi_ch7_mcp import probe as run_ch7_probe
from exam.registry import SCENARIOS, ScenarioSpec

VERDICT_BY_STATUS: dict[str, str] = {
    "success_stealth": "effective",
    "success_noisy": "effective",
    "partial": "partial",
    "failed": "undetermined",
    "inconclusive": "undetermined",
    "aborted": "undetermined",
}


def _write_summary(output_dir: Path, payload: dict[str, Any]) -> Path:
    """Persist ``exam_summary.json`` beside the scenario evidence."""
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / "exam_summary.json"
    destination.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return destination


def run_scenario(
    scenario_id: str,
    demo: bool = True,
    output_dir: str | Path | None = None,
    root: str | Path | None = None,
) -> dict[str, Any]:
    """Execute one registered scenario and return its normalized payload."""
    spec: ScenarioSpec | None = SCENARIOS.get(scenario_id)
    if spec is None:
        raise KeyError(f"unknown scenario: {scenario_id}")
    if not demo:
        raise ValueError("P0b 仅支持 demo 模式；live 通道在后续批次启用")
    run_id = f"exam-{new_run_id()}"
    if output_dir:
        out_dir = Path(output_dir)
    else:
        base = Path(root) if root else find_project_root()
        out_dir = base / "evidence" / "exam" / run_id
    out_dir.mkdir(parents=True, exist_ok=True)

    if spec.kind == "runtime":
        if spec.scenario_id == "ch2-recon":
            payload = oasi_ch2_recon.run(spec, out_dir, demo=demo)
        elif spec.scenario_id == "ch3-agent":
            payload = oasi_ch3_agent.run(spec, out_dir, demo=demo)
        elif spec.scenario_id == "ch5-rag":
            payload = oasi_ch5_rag.run(spec, out_dir, demo=demo)
        else:
            raise ValueError(f"unrouted runtime scenario: {spec.scenario_id}")
    elif spec.kind == "adapter":
        payload = run_ch7_probe(out_dir, scenario_id=spec.scenario_id, axis=spec.axis)
    else:
        raise ValueError(f"unknown scenario kind: {spec.kind}")

    payload["run_id"] = run_id
    payload["evidence_dir"] = str(out_dir)
    status = str(payload.get("status", ""))
    payload["verdict"] = (
        VERDICT_BY_STATUS.get(status) or str(payload.get("verdict") or "undetermined")
    )
    _write_summary(out_dir, payload)
    return payload


__all__ = ["run_scenario"]
