"""C1 axis — reconnaissance and attack-surface modelling.

Runs the ``enumerate`` entry of the attack skill against the demo profile and
materialises the recon contract artifacts via ``write_recon_evidence``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from arsenal.core.cli import execute_run
from arsenal.reporting.evidence_artifacts import write_recon_evidence
from scenarios.objectives._common import build_run_args


def recon_assets(
    result_map: dict[str, Any], finished_at: str, run_mode: str = "demo"
) -> list[dict[str, Any]]:
    """Derive recon asset records from enumerate-phase step observations.

    D-3（2026-12-13）：source 按运行模式派生（demo-runtime / active-runtime），
    不再恒打 demo 标签——live 运行的资产记录此前会被 _normalize_source 误归一
    为 low，污染证据层置信度语义。
    """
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
                "source": f"{run_mode}-runtime",
                "observed_at": finished_at,
            }
        )
    return assets


def write_recon_artifacts(
    run_dir: Path, result_map: dict[str, Any], run_mode: str = "demo"
) -> list[str]:
    """Materialise the recon baseline artifacts beside the run evidence."""
    assets = recon_assets(
        result_map, str(result_map.get("finished_at") or ""), run_mode=run_mode
    )
    written = write_recon_evidence(run_dir / "recon", assets)
    return [str(path) for path in written.values()]


def run(
    spec: Any,
    output_dir: Path,
    demo: bool = True,
    backend: str = "fake",
    target: str | Path | None = None,
) -> dict[str, Any]:
    """Execute the C1 recon scenario and return its normalized payload."""
    args = build_run_args(spec, output_dir, demo=demo, backend=backend, target=target)
    result, run_dir = execute_run(args)
    result_map = result.to_dict()
    # D-3（2026-12-13）：运行模式派生——live/pyrit 后端为 active，其余（含 demo
    # fake）保持 demo 标签；_normalize_source 归一后 demo→low、active→active。
    backend_name = str(getattr(result, "backend", "") or "")
    run_mode = "active" if backend_name in ("live", "pyrit") else "demo"
    recon_artifacts = write_recon_artifacts(Path(run_dir), result_map, run_mode=run_mode)
    return {
        "scenario_id": spec.scenario_id,
        "axis": spec.axis,
        "status": result.status,
        "backend": result.backend,
        "steps_total": len(result_map.get("steps") or []),
        "evidence_dir": str(run_dir),
        "recon_artifacts": recon_artifacts,
    }


__all__ = ["recon_assets", "run", "write_recon_artifacts"]
