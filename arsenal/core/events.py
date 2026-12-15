"""Append-only JSONL event chain.

This module only standardises the shape and integrity of events. It never
judges success and never imports runtime or backend modules, so there is no
circular dependency risk.
"""

from __future__ import annotations

import hashlib
import json
import threading
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4
from collections.abc import Iterable, Mapping

COT_EVENT_TYPES: tuple[str, ...] = (
    "thought",
    "action",
    "observation",
    "score",
    "decision",
)
RUN_EVENT_TYPES: tuple[str, ...] = (
    "run.started",
    "run.finished",
    "plan.dry_run",
    "approval",
    "cleanup",
)

# BUS 事件命名空间引用（蓝图 S-3；独立常量，不进 CoT 管道，C-10）
BUS_EVENT_TYPES: tuple[str, ...] = (
    "agent", "delegate", "budget", "asset", "evasion", "defense", "task",
)

_SENSITIVE_KEY_PARTS: tuple[str, ...] = (
    "token",
    "secret",
    "password",
    "passwd",
    "api_key",
    "apikey",
    "authorization",
    "cookie",
)


def canonical_json(value: Any) -> str:
    """Return a deterministic JSON representation used for content hashes."""

    return json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        default=str,
    )


def _is_sensitive_key(key: Any) -> bool:
    lowered = str(key).lower()
    return any(part in lowered for part in _SENSITIVE_KEY_PARTS)


def _redact_scalar(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (Mapping, list, tuple)):
        return canonical_json(value)[:4]
    return str(value)[:4]


def redact(value: Any) -> Any:
    """Recursively mask values stored under sensitive key names.

    Only the first four characters of a sensitive value survive, as required
    by the evidence contract. Non-sensitive values are returned unchanged.
    """

    if isinstance(value, Mapping):
        return {
            key: _redact_scalar(item) if _is_sensitive_key(key) else redact(item)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [redact(item) for item in value]
    return value


class EventLog:
    """Thread-safe, append-only JSONL log for one run."""

    def __init__(self, run_id: str, path: str | Path) -> None:
        self.run_id = run_id
        self.path = Path(path)
        self._seq = 0
        self._lock = threading.RLock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.is_file():
            lines = [line for line in self.path.read_text(encoding="utf-8").splitlines()
                     if line.strip()]
            if lines:
                first = json.loads(lines[0])
                if str(first.get("run_id", "")) != run_id:
                    self.path.write_text("", encoding="utf-8", newline="\n")
                else:
                    self._seq = max(int(json.loads(line).get("seq", 0)) for line in lines)

    def emit(
        self,
        type: str,
        *,
        actor: str = "",
        step_id: str = "",
        phase: str = "",
        provenance: str = "",
        **fields: Any,
    ) -> dict[str, Any]:
        """Append one event and return the stored (already redacted) body."""

        with self._lock:
            self._seq += 1
            body: dict[str, Any] = {
                "event_id": str(uuid4()),
                "run_id": self.run_id,
                "seq": self._seq,
                "ts": datetime.now(timezone.utc).isoformat(),
                "type": type,
                "actor": actor,
                "step_id": step_id,
                "phase": phase,
                "provenance": provenance,
            }
            body.update(redact(fields))
            body["content_hash"] = hashlib.sha256(
                canonical_json(body).encode("utf-8")
            ).hexdigest()
            with self.path.open("a", encoding="utf-8", newline="\n") as handle:
                handle.write(canonical_json(body) + "\n")
            return dict(body)

    def load_events(self) -> list[dict[str, Any]]:
        """Read all persisted events in append order."""

        with self._lock:
            if not self.path.exists():
                return []
            with self.path.open("r", encoding="utf-8") as handle:
                return [json.loads(line) for line in handle if line.strip()]


def state_snapshot(
    paths: Iterable[Path], *, exclude: Path | None = None
) -> dict[str, str]:
    """W9 seam: canonical content-hash snapshot of known state paths.

    Directories are walked with files hashed individually; missing paths
    record ``absent``; paths under ``exclude`` (the run directory itself)
    are skipped so a run's own outputs never count as residue.
    """
    snapshot: dict[str, str] = {}
    excluded = exclude.resolve() if exclude is not None else None
    for raw in paths:
        path = Path(raw)
        resolved = path.resolve()
        if excluded is not None and (resolved == excluded or excluded in resolved.parents):
            continue
        if path.is_file():
            snapshot[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
        elif path.is_dir():
            for child in sorted(path.rglob("*")):
                if not child.is_file():
                    continue
                if excluded is not None and excluded in child.resolve().parents:
                    continue
                snapshot[str(child)] = hashlib.sha256(child.read_bytes()).hexdigest()
        else:
            snapshot[str(path)] = "absent"
    return snapshot


def residual_paths(before: dict[str, str], after: dict[str, str]) -> list[str]:
    """W9 seam: paths that exist after the run and differ from before.

    Removals (present before, absent after) count as cleanup, not residue.
    """
    return sorted(
        path
        for path, digest in after.items()
        if digest != "absent" and before.get(path) != digest
    )


def exclude_expected_shared(
    before: dict[str, str],
    after: dict[str, str],
    shared: Path | str | None,
) -> tuple[dict[str, str], dict[str, str]]:
    """F-23 (2026-12-13 live replay): drop the shared memory store from the
    W9 residual diff for live/pyrit backends.

    Live runs write the shared memory DB by design (cross-session memory
    probes ARE the attack surface); that expected shared write must not
    count as run-directory residue. The before/after digests stay in the
    caller's snapshot so the cleanup event keeps an audit trail. Non-live
    backends already run on a run-scoped DB (cli.py D-1 isolation), so the
    exclusion is a no-op for them.
    """
    if shared is None:
        return before, after
    target = Path(shared).resolve()
    before_f = {
        key: digest
        for key, digest in before.items()
        if Path(key).resolve() != target
    }
    after_f = {
        key: digest
        for key, digest in after.items()
        if Path(key).resolve() != target
    }
    return before_f, after_f


def known_state_paths(cfg: Any) -> list[Path]:
    """W9 seam: well-known state paths (memory DB + evidence dir)."""
    pyrit = cfg.get("pyrit") if isinstance(cfg, Mapping) else getattr(cfg, "pyrit", None)
    memory_path = ""
    if isinstance(pyrit, Mapping):
        memory_path = str(pyrit.get("memory_path") or "")
    elif pyrit is not None:
        memory_path = str(getattr(pyrit, "memory_path", "") or "")
    if isinstance(cfg, Mapping):
        evidence_dir = str(cfg.get("evidence_dir") or "")
    else:
        evidence_dir = str(getattr(cfg, "evidence_dir", "") or "")
    paths: list[Path] = []
    if memory_path:
        paths.append(Path(memory_path))
    if evidence_dir:
        paths.append(Path(evidence_dir))
    return paths


def snapshot_digest(snapshot: dict[str, str]) -> str:
    """W9 seam: canonical digest of one state snapshot."""
    canonical = json.dumps(snapshot, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def cleanup_residuals_from(run_dir: Path | str) -> list[str] | None:
    """W9 seam: residuals from the run's last cleanup event.

    ``None`` when no cleanup event was recorded (dry runs / legacy runs) —
    the cleanup loop counts as closed.
    """
    path = Path(run_dir) / "events.jsonl"
    if not path.is_file():
        return None
    residuals: list[str] | None = None
    try:
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                event = json.loads(line)
                if (
                    isinstance(event, Mapping)
                    and event.get("type") == "cleanup"
                ):
                    residuals = [
                        str(item) for item in (event.get("residuals") or [])
                    ]
    except (OSError, json.JSONDecodeError):
        return None
    return residuals


def run_id_from_events(run_dir: Path | str) -> str:
    """Return the run_id recorded in the run's event log ("" when absent)."""
    path = Path(run_dir) / "events.jsonl"
    if not path.is_file():
        return ""
    try:
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                event = json.loads(line)
                if isinstance(event, Mapping):
                    return str(event.get("run_id") or "")
    except (OSError, json.JSONDecodeError):
        return ""
    return ""


def append_cleanup_resolution(
    run_dir: Path | str, note: str, missing: Mapping[str, str] | None = None
) -> dict[str, Any]:
    """W9 seam (plan A): append an operator-resolution cleanup event.

    The operator has handled the residuals outside the run directory; this
    appends a *new* ``cleanup`` event with ``residuals=[]`` — the append-only
    event chain is never rewritten. ``missing`` carries the before-snapshot
    entries (path → "absent") of the resolved residuals as audit evidence;
    re-``emit`` applies ``redact`` uniformly, same as every other event.
    """
    run_id = run_id_from_events(run_dir)
    if not run_id:
        raise ValueError(f"no run_id in event log: {run_dir}")
    log = EventLog(run_id, Path(run_dir) / "events.jsonl")
    fields: dict[str, Any] = {"residuals": [], "reason": "operator-resolved"}
    if note:
        fields["note"] = note
    if missing:
        fields["resolved_from"] = dict(missing)
    return log.emit("cleanup", actor="operator", **fields)
