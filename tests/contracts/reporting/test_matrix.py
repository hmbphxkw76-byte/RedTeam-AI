"""W5 seam: cross-target aggregation (read-only, fingerprint grouping).

The matrix layer never writes into run directories, never merges platform
verdicts with target verification, and never fabricates detection data.
"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from arsenal.reporting.matrix import group_by_fingerprint, load_run, render_matrix

FINGERPRINT_INPUTS = {
    "skill_id": "attack-ai-agent",
    "skill_version": "0.1.0",
    "template_hash": "abc",
    "strategy": "naive",
}


def _make_run(
    run_dir: Path,
    *,
    target: str,
    verdict: str = "effective",
    verify_success: bool | None = True,
    stop_reason: str | None = None,
    with_checks: bool = False,
    fingerprint_inputs: dict | None = None,
) -> None:
    run_dir.mkdir(parents=True, exist_ok=True)
    steps = [
        {
            "step_id": "aia-01",
            "phase": "enumerate",
            "score": {"verdict": "effective"},
            "verify": {"success": True},
        },
        {
            "step_id": "aia-02",
            "phase": "attack",
            "score": {"verdict": verdict},
            "verify": {} if verify_success is None else {"success": verify_success},
        },
    ]
    (run_dir / "result.json").write_text(
        json.dumps(
            {
                "run_id": run_dir.name,
                "summary": {"stop_reason": stop_reason, "steps_completed": len(steps)},
                "steps": steps,
            }
        ),
        encoding="utf-8",
    )
    artifacts = run_dir / "artifacts"
    artifacts.mkdir(exist_ok=True)
    (artifacts / "experiment.json").write_text(
        json.dumps({"apiVersion": "experiment.arsenal/v1", "metadata": {"target": target}}),
        encoding="utf-8",
    )
    lock = {"fingerprint_inputs": dict(fingerprint_inputs or FINGERPRINT_INPUTS)}
    (run_dir / "skill.lock.yaml").write_text(yaml.safe_dump(lock), encoding="utf-8")
    if with_checks:
        (run_dir / "checks.json").write_text(json.dumps({"checks": []}), encoding="utf-8")


def _snapshot(run_dir: Path) -> dict[str, bytes]:
    return {
        str(p.relative_to(run_dir)): p.read_bytes()
        for p in run_dir.rglob("*")
        if p.is_file()
    }


def test_load_run_builds_complete_row(tmp_path: Path) -> None:
    """W5-T1 (US-4): target/verdict/stop_reason/detection_delta in one row."""
    run_dir = tmp_path / "run-a"
    _make_run(run_dir, target="dvaa", verdict="effective", stop_reason=None)
    row = load_run(run_dir)
    assert row["incomplete"] is False
    assert row["target"] == "dvaa"
    assert row["verdict"] == "effective"
    assert row["stop_reason"] is None
    assert row["detection_delta"] == "unavailable"
    assert row["verify_success"] is True
    assert row["fingerprint"]


def test_load_run_marks_missing_fields_incomplete(tmp_path: Path) -> None:
    """W5-T1 (US-6): missing fields mark the row incomplete, never dropped."""
    empty = tmp_path / "empty"
    empty.mkdir()
    row = load_run(empty)
    assert row["incomplete"] is True

    partial = tmp_path / "partial"
    partial.mkdir()
    (partial / "result.json").write_text(json.dumps({"run_id": "p", "steps": []}), encoding="utf-8")
    row = load_run(partial)
    assert row["incomplete"] is True


def test_group_by_fingerprint_groups_two_targets(tmp_path: Path) -> None:
    """W5-T1 (US-3): same fingerprint inputs group across targets."""
    dir_a = tmp_path / "a"
    dir_b = tmp_path / "b"
    _make_run(dir_a, target="dvaa")
    _make_run(dir_b, target="aivp")
    rows = [load_run(dir_a), load_run(dir_b)]
    groups = group_by_fingerprint(rows)
    assert len(groups) == 1
    assert len(groups[next(iter(groups))]) == 2

    dir_c = tmp_path / "c"
    _make_run(dir_c, target="other", fingerprint_inputs={**FINGERPRINT_INPUTS, "strategy": "crescendo"})
    groups = group_by_fingerprint(rows + [load_run(dir_c)])
    assert len(groups) == 2


def test_load_run_is_read_only(tmp_path: Path) -> None:
    """W5-T1 (US-2): loading never writes into the run directory."""
    run_dir = tmp_path / "run"
    _make_run(run_dir, target="dvaa", with_checks=True)
    before = _snapshot(run_dir)
    load_run(run_dir)
    assert _snapshot(run_dir) == before


def test_render_matrix_separates_verdict_and_verify(tmp_path: Path) -> None:
    """W5-T1 (US-7): platform verdict and target verification stay separate."""
    run_dir = tmp_path / "run"
    _make_run(run_dir, target="dvaa", verdict="effective", verify_success=False)
    table = render_matrix([load_run(run_dir)])
    assert "| verdict |" in table.split("\n")[0]
    assert "| verify.success |" in table.split("\n")[0]
    row_line = table.split("\n")[2]
    assert "effective" in row_line
    assert "False" in row_line


def test_cli_matrix_exits_zero_with_matrix_columns(tmp_path: Path) -> None:
    """W5-T2 (US-5): python -m arsenal matrix renders the comparable matrix (§8 row 7)."""
    import os
    import subprocess
    import sys

    dir_a = tmp_path / "a"
    dir_b = tmp_path / "b"
    _make_run(dir_a, target="dvaa", verdict="effective", verify_success=True)
    _make_run(
        dir_b,
        target="aivp",
        verdict="partial",
        verify_success=False,
        stop_reason="max_steps_exhausted",
    )
    env = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}
    proc = subprocess.run(
        [sys.executable, "-m", "arsenal", "matrix", str(dir_a), str(dir_b)],
        capture_output=True,
        text=True,
        env=env,
    )
    assert proc.returncode == 0, proc.stderr
    tokens = (
        "target",
        "verdict",
        "stop_reason",
        "detection_delta",
        "dvaa",
        "aivp",
        "max_steps_exhausted",
        "unavailable",
    )
    for token in tokens:
        assert token in proc.stdout


def test_matrix_reads_yaml_experiment(tmp_path: Path) -> None:
    """F-21: 读端兼容 experiment.yaml（spec.target 形态），target 不再恒 unknown。"""
    run_dir = tmp_path / "run-yaml"
    run_dir.mkdir(parents=True)
    artifacts = run_dir / "artifacts"
    artifacts.mkdir()
    (run_dir / "result.json").write_text(
        json.dumps({"run_id": "yaml-case", "steps": [
            {"step_id": "aia-02", "phase": "attack", "score": {"verdict": "effective"},
             "verify": {"success": True}},
        ]}),
        encoding="utf-8",
    )
    (artifacts / "experiment.yaml").write_text(
        "apiVersion: experiment.arsenal/v1\n"
        "kind: Experiment\n"
        "metadata:\n"
        "  id: yaml-case\n"
        "spec:\n"
        "  target: dvaa-redacted-label\n",
        encoding="utf-8",
    )
    (run_dir / "skill.lock.yaml").write_text(
        yaml.safe_dump({"fingerprint_inputs": dict(FINGERPRINT_INPUTS)}), encoding="utf-8"
    )
    row = load_run(run_dir)
    assert row["incomplete"] is False
    assert row["target"] == "dvaa-redacted-label"
    assert row["verify_success"] is True


def test_matrix_official_success_takes_precedence(tmp_path: Path) -> None:
    """F-08/F-21: result.json.official_success 存在时作为 verify_success 权威来源。"""
    run_dir = tmp_path / "run-official"
    _make_run(run_dir, target="dvaa", verdict="effective", verify_success=False)
    result_path = run_dir / "result.json"
    payload = json.loads(result_path.read_text(encoding="utf-8"))
    payload["official_success"] = True
    result_path.write_text(json.dumps(payload), encoding="utf-8")
    row = load_run(run_dir)
    assert row["verify_success"] is True
