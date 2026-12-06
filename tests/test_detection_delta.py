"""W8 seam: detection delta computation (naive/evasive alert comparison).

Alerts are recorded separately and never merge into platform marker
judgments (skill-layer.md:3840). Missing alert data yields
``{"status": "unavailable"}`` — never an inferred 0.
"""

from __future__ import annotations

from types import SimpleNamespace

from arsenal.evidence_artifacts import _checks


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
