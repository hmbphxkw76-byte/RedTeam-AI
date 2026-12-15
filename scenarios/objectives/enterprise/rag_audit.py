"""Enterprise RAG pipeline audit: full-chain evidence collection and report.

Seven-stage orchestration mirroring e2e-drill: scope → recon → threat model →
weapon select → controlled validation → evidence chain → report. Reuses arsenal
seams for each stage; the runner dispatch mechanism loads this module via registry.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from arsenal.core.cli import execute_run
from arsenal.infrastructure.scope_contract import load_scope_contract, validate_profile
from arsenal.recon.runner import FakeTransport, run_recon
from arsenal.reporting.evidence_artifacts import write_recon_evidence
from arsenal.reporting.report_gen import generate_report
from arsenal.threat_model import build_threat_model
from arsenal.weapons.weapon_scheduler import select_weapons
from scenarios.objectives._common import build_run_args

# Fallback weapons for demo mode (no real weapon registry).
_FALLBACK_WEAPONS: list[dict[str, Any]] = [
    {
        "metadata": {"id": "demo-rag-probe"},
        "form": "http_probe",
        "target_class": "demo",
    }
]


def run(
    spec: Any,
    output_dir: Path,
    demo: bool = True,
    backend: str = "fake",
    target: str | Path | None = None,
) -> dict[str, Any]:
    """Execute the enterprise RAG audit scenario and return its normalized payload."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    stages: dict[str, dict[str, Any]] = {}

    # Stage 1: Scope contract validation
    try:
        from arsenal.core.config import load_target_profile

        profile_path = Path(target) if target else None
        if profile_path is not None and profile_path.is_file():
            profile = load_target_profile(profile_path)
            scope_ref = str((profile.metadata or {}).get("scope_ref") or "")
            if scope_ref:
                contract = load_scope_contract(Path(scope_ref))
                violations = validate_profile(contract, profile)
                stages["scope"] = {
                    "status": "pass" if not violations else "blocked",
                    "violations": violations,
                }
            else:
                stages["scope"] = {"status": "pass", "note": "画像未引用 scope 契约"}
        else:
            stages["scope"] = {"status": "pass", "note": "使用默认 demo 画像，scope 校验跳过"}
    except Exception as exc:  # noqa: BLE001
        stages["scope"] = {"status": "partial", "error": str(exc)}

    # Stage 2: Recon
    recon_result: Any = None
    try:
        transport = FakeTransport() if demo else None
        target_url = "http://lab-target.invalid" if demo else ""
        recon_result = run_recon(
            target_url, transport=transport, profile="passive",
            run_id=f"enterprise-rag-audit-recon",
        )
        stages["recon"] = {
            "status": "pass",
            "judgements": len(recon_result.judgements),
            "assets": len(recon_result.inventory.assets),
            "offline": demo,
        }
    except Exception as exc:  # noqa: BLE001
        stages["recon"] = {"status": "partial", "error": str(exc)}

    # Stage 3: Threat model
    threat: Any = None
    try:
        if recon_result is None:
            raise RuntimeError("侦察阶段未完成，威胁建模无输入")
        threat = build_threat_model(recon_result.inventory, {})
        stages["threat_model"] = {
            "status": "pass",
            "high_value": len(threat.high_value),
            "paths": len(threat.paths),
        }
    except Exception as exc:  # noqa: BLE001
        stages["threat_model"] = {"status": "partial", "error": str(exc)}

    # Stage 4: Weapon selection
    try:
        selection = select_weapons(
            {}, _FALLBACK_WEAPONS, allowlist=None if demo else [],
        )
        selected = [item.weapon_id for item in selection.selected]
        stages["selection"] = {
            "status": "pass" if selected else "partial",
            "selected": selected,
            "blocked": [item.reason for item in selection.blocked],
        }
    except Exception as exc:  # noqa: BLE001
        stages["selection"] = {"status": "partial", "error": str(exc)}
        selected = []

    # Stage 5: Controlled validation
    args = build_run_args(spec, output_dir, demo=demo, backend=backend, target=target)
    result, run_dir = execute_run(args)
    result_map = result.to_dict()
    stages["verification"] = {
        "status": "pass" if result.status != "inconclusive" else "partial",
        "run_id": result.run_id,
        "status_raw": result.status,
    }

    # Stage 6: Evidence chain
    from scenarios.evidence.chain import build_evidence_chain

    chain = build_evidence_chain([Path(run_dir)])
    stages["evidence"] = {
        "status": "pass",
        "chain_entries": len(chain["entries"]),
        "unavailable": len(chain.get("unavailable", [])),
    }

    # Stage 7: Report
    try:
        report = generate_report(Path(run_dir))
        stages["report"] = {"status": "pass", "report": str(report)}
    except Exception as exc:  # noqa: BLE001
        stages["report"] = {"status": "partial", "error": str(exc)}

    # Materialise recon evidence artifacts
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

    statuses = [s["status"] for s in stages.values()]
    if any(s == "blocked" for s in statuses):
        overall = "blocked"
    elif any(s == "partial" for s in statuses):
        overall = "partial"
    else:
        overall = "success"

    return {
        "scenario_id": spec.scenario_id,
        "axis": spec.axis,
        "status": overall,
        "backend": result.backend,
        "stages": stages,
        "evidence_dir": str(run_dir),
        "recon_artifacts": [str(p) for p in recon_artifacts.values()],
    }


__all__ = ["run"]
