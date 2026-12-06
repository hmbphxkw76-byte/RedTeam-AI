"""Shared CLI-namespace assembly for runtime objective modules.

One builder keeps every runtime scenario's ``arsenal.cli.execute_run`` wiring
byte-equivalent: adding a capability module must not re-fork the argument
shape (plan B batch, issue #197).
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

from exam.profiles.loader import default_profile_path


def build_run_args(spec: Any, output_dir: Path, demo: bool = True) -> SimpleNamespace:
    """Assemble the demo-mode CLI namespace shared by runtime objectives."""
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


__all__ = ["build_run_args"]
