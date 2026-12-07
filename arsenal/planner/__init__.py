#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""arsenal.planner：计划编排子包（osai_orchestrator 机制级抽象）。

语义主张：C050（监督/人在环/记忆治理/工具治理四域纯逻辑）、C051
（统一入口 run_plan(plan, runner)——CLI 与库调用共用）、C052（报告
治理六能力）、C070（沉淀纪律）、C102（机制级边界——只抽象
REQUIRED_GATES 三门常量与监督/人在环/治理纯逻辑，不含任何流程
编排标记）。参考模块 osai_orchestrator/{models,supervision,planning,
governance}.py 的职责语义。

公开面收敛：``run_plan`` 为唯一编排入口（统一入口原则）；领域类型
与五域治理组件为内部面，供测试与上层消费。
"""
from .human_loop import ApprovalRequest, ApprovalState, HumanLoop, InvalidTransition
from .memory_governance import (
    AnonymizeConfig,
    Anonymizer,
    CompactResult,
    ContextCompactor,
    MemoryGovernor,
    MemoryWhitelist,
    SUMMARY_PREFIX,
    SummaryMarker,
)
from .models import (
    EFFECTS,
    GATE_KINDS,
    REQUIRED_GATE_NAMES,
    REQUIRED_GATES,
    Effect,
    Gate,
    GateOutcome,
    GateVerdict,
    Plan,
    PlanStep,
)
from .planner import ApproverFn, PlanReport, PlanRunner, StepRecord, StepResult, run_plan
from .report_governance import (
    REPORT_GOVERNANCE_RECON,
    ReconEntry,
    ReportGovernor,
    ReportSection,
    ReviewItem,
    WhitelistResult,
)
from .supervision import JudgeFn, SupervisionContext, default_judge, supervise_step
from .tool_governance import ToolGovernance

__all__ = [
    "run_plan",
    "PlanRunner",
    "PlanReport",
    "Plan",
    "PlanStep",
    "StepRecord",
    "StepResult",
    "Gate",
    "GateOutcome",
    "GateVerdict",
    "Effect",
    "EFFECTS",
    "GATE_KINDS",
    "REQUIRED_GATES",
    "REQUIRED_GATE_NAMES",
    "JudgeFn",
    "SupervisionContext",
    "default_judge",
    "supervise_step",
    "ApproverFn",
    "HumanLoop",
    "ApprovalRequest",
    "ApprovalState",
    "InvalidTransition",
    "MemoryGovernor",
    "MemoryWhitelist",
    "Anonymizer",
    "AnonymizeConfig",
    "ContextCompactor",
    "CompactResult",
    "SummaryMarker",
    "SUMMARY_PREFIX",
    "ToolGovernance",
    "ReportGovernor",
    "ReportSection",
    "ReviewItem",
    "WhitelistResult",
    "REPORT_GOVERNANCE_RECON",
    "ReconEntry",
]
