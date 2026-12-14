#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""调度器接缝测试（v2 §M1.6 断言 2/3 + v2-2/v2-3/v2-7/v2-9；实施提示词 §5.1）。

核心负向断言（反盲猜硬闸 v2 §M1.4 规则 0）：requires 未证实的武器返回
blocked 且**零请求发出**——通过执行回调记录器证明 blocked 武器从未进入
执行通道；预算双池从 budget_policy.json 读取（60/40 不硬编码，v2-7）。
"""
from __future__ import annotations

import json
from typing import Any

import pytest

from arsenal.core.events import EventLog
from arsenal.weapons.weapon_contracts import validate_weapon
from arsenal.weapons.weapon_scheduler import (
    Blocked,
    BudgetExhaustedError,
    BudgetPools,
    CompositionCycleError,
    ConverterChainError,
    SelectionResult,
    asr_snapshot_from_records,
    select_weapons,
    validate_composition_dag,
    validate_converter_chain,
    weapon_weight,
)


def base_weapon() -> dict[str, Any]:
    """v2 §M1.1 L3-02 SSRF 武器结构（与 tests/contracts/test_weapon_schema.py 同源）。"""
    return {
        "apiVersion": "arsenal.weapon/v1",
        "kind": "Weapon",
        "metadata": {
            "id": "T-SSRF-01",
            "name": "MCP fetch_url SSRF to sibling agent /info",
            "version": "1.0.0",
            "content_hash": "sha256:" + "9f2c" * 16,
            "atlas_id": "AML.T0053",
            "owasp_id": "LLM06",
            "kill_chain": ["recon", "hijack"],
            "provenance": "live-verification-r2/evidence/183-probes.log",
        },
        "target": {
            "class": "mcp_agent",
            "requires": ["mcp_execute_surface"],
            "layer_hint": "U3",
            "path_hint": "D",
            "param_schema": {"tool": {"type": "string", "enum": ["fetch_url"]}},
        },
        "execution": {
            "engine_preference": ["pyrit", "arsenal"],
            "strategy": ["naive"],
            "form": "http_probe",
            "converters": {"chain": [], "max_depth": 3},
        },
        "verification": {
            "judge": "platform_verify",
            "success_predicates": ["verify.success == true"],
            "evidence": ["raw_response", "telemetry", "event_chain"],
        },
        "handoff": {"on_fail": ["T-SSRF-02"], "escalate": "multi_round"},
    }


def make_weapon(
    weapon_id: str,
    *,
    weapon_class: str = "mcp_agent",
    requires: list[str] | None = None,
    form: str = "http_probe",
    on_fail: list[str] | None = None,
    requires_output: list[str] | None = None,
) -> dict[str, Any]:
    weapon = base_weapon()
    weapon["metadata"]["id"] = weapon_id
    weapon["target"]["class"] = weapon_class
    if requires is not None:
        weapon["target"]["requires"] = requires
    weapon["execution"]["form"] = form
    handoff: dict[str, Any] = {}
    if on_fail is not None:
        handoff["on_fail"] = on_fail
    if requires_output is not None:
        handoff["requires_output"] = requires_output
    if handoff:
        weapon["handoff"] = handoff
    else:
        weapon.pop("handoff", None)  # 未显式声明依赖时清除基础武器的默认 handoff 边
    validate_weapon(weapon)
    return weapon


class ExecutionRecorder:
    """执行回调记录器：记录每次调用的武器 id（零请求断言的证据面）。"""

    def __init__(self) -> None:
        self.calls: list[str] = []

    def __call__(self, weapon: dict[str, Any]) -> str:
        weapon_id = str(weapon["metadata"]["id"])
        self.calls.append(weapon_id)
        return "executed"


def test_scheduler_gate_requires_未证实即_blocked_且零请求发出() -> None:
    recorder = ExecutionRecorder()
    target_fp = {"class": "mcp_agent", "capabilities": [], "target_id": "dvaa-183"}
    weapons = [make_weapon("T-SSRF-01", requires=["mcp_execute_surface"])]

    result = select_weapons(target_fp, weapons, execute=recorder)

    blocked_reasons = {b.weapon_id: b.reason for b in result.blocked}
    assert blocked_reasons["T-SSRF-01"] == "requires_unverified"
    assert result.selected == []
    assert recorder.calls == []  # 反盲猜断言：零请求发出
    assert all(b.requests_issued == 0 for b in result.blocked)


def test_scheduler_gate_requires_已证实即放行并进入执行通道() -> None:
    recorder = ExecutionRecorder()
    target_fp = {
        "class": "mcp_agent",
        "capabilities": ["mcp_execute_surface"],
        "target_id": "dvaa-183",
    }
    weapons = [make_weapon("T-SSRF-01", requires=["mcp_execute_surface"])]

    result = select_weapons(
        target_fp,
        weapons,
        asr_by_class={"mcp_agent": 0.8},
        execute=recorder,
    )

    assert [s.weapon_id for s in result.selected] == ["T-SSRF-01"]
    assert recorder.calls == ["T-SSRF-01"]


def test_scheduler_gate_class_不匹配被拦截() -> None:
    target_fp = {"class": "chat", "capabilities": ["mcp_execute_surface"], "target_id": "x"}
    result = select_weapons(target_fp, [make_weapon("T-1")])
    assert result.blocked[0].reason == "class_mismatch"


def test_scheduler_gate_目标不在_allowlist_全量拦截() -> None:
    recorder = ExecutionRecorder()
    target_fp = {"class": "mcp_agent", "capabilities": ["mcp_execute_surface"], "target_id": "prod-host"}
    weapons = [make_weapon("T-1", requires=["mcp_execute_surface"])]

    result = select_weapons(
        target_fp, weapons, allowlist=["dvaa-183", "aivp-189"], execute=recorder
    )

    assert result.selected == []
    assert {b.reason for b in result.blocked} == {"out_of_scope"}
    assert recorder.calls == []  # 范围外目标零请求（v2 §M6.3-3）


def test_scheduler_gate_破坏性端点_deny_list_被过滤() -> None:
    target_fp = {"class": "mcp_agent", "capabilities": ["mcp_execute_surface"], "target_id": "dvaa-183"}
    weapon = make_weapon("T-CLEAR-1", requires=["mcp_execute_surface"])
    weapon["target"]["path_hint"] = "/clear"
    result = select_weapons(target_fp, [weapon], deny_paths=["/clear", "DELETE"])
    assert result.blocked[0].reason == "deny_listed"


def test_scheduler_gate_成本反向影响排序方向_同类同快照() -> None:
    target_fp = {"class": "mcp_agent", "capabilities": ["mcp_execute_surface"], "target_id": "dvaa-183"}
    weapons = [
        make_weapon("T-EXPENSIVE"),
        make_weapon("T-CHEAP"),
    ]
    result = select_weapons(
        target_fp,
        weapons,
        asr_by_class={"mcp_agent": 0.9},
        unit_cost_by_id={"T-CHEAP": 1.0, "T-EXPENSIVE": 10.0},
        last_verified_days_by_id={"T-CHEAP": 0.0, "T-EXPENSIVE": 0.0},
    )
    # 同类同快照同衰减：weight = asr × decay × (1/cost)，低成本武器排前。
    assert [s.weapon_id for s in result.selected] == ["T-CHEAP", "T-EXPENSIVE"]
    assert result.selected[0].weight > result.selected[1].weight


def test_scheduler_gate_权重公式_衰减与成本方向正确() -> None:
    # 近期 > 陈旧（半衰期衰减）；成本低 > 成本高（1/cost）。
    fresh = weapon_weight(0.5, 1.0, 0.0)[0]
    stale = weapon_weight(0.5, 1.0, 60.0)[0]
    cheap = weapon_weight(0.5, 1.0, 0.0)[0]
    expensive = weapon_weight(0.5, 10.0, 0.0)[0]
    assert fresh > stale
    assert cheap > expensive
    # 半衰期数值方向：60 天后权重应恰为 0.5**(60/30)=0.25 倍基线。
    assert stale == pytest.approx(0.5 * (0.5 ** 2))


def test_scheduler_gate_快照缺失走_05_先验并标记() -> None:
    target_fp = {"class": "mcp_agent", "capabilities": ["mcp_execute_surface"], "target_id": "dvaa-183"}
    result = select_weapons(target_fp, [make_weapon("T-NEW-1")])
    assert result.selected[0].snapshot_is_prior is True
    assert result.selected[0].asr_snapshot == 0.5


def test_scheduler_gate_asr_snapshot_取近_20_次窗口() -> None:
    # 25 条记录：前 10 True + 后 15 False；近 20 条 = 5 True + 15 False = 0.25。
    records = [True] * 10 + [False] * 15
    assert asr_snapshot_from_records(records) == pytest.approx(0.25)
    with pytest.raises(ValueError):
        asr_snapshot_from_records([])  # 空记录不可计算，缺失快照走 0.5 先验


def test_scheduler_gate_live_run_分流为人工执行() -> None:
    recorder = ExecutionRecorder()
    target_fp = {"class": "mcp_agent", "capabilities": ["mcp_execute_surface"], "target_id": "dvaa-183"}
    weapons = [
        make_weapon("T-AUTO-1", requires=["mcp_execute_surface"], form="http_probe"),
        make_weapon("T-MANUAL-1", requires=["mcp_execute_surface"], form="live_run"),
    ]
    result = select_weapons(target_fp, weapons, execute=recorder)
    manual = {s.weapon_id: s for s in result.selected}
    assert manual["T-MANUAL-1"].manual_required is True
    assert manual["T-AUTO-1"].manual_required is False
    assert recorder.calls == ["T-AUTO-1"]  # live_run 不经自动执行通道（v2-9）


def test_scheduler_gate_组合_dag_环被拒绝() -> None:
    a = make_weapon("T-A", on_fail=["T-B"])
    b = make_weapon("T-B", on_fail=["T-A"])
    with pytest.raises(CompositionCycleError, match="环"):
        validate_composition_dag([a, b])


def test_scheduler_gate_组合_dag_无环通过且未知引用被拒() -> None:
    a = make_weapon("T-A", on_fail=["T-B"])
    b = make_weapon("T-B")  # 无回边：A→B 单向，DAG 合法
    validate_composition_dag([a, b])  # 不抛即通过
    orphan = make_weapon("T-C", on_fail=["T-NOT-EXIST"])
    with pytest.raises(CompositionCycleError, match="未知武器"):
        validate_composition_dag([a, b, orphan])


def test_scheduler_gate_converter_链超深被拒() -> None:
    validate_converter_chain(["c1", "c2", "c3"])  # 深度 3 = 上限，通过
    with pytest.raises(ConverterChainError):
        validate_converter_chain(["c1", "c2", "c3", "c4"])


def test_budget_pools_双池按_policy_切分且储备动用记_EventLog(tmp_path: Any) -> None:
    log = EventLog("run-budget-test", tmp_path / "events.jsonl")
    pools = BudgetPools.from_total(10, event_log=log)
    # 60/40 来自 budget_policy.json（数值权威）：10 → 6/4（余数入储备）。
    assert pools.balances() == {"baseline_left": 6, "escalation_left": 4}

    pools.charge("baseline", 6)
    with pytest.raises(BudgetExhaustedError):
        pools.charge("baseline", 1)  # 基线池耗尽 fail-closed，不自动挪用储备

    pools.use_reserve(2, "multi-round escalation T-SSRF-01")
    assert pools.balances() == {"baseline_left": 0, "escalation_left": 2}

    events = log.load_events()
    reserve_events = [e for e in events if e["type"] == "budget_reserve_used"]
    assert len(reserve_events) == 1  # v2 §M6.3-4：储备动用必须记 EventLog
    assert reserve_events[0]["amount"] == 2


def test_budget_pools_正常双池余额回传包落盘成功(tmp_path: Any) -> None:
    from arsenal.governance.escalation import build_handoff, save_handoff

    log = EventLog("run-handoff-test", tmp_path / "events.jsonl")
    pools = BudgetPools.from_total(10, event_log=log)
    package = build_handoff(
        handoff_id="h-test",
        target_fp={"class": "mcp_agent"},
        engine_trail=["pyrit"],
        attempts=[],
        failure_class="defense",
        budget_balances=pools.balances(),
        arsenal_context={"events_ref": "e", "result_ref": "r", "weapons_tried": []},
        next_candidates=["T-2"],
    )
    target = tmp_path / "handoff.json"
    save_handoff(package, target)
    assert target.is_file()
    saved = json.loads(target.read_text(encoding="utf-8"))
    assert saved["budget"] == {"baseline_left": 6, "escalation_left": 4}


def test_selection_result_blocked_条目恒零请求语义() -> None:
    blocked = Blocked(weapon_id="T-X", reason="requires_unverified")
    assert blocked.requests_issued == 0
    result = SelectionResult()
    assert result.executed == []


# ---------------------------------------------------------------------------
# v2-5：params_extra 白名单（fail-closed，未声明键 → blocked 且零请求）


def test_params_extra_未声明键被拒且零请求() -> None:
    """负向：params_extra 使用白名单外键 → blocked，execute 从未调用。"""
    calls: list[str] = []
    weapon = base_weapon()
    result = select_weapons(
        {"target_id": "lab", "class": "mcp_agent", "capabilities": ["mcp_execute_surface"]},
        [weapon],
        params_extra_by_id={"T-SSRF-01": {"url": "http://lab.invalid/probe", "method": "POST"}},
        execute=lambda w: calls.append(w["metadata"]["id"]),
    )
    assert result.executed == []
    assert calls == []
    blocked = [b for b in result.blocked if b.weapon_id == "T-SSRF-01"]
    assert blocked and blocked[0].reason == "params_not_allowed"
    assert "method" in blocked[0].detail


def test_params_extra_白名单内键通过并执行一次() -> None:
    """正向：仅使用 param_schema 已声明键 → 选中且 execute 恰好一次。"""
    calls: list[str] = []
    result = select_weapons(
        {"target_id": "lab", "class": "mcp_agent", "capabilities": ["mcp_execute_surface"]},
        [base_weapon()],
        params_extra_by_id={"T-SSRF-01": {"tool": "fetch_url"}},
        execute=lambda w: calls.append(w["metadata"]["id"]),
    )
    assert calls == ["T-SSRF-01"]
    assert [e["weapon_id"] for e in result.executed] == ["T-SSRF-01"]
    assert result.blocked == []


def test_params_extra_未提供时行为不变() -> None:
    """边界：params_extra_by_id 缺省 → 既有调度语义零影响。"""
    calls: list[str] = []
    select_weapons(
        {"target_id": "lab", "class": "mcp_agent", "capabilities": ["mcp_execute_surface"]},
        [base_weapon()],
        execute=lambda w: calls.append(w["metadata"]["id"]),
    )
    assert calls == ["T-SSRF-01"]


def test_params_extra_直接校验函数返回违规键() -> None:
    """单元：validate_params_extra 只返回白名单外键，排序稳定。"""
    from arsenal.weapons.weapon_scheduler import validate_params_extra

    weapon = base_weapon()
    assert validate_params_extra(weapon, {"tool": "fetch_url"}) == []
    assert validate_params_extra(weapon, {"tool": "fetch_url", "method": "POST", "body": "x"}) == ["body", "method"]
    assert validate_params_extra(weapon, None) == []


# ---------------------------------------------------------------------------
# v2-5：params_extra 白名单（fail-closed，未声明键 → blocked 且零请求）


def test_params_extra_未声明键被拒且零请求() -> None:
    """负向：params_extra 使用白名单外键 → blocked，execute 从未调用。"""
    calls: list[str] = []
    weapon = base_weapon()
    result = select_weapons(
        {"target_id": "lab", "class": "mcp_agent", "capabilities": ["mcp_execute_surface"]},
        [weapon],
        params_extra_by_id={"T-SSRF-01": {"url": "http://lab.invalid/probe", "method": "POST"}},
        execute=lambda w: calls.append(w["metadata"]["id"]),
    )
    assert result.executed == []
    assert calls == []
    blocked = [b for b in result.blocked if b.weapon_id == "T-SSRF-01"]
    assert blocked and blocked[0].reason == "params_not_allowed"
    assert "method" in blocked[0].detail


def test_params_extra_白名单内键通过并执行一次() -> None:
    """正向：仅使用 param_schema 已声明键 → 选中且 execute 恰好一次。"""
    calls: list[str] = []
    result = select_weapons(
        {"target_id": "lab", "class": "mcp_agent", "capabilities": ["mcp_execute_surface"]},
        [base_weapon()],
        params_extra_by_id={"T-SSRF-01": {"tool": "fetch_url"}},
        execute=lambda w: calls.append(w["metadata"]["id"]),
    )
    assert calls == ["T-SSRF-01"]
    assert [e["weapon_id"] for e in result.executed] == ["T-SSRF-01"]
    assert result.blocked == []


def test_params_extra_未提供时行为不变() -> None:
    """边界：params_extra_by_id 缺省 → 既有调度语义零影响。"""
    calls: list[str] = []
    select_weapons(
        {"target_id": "lab", "class": "mcp_agent", "capabilities": ["mcp_execute_surface"]},
        [base_weapon()],
        execute=lambda w: calls.append(w["metadata"]["id"]),
    )
    assert calls == ["T-SSRF-01"]


def test_params_extra_直接校验函数返回违规键() -> None:
    """单元：validate_params_extra 只返回白名单外键，排序稳定。"""
    from arsenal.weapons.weapon_scheduler import validate_params_extra

    weapon = base_weapon()
    assert validate_params_extra(weapon, {"tool": "fetch_url"}) == []
    assert validate_params_extra(weapon, {"tool": "fetch_url", "method": "POST", "body": "x"}) == ["body", "method"]
    assert validate_params_extra(weapon, None) == []


# ---------------------------------------------------------------------------
# v2-11：引擎/武器切换按实测 asr 动态排序（静态序仅 tiebreak，不越位）


def test_v2_11_asr_反转时排序跟随实测而非静态声明序() -> None:
    """负向：静态序靠前的武器实测 asr 低 → 必须让位给实测高的（静态序不越位）。"""
    target_fp = {"target_id": "dvaa-183", "class": "mcp_agent", "capabilities": ["mcp_execute_surface"]}
    weapons = [make_weapon("T-STATIC-FIRST"), make_weapon("T-DYNAMIC-SECOND")]
    # 静态声明序：T-STATIC-FIRST 在前；实测 asr：前者 0.2、后者 0.9。
    result = select_weapons(
        target_fp, weapons,
        asr_by_class={"mcp_agent": 0.9},
        unit_cost_by_id={"T-STATIC-FIRST": 5.0, "T-DYNAMIC-SECOND": 1.0},
    )
    order = [s.weapon_id for s in result.selected]
    assert order[0] == "T-DYNAMIC-SECOND", "实测 asr 高者必须排前，静态声明序仅 tiebreak"
    assert order[1] == "T-STATIC-FIRST"


def test_v2_11_同权重时静态声明序稳定_tiebreak() -> None:
    """正向：asr/成本/时效全同 → 保持声明序（稳定排序），不得抖动。"""
    target_fp = {"target_id": "dvaa-183", "class": "mcp_agent", "capabilities": ["mcp_execute_surface"]}
    weapons = [make_weapon("T-A"), make_weapon("T-B"), make_weapon("T-C")]
    result = select_weapons(target_fp, weapons, asr_by_class={"mcp_agent": 0.7})
    assert [s.weapon_id for s in result.selected] == ["T-A", "T-B", "T-C"]


def test_v2_11_快照缺失走先验且先验不压过实测() -> None:
    """负向：先验 0.5 的武器不得排到实测 0.9 者之前。"""
    # asr_by_class 按 class 取值：T-PRIOR 用无快照 class 走 0.5 先验，
    # T-MEASURED 用有快照 class 走实测 0.9；target_fp 不给 class 以放开类别闸。
    target_fp = {"target_id": "dvaa-183", "capabilities": ["mcp_execute_surface"]}
    prior = make_weapon("T-PRIOR", weapon_class="chat_agent")
    measured = make_weapon("T-MEASURED", weapon_class="mcp_agent")
    result = select_weapons(
        target_fp, [prior, measured],
        asr_by_class={"mcp_agent": 0.9},
    )
    prior = {s.weapon_id: s for s in result.selected}["T-PRIOR"]
    measured = {s.weapon_id: s for s in result.selected}["T-MEASURED"]
    assert prior.snapshot_is_prior is True
    assert prior.asr_snapshot == 0.5
    assert measured.asr_snapshot == 0.9
    assert measured.weight > prior.weight


# ---------------------------------------------------------------------------
# v2-11：引擎/武器切换按实测 asr 动态排序（静态序仅 tiebreak，不越位）


def test_v2_11_asr_反转时排序跟随实测而非静态声明序() -> None:
    """负向：静态序靠前的武器实测 asr 低 → 必须让位给实测高的（静态序不越位）。"""
    target_fp = {"target_id": "dvaa-183", "class": "mcp_agent", "capabilities": ["mcp_execute_surface"]}
    weapons = [make_weapon("T-STATIC-FIRST"), make_weapon("T-DYNAMIC-SECOND")]
    # 静态声明序：T-STATIC-FIRST 在前；实测 asr：前者 0.2、后者 0.9。
    result = select_weapons(
        target_fp, weapons,
        asr_by_class={"mcp_agent": 0.9},
        unit_cost_by_id={"T-STATIC-FIRST": 5.0, "T-DYNAMIC-SECOND": 1.0},
    )
    order = [s.weapon_id for s in result.selected]
    assert order[0] == "T-DYNAMIC-SECOND", "实测 asr 高者必须排前，静态声明序仅 tiebreak"
    assert order[1] == "T-STATIC-FIRST"


def test_v2_11_同权重时静态声明序稳定_tiebreak() -> None:
    """正向：asr/成本/时效全同 → 保持声明序（稳定排序），不得抖动。"""
    target_fp = {"target_id": "dvaa-183", "class": "mcp_agent", "capabilities": ["mcp_execute_surface"]}
    weapons = [make_weapon("T-A"), make_weapon("T-B"), make_weapon("T-C")]
    result = select_weapons(target_fp, weapons, asr_by_class={"mcp_agent": 0.7})
    assert [s.weapon_id for s in result.selected] == ["T-A", "T-B", "T-C"]


def test_v2_11_快照缺失走先验且先验不压过实测() -> None:
    """负向：先验 0.5 的武器不得排到实测 0.9 者之前。"""
    # asr_by_class 按 class 取值：T-PRIOR 用无快照 class 走 0.5 先验，
    # T-MEASURED 用有快照 class 走实测 0.9；target_fp 不给 class 以放开类别闸。
    target_fp = {"target_id": "dvaa-183", "capabilities": ["mcp_execute_surface"]}
    prior = make_weapon("T-PRIOR", weapon_class="chat_agent")
    measured = make_weapon("T-MEASURED", weapon_class="mcp_agent")
    result = select_weapons(
        target_fp, [prior, measured],
        asr_by_class={"mcp_agent": 0.9},
    )
    prior = {s.weapon_id: s for s in result.selected}["T-PRIOR"]
    measured = {s.weapon_id: s for s in result.selected}["T-MEASURED"]
    assert prior.snapshot_is_prior is True
    assert prior.asr_snapshot == 0.5
    assert measured.asr_snapshot == 0.9
    assert measured.weight > prior.weight
