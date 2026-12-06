"""Scenario execution: compose arsenal seams per capability axis (zero core changes).

Every scenario routes through its registry ``dispatch`` module; runtime-kind
modules delegate to ``arsenal.cli.execute_run`` (evidence seven-piece +
contract artifacts included) and the adapter kind probes protocol surfaces
offline. Every run writes an ``exam_summary.json`` beside the evidence.
"""

from __future__ import annotations

import importlib
import json
from pathlib import Path
from typing import Any

from arsenal.cli import new_run_id
from arsenal.config import find_project_root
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

    if not spec.dispatch:
        raise ValueError(f"scenario missing dispatch route: {spec.scenario_id}")
    module = importlib.import_module(spec.dispatch)
    payload = module.run(spec, out_dir, demo=demo)

    payload["run_id"] = run_id
    payload["evidence_dir"] = str(out_dir)
    status = str(payload.get("status", ""))
    payload["verdict"] = (
        VERDICT_BY_STATUS.get(status) or str(payload.get("verdict") or "undetermined")
    )
    _write_summary(out_dir, payload)
    return payload


__all__ = ["run_scenario"]
