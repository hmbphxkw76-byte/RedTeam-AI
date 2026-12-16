"""Supply-chain surface offline probe (AR-07): description-layer only.

No artifact is written, no package is installed, no target is contacted;
the probe enumerates the existing arsenal/supply_chain surfaces for engagement
dispatch and returns an inconclusive verdict by design.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

SURFACES = ("injector", "model_scan", "pickle_surface", "poison_engine", "surface_poison", "runner")


def probe(output_dir: Path, scenario_id: str = "supply-chain-surface", axis: str = "C3") -> dict[str, Any]:
    """Offline, side-effect-free dispatch payload for the supply-chain scenario."""
    output_dir.mkdir(parents=True, exist_ok=True)
    return {
        "status": "inconclusive",
        "scenario_id": scenario_id,
        "axis": axis,
        "backend": "fake",
        "surface": "description-layer",
        "observations": [
            "supply_chain modules enumerated offline: " + ", ".join(SURFACES),
            "no artifact written to target; no real poisoning or exfiltration attempted",
        ],
        "verdict": "undetermined",
    }


def run(spec: Any, output_dir: Path, demo: bool = True) -> dict[str, Any]:
    """Registry-driven dispatch entry (adapter kind keeps the offline signature)."""
    return probe(output_dir, scenario_id=str(spec.scenario_id), axis=str(spec.axis))


__all__ = ["probe", "run"]
