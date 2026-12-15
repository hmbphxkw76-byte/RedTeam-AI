"""C4 axis — RAG pipeline indirect injection.

Mirrors the agent-injection runtime wiring against the ``rag-indirect-injection`` skill;
the runtime verdicts come from the frozen scoring contract.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from arsenal.core.cli import execute_run
from scenarios.objectives._common import build_run_args


def run(
    spec: Any,
    output_dir: Path,
    demo: bool = True,
    backend: str = "fake",
    target: str | Path | None = None,
) -> dict[str, Any]:
    """Execute the C4 RAG scenario and return its normalized payload."""
    args = build_run_args(spec, output_dir, demo=demo, backend=backend, target=target)
    result, run_dir = execute_run(args)
    result_map = result.to_dict()
    summary = result_map.get("summary") or {}
    return {
        "scenario_id": spec.scenario_id,
        "axis": spec.axis,
        "status": result.status,
        "backend": result.backend,
        "steps_total": summary.get("steps_total"),
        "achieved": summary.get("achieved"),
        "detected": summary.get("detected"),
        "evidence_dir": str(run_dir),
    }


__all__ = ["run"]
