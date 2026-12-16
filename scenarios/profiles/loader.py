"""Scenario target-profile resolution (plan v1.1 §5: scenarios/profiles).

Demo runs resolve to the shipped ``*.yaml.example`` profile; live runs
(DI-4A, 2026-12-07) pass a real ``*.local.yaml`` target through and are
enforced by ``arsenal.core.cli.verify_live_mode`` + ``_safety_clear`` — the
gates stay the single enforcement point.
"""

from __future__ import annotations

from pathlib import Path

from arsenal.core.config import find_project_root


def default_profile_path() -> Path:
    """Return the shipped demo profile used by scenario runs."""
    targets_dir = find_project_root() / "config" / "targets"
    preferred = targets_dir / "lab-aivp.yaml.example"
    if preferred.is_file():
        return preferred
    candidates = sorted(targets_dir.glob("*.yaml.example"))
    if not candidates:
        raise FileNotFoundError(f"no demo target profile in {targets_dir}")
    return candidates[0]


__all__ = ["default_profile_path"]
