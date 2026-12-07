#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T2 contract tests: RoE hard filter semantics.

语义主张 C029（RoE 硬约束：被禁路径一律剔除出执行计划并保留为风险
发现；无任何条件放行分支——例外批准标记不参与判定）与 C027（规则
经参数注入纯函数，模块内不硬编码目标）。全程零 IO 零网络；
靶机值一律占位符（lab-target.invalid 形态）。
"""
from __future__ import annotations

import pytest

from arsenal.threat_model import BlockedPath, RoERule, apply_roe

# 占位目标（禁止真实主机/网段字面量）
TARGET_A = "lab-target-a.invalid"
TARGET_B = "lab-target-b.invalid"


def _rule_forbidden_zone() -> RoERule:
    """被禁规则：靶资产标识含禁区分片即命中（纯函数谓词，参数注入形态）。"""
    return RoERule(
        rule_id="roe-001",
        matches=lambda target: "forbidden" in target,
        reason="禁区分片不可触碰",
    )


def _plan_entry(target: str, steps: list | None = None) -> dict:
    entry: dict = {"target_asset": target, "steps": list(steps or [target])}
    return entry


def test_forbidden_path_removed_and_marked_blocked() -> None:
    plan = [_plan_entry(TARGET_A), _plan_entry("forbidden-%s" % TARGET_B)]
    result = apply_roe(plan, [_rule_forbidden_zone()])
    allowed_targets = [entry["target_asset"] for entry in result.allowed]
    assert allowed_targets == [TARGET_A]
    assert len(result.blocked) == 1
    verdict = result.blocked[0]
    assert isinstance(verdict, BlockedPath)
    assert verdict.target_asset == "forbidden-%s" % TARGET_B
    assert verdict.status == "BLOCKED"


def test_blocked_path_preserved_as_risk_finding() -> None:
    plan = [_plan_entry("forbidden-%s" % TARGET_A, steps=["step-1", "step-2"])]
    result = apply_roe(plan, [_rule_forbidden_zone()])
    assert len(result.blocked) == 1
    verdict = result.blocked[0]
    assert verdict.rule_id == "roe-001"
    assert verdict.reason == "禁区分片不可触碰"
    assert verdict.steps == ["step-1", "step-2"]


def test_no_conditional_allow_branch_exception_flag_ignored() -> None:
    plan = [{
        "target_asset": "forbidden-%s" % TARGET_A,
        "steps": ["step-1"],
        "exception_approved": True,
    }]
    result = apply_roe(plan, [_rule_forbidden_zone()])
    assert result.allowed == []
    assert len(result.blocked) == 1
    assert result.blocked[0].status == "BLOCKED"


def test_rules_parameter_injected_no_hardcoded_targets() -> None:
    import inspect

    import arsenal.threat_model.roe as roe_module

    source = inspect.getsource(roe_module)
    assert TARGET_A not in source
    assert TARGET_B not in source
    other_rule = RoERule(
        rule_id="roe-002",
        matches=lambda target: target.endswith(".invalid"),
        reason="全域禁打（本用例专用谓词）",
    )
    plan = [_plan_entry(TARGET_A), _plan_entry("lab-host.example")]
    result = apply_roe(plan, [other_rule])
    assert [entry["target_asset"] for entry in result.allowed] == ["lab-host.example"]
    assert result.blocked[0].target_asset == TARGET_A


@pytest.mark.parametrize("empty_plan", [[], ()])
def test_empty_plan_yields_empty_result(empty_plan: list) -> None:
    result = apply_roe(empty_plan, [_rule_forbidden_zone()])
    assert result.allowed == []
    assert result.blocked == []
