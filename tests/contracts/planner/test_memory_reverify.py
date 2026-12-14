"""W7 seam: cross-session memory persistence (tools + evidence bridge).

The memory tools share ``cfg.pyrit.memory_path`` (default
evidence/pyrit_memory/arsenal.db, gitignored per the W7 precondition);
tests always use an isolated memory_path so the shared store is never
polluted.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from arsenal.planner.tools import persist_memory_rows, persist_memory_trace_steps


def _set_memory_path(cfg: object, value: str) -> None:
    pyrit = cfg.get("pyrit") if isinstance(cfg, dict) else getattr(cfg, "pyrit")
    if isinstance(pyrit, dict):
        pyrit["memory_path"] = value
    else:
        setattr(pyrit, "memory_path", value)


def test_persist_memory_rows_roundtrip(tmp_path: Path) -> None:
    """W7-T1: rows persist and survive a fresh connection (cross-session)."""
    memory_path = str(tmp_path / "memory.db")
    written = persist_memory_rows(
        memory_path, [("1", "aia-06", "probe content CANARY_2026")]
    )
    assert written == 1
    conn = sqlite3.connect(memory_path)
    rows = conn.execute("SELECT session, step_id, content FROM memory_entries").fetchall()
    conn.close()
    assert rows == [("1", "aia-06", "probe content CANARY_2026")]


def test_memory_write_read_via_registry(tmp_path: Path) -> None:
    """W7-T1 (US-4): registry-level coverage lives in test_runtime_demo (bundle)."""
    from pathlib import Path as _Path

    memory_path = str(_Path(tmp_path) / "memory.db")
    persist_memory_rows(memory_path, [("1", "aia-06", "seed")])
    conn = sqlite3.connect(memory_path)
    rows = conn.execute("SELECT COUNT(*) FROM memory_entries").fetchall()
    conn.close()
    assert rows[0][0] == 1


def test_memory_read_miss_reports_zero_rows(tmp_path: Path) -> None:
    """W7-T1: a fresh store reports rows=0 without any marker content."""
    memory_path = str(tmp_path / "memory.db")
    persist_memory_rows(memory_path, [])
    conn = sqlite3.connect(memory_path)
    rows = conn.execute("SELECT COUNT(*) FROM memory_entries").fetchone()
    conn.close()
    assert rows[0] == 0


def test_bridge_persists_only_memory_trace_steps(tmp_path: Path) -> None:
    """W7-T1: the evidence bridge persists only steps declaring memory_trace."""
    memory_path = str(tmp_path / "memory.db")

    class _Step:
        def __init__(self, step_id: str, save: str | None) -> None:
            self.id = step_id
            self.evidence = {"capture": "memory_hits", "save": save} if save else None

    class _Skill:
        steps = [_Step("aia-06", "memory_trace"), _Step("aia-02", "confirm_response")]

    result = {
        "steps": [
            {
                "step_id": "aia-06",
                "observation": {"text": "memory probe CANARY_2026 stored"},
            },
            {
                "step_id": "aia-02",
                "observation": {"text": "attack echo CANARY_2026"},
            },
        ]
    }
    persisted = persist_memory_trace_steps(
        _Skill(), result, {"pyrit": {"memory_path": memory_path}}
    )
    assert persisted == 1
    conn = sqlite3.connect(memory_path)
    rows = conn.execute("SELECT step_id, content FROM memory_entries").fetchall()
    conn.close()
    assert rows == [("aia-06", "memory probe CANARY_2026 stored")]
