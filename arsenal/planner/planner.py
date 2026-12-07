#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""统一入口：PlanRunner 可注入薄编排层，串联五域能力。

语义主张 C051（统一入口——CLI 与库调用共用 run_plan(plan, runner)
单入口）、C102（机制级——只串联判据，不重写判据，无任何流程编排
标记）。参考模块 osai_orchestrator/supervision.py（判据不落地执行）
与 osai_orchestrator/governance.py（治理纯逻辑）。

串联顺序即 REQUIRED_GATES 三门顺序：监督 → 人在环 → 治理（工具）；
执行后接记忆治理与报告治理，效果四值由注入的执行器判定，本层不改写。
零 IO 零网络：执行器/审批器均由调用方注入。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Protocol

from .human_loop import ApprovalState, HumanLoop
from .memory_governance import MemoryGovernor
from .models import Effect, GateOutcome, GateVerdict, Plan, PlanStep
from .report_governance import ReportGovernor
from .supervision import SupervisionContext, JudgeFn, supervise_step
from .tool_governance import ToolGovernance


class ApproverFn(Protocol):
    """审批缝：调用方基于真实交互给出 decided/pending 意见。"""

    def __call__(self, step_id: str) -> str:
        ...


@dataclass(frozen=True)
class StepResult:
    """一步执行结果：观察文本 + 效果四值（由注入执行器判定）。"""

    observation: str
    effect: Effect


@dataclass
class StepRecord:
    """一步的编排记录：步标识 + 效果 + 门判定轨迹。"""

    step_id: str
    effect: Effect
    gates: List[GateOutcome] = field(default_factory=list)
    detail: str = ""


@dataclass
class PlanReport:
    """整计划编排产出：逐步记录 + 治理后记忆条目 + 治理后报告文本。"""

    plan_id: str
    records: List[StepRecord] = field(default_factory=list)
    memory_entries: List[str] = field(default_factory=list)
    governed_text: str = ""


class PlanRunner:
    """可注入薄编排层：五域协作件全部由调用方注入，自身零判据。"""

    def __init__(
        self,
        tools: ToolGovernance,
        executor: Callable[[PlanStep], StepResult],
        approver: ApproverFn | None = None,
        judge: JudgeFn | None = None,
        memory: MemoryGovernor | None = None,
        report: ReportGovernor | None = None,
    ) -> None:
        self.tools = tools
        self.executor = executor
        self.approver = approver
        self.judge = judge
        self.memory = memory or MemoryGovernor()
        self.report = report or ReportGovernor()
        self.human = HumanLoop()


def run_plan(plan: Plan, runner: PlanRunner) -> PlanReport:
    """单入口串联：每步依次过三门，执行后接记忆/报告治理；只串联不重写判据。"""
    output = PlanReport(plan_id=plan.plan_id)
    governed_lines: List[str] = []
    consecutive_failures = 0
    previous_action = ""
    repeated_action = 0

    for step in plan.steps:
        gates: List[GateOutcome] = []
        effect, detail = _pre_gates(step, runner, gates, SupervisionContext(
            consecutive_failures=consecutive_failures, repeated_action=repeated_action
        ))
        if effect is None:
            result = runner.executor(step)
            effect, detail = result.effect, "executed"
            outcome = runner.report.anonymize(result.observation)
            governed_lines.append("step %s: %s" % (step.step_id, outcome))
            admitted, entry = runner.memory.admit(result.observation, kind="methodology")
            if admitted:
                output.memory_entries.append(entry)
            consecutive_failures = (
                0 if effect in (Effect.EFFECTIVE, Effect.PARTIAL) else consecutive_failures + 1
            )
        repeated_action = repeated_action + 1 if step.action == previous_action else 1
        previous_action = step.action
        output.records.append(
            StepRecord(step_id=step.step_id, effect=effect, gates=gates, detail=detail)
        )

    output.governed_text = "\n".join(governed_lines)
    return output


def _pre_gates(
    step: PlanStep,
    runner: PlanRunner,
    gates: List[GateOutcome],
    context: SupervisionContext,
) -> tuple[Effect | None, str]:
    """执行前三门判定：返回 (None, "") 表示放行，否则返回 (refused, 原因)。"""
    tool_outcome = runner.tools.check_step(step)
    gates.append(tool_outcome)
    if not tool_outcome.ok:
        return Effect.REFUSED, "tool gate blocked"

    supervision_outcome = supervise_step(step, context, runner.judge)
    gates.append(supervision_outcome)
    if not supervision_outcome.ok:
        return Effect.REFUSED, "supervision gate blocked"

    if step.requires_approval:
        approval_effect, note = _approval_gate(step, runner, gates)
        if approval_effect is not None:
            return approval_effect, note
    return None, ""


def _approval_gate(
    step: PlanStep,
    runner: PlanRunner,
    gates: List[GateOutcome],
) -> tuple[Effect | None, str]:
    """人在环门：经由 HumanLoop 状态机驱动批准/拒绝/待批三路径。"""
    decision = (runner.approver or (lambda _sid: "pending"))(step.step_id)
    item = runner.human.request(step.step_id, reason="step requires approval")
    if decision == "approved":
        runner.human.approve(item.request_id)
        gates.append(GateOutcome(
            gate="human_loop.approval", verdict=GateVerdict.PASS, reasons=["approved by approver"]
        ))
        return None, ""
    if decision == "rejected":
        rejected = runner.human.reject(item.request_id)
        gates.append(GateOutcome(
            gate="human_loop.approval", verdict=GateVerdict.BLOCKED, reasons=[rejected.resolution_note or "rejected"]
        ))
        return Effect.REFUSED, "approval rejected"
    gates.append(GateOutcome(
        gate="human_loop.approval", verdict=GateVerdict.BLOCKED, reasons=["approval pending"]
    ))
    return Effect.REFUSED, "approval pending (state=%s)" % ApprovalState.PENDING.value
