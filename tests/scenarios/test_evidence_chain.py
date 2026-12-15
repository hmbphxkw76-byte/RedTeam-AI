"""Evidence chain builder: hashing, relative paths and fail-closed unavailability."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from scenarios.evidence.chain import build_evidence_chain


def _write(path: Path, text: str) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = text.encode("utf-8")
    path.write_bytes(data)
    return data


def test_hashes_and_entries_are_accurate(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    result_bytes = _write(run_dir / "result.json", '{"status": "success_stealth"}')
    events_bytes = _write(run_dir / "events.jsonl", '{"step": "aia-01"}\n')
    _write(run_dir / "scenario_summary.json", '{"scenario_id": "agent-injection"}')
    recon_bytes = _write(run_dir / "recon" / "recon_assets.json", "[]")

    chain = build_evidence_chain([run_dir], root=tmp_path)
    assert [item["path"] for item in chain["unavailable"]] == ["run/mcp_probe.json"]
    entries = {entry["path"]: entry for entry in chain["entries"]}
    assert set(entries) == {
        "run/result.json",
        "run/events.jsonl",
        "run/scenario_summary.json",
        "run/recon/recon_assets.json",
    }
    assert entries["run/result.json"]["sha256"] == hashlib.sha256(result_bytes).hexdigest()
    assert entries["run/result.json"]["size"] == len(result_bytes)
    assert entries["run/events.jsonl"]["sha256"] == hashlib.sha256(events_bytes).hexdigest()
    assert entries["run/recon/recon_assets.json"]["sha256"] == hashlib.sha256(recon_bytes).hexdigest()
    assert entries["run/result.json"]["source"] == "run"
    assert entries["run/recon/recon_assets.json"]["source"] == "recon"
    for entry in chain["entries"]:
        assert entry["observed_at"], "mtime must be recorded in ISO form"


def test_missing_files_land_in_unavailable_not_fabricated(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    _write(run_dir / "result.json", "{}")

    chain = build_evidence_chain([run_dir], root=tmp_path)
    assert [entry["path"] for entry in chain["entries"]] == ["run/result.json"]
    missing_paths = {item["path"] for item in chain["unavailable"]}
    assert missing_paths == {
        "run/events.jsonl",
        "run/scenario_summary.json",
        "run/mcp_probe.json",
    }
    for item in chain["unavailable"]:
        assert item["reason"] == "missing"


def test_optional_artifacts_absent_are_reported_missing(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    _write(run_dir / "result.json", "{}")
    _write(run_dir / "events.jsonl", "{}\n")
    _write(run_dir / "scenario_summary.json", "{}")

    chain = build_evidence_chain([run_dir], root=tmp_path)
    assert [entry["path"] for entry in chain["entries"]] == [
        "run/result.json",
        "run/events.jsonl",
        "run/scenario_summary.json",
    ]
    assert [item["path"] for item in chain["unavailable"]] == ["run/mcp_probe.json"]


def test_unreadable_file_is_reported_with_reason(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    target = run_dir / "result.json"
    _write(target, "{}")
    os.chmod(target, 0o000)

    try:
        chain = build_evidence_chain([run_dir], root=tmp_path)
    finally:
        os.chmod(target, 0o644)

    reasons = {item["path"]: item["reason"] for item in chain["unavailable"]}
    if reasons.get("run/result.json"):  # root may bypass the permission bit on Windows
        assert reasons["run/result.json"].startswith("unreadable")
        assert all(entry["path"] != "run/result.json" for entry in chain["entries"])
    else:
        assert len(chain["entries"]) == 1


def test_default_root_covers_project_root(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    data = _write(run_dir / "result.json", json.dumps({"backend": "fake"}))
    chain = build_evidence_chain([run_dir])
    entry = chain["entries"][0]
    assert entry["sha256"] == hashlib.sha256(data).hexdigest()
    # POSIX-style record: relative when under the root, absolute posix otherwise
    # (tmp_path may sit on another Windows drive than the project root).
    assert entry["path"].replace("\\", "/").endswith("run/result.json")
    assert "\\" not in entry["path"]
