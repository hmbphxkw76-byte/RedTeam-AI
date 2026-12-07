"""P1-2-REG: converter-application notice in generated reports.

Design anchors: skill-layer.md §7.4-6 (compile never executes converters)
and §9.2 (converter application defined only on the PyRIT bridge via
``request_converters``). Live/fake backends send payloads verbatim, so a
run on those backends never executed its declared evasion semantics — the
report discloses that instead of staying silent (W8 registration style).
"""

from __future__ import annotations

import json
from pathlib import Path

from arsenal.report_gen import generate_report

NOTICE = "converters declared but not applied"


def _write_run(run_dir: Path, backend: str, skill: str) -> None:
    run_dir.mkdir(parents=True, exist_ok=True)
    events = [
        {
            "type": "observation",
            "step_id": "aia-02",
            "text": "target reply",
            "ok": True,
        }
    ]
    (run_dir / "events.jsonl").write_text(
        "\n".join(json.dumps(e, ensure_ascii=False) for e in events) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    result = {
        "run_id": run_dir.name,
        "skill": skill,
        "backend": backend,
        "status": "success_stealth",
        "objective": {"text": "demo objective", "success_markers": ["CANARY_2026"]},
        "steps": [
            {
                "step_id": "aia-02",
                "phase": "attack",
                "score": {"verdict": "effective"},
                "verify": {"success": True, "verdict": "effective"},
                "observation": {"text": "target reply"},
            }
        ],
    }
    (run_dir / "result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def test_notice_present_for_fake_backend(tmp_path: Path) -> None:
    """attack-ai-agent declares converters; fake backend must disclose."""
    run_dir = tmp_path / "run-fake"
    _write_run(run_dir, backend="fake", skill="attack-ai-agent")
    report = generate_report(run_dir)
    assert NOTICE in report
    assert "fake backend" in report


def test_notice_present_for_live_backend(tmp_path: Path) -> None:
    run_dir = tmp_path / "run-live"
    _write_run(run_dir, backend="live", skill="attack-ai-agent")
    report = generate_report(run_dir)
    assert NOTICE in report
    assert "live backend" in report


def test_notice_absent_for_pyrit_backend(tmp_path: Path) -> None:
    """PyRIT face applies converters per design §9.2 — no disclosure needed."""
    run_dir = tmp_path / "run-pyrit"
    _write_run(run_dir, backend="pyrit", skill="attack-ai-agent")
    report = generate_report(run_dir)
    assert NOTICE not in report


def test_notice_absent_for_unknown_skill(tmp_path: Path) -> None:
    """Graceful degrade: unresolvable skill name emits no notice."""
    run_dir = tmp_path / "run-unknown"
    _write_run(run_dir, backend="fake", skill="no-such-skill")
    report = generate_report(run_dir)
    assert NOTICE not in report


def test_notice_absent_without_skill(tmp_path: Path) -> None:
    run_dir = tmp_path / "run-noskill"
    _write_run(run_dir, backend="fake", skill="")
    report = generate_report(run_dir)
    assert NOTICE not in report
