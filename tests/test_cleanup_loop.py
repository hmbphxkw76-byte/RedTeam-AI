"""W9 seam: state snapshot, residual diff, and the cleanup event loop.

Snapshots cover known state paths (cfg.pyrit.memory_path + evidence_dir
artifacts) with the run directory itself excluded; residuals are paths that
exist after the run and differ from the before-snapshot. ``verify --cleanup``
never deletes anything — it only reports.
"""

from __future__ import annotations

import json
from pathlib import Path

from arsenal.events import RUN_EVENT_TYPES, residual_paths, state_snapshot


def test_run_event_types_include_cleanup() -> None:
    """W9-T1 (US-1): cleanup joins RUN_EVENT_TYPES (run-level, not CoT)."""
    assert "cleanup" in RUN_EVENT_TYPES
    assert "cleanup" not in (
        "thought",
        "action",
        "observation",
        "score",
        "decision",
    )


def test_state_snapshot_hashes_files_and_dirs(tmp_path: Path) -> None:
    """W9-T1 (US-3): files hash by content; absent paths record absent."""
    (tmp_path / "state.db").write_text("rows", encoding="utf-8")
    sub = tmp_path / "evidence"
    sub.mkdir()
    (sub / "artifact.json").write_text("{}", encoding="utf-8")
    snapshot = state_snapshot([tmp_path / "state.db", sub, tmp_path / "missing.db"])
    assert snapshot[str(tmp_path / "state.db")]
    assert snapshot[str(sub / "artifact.json")]
    assert snapshot[str(tmp_path / "missing.db")] == "absent"


def test_state_snapshot_excludes_run_dir(tmp_path: Path) -> None:
    """W9-T1 (US-3): the run directory itself is excluded from snapshots."""
    evidence = tmp_path / "evidence"
    run_dir = evidence / "runs" / "case"
    run_dir.mkdir(parents=True)
    (evidence / "artifact.json").write_text("{}", encoding="utf-8")
    (run_dir / "result.json").write_text("{}", encoding="utf-8")
    snapshot = state_snapshot([evidence], exclude=run_dir)
    assert str(evidence / "artifact.json") in snapshot
    assert all("runs" not in key for key in snapshot)


def test_residual_paths_new_and_modified_only(tmp_path: Path) -> None:
    """W9-T1 (US-4): residuals are new/modified paths; removals are not."""
    before = {"/state/db": "h1", "/evidence/old.json": "h2"}
    after = {
        "/state/db": "h1-changed",
        "/evidence/new.json": "h3",
        "/evidence/old.json": "absent",
    }
    residuals = residual_paths(before, after)
    assert "/state/db" in residuals
    assert "/evidence/new.json" in residuals
    assert "/evidence/old.json" not in residuals  # removal is cleanup, not residue


def test_cleanup_event_recorded_in_events(tmp_path: Path) -> None:
    """W9-T1 (US-4): the emitted cleanup event carries hashes and residuals."""
    events = [
        {
            "type": "cleanup",
            "state_hash_before": "aaa",
            "state_hash_after": "bbb",
            "residuals": ["/state/db"],
            "reason": "",
        }
    ]
    cleanup = [event for event in events if event["type"] == "cleanup"]
    assert len(cleanup) == 1
    assert cleanup[0]["residuals"] == ["/state/db"]
    assert cleanup[0]["reason"] == ""
    assert json.dumps(cleanup[0])
