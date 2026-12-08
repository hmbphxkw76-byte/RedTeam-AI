#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""arsenal.campaign：multi-agent 非 A2A 面（workflow_disrupt 编排，语义主张 C101）。

公开面收敛为：run_attack（唯一编排入口）、CampaignReport、领域类型
（WorkflowDisruptPlan / WorkflowDisruptResult / WorkflowStep / Effect /
LEVELS / CampaignPhase / DisruptSignals / ContextPoisonRequest）与 A2A
暂缓登记（DEFERRED_REASON / deferred_scope）。其余模块为实现细节，
可自由重构而不影响调用方（深层模块原则）。

走查面（B7/T20b）：rehearse 为唯一走查深层入口（语义主张 C059），对象图
收敛为 RehearsalReport（C060）；既有 run_attack 编排入口保持唯一不变。

A2A 面（Q5 结论解除暂缓，2026-12-07）：协议面（agent 卡片发现/注册注销/
跨 agent 委派）已由 campaign/a2a.py 实现——本地测试对端（进程内 transport）
+ orchestrator/3 角色 agent/注册表拓扑；攻击语义仍为薄壳（委托 adapters 包
a2a 适配器单一事实源），描述层纪律不变。
"""
from .a2a import DEFERRED, DEFERRED_REASON, deferred_scope
from .grade import cap_partial, derive_disrupt, grade, reason_text
from .model import (CampaignPhase, ContextPoisonRecord, ContextPoisonRequest,
                    DependencyBreakRecord, DisruptSignals, Effect, ExecutionEvent,
                    LEVELS, ReorderRecord, ResourceContentionRecord,
                    WorkflowDisruptPlan, WorkflowDisruptResult, WorkflowStep)
from .runner import CampaignReport, ExecutionResult, execute_plan, run_attack
from .rehearse import RehearsalReport, RehearsalStepResult, rehearse
from .workflow import (CurlRenderer, apply_context_poison, build_disrupt_plan,
                       parse_context_poison_params, render_disrupt_command)

__all__ = [
    "run_attack", "CampaignReport",
    "execute_plan", "ExecutionResult", "ExecutionEvent",
    "WorkflowDisruptPlan", "WorkflowDisruptResult", "WorkflowStep",
    "Effect", "LEVELS", "CampaignPhase", "DisruptSignals",
    "ReorderRecord", "DependencyBreakRecord", "ResourceContentionRecord",
    "ContextPoisonRecord", "ContextPoisonRequest",
    "grade", "reason_text", "derive_disrupt", "cap_partial",
    "build_disrupt_plan", "apply_context_poison",
    "parse_context_poison_params", "render_disrupt_command", "CurlRenderer",
    "DEFERRED", "DEFERRED_REASON", "deferred_scope",
    "rehearse", "RehearsalReport", "RehearsalStepResult",
]
