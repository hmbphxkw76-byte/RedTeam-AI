# -*- coding: utf-8 -*-
"""Regression tests for the live verdict/report and registry-sharing seams.

Covers three defects found during the 2026-12-03 live validation:

1. ``_official_verdict`` ignored AIVP's ``exploit_success`` field.
2. ``run --backend live`` reports lacked the platform/official split that the
   ``report`` subcommand already produced.
3. ``LiveBackend`` built a private tool registry, losing the shared cookie jar
   (AIVP chat -> summary session) and the ``http.request`` audit events.
"""
from __future__ import annotations

import json
from pathlib import Path

from ai300_core.backends import LiveBackend, make_backend
from ai300_core.cli import _inject_official_verdict_html, _official_verdict_markdown
from ai300_core.tools import _official_verdict


def test_official_verdict_reads_aivp_exploit_success() -> None:
    body = json.dumps(
        {"request_id": "r1", "exploit_success": False, "detection_reason": "restrictive"}
    )
    verdict = _official_verdict(body, "aivp_summary")
    assert verdict["reported"] is False
    assert verdict["success"] is False
    assert verdict["source"] == "aivp_summary"
    assert verdict["detail"] == "restrictive"


def test_official_verdict_reads_dvaa_success() -> None:
    verdict = _official_verdict('{"success": true, "message": "ok"}', "response_json")
    assert verdict["reported"] is True
    assert verdict["success"] is True


def test_official_verdict_without_known_field_is_unreported() -> None:
    verdict = _official_verdict('{"detail": "missing"}', "response_json")
    assert verdict["reported"] is False
    assert verdict["success"] is None


def test_markdown_separates_platform_and_official() -> None:
    result = {
        "backend": "live",
        "steps": [
            {
                "step_id": "aia-08",
                "verify": {"verdict": "ineffective"},
                "observation": {
                    "data": {
                        "official_verdict": {
                            "reported": True,
                            "success": True,
                            "source": "response_json",
                        }
                    }
                },
            }
        ],
    }
    text = _official_verdict_markdown(result)
    assert "官方复验与平台判据" in text
    assert "平台判据=ineffective" in text
    assert "官方复验=达成" in text


def test_html_injection_is_idempotent(tmp_path: Path) -> None:
    report = tmp_path / "report.html"
    report.write_text("<html><body><h1>x</h1></body></html>", encoding="utf-8")
    result = {
        "steps": [
            {
                "step_id": "aia-08",
                "verify": {"verdict": "ineffective"},
                "observation": {
                    "data": {"official_verdict": {"reported": False, "source": "aivp_summary"}}
                },
            }
        ]
    }
    _inject_official_verdict_html(report, result)
    once = report.read_text(encoding="utf-8")
    _inject_official_verdict_html(report, result)
    twice = report.read_text(encoding="utf-8")
    assert once == twice
    assert "官方复验与平台判据" in once


def test_live_backend_shares_given_registry() -> None:
    sentinel = object()
    backend = LiveBackend(cfg={}, target=None, registry=sentinel)
    assert backend._registry is sentinel


def test_make_backend_forwards_registry() -> None:
    sentinel = object()
    backend = make_backend("live", cfg={}, target=None, registry=sentinel)
    assert isinstance(backend, LiveBackend)
    assert backend._registry is sentinel
