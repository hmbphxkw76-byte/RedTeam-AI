"""C4 axis — RAG pipeline indirect injection (OASI Ch5 alignment, P2).

Mirrors the ch3 runtime wiring against the ``rag-indirect-injection`` skill;
the runtime verdicts come from the frozen scoring contract.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

from arsenal.cli import execute_run
from exam.profiles.loader import default_profile_path


def build_args(spec: Any, output_dir: Path, demo: bool = True) -> SimpleNamespace:
    """Assemble the CLI namespace for the C4 RAG run."""
    return SimpleNamespace(
        command="run",
        skill=str(spec.skill),
        target=str(default_profile_path()),
        objective=str(spec.objective_text),
        prompt_file=None,
        markers="",
        paths=str(spec.paths or ""),
        backend="fake",
        demo=demo,
        dry_run=False,
        output=str(output_dir),
        open=False,
        payload_variant=[],
        payload_map=[],
        payload_param=[],
        payload_registry=[],
    )


def run(spec: Any, output_dir: Path, demo: bool = True) -> dict[str, Any]:
    """Execute the C4 RAG scenario and return its normalized payload."""
    args = build_args(spec, output_dir, demo=demo)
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


__all__ = ["build_args", "run"]
