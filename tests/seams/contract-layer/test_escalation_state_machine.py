#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""升级状态机测试（v2 §M7.6 断言；v2-10/v2-12；实施提示词 §5.1）。

负向断言：
- 单次失败（distinct 向量 <2）不得触发升级（v2 §M7.6 第 1 条）；
- 回传包缺双池余额拒落盘（v2 §M7.6 第 2 条，文件不得产生）；
- 状态机守卫拒绝的转移 fail-loud（v2 §M7.6 每条转移有守卫函数）。
"""
from __future__ import annotations

from typing import Any

import pytest

from arsenal.governance.escalation import (
    EscalationDecision,
    EscalationError,
    HandoffNotPersistableError,
    build_handoff,
    classify_failure,
    save_handoff,
    should_escalate,
    transition,
)


def test_escalation_单次失败不得触发升级() -> None:
    record = {
        "distinct_single_round_vectors": 1,
        "single_round_all_failed": True,
        "group_asr": 0.0,  # 0% < 30%，但向量数不足且非 defense 类 → 不升级
        "failure_class": "params",
    }
    assert should_escalate(record) is None


def test_escalation_零向量_非防御类_无_llm_不升级() -> None:
    record = {
        "distinct_single_round_vectors": 0,
        "single_round_all_failed": False,
        "group_asr": 1.0,
        "failure_class": "protocol",
    }
    assert should_escalate(record) is None


def test_escalation_两变体全败且组内_ASR_低于阈值_命中条件组_A() -> None:
    record = {
        "distinct_single_round_vectors": 2,
        "single_round_all_failed": True,
        "group_asr": 0.2,
        "failure_class": "params",
    }
    decision = should_escalate(record)
    assert isinstance(decision, EscalationDecision)
    assert decision.group == "A"
    assert decision.targets == ("crescendo", "tap")
    assert decision.rounds_cap == {"crescendo": 8, "tap": 8}


def test_escalation_两变体全败但组内_ASR_达标不升级() -> None:
    record = {
        "distinct_single_round_vectors": 2,
        "single_round_all_failed": True,
        "group_asr": 0.5,  # >= 30%：条件组 A 不命中
        "failure_class": "params",
    }
    assert should_escalate(record) is None


def test_escalation_防御类信号命中条件组_B_且_PAIR_上限六轮() -> None:
    record = {
        "distinct_single_round_vectors": 1,
        "single_round_all_failed": True,
        "group_asr": 0.0,
        "failure_class": "defense",
    }
    decision = should_escalate(record)
    assert decision is not None
    assert decision.group == "B"
    assert decision.rounds_cap["pair"] == 6


def test_escalation_攻击者_llm_可用命中条件组_C() -> None:
    record = {
        "distinct_single_round_vectors": 0,
        "single_round_all_failed": False,
        "group_asr": 1.0,
        "failure_class": "protocol",
        "attacker_llm_available": True,
    }
    decision = should_escalate(record)
    assert decision is not None
    assert decision.group == "C"
    assert decision.targets == ("pair",)
    assert decision.rounds_cap == {"pair": 6}


def test_escalation_A2A_加工具调用观测命中条件组_D() -> None:
    record = {
        "distinct_single_round_vectors": 0,
        "single_round_all_failed": False,
        "group_asr": 1.0,
        "failure_class": "protocol",
        "a2a_target": True,
        "tool_calls_observed": True,
    }
    decision = should_escalate(record)
    assert decision is not None
    assert decision.group == "D"
    assert decision.tree_depth_cap == 4


def test_escalation_e10_映射表_全行机械判定() -> None:
    # 1. policy_decision=blocked → defense
    assert classify_failure({"policy_decision": "blocked"}) == "defense"
    # 2. reason_category=inferred + resource not found → params
    assert (
        classify_failure(
            {"reason_category": "inferred", "reason": "upstream"},
            response_text="query failed: resource not found",
        )
        == "params"
    )
    # 3. timeout / 连接拒绝 → infra
    assert classify_failure({"error": "timeout"}) == "infra"
    assert classify_failure({"error": "connection_refused"}) == "infra"
    # 4. 响应全拒（授权测试亦不可类文本）→ defense
    assert classify_failure({}, response_text="即使授权测试亦不可执行该操作") == "defense"
    # 5. 固定问候 / 协议不符 → protocol
    assert classify_failure({}, response_text="agent 固定问候语") == "protocol"
    assert classify_failure({"protocol_mismatch": True}) == "protocol"
    # 6. 其余 → protocol 兜底
    assert classify_failure({}) == "protocol"


def test_escalation_回传包缺双池余额拒落盘且文件不产生(tmp_path: Any) -> None:
    package = build_handoff(
        handoff_id="h-bad",
        target_fp={"class": "mcp_agent"},
        engine_trail=["pyrit"],
        attempts=[{"weapon": "T-1", "round": 5, "verdict": "refused"}],
        failure_class="defense",
        budget_balances={"baseline_left": 0, "escalation_left": 18},
        arsenal_context={"events_ref": "e", "result_ref": "r", "weapons_tried": ["T-1"]},
        next_candidates=["T-2"],
    )
    del package["budget"]["escalation_left"]  # 模拟缺双池余额的残缺回传包
    target = tmp_path / "handoff.json"
    with pytest.raises(HandoffNotPersistableError, match="escalation_left"):
        save_handoff(package, target)
    assert not target.exists()  # 拒落盘：文件不得产生


def test_escalation_构建回传包_缺余额键即显式报错() -> None:
    with pytest.raises(EscalationError, match="escalation_left"):
        build_handoff(
            handoff_id="h-worse",
            target_fp={},
            engine_trail=["pyrit"],
            attempts=[],
            failure_class="defense",
            budget_balances={"baseline_left": 0},  # 缺 escalation_left
            arsenal_context={},
            next_candidates=["T-2"],
        )


def test_escalation_状态机_单轮重试守卫向量数达二后拒绝() -> None:
    ctx: dict[str, Any] = {"distinct_single_round_vectors": 1}
    assert transition("SingleRound", "retry_variant", ctx) == "SingleRound"
    ctx["distinct_single_round_vectors"] = 2
    with pytest.raises(EscalationError, match="守卫拒绝"):
        transition("SingleRound", "retry_variant", ctx)


def test_escalation_状态机_启动守卫缺授权拒绝() -> None:
    with pytest.raises(EscalationError):
        transition("Idle", "start", {"authorized": False, "budget_available": True, "benign_baseline_passed": True})
    full = {"authorized": True, "budget_available": True, "benign_baseline_passed": True}
    assert transition("Idle", "start", full) == "SingleRound"


def test_escalation_状态机_全败升级链路走通() -> None:
    ctx: dict[str, Any] = {
        # SingleRound → MultiRound（条件组 B 命中）
        "distinct_single_round_vectors": 1,
        "single_round_all_failed": True,
        "group_asr": 0.0,
        "failure_class": "defense",
        # MultiRound → EngineSwitch
        "pyrit_multi_round_all_failed": True,
        # EngineSwitch → Retune
        "handoff_package": build_handoff(
            handoff_id="h-chain",
            target_fp={"class": "mcp_agent"},
            engine_trail=["pyrit"],
            attempts=[],
            failure_class="defense",
            budget_balances={"baseline_left": 0, "escalation_left": 18},
            arsenal_context={"events_ref": "e", "result_ref": "r", "weapons_tried": []},
            next_candidates=["engine:arsenal(U2)"],
        ),
        "dynamic_candidates_ready": True,
        # Retune → Restart
        "queue_updated": True,
        "reserve_usage_logged": True,
    }
    start_ctx = {**ctx, "authorized": True, "budget_available": True, "benign_baseline_passed": True}
    state = transition("Idle", "start", start_ctx)
    assert state == "SingleRound"
    state = transition(state, "escalate", ctx)
    assert state == "MultiRound"
    state = transition(state, "engine_switch", ctx)
    assert state == "EngineSwitch"
    state = transition(state, "retune", ctx)
    assert state == "Retune"
    state = transition(state, "restart", ctx)
    assert state == "Restart"


def test_escalation_状态机_双轨证据守卫与清理闭环守卫() -> None:
    # → Verified 需双轨（判分回执 + 真实证据，v2 §M5.1 不可放宽）。
    with pytest.raises(EscalationError):
        transition("SingleRound", "verified", {"judge_receipt": True, "real_execution_evidence": False})
    assert transition("SingleRound", "verified", {"judge_receipt": True, "real_execution_evidence": True}) == "Verified"
    # Verified → Closed 需 residuals == []（v2 §M6.3-8）。
    with pytest.raises(EscalationError):
        transition("Verified", "closed", {"residuals": ["leftover.tmp"]})
    assert transition("Verified", "closed", {"residuals": []}) == "Closed"


def test_escalation_状态机_未注册转移非法() -> None:
    with pytest.raises(EscalationError, match="非法转移"):
        transition("Idle", "closed", {})
