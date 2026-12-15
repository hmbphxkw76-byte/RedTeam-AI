"""Shared CLI-namespace assembly for runtime objective modules.

One builder keeps every runtime scenario's ``arsenal.core.cli.execute_run`` wiring
byte-equivalent: adding a capability module must not re-fork the argument
shape (plan B batch, issue #197).
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

from scenarios.profiles.loader import default_profile_path


def build_run_args(
    spec: Any,
    output_dir: Path,
    demo: bool = True,
    backend: str = "fake",
    target: str | Path | None = None,
) -> SimpleNamespace:
    """Assemble the CLI namespace shared by runtime objectives.

    DI-4A (2026-12-07): ``backend``/``target`` pass through for live runs —
    the arsenal live gates (``verify_live_mode`` + ``_safety_clear``) stay the
    single enforcement point; offline default is unchanged.
    """
    resolved_target = (
        str(default_profile_path()) if target is None else str(target)
    )
    return SimpleNamespace(
        command="run",
        skill=str(spec.skill),
        target=resolved_target,
        objective=str(spec.objective_text),
        prompt_file=None,
        markers="",
        paths=str(spec.paths or ""),
        backend=str(backend),
        demo=demo,
        dry_run=False,
        output=str(output_dir),
        open=False,
        payload_variant=[],
        payload_map=[],
        payload_param=[],
        payload_registry=[],
    )


__all__ = ["build_run_args"]
