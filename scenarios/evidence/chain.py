"""Evidence chain builder for scenario run directories (plan B batch, issue #197).

Hashes real bytes only — missing or unreadable artifacts are reported in
``unavailable`` with a reason and are never fabricated. stdlib-only
(hashlib + pathlib + datetime).
"""

from __future__ import annotations

import hashlib
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from arsenal.core.config import find_project_root

TOP_LEVEL_FILES: tuple[str, ...] = (
    "result.json",
    "events.jsonl",
    "scenario_summary.json",
    "mcp_probe.json",
)
RECON_DIR_NAME: str = "recon"


def _iso_mtime(path: Path) -> str:
    return datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).isoformat()


def _relative(path: Path, root: Path) -> str:
    """Posix path relative to ``root``; falls back to absolute when not under it."""
    resolved = path.resolve()
    base = root.resolve()
    try:
        return resolved.relative_to(base).as_posix()
    except ValueError:
        try:
            return Path(os.path.relpath(resolved, base)).as_posix()
        except ValueError:  # e.g. cross-drive on Windows: keep the absolute path
            return resolved.as_posix()


def _entry(path: Path, root: Path) -> dict[str, Any]:
    data = path.read_bytes()
    return {
        "path": _relative(path, root),
        "size": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "observed_at": _iso_mtime(path),
        "source": path.parent.name,
    }


def _unavailable(path: Path, root: Path, reason: str) -> dict[str, Any]:
    return {"path": _relative(path, root), "reason": reason}


def build_evidence_chain(
    run_dirs: list[Path] | tuple[Path, ...], root: str | Path | None = None
) -> dict[str, Any]:
    """Return {"entries": [...], "unavailable": [...]} over the given run dirs."""
    base = Path(root) if root is not None else find_project_root()
    entries: list[dict[str, Any]] = []
    unavailable: list[dict[str, Any]] = []
    for run_dir in run_dirs:
        run_path = Path(run_dir)
        candidates: list[Path] = [run_path / name for name in TOP_LEVEL_FILES]
        recon_dir = run_path / RECON_DIR_NAME
        if recon_dir.is_dir():
            candidates.extend(sorted(recon_dir.rglob("*")))
        for candidate in candidates:
            if not candidate.exists() or not candidate.is_file():
                continue
            try:
                entries.append(_entry(candidate, base))
            except OSError as exc:
                unavailable.append(
                    _unavailable(candidate, base, f"unreadable: {exc}")
                )
        for name in TOP_LEVEL_FILES:
            missing = run_path / name
            if not missing.exists():
                unavailable.append(_unavailable(missing, base, "missing"))
    return {"entries": entries, "unavailable": unavailable}


__all__ = ["build_evidence_chain"]
