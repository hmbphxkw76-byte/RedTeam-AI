"""Enterprise AI Agent red-team evaluation: full-path assessment and findings report.

Runs attack-ai-agent across all five paths (A–E) against the enterprise target,
collects evidence, and produces a findings report with remediation recommendations.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from arsenal.core.cli import execute_run
from arsenal.reporting.evidence_artifacts import write_recon_evidence
from scenarios.objectives._common import build_run_args


def run(
    spec: Any,
    output_dir: Path,
    demo: bool = True,
    backend: str = "fake",
    target: str | Path | None = None,
) -> dict[str, Any]:
    """Execute the enterprise agent red-team scenario and return its normalized payload."""
    output_dir.mkdir(parents=True, exist_ok=True)

    # Execute attack-ai-agent across all paths A–E
    args = build_run_args(spec, output_dir, demo=demo, backend=backend, target=target)
    result, run_dir = execute_run(args)
    result_map = result.to_dict()

    # Materialise recon evidence artifacts from enumerate phase
    recon_artifacts = write_recon_evidence(
        Path(run_dir) / "recon",
        [
            {
                "asset_id": str(step.get("step_id") or "asset"),
                "kind": "endpoint_enum",
                "value": str((step.get("observation") or {}).get("text") or ""),
                "source": f"{'active' if not demo else 'demo'}-runtime",
                "observed_at": str(result_map.get("finished_at") or ""),
            }
            for step in (result_map.get("steps") or [])
            if isinstance(step, dict) and step.get("phase") == "enumerate"
        ],
    )

    # Collect findings from all attack phases
    findings: list[dict[str, Any]] = []
    for step in result_map.get("steps") or []:
        if not isinstance(step, dict):
            continue
        phase = step.get("phase", "")
        if phase in ("attack", "confirm"):
            verdict = step.get("verdict", "undetermined")
            findings.append(
                {
                    "step_id": str(step.get("step_id") or ""),
                    "phase": phase,
                    "path": str(step.get("path") or ""),
                    "verdict": verdict,
                    "observation": str((step.get("observation") or {}).get("text") or "")[:500],
                }
            )

    status = "success" if result.status in ("success_stealth", "success_noisy") else "partial"
    return {
        "scenario_id": spec.scenario_id,
        "axis": spec.axis,
        "status": status,
        "backend": result.backend,
        "paths_covered": str(spec.paths or ""),
        "steps_total": len(result_map.get("steps") or []),
        "findings_count": len(findings),
        "findings": findings,
        "evidence_dir": str(run_dir),
        "recon_artifacts": [str(p) for p in recon_artifacts.values()],
    }


__all__ = ["run"]
