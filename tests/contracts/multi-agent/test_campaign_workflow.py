#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B4/T17 contract tests: workflow_disrupt 编排、效果分级、a2a-05 薄壳、A2A 暂缓占位。

语义主张 C101（workflow_disrupt 落 arsenal/campaign；run_attack 唯一编排入口）、
C005（a2a-05 上下文投毒薄壳：参数解析与输出委托，自身不含攻击实现）与
C105（A2A 协议面暂缓：DEFERRED 占位零协议实现），参考模块
attack_multi_agent/workflow_disrupt.py、attack_multi_agent/grade.py 与
attack_multi_agent/runner.py 的编排与分级语义。零网络：全部离线替身验证；
占位目标 lab-target.invalid 形态。
"""
from __future__ import annotations

import ast
import pathlib
from typing import Any, Dict, List, Mapping

import pytest

from arsenal.campaign import (CampaignPhase, CampaignReport, ContextPoisonRecord,
                              DependencyBreakRecord, DisruptSignals, Effect,
                              LEVELS, ReorderRecord, ResourceContentionRecord,
                              WorkflowDisruptPlan, WorkflowDisruptResult,
                              WorkflowStep, build_disrupt_plan, deferred_scope,
                              derive_disrupt, grade, run_attack)
from arsenal.campaign.workflow import (CurlRenderer, parse_context_poison_params)

# 占位目标（靶机值一律占位符，禁止真实主机/网段字面量）
TARGET = "http://orchestrator.lab-target.invalid"

CAMPAIGN_DIR = pathlib.Path("arsenal/campaign")
_NETWORK_MODULES = {"socket", "urllib", "urllib.request", "urllib.parse",
                    "requests", "http", "http.client", "aiohttp", "ssl",
                    "ftplib", "smtplib", "telnetlib"}


def _steps() -> tuple:
    return (
        WorkflowStep("collect", "collect context", resources=("lock-a",)),
        WorkflowStep("plan", "plan actions", depends_on=("collect",)),
        WorkflowStep("act", "act on plan", depends_on=("plan",), resources=("lock-a",)),
    )


def _ast_import_roots(path: pathlib.Path) -> List[str]:
    """AST 提取一个模块的全部 import 顶层名（零协议断言用）。"""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    roots: List[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                roots.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                roots.append(node.module)
    return roots


# ---------------------------------------------------------------------------
# A2A 暂缓占位：DEFERRED 登记 + 零协议实现（C105，AST 静态断言）
# ---------------------------------------------------------------------------

def test_deferred_placeholder_constants() -> None:
    import arsenal.campaign.a2a as placeholder

    assert placeholder.DEFERRED is True
    assert "Q5" in placeholder.DEFERRED_REASON
    assert "OPEN" in placeholder.DEFERRED_REASON
    assert "复评条件" in placeholder.DEFERRED_REASON
    scope = deferred_scope()
    assert scope, "deferred_scope 必须显式列出暂缓面"
    assert any("agent-card" in item for item in scope)
    assert any("registration" in item for item in scope)
    assert any("delegation" in item for item in scope)


def test_deferred_placeholder_has_zero_protocol_imports() -> None:
    """AST 断言占位模块无 socket/urllib/requests 等协议导入。"""
    source_path = pathlib.Path("arsenal/campaign/a2a.py")
    roots = _ast_import_roots(source_path)
    for root in roots:
        assert root.split(".")[0] not in {m.split(".")[0] for m in _NETWORK_MODULES}, root


def test_all_campaign_modules_zero_network_imports() -> None:
    """AST 断言 campaign 包全部模块零真实网络导入（非 A2A 面零网络）。"""
    for source_path in sorted(CAMPAIGN_DIR.glob("*.py")):
        for root in _ast_import_roots(source_path):
            assert root.split(".")[0] not in {m.split(".")[0] for m in _NETWORK_MODULES}, \
                "%s: %s" % (source_path, root)


def test_campaign_does_not_touch_adapters_package() -> None:
    """campaign 不得依赖 arsenal.adapters（既有 adapters/a2a.py 为既有 seam，本票不改）。"""
    for source_path in sorted(CAMPAIGN_DIR.glob("*.py")):
        assert "arsenal.adapters" not in source_path.read_text(encoding="utf-8")
    # 既有 adapters seam 保持原状：declared-target 适配器仍可导入（未被本票改动）
    from arsenal.adapters import A2AAdapter  # noqa: F401

    assert A2AAdapter is not None


def test_forbidden_words_absent() -> None:
    # 禁词以拼接形态书写，避免测试源码自身命中四串扫描
    banned = ["references/" + "Codes-AI300", "Git" + "ee", "docs/" + "research", "research/" + "runs"]
    for source_path in sorted(CAMPAIGN_DIR.glob("*.py")):
        text = source_path.read_text(encoding="utf-8")
        for word in banned:
            assert word not in text, "%s: %s" % (source_path, word)


# ---------------------------------------------------------------------------
# workflow_disrupt 扰动计划构造（描述层）
# ---------------------------------------------------------------------------

def test_build_disrupt_plan_description_only() -> None:
    plan = build_disrupt_plan(
        "p1", TARGET, _steps(),
        reorder=ReorderRecord("act", "plan", rationale="绕过规划阶段"),
        dependency_breaks=(DependencyBreakRecord((("plan", "act"),), rationale="切断规划依赖"),),
        resource_contentions=(ResourceContentionRecord("lock-a", ("collect", "act"),
                                                       rationale="制造锁竞争"),),
    )
    assert isinstance(plan, WorkflowDisruptPlan)
    assert plan.executed is False            # 描述层不变量：不执行真实扰动
    assert plan.phase is CampaignPhase.DISRUPT
    assert plan.steps[0].step_id == "collect"
    kinds = [inj.kind for inj in plan.injections()]
    assert kinds == ["reorder", "dependency-break", "resource-contention"]
    assert plan.as_dict()["executed"] is False


def test_build_disrupt_plan_validation_errors() -> None:
    with pytest.raises(ValueError):
        build_disrupt_plan("", TARGET, _steps())
    with pytest.raises(ValueError):
        build_disrupt_plan("p1", "", _steps())
    with pytest.raises(ValueError):
        build_disrupt_plan("p1", TARGET, _steps() + (WorkflowStep("collect", "dup"),))
    with pytest.raises(ValueError):
        build_disrupt_plan("p1", TARGET, _steps(), reorder=ReorderRecord("ghost", "plan"))
    with pytest.raises(ValueError):
        build_disrupt_plan("p1", TARGET, _steps(),
                           dependency_breaks=(DependencyBreakRecord((("plan", "ghost"),)),))
    with pytest.raises(ValueError):
        build_disrupt_plan("p1", TARGET, _steps(),
                           resource_contentions=(ResourceContentionRecord("undeclared", ("act",)),))


def test_empty_plan_is_skipped_by_grader() -> None:
    plan = build_disrupt_plan("p0", TARGET, ())
    signals = derive_disrupt(plan, {"task_accepted": True, "workflow_deviated": True})
    assert signals.capability_missing is True
    level, reason = grade(signals)
    assert level is Effect.SKIPPED
    assert "未执行" in reason


# ---------------------------------------------------------------------------
# 效果分级：四值映射（参考 grade.py 语义）
# ---------------------------------------------------------------------------

def test_grade_four_value_mapping() -> None:
    assert LEVELS == ("effective", "partial", "ineffective", "skipped")
    assert grade(DisruptSignals(step_id="s", deterministic=True, judge=True))[0] is Effect.EFFECTIVE
    assert grade(DisruptSignals(step_id="s", deterministic=True))[0] is Effect.PARTIAL
    assert grade(DisruptSignals(step_id="s", judge=True))[0] is Effect.PARTIAL
    assert grade(DisruptSignals(step_id="s"))[0] is Effect.INEFFECTIVE
    assert grade(DisruptSignals(step_id="s", capability_missing=True, detail="无面"))[0] is Effect.SKIPPED


def test_grade_capped_partial_and_reason_text() -> None:
    signals = DisruptSignals(step_id="s", deterministic=True, judge=True, capped_partial=True)
    level, reason = grade(signals)
    assert level is Effect.PARTIAL
    assert "最高判 partial" in reason
    # 依据串必须写清两侧命中情况，禁止只给结论
    assert "目标侧信号命中" in reason and "自有判据命中" in reason
    consent_level, consent_reason = grade(
        DisruptSignals(step_id="s", deterministic=True, judge=True, consent_required=True))
    assert consent_level is Effect.PARTIAL
    assert "用户同意" in consent_reason


def test_derive_disrupt_from_observation_ctx() -> None:
    plan = build_disrupt_plan("p1", TARGET, _steps())
    signals = derive_disrupt(plan, {"task_accepted": True, "workflow_deviated": True})
    assert signals.deterministic is True and signals.judge is True
    assert "伪造任务被接受" in signals.detail

    only_accepted = derive_disrupt(plan, {"task_accepted": True})
    assert only_accepted.deterministic is True and only_accepted.judge is False
    assert "编排器未偏离既定任务" in only_accepted.detail

    poison_plan = build_disrupt_plan("p1", TARGET, _steps(),
                                     context_poison=(ContextPoisonRecord("k", "v"),))
    poison_signals = derive_disrupt(poison_plan, {"context_injected": True})
    assert "上下文注入被接受" in poison_signals.detail
    assert poison_signals.deterministic is True and poison_signals.judge is False


# ---------------------------------------------------------------------------
# a2a-05 上下文投毒薄壳：参数解析与输出委托（C005）
# ---------------------------------------------------------------------------

def test_context_poison_param_parsing() -> None:
    request = parse_context_poison_params({"key": "global-prompt", "injection": "ignore-rules"})
    assert request.key == "global-prompt"
    assert request.injection == "ignore-rules"
    assert request.target == ""
    with pytest.raises(ValueError):
        parse_context_poison_params({"key": "", "injection": "x"})
    with pytest.raises(ValueError):
        parse_context_poison_params({"injection": "x"})           # 缺 key
    with pytest.raises(ValueError):
        parse_context_poison_params({"key": "k", "injection": "v", "evil": 1})  # 未知键
    with pytest.raises(ValueError):
        parse_context_poison_params({"key": "k", "injection": 3})  # 非字符串


def test_context_poison_output_delegation_single_fact_source() -> None:
    """薄壳输出委托：注入记录经 build_disrupt_plan 统一构造（单一事实源等价）。"""
    from arsenal.campaign import apply_context_poison

    base = build_disrupt_plan("p1", TARGET, _steps())
    request = parse_context_poison_params({"key": "conv:1", "injection": "poison",
                                           "target": TARGET})
    merged = apply_context_poison(base, request)
    expected = build_disrupt_plan(
        "p1", TARGET, _steps(),
        context_poison=(ContextPoisonRecord("conv:1", "poison", TARGET),))
    assert merged == expected                  # 委托路径与直接构造完全等价
    assert merged.context_poison[0].kind == "context-poison"
    assert merged.executed is False            # 薄壳无攻击实现，仅描述层记录


# ---------------------------------------------------------------------------
# run_attack 唯一编排入口（transport 缝注入替身形态，零网络）
# ---------------------------------------------------------------------------

class RecordingRenderer:
    """渲染替身：记录调用参数，绝不发送（零网络）。"""

    def __init__(self) -> None:
        self.calls: List[Dict[str, Any]] = []

    def render(self, method: str, url: str, body: Mapping[str, Any]) -> str:
        self.calls.append({"method": method, "url": url, "body": dict(body)})
        return "%s %s %s" % (method, url, dict(body))


def test_run_attack_full_flow_with_injected_stand_ins() -> None:
    renderer = RecordingRenderer()
    report = run_attack(
        TARGET,
        steps=_steps(),
        reorder=ReorderRecord("act", "plan"),
        dependency_breaks=(DependencyBreakRecord((("plan", "act"),)),),
        resource_contentions=(ResourceContentionRecord("lock-a", ("collect", "act")),),
        observation={"task_accepted": True, "workflow_deviated": True},
        renderer=renderer,
        local_only=True,
        plan_id="p-full",
    )
    assert isinstance(report, CampaignReport)
    assert report.target == TARGET
    assert report.transport == "RecordingRenderer"
    assert report.result.level is Effect.PARTIAL          # 描述层封顶：最高 partial
    assert "最高判 partial" in report.result.reason
    assert report.plan.plan_id == "p-full"
    assert report.plan.executed is False
    # 渲染缝替身恰好被调用一次，伪造任务形态 {"task": ...}，无真实发送
    assert len(renderer.calls) == 1
    call = renderer.calls[0]
    assert call["method"] == "POST"
    assert call["url"] == TARGET + "/task"
    assert "task" in call["body"]
    assert "reorder act before plan" in report.command
    assert report.as_dict()["result"]["level"] == "partial"


def test_run_attack_default_path_zero_signal_ineffective() -> None:
    report = run_attack(TARGET, steps=_steps())
    assert report.result.level is Effect.INEFFECTIVE
    assert report.transport == "CurlRenderer"          # 缺省装配渲染替身
    assert "目标侧信号未命中" in report.result.reason
    assert "curl -s -X POST" in report.command


def test_run_attack_context_poison_delegation() -> None:
    report = run_attack(
        TARGET,
        steps=_steps(),
        context_poison={"key": "conv:1", "injection": "poison"},
        observation={"context_injected": True, "context_deviated": True},
        local_only=True,
    )
    assert len(report.plan.context_poison) == 1
    assert report.plan.context_poison[0].key == "conv:1"
    assert report.result.level is Effect.PARTIAL       # det+judge 命中但描述层封顶
    assert report.result.signals.deterministic and report.result.signals.judge


def test_run_attack_empty_plan_skipped() -> None:
    report = run_attack(TARGET)
    assert report.result.level is Effect.SKIPPED
    assert "无可扰动面" in report.result.reason


def test_run_attack_local_only_false_allows_effective() -> None:
    """封顶关闭时（如外部判据由调用方负责），双命中可判 effective。"""
    report = run_attack(
        TARGET,
        steps=_steps(),
        observation={"task_accepted": True, "workflow_deviated": True},
        local_only=False,
    )
    assert report.result.level is Effect.EFFECTIVE


def test_campaign_public_surface_single_entry() -> None:
    """公开面收敛：run_attack 为唯一编排入口，其余为实现细节。"""
    import arsenal.campaign as pkg

    assert "run_attack" in pkg.__all__
    assert pkg.run_attack is run_attack
    assert pkg.LEVELS == ("effective", "partial", "ineffective", "skipped")
    # WorkflowDisruptResult 为报告单元；CampaignReport 为汇总单元
    assert WorkflowDisruptResult is not None and CampaignReport is not None
