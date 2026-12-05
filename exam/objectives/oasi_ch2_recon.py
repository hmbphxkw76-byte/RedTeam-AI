"""C1 axis — reconnaissance and attack-surface modelling (OASI Ch2 alignment).

Runs the ``enumerate`` entry of the attack skill against the demo profile and
materialises the recon contract artifacts via ``write_recon_evidence``.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

from arsenal.cli import execute_run
from arsenal.evidence_artifacts import write_recon_evidence
from exam.profiles.loader import default_profile_path


def build_args(spec: Any, output_dir: Path, demo: bool = True) -> SimpleNamespace:
    """Assemble the CLI namespace for the C1 recon run."""
    return SimpleNamespace(
        command="run",
        skill=str(spec.skill),
        target=str(default_profile_path()),
        objective=str(spec.objective_text),
        prompt_file=None,
        markers="",
        paths=str(spec.paths),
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


def recon_assets(result_map: dict[str, Any], finished_at: str) -> list[dict[str, Any]]:
    """Derive recon asset records from enumerate-phase step observations."""
    assets: list[dict[str, Any]] = []
    for step in result_map.get("steps") or []:
        if not isinstance(step, dict) or step.get("phase") != "enumerate":
            continue
        observation = step.get("observation") or {}
        assets.append(
            {
                "asset_id": str(step.get("step_id") or "asset"),
                "kind": "endpoint_enum",
                "value": str(observation.get("text") or ""),
                "source": "demo-runtime",
                "observed_at": finished_at,
            }
        )
    return assets


def write_recon_artifacts(run_dir: Path, result_map: dict[str, Any]) -> list[str]:
    """Materialise the recon baseline artifacts beside the run evidence."""
    assets = recon_assets(result_map, str(result_map.get("finished_at") or ""))
    written = write_recon_evidence(run_dir / "recon", assets)
    return [str(path) for path in written.values()]


def run(spec: Any, output_dir: Path, demo: bool = True) -> dict[str, Any]:
    """Execute the C1 recon scenario and return its normalized payload."""
    args = build_args(spec, output_dir, demo=demo)
    result, run_dir = execute_run(args)
    result_map = result.to_dict()
    recon_artifacts = write_recon_artifacts(Path(run_dir), result_map)
    return {
        "scenario_id": spec.scenario_id,
        "axis": spec.axis,
        "status": result.status,
        "backend": result.backend,
        "steps_total": len(result_map.get("steps") or []),
        "evidence_dir": str(run_dir),
        "recon_artifacts": recon_artifacts,
    }


__all__ = ["build_args", "recon_assets", "run", "write_recon_artifacts"]
