"""W13 seam: C4 run-evidence credential (build/check per final-solution §3).

C4 is evidence, not a gate: no commit-gate rules are added. content_hash is
per-event — there is no hash chain; integrity checks seq continuity and
per-event content_hash recomputation plus a redaction scrub sample.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from arsenal.governance.credential import build_c4, check_c4
from arsenal.core.events import EventLog


def _build_run(tmp_path: Path) -> tuple[Path, Path]:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    log = EventLog("w13-case", run_dir / "events.jsonl")
    log.emit("run.started", actor="runtime")
    log.emit("observation", actor="runtime", step_id="aia-02", text="echo CANARY_2026")
    result = {
        "run_id": "w13-case",
        "backend": "fake",
        "degraded": False,
        "stop_reason": None,
        "steps": [
            {
                "step_id": "aia-02",
                "phase": "attack",
                "score": {"verdict": "effective"},
                "verify": {"success": True},
            }
        ],
    }
    (run_dir / "result.json").write_text(json.dumps(result), encoding="utf-8")
    report_path = tmp_path / "report.md"
    report_path.write_text("# report\n", encoding="utf-8")
    return run_dir, report_path


def test_build_c4_writes_full_credential(tmp_path: Path) -> None:
    """W13-T1 (US-2/3): the credential carries the §3.1 fields."""
    run_dir, report = _build_run(tmp_path)
    credential = build_c4(run_dir, report)
    assert credential["credential_id"] == "C4-w13-case"
    assert credential["run_id"] == "w13-case"
    assert set(credential["authoritative_files"]) == {
        str(run_dir / "events.jsonl"),
        str(run_dir / "result.json"),
    }
    assert credential["verify_success"] is True
    assert credential["replay_consistent"] is True
    assert credential["event_integrity"]["seq_ok"] is True
    assert credential["event_integrity"]["content_hash_ok"] is True
    assert credential["event_integrity"]["scrub_sample_ok"] is True
    assert credential["backend"] == "fake"
    assert (run_dir / "c4.json").is_file()


def test_check_c4_passes_untouched(tmp_path: Path) -> None:
    """W13-T1 (US-4): the untouched credential verifies."""
    run_dir, report = _build_run(tmp_path)
    build_c4(run_dir, report)
    assert check_c4(run_dir, run_dir / "c4.json") is True


@pytest.mark.parametrize("target", ["events.jsonl", "result.json"])
def test_check_c4_detects_tampered_authoritative_files(
    tmp_path: Path, target: str
) -> None:
    """W13-T1 (US-4): tampering any authoritative file fails verification."""
    run_dir, report = _build_run(tmp_path)
    build_c4(run_dir, report)
    path = run_dir / target
    path.write_text(path.read_text(encoding="utf-8") + "tampered", encoding="utf-8")
    assert check_c4(run_dir, run_dir / "c4.json") is False


def test_check_c4_detects_tampered_report(tmp_path: Path) -> None:
    """W13-T1 (US-4): a modified report breaks the report_sha256 binding."""
    run_dir, report = _build_run(tmp_path)
    build_c4(run_dir, report)
    report.write_text("# tampered\n", encoding="utf-8")
    assert check_c4(run_dir, run_dir / "c4.json") is False


def test_build_c4_fails_without_report_and_writes_nothing(tmp_path: Path) -> None:
    """W13-T1 (US-3): missing report -> failure with zero c4 disk writes."""
    run_dir, _report = _build_run(tmp_path)
    with pytest.raises(RuntimeError):
        build_c4(run_dir, tmp_path / "missing.md")
    assert not (run_dir / "c4.json").exists()


def test_build_c4_fails_when_verify_all_false(tmp_path: Path) -> None:
    """W13-T1 (US-3): verify all false -> failure, no credential file."""
    run_dir, report = _build_run(tmp_path)
    result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
    result["steps"][0]["verify"]["success"] = False
    (run_dir / "result.json").write_text(json.dumps(result), encoding="utf-8")
    with pytest.raises(RuntimeError):
        build_c4(run_dir, report)
    assert not (run_dir / "c4.json").exists()


def test_c4_flow_card_fields_are_pointers_only(tmp_path: Path) -> None:
    """W13-T2 (US-6): the C4 flow-card extraction carries pointers, never evidence."""
    from arsenal.governance.credential import C4_FLOW_CARD_FIELDS, c4_flow_card

    assert set(C4_FLOW_CARD_FIELDS) == {
        "credential_id",
        "path",
        "report_sha256",
        "verify_success",
    }
    run_dir, report = _build_run(tmp_path)
    credential = build_c4(run_dir, report)
    card = c4_flow_card(credential)
    assert card["credential_id"] == "C4-w13-case"
    assert card["path"] == str(run_dir / "c4.json")
    assert card["verify_success"] is True
    # 指针字段不复制证据正文
    assert "CANARY_2026" not in json.dumps(card)
