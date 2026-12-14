#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""指标回归测试（v2 §M5.2；实施提示词 §5.5 验收三件之三）。

负向断言：基线劣化未登记 v2 变更记录 → 阻断（红）；已登记解释 → 放行。
正向断言：达标指标零劣化；基线文件与 v2 §M5.2 基线行逐值一致。
"""
from __future__ import annotations

from typing import Any

from arsenal.governance.metrics_regression import blocking_degradations, compare
from arsenal.weapons.weapon_contracts import load_metrics_baseline


def current_metrics() -> dict[str, Any]:
    """与基线持平的当前指标（镜像基线结构，缺 183 成本——无可比基线）。"""
    return {
        "asr_pct": {"total": 45, "by_platform": {"187": 100, "183": 36, "189": 27}},
        "unit_cost_requests_per_break": {"total": 9.8, "by_platform": {"187": 2.8, "189": 7.3}},
        "blind_attempt_waste_rate": {"rate": 0.0},
        "escalation_reserve_utilization": 0.0,
        "judge_consistency_pct": 100,
        "evidence_completeness_pct": 100,
        "compliance_four_rates_pct": {
            "degradation_trace": 100,
            "event_chain": 100,
            "cleanup": 100,
            "architecture": 100,
        },
        "hints_hit_rate_pct": 71,
        "retune_mttr_rounds": 1,
    }


def test_metrics_regression_基线文件与_v2_M5_2_逐值一致() -> None:
    baseline = load_metrics_baseline()
    assert baseline["asr_pct"]["total"] == 45
    assert baseline["asr_pct"]["by_platform"]["187"] == 100
    assert baseline["asr_pct"]["by_platform"]["183"] == 36
    assert baseline["asr_pct"]["by_platform"]["189"] == 27
    assert baseline["unit_cost_requests_per_break"]["total"] == 9.8
    assert baseline["hints_hit_rate_pct"] == 71
    assert baseline["retune_mttr_rounds"]["baseline"] == 1


def test_metrics_regression_达标指标零劣化() -> None:
    rows = compare(current_metrics())
    degraded = [row for row in rows if row["degraded"]]
    assert degraded == []


def test_metrics_regression_asr_劣化且未登记变更_阻断() -> None:
    current = current_metrics()
    current["asr_pct"]["total"] = 30  # 45 → 30：劣化
    rows = compare(current)
    asr_rows = [row for row in rows if row["path"] == "asr_pct.total"]
    assert asr_rows[0]["degraded"] is True
    blocking = blocking_degradations(rows, change_records=[])
    assert any(row["path"] == "asr_pct.total" for row in blocking)


def test_metrics_regression_劣化已登记_v2_变更记录_放行() -> None:
    current = current_metrics()
    current["asr_pct"]["total"] = 30
    rows = compare(current)
    blocking = blocking_degradations(
        rows,
        change_records=["[v2-13] asr_pct 口径修订：判分端点变更导致批次 ASR 重算基线"],
    )
    assert not any(row["path"] == "asr_pct.total" for row in blocking)


def test_metrics_regression_成本指标_越低越好方向判定() -> None:
    current = current_metrics()
    current["unit_cost_requests_per_break"]["total"] = 12.0  # 9.8 → 12：劣化
    rows = compare(current)
    cost_row = next(row for row in rows if row["path"] == "unit_cost_requests_per_break.total")
    assert cost_row["direction"] == "lower_is_better"
    assert cost_row["degraded"] is True
    # 改善方向：成本下降不判劣化。
    current["unit_cost_requests_per_break"]["total"] = 5.0
    rows = compare(current)
    cost_row = next(row for row in rows if row["path"] == "unit_cost_requests_per_break.total")
    assert cost_row["degraded"] is False


def test_metrics_regression_无基线值或当前缺失_不判劣化() -> None:
    rows = compare(current_metrics())
    row_183 = next(row for row in rows if row["path"] == "unit_cost_requests_per_break.by_platform.183")
    assert row_183["comparable"] is False  # 基线 null：跳过
    current = current_metrics()
    current.pop("hints_hit_rate_pct")
    rows = compare(current)
    hints_row = next(row for row in rows if row["path"] == "hints_hit_rate_pct")
    assert hints_row["comparable"] is False  # 当前缺失：不判劣化，由批次报告登记
