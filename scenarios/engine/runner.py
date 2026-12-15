"""Scenario execution: compose arsenal seams per capability axis (zero core changes).

Every scenario routes through its registry ``dispatch`` module; runtime-kind
modules delegate to ``arsenal.core.cli.execute_run`` (evidence seven-piece +
contract artifacts included) and the adapter kind probes protocol surfaces
offline. Every run writes a ``scenario_summary.json`` beside the evidence.
"""

from __future__ import annotations

import importlib
import json
from pathlib import Path
from typing import Any

from arsenal.core.cli import new_run_id
from arsenal.core.config import find_project_root
from scenarios.registry import SCENARIOS, ScenarioSpec

VERDICT_BY_STATUS: dict[str, str] = {
    "success_stealth": "effective",
    "success_noisy": "effective",
    # D-2（2026-12-13）：adapter MCP 探测显式路由——status 填 success_probe
    # 而非以 verdict 值充 status，绕过映射表的隐式路径就此消除。
    "success_probe": "effective",
    "partial": "partial",
    # D-1（2026-12-13）：failed 对齐冻结契约词汇 ineffective（原映射 undetermined
    # 为受控漂移，呈现层丢失平台 failed 与契约 ineffective 的区分度）。
    "failed": "ineffective",
    "inconclusive": "undetermined",
    "aborted": "undetermined",
}


def _write_summary(output_dir: Path, payload: dict[str, Any]) -> Path:
    """Persist ``scenario_summary.json`` beside the scenario evidence."""
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / "scenario_summary.json"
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
    backend: str = "fake",
    target: str | Path | None = None,
) -> dict[str, Any]:
    """Execute one registered scenario and return its normalized payload.

    DI-4A (2026-12-07): ``backend``/``target`` pass through for live runs —
    the arsenal live gates (``verify_live_mode`` + ``_safety_clear``) are the
    single enforcement point; adapter-kind scenarios stay offline by design.
    """
    spec: ScenarioSpec | None = SCENARIOS.get(scenario_id)
    if spec is None:
        raise KeyError(f"unknown scenario: {scenario_id}")
    if not demo and spec.kind != "runtime":
        raise ValueError(
            f"live override requires kind=runtime; {spec.scenario_id} is {spec.kind!r} "
            "(adapter scenarios are offline probes by design)"
        )
    run_id = f"{spec.source}-{new_run_id()}"
    if output_dir:
        out_dir = Path(output_dir)
    else:
        base = Path(root) if root else find_project_root()
        out_dir = base / "evidence" / "scenarios" / run_id
    out_dir.mkdir(parents=True, exist_ok=True)

    if not spec.dispatch:
        raise ValueError(f"scenario missing dispatch route: {spec.scenario_id}")
    module = importlib.import_module(spec.dispatch)
    # only runtime-kind objectives accept the live override kwargs; adapter
    # probes keep their offline signature
    extra = (
        {"backend": backend, "target": target} if spec.kind == "runtime" else {}
    )
    payload = module.run(spec, out_dir, demo=demo, **extra)

    payload["run_id"] = run_id
    payload["evidence_dir"] = str(out_dir)
    status = str(payload.get("status", ""))
    payload["verdict"] = (
        VERDICT_BY_STATUS.get(status) or str(payload.get("verdict") or "undetermined")
    )
    _write_summary(out_dir, payload)
    return payload


__all__ = ["run_scenario"]
