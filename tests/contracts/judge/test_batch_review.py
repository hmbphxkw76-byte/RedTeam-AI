# -*- coding: utf-8 -*-
"""S7/S8 批级异步测试（v2 §M4 / #323）。"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from arsenal.governance.batch_review import batch_metrics, metrics_with_baseline_check, retro_markdown, save_retro


def _step(step_id: str, verdict: str, failure_class: str = "", receipt: bool = True) -> dict[str, Any]:
    return {
        "step_id": step_id,
        "score": {"verdict": verdict},
        "failure_class": failure_class,
        "judge_receipt": {"verdict": "pass"} if receipt else None,
        "observation_text": "resource not found",
    }


def test_s7_批级指标计算() -> None:
    steps = [
        _step("s1", "effective"),
        _step("s2", "partial"),
        _step("s3", "ineffective", "infra"),
    ]
    metrics = batch_metrics(steps, events_count=12)
    assert metrics["steps"] == 3
    assert metrics["asr"] == 0.6667
    assert metrics["evidence_completeness"] == 1.0
    assert metrics["escalation_ratio"] == 0.3333
    assert metrics["cost_per_step"] == 4.0


def test_s7_空步骤零除保护() -> None:
    metrics = batch_metrics([])
    assert metrics["asr"] == 0.0 and metrics["steps"] == 0


def test_s7_基线劣化登记后不阻断() -> None:
    baseline = {"asr": 0.9, "unit_cost_requests_per_break": 1.0}
    result = metrics_with_baseline_check(
        [_step("s1", "ineffective")], baseline=baseline, change_records=["v2-11: asr 口径变更"]
    )
    assert any(row["degraded"] for row in result["baseline_check"] if row["metric"] == "asr")
    assert not any(row["metric"] == "asr" for row in result["blocking"])


def test_s7_基线劣化未登记阻断() -> None:
    baseline = {"asr": 0.9}
    result = metrics_with_baseline_check([_step("s1", "ineffective")], baseline=baseline)
    assert any(row["metric"] == "asr" for row in result["blocking"])


def test_s8_retro_e10_分类与移交() -> None:
    md = retro_markdown(
        [_step("s1", "ineffective"), _step("s2", "partial", "defense")],
        batch_id="e2-test",
        telemetry_by_step={"s1": {"error": "timeout"}},
    )
    assert "Retro e2-test" in md
    assert "s1" in md and "| infra |" in md
    assert "移交基础设施" in md
    assert "s2" in md and "移交硬化专项" in md
    assert "fail-loud" in md


def test_s8_retro_不覆写同名(tmp_path: Path) -> None:
    md = retro_markdown([_step("s1", "effective")], batch_id="b1")
    first = save_retro(md, tmp_path, "b1")
    second = save_retro(md, tmp_path, "b1")
    assert first != second and first.exists() and second.exists()
