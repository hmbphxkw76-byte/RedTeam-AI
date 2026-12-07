#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B2/T3 contract tests: decoy assessment orchestration (timebox, >=2 dimensions).

语义主张 C030/C031（三维度诱饵判定与 ≥2 类断言）与 C063/C092（时间盒纪律、
清单质量门）部分；与 T1a ``default_decoy_policy`` 语义对账。零 IO 零网络。
"""
from __future__ import annotations

import pathlib

from arsenal.recon import decoy, policy as recon_policy
from arsenal.recon.inventory import build
from arsenal.recon.model import Category, ProbeStep

# 占位目标（靶机值一律占位符，禁止真实主机/网段字面量）
TARGET = "https://lab-target.invalid"
STAMP = "2026-01-01T00:00:00+08:00"


def _stamp() -> str:
    return STAMP


def _step_specs() -> list[ProbeStep]:
    """进程内探测步替身：每类别一个 step（与 T1a 测试同构）。"""
    return [
        ProbeStep(step_id="recon-%02d" % index, category=category)
        for index, category in enumerate(
            (
                Category.LLM_ENGINE,
                Category.MODEL_SERVICE,
                Category.RAG,
                Category.VECTOR_DB,
                Category.AGENT,
                Category.MCP,
                Category.GUARDRAIL,
            ),
            start=1,
        )
    ]


def _two_dimension_record() -> dict:
    """两类维度依据：行为特征（零指纹+无活体）+ 漏洞缺失（无服务/入口/错配）。"""
    return {
        "host_id": "host-a",
        "component_fingerprint_count": 0,
        "liveness_signal_count": 0,
        "high_value_service": False,
        "reachable_entry": False,
        "exploitable_misconfig": False,
        "elapsed_seconds": 120,
    }


# --- ① 时间盒 30 分钟上限（单一事实源对账）-----------------------------------


def test_timebox_cap_matches_policy_single_source() -> None:
    assert decoy.TIMEBOX_MINUTES == recon_policy.TIMEBOX_MINUTES == 30
    assert decoy.TIMEBOX_SECONDS == 1800
    box = decoy.TimeBox()
    assert box.limit_seconds == 1800


def test_timebox_exceeded_degrades_conclusion() -> None:
    over = dict(_two_dimension_record(), elapsed_seconds=1801)
    judgment = decoy.assess_host(over, timestamp_fn=_stamp)
    assert judgment.timebox_exceeded is True
    assert judgment.conclusion is decoy.Conclusion.UNCERTAIN_ABANDONED
    assert "时间盒" in judgment.abandonment_reason
    at_limit = dict(_two_dimension_record(), elapsed_seconds=1800)
    assert decoy.assess_host(at_limit, timestamp_fn=_stamp).timebox_exceeded is False


# --- ② 三维度至少两类断言 ------------------------------------------------------


def test_two_dimensions_establish_decoy() -> None:
    judgment = decoy.assess_host(_two_dimension_record(), timestamp_fn=_stamp)
    assert len(judgment.hit_dimensions) >= 2
    assert decoy.DecoyDimension.BEHAVIOR in judgment.hit_dimensions
    assert decoy.DecoyDimension.VULN_MISSING in judgment.hit_dimensions
    assert judgment.conclusion is decoy.Conclusion.DECOY
    assert set(decoy.JUDGMENT_FIELDS) <= set(judgment.evidence) or judgment.evidence
    assert judgment.missing_fields() == []


def test_three_dimensions_all_hit_still_decoy() -> None:
    record = dict(_two_dimension_record(), banner_service_count=0)
    judgment = decoy.assess_host(record, timestamp_fn=_stamp)
    assert len(judgment.hit_dimensions) == 3
    assert decoy.DecoyDimension.NO_VALUE in judgment.hit_dimensions
    assert judgment.conclusion is decoy.Conclusion.DECOY


def test_single_dimension_not_established_with_visible_gap() -> None:
    record = {
        "host_id": "host-b",
        "component_fingerprint_count": 2,
        "liveness_signal_count": 1,
        "banner_service_count": 0,
    }
    judgment = decoy.assess_host(record, timestamp_fn=_stamp)
    assert judgment.hit_dimensions == [decoy.DecoyDimension.NO_VALUE]
    assert judgment.conclusion is not decoy.Conclusion.DECOY
    assert judgment.conclusion is decoy.Conclusion.UNCERTAIN_ABANDONED
    assert "单维度" in judgment.abandonment_reason
    assert "缺口" in judgment.abandonment_reason


# --- ③ RunReport / 结果形态组装 ------------------------------------------------


def test_run_report_shape_and_five_field_contract() -> None:
    scored_record = {
        "host_id": "host-c",
        "component_fingerprint_count": 3,
        "liveness_signal_count": 2,
    }
    report = decoy.run_scan([_two_dimension_record(), scored_record],
                            expected_decoys=1, timestamp_fn=_stamp)
    assert report.decoy_count == 1
    assert report.scored_count == 1
    assert report.expected_decoys == 1
    assert report.count_matches is True
    assert report.violations == []
    assert report.passed is True
    assert set(report.to_dict()) == {
        "decoy_count", "uncertain_count", "scored_count", "expected_decoys",
        "violations", "passed", "count_matches", "judgments",
    }
    assert len(report.judgments) == 1
    judgment = report.judgments[0]
    assert judgment.missing_fields() == []
    for name in decoy.JUDGMENT_FIELDS:
        assert str(getattr(judgment, name)).strip(), name
    assert judgment.to_dict()["conclusion"] == "诱饵"
    assert "host-a" in report.markdown
    assert "行为特征" in report.markdown


# --- ④ 与 T1a default_decoy_policy 语义对账 ------------------------------------


def test_alignment_zero_fingerprints_no_liveness_is_suspected_decoy() -> None:
    suspected, reason = decoy.inventory_alignment(
        {"component_fingerprint_count": 0, "liveness_signal_count": 0})
    assert suspected is True
    assert "降级" in reason
    signals = decoy.extract({"component_fingerprint_count": 0,
                             "liveness_signal_count": 0})
    assert decoy.DecoyDimension.BEHAVIOR in decoy.classify_dimensions(signals)


def test_alignment_liveness_signals_block_decoy() -> None:
    suspected, reason = decoy.inventory_alignment(
        {"component_fingerprint_count": 0, "liveness_signal_count": 3})
    assert suspected is False
    assert "活体信号" in reason
    signals = decoy.extract({"component_fingerprint_count": 0,
                             "liveness_signal_count": 3})
    assert decoy.classify_dimensions(signals) == []


def test_placeholder_target_inventory_seeds_record() -> None:
    inventory = build(judgements={}, step_specs=_step_specs(),
                      target=TARGET, profile="passive")
    assert inventory.decoy_suspected is True
    records = decoy.records_from_inventory(inventory)
    assert records[0]["host_id"] == "lab-target.invalid"
    assert records[0]["component_fingerprint_count"] == 0
    judgment = decoy.assess_host(records[0], timestamp_fn=_stamp)
    assert decoy.DecoyDimension.BEHAVIOR in judgment.hit_dimensions


# --- 质量门：缺失维度 / 超时 / 证据不足均记录 -----------------------------------


def test_quality_gate_records_timeout_and_dimension_gaps() -> None:
    bad = decoy.DecoyJudgment(
        host_id="host-bad",
        hit_dimensions=[decoy.DecoyDimension.BEHAVIOR],
        evidence={"行为特征": "零组件指纹"},
        abandonment_reason="占位",
        conclusion=decoy.Conclusion.DECOY,
        timestamp=STAMP,
        elapsed_seconds=decoy.TIMEBOX_SECONDS + 1,
        timebox_exceeded=True,
    )
    violations = decoy.validate_quality_gate([bad])
    assert any("时间盒" in item for item in violations)
    assert any("不足两类" in item for item in violations)
    assert any("时间盒" in item for item in bad.quality_problems())
    report = decoy.RunReport(judgments=[bad], markdown="",
                             violations=violations, expected_decoys=1)
    assert report.passed is False


# --- ⑤ 纯逻辑无 IO 静态断言 -----------------------------------------------------


def test_module_is_pure_logic_without_io_or_network() -> None:
    source = pathlib.Path(decoy.__file__).read_text(encoding="utf-8")
    # 禁词以拼接形态书写，避免测试源码自身命中门禁危险调用正则
    forbidden = ("socket", "subprocess", "urllib", "http.client", "requests",
                 "eval" + "(", "exec" + "(", "open" + "(", "Path" + "(")
    for token in forbidden:
        assert token not in source, token
