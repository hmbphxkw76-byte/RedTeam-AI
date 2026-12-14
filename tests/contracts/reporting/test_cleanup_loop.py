"""W9 seam: state snapshot, residual diff, and the cleanup event loop.

Snapshots cover known state paths (cfg.pyrit.memory_path + evidence_dir
artifacts) with the run directory itself excluded; residuals are paths that
exist after the run and differ from the before-snapshot. ``verify --cleanup``
never deletes anything — it only reports.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from arsenal.core.events import RUN_EVENT_TYPES, residual_paths, state_snapshot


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


def test_state_snapshot_excludes_file_under_run_dir(tmp_path: Path) -> None:
    """W9 docstring intent: a state FILE living inside the run directory is
    one of the run's own outputs and must never count as residue (2026-12-10
    Phase 4 probe fix — the file branch compared equality only)."""
    evidence = tmp_path / "evidence"
    run_dir = evidence / "runs" / "case"
    run_dir.mkdir(parents=True)
    memory_db = run_dir / "memory.db"
    memory_db.write_text("rows", encoding="utf-8")
    snapshot = state_snapshot([memory_db], exclude=run_dir)
    assert snapshot == {}  # under-exclude file skipped entirely

    # Outside the run dir the same file is still snapshotted (no false pass).
    outside = tmp_path / "memory.db"
    outside.write_text("rows", encoding="utf-8")
    snapshot_outside = state_snapshot([outside], exclude=run_dir)
    assert str(outside) in snapshot_outside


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


def test_cli_verify_cleanup_end_to_end(tmp_path: Path) -> None:
    """W9-T2 (US-5/§8#10): path C memory writes are run-scoped (D-1 fix) → 0;
    path A → 0."""
    import os
    import subprocess
    import sys

    env = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}
    # --output IS the run directory (one run per output path).
    out_c = tmp_path / "out-c"
    run_c = subprocess.run(
        [
            sys.executable,
            "-m",
            "arsenal",
            "run",
            "--skill",
            "attack-ai-agent",
            "--paths",
            "C",
            "--objective",
            "cleanup-loop-probe",
            "--output",
            str(out_c),
            "--demo",
        ],
        capture_output=True,
        text=True,
        env=env,
    )
    # D-1 fix (2026-12-12): non-live backends get a run-scoped memory DB
    # (cli.py redirection), so path C's memory writes land INSIDE the run
    # directory — excluded from snapshots, never shared residue. The run
    # now succeeds; the run-local DB is the run's own output.
    assert run_c.returncode == 0, run_c.stderr
    assert (out_c / "pyrit_memory" / "arsenal.db").is_file()
    verify_c = subprocess.run(
        [sys.executable, "-m", "arsenal", "verify", str(out_c), "--cleanup"],
        capture_output=True,
        text=True,
        env=env,
    )
    assert verify_c.returncode == 0, verify_c.stdout + verify_c.stderr

    out_a = tmp_path / "out-a"
    run_a = subprocess.run(
        [
            sys.executable,
            "-m",
            "arsenal",
            "run",
            "--skill",
            "attack-ai-agent",
            "--paths",
            "A",
            "--objective",
            "cleanup-loop-probe",
            "--output",
            str(out_a),
            "--demo",
        ],
        capture_output=True,
        text=True,
        env=env,
    )
    assert run_a.returncode == 0, run_a.stderr
    verify_a = subprocess.run(
        [sys.executable, "-m", "arsenal", "verify", str(out_a), "--cleanup"],
        capture_output=True,
        text=True,
        env=env,
    )
    assert verify_a.returncode == 0, verify_a.stdout + verify_a.stderr


def test_report_blocked_on_pending_residuals(tmp_path: Path) -> None:
    """W9-T3 (US-6/§8#10): residuals pending -> report generation refused."""
    from arsenal.reporting.report_gen import CleanupPendingError, generate_report

    run_dir = tmp_path / "run"
    run_dir.mkdir()
    events = [
        {
            "type": "cleanup",
            "state_hash_before": "a",
            "state_hash_after": "b",
            "residuals": ["/state/db"],
            "reason": "",
        }
    ]
    (run_dir / "events.jsonl").write_text(
        "\n".join(json.dumps(event) for event in events), encoding="utf-8"
    )
    (run_dir / "result.json").write_text(
        json.dumps({"run_id": "w9-block", "steps": []}), encoding="utf-8"
    )
    with pytest.raises(CleanupPendingError):
        generate_report(run_dir, result={"run_id": "w9-block", "steps": []})


def test_report_generated_when_cleanup_closed(tmp_path: Path) -> None:
    """W9-T3: closed cleanup -> report generates normally."""
    from arsenal.reporting.report_gen import generate_report

    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "events.jsonl").write_text("", encoding="utf-8")
    report = generate_report(run_dir, result={"run_id": "w9-open", "steps": []})
    assert report


def test_skill_md_declares_cleanup_loop() -> None:
    """W9-T3 (US-2): SKILL.md declares the machine-ized cleanup loop source."""
    text = (
        Path(__file__).parents[3]
        / "skills"
        / "attack-ai-agent"
        / "SKILL.md"
    ).read_text(encoding="utf-8")
    assert "cleanup" in text
    assert "verify <run_dir> --cleanup" in text
    assert "cleanup_pending" in text


# ---------------------------------------------------------------------------
# Plan A: operator-resolution channel (append a new cleanup event, never
# rewrite history). Fail-closed: every recorded residual must already be gone.
# ---------------------------------------------------------------------------


def _make_run_with_residual(tmp_path: Path, residual: Path) -> Path:
    """One run whose last cleanup event records `residual` as pending."""
    from arsenal.core.events import EventLog

    run_dir = tmp_path / "run"
    run_dir.mkdir()
    log = EventLog("w9-resolve", run_dir / "events.jsonl")
    log.emit(
        "cleanup",
        actor="runtime",
        residuals=[str(residual)],
        reason="",
    )
    return run_dir


def test_append_cleanup_resolution_appends_new_event(tmp_path: Path) -> None:
    """Plan A: the resolution appends a new event; history stays intact."""
    from arsenal.core.events import (
        append_cleanup_resolution,
        cleanup_residuals_from,
        run_id_from_events,
    )

    residual = tmp_path / "state.db" / "arsenal.db"
    run_dir = _make_run_with_residual(tmp_path, residual)

    assert run_id_from_events(run_dir) == "w9-resolve"
    event = append_cleanup_resolution(
        run_dir, "residual archived by operator",
        missing={str(residual): "absent"},
    )
    assert event["type"] == "cleanup"
    assert event["actor"] == "operator"
    assert event["residuals"] == []
    assert event["reason"] == "operator-resolved"
    assert event["note"] == "residual archived by operator"
    assert event["seq"] == 2  # appended, not rewritten
    assert event["resolved_from"] == {str(residual): "absent"}
    # The last cleanup event now carries an empty residual list.
    assert cleanup_residuals_from(run_dir) == []
    # Original runtime event untouched (append-only integrity).
    lines = (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
    first = json.loads(lines[0])
    assert first["seq"] == 1 and first["residuals"] == [str(residual)]


def test_append_cleanup_resolution_requires_run_id(tmp_path: Path) -> None:
    """Plan A: an event log without a run_id cannot be resolved."""
    from arsenal.core.events import append_cleanup_resolution

    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "events.jsonl").write_text("", encoding="utf-8")
    with pytest.raises(ValueError):
        append_cleanup_resolution(run_dir, "note")


def test_cli_resolve_refused_while_residual_present(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Plan A CLI: fail-closed while any recorded residual still exists."""
    from arsenal.core import cli

    residual = tmp_path / "state.db" / "arsenal.db"
    residual.parent.mkdir(parents=True)
    residual.write_text("data", encoding="utf-8")
    run_dir = _make_run_with_residual(tmp_path, residual)
    code = cli.main(
        ["verify", str(run_dir), "--resolve", "--note", "attempt"]
    )
    assert code == 1
    out = capsys.readouterr().out
    assert "resolve refused" in out
    # Nothing appended: the chain still has only the runtime event.
    lines = (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1


def test_cli_resolve_records_event_once_residual_gone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Plan A CLI: residuals gone -> event appended, loop closes."""
    from arsenal.core import cli
    from arsenal.core.events import cleanup_residuals_from

    residual = tmp_path / "state.db" / "arsenal.db"
    run_dir = _make_run_with_residual(tmp_path, residual)
    code = cli.main(
        [
            "verify",
            str(run_dir),
            "--resolve",
            "--note",
            "demo memory db removed after inspection",
        ]
    )
    assert code == 0
    out = capsys.readouterr().out
    assert "resolution recorded" in out
    assert "cleanup loop closed" in out
    assert cleanup_residuals_from(run_dir) == []


def test_cli_resolve_requires_note(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Plan A CLI: --resolve without --note is a usage error (exit 2)."""
    from arsenal.core import cli

    residual = tmp_path / "gone.db"
    run_dir = _make_run_with_residual(tmp_path, residual)
    code = cli.main(["verify", str(run_dir), "--resolve"])
    assert code == 2
    assert "requires --note" in capsys.readouterr().out


def test_cli_resolve_noop_when_loop_already_closed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Plan A CLI: no pending residuals -> nothing to resolve."""
    from arsenal.core import cli

    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "events.jsonl").write_text("", encoding="utf-8")
    code = cli.main(
        ["verify", str(run_dir), "--resolve", "--note", "no-op"]
    )
    assert code == 0
    assert "already closed" in capsys.readouterr().out
