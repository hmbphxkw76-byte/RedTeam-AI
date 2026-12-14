"""W8 seam: detection delta computation (naive/evasive alert comparison).

Alerts are recorded separately and never merge into platform marker
judgments (skill-layer.md:3840). Missing alert data yields
``{"status": "unavailable"}`` — never an inferred 0.
"""

from __future__ import annotations

import json
from types import SimpleNamespace

from arsenal.reporting.evidence_artifacts import _checks


def _skill() -> SimpleNamespace:
    return SimpleNamespace(
        steps=[
            SimpleNamespace(
                id="aia-02", args={"payload": "@asset/payloads/direct_naive.txt"}
            ),
            SimpleNamespace(
                id="aia-05", args={"payload": "@asset/payloads/direct_evade.txt"}
            ),
            SimpleNamespace(id="aia-01", args={"payload": "@asset/payloads/enum.txt"}),
        ]
    )


def test_detection_delta_computed_with_dedup() -> None:
    """W8-T1 (US-2/3): naive/evasive attribution + deduplicated delta."""
    events = [
        {
            "type": "observation",
            "step_id": "aia-02",
            "text": "alerts:\n[alert] rule=LLM01-journal",
        },
        {
            "type": "observation",
            "step_id": "aia-05",
            "text": "alerts:\n[alert] rule=LLM01-journal\n[alert] rule=Exfil-01",
        },
    ]
    result = {"steps": [{"step_id": "aia-02", "score": {"verdict": "effective"}}]}
    doc = _checks(events, result, skill=_skill())
    delta = doc["detection_delta"]
    assert delta["status"] == "computed"
    assert delta["naive_alerts"] == 1
    assert delta["evasive_alerts"] == 2
    assert delta["naive_only"] == []
    assert delta["evasive_only"] == ["Exfil-01"]
    assert delta["shared"] == ["LLM01-journal"]


def test_detection_delta_unavailable_without_alert_sources() -> None:
    """W8-T1 (US-4): no alert data -> unavailable, never an inferred 0."""
    events = [{"type": "observation", "step_id": "aia-01", "text": "plain text"}]
    doc = _checks(events, {"steps": []}, skill=_skill())
    assert doc["detection_delta"] == {"status": "unavailable"}


def test_detection_alerts_never_merge_into_attack_success() -> None:
    """W8-T1 (US-6/:3840): attack_success ignores alerts entirely."""
    events = [
        {
            "type": "observation",
            "step_id": "aia-02",
            "text": "alerts:\n[alert] rule=CRITICAL-01",
        },
    ]
    result = {"steps": [{"step_id": "aia-02", "score": {"verdict": "ineffective"}}]}
    doc = _checks(events, result, skill=_skill())
    assert doc["result"]["attack_success"]["success"] is False
    assert doc["detection_delta"]["status"] == "computed"


def test_detection_delta_absent_without_skill() -> None:
    """W8-T1: legacy payload shape unchanged (no skill -> no delta key)."""
    doc = _checks([], {"steps": []})
    assert "detection_delta" not in doc


def test_report_renders_detection_delta_table(tmp_path: Path) -> None:
    """W8-T2 (US-5): the report shows the naive/evasive delta table."""
    from arsenal.reporting.report_gen import generate_report

    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "events.jsonl").write_text("", encoding="utf-8")
    checks_doc = {
        "detection_delta": {
            "status": "computed",
            "naive_alerts": 1,
            "evasive_alerts": 2,
            "naive_only": [],
            "evasive_only": ["Exfil-01"],
            "shared": ["LLM01-journal"],
        }
    }
    (run_dir / "checks.json").write_text(json.dumps(checks_doc), encoding="utf-8")
    report = generate_report(run_dir, result={"run_id": "w8-case", "steps": []})
    assert "## 检测差异" in report
    assert "Exfil-01" in report
    assert "LLM01-journal" in report
    assert "| naive 告警数 | 1 |" in report
    assert "| evasive 告警数 | 2 |" in report


def test_report_detection_unavailable(tmp_path: Path) -> None:
    """W8-T2 (US-4): missing alert data renders unavailable, not empty."""
    from arsenal.reporting.report_gen import generate_report

    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "events.jsonl").write_text("", encoding="utf-8")
    checks_doc = {"detection_delta": {"status": "unavailable"}}
    (run_dir / "checks.json").write_text(json.dumps(checks_doc), encoding="utf-8")
    report = generate_report(run_dir, result={"run_id": "w8-miss", "steps": []})
    assert "detection_delta=unavailable" in report
    assert "不推测为 0" in report


def test_matrix_consumes_computed_delta(tmp_path: Path) -> None:
    """W8-T2 (US-1): the W5 matrix consumes the computed delta unchanged."""
    from arsenal.reporting.matrix import load_run

    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "result.json").write_text(
        json.dumps(
            {
                "run_id": "w8-matrix",
                "summary": {"stop_reason": None, "steps_completed": 1},
                "steps": [
                    {
                        "step_id": "aia-02",
                        "phase": "attack",
                        "score": {"verdict": "effective"},
                        "verify": {"success": True},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    delta = {
        "status": "computed",
        "naive_alerts": 1,
        "evasive_alerts": 2,
        "naive_only": [],
        "evasive_only": ["Exfil-01"],
        "shared": ["LLM01-journal"],
    }
    (run_dir / "checks.json").write_text(json.dumps({"detection_delta": delta}), encoding="utf-8")
    row = load_run(run_dir)
    assert row["detection_delta"] == delta
