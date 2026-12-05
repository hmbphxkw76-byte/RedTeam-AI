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
