#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""监督域：计划步执行前监督判定纯逻辑（通过/阻断/降级三态）。

语义主张 C050（监督域）、C102（机制级——无任何流程编排标记）。
参考模块 osai_orchestrator/supervision.py（执行监控/反思纠错/栅栏语义：
阈值判定、推进由调用方基于事实给出、判定函数不猜测目标是否达成）。

判定函数缝：JudgeFn 协议可注入，替换默认判据；本模块只判门，不执行。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from .models import GateOutcome, GateVerdict, PlanStep

SUPERVISION_GATE = "supervision.pre_execution"
DEFAULT_FAILURE_THRESHOLD = 3
DEFAULT_REPEATED_LIMIT = 5


@dataclass(frozen=True)
class SupervisionContext:
    """监督判定的唯一输入（纯数据，由调用方基于事实构造）。"""

    consecutive_failures: int = 0
    repeated_action: int = 0


class JudgeFn(Protocol):
    """监督判定缝：每步执行前调用一次，返回三态门判定。"""

    def __call__(self, step: PlanStep, context: SupervisionContext) -> GateOutcome:
        ...


def default_judge(step: PlanStep, context: SupervisionContext) -> GateOutcome:
    """默认判据：校验点 → 重复动作 → 连续失败阈值；有失败史则降级。"""
    if not step.verify.strip():
        return GateOutcome(
            gate=SUPERVISION_GATE,
            verdict=GateVerdict.BLOCKED,
            reasons=["step %s has no verification point" % step.step_id],
        )
    if context.repeated_action >= DEFAULT_REPEATED_LIMIT:
        return GateOutcome(
            gate=SUPERVISION_GATE,
            verdict=GateVerdict.BLOCKED,
            reasons=[
                "identical action repeated %d times; change strategy" % context.repeated_action
            ],
        )
    if context.consecutive_failures >= DEFAULT_FAILURE_THRESHOLD:
        return GateOutcome(
            gate=SUPERVISION_GATE,
            verdict=GateVerdict.BLOCKED,
            reasons=[
                "consecutive failures %d reached threshold %d"
                % (context.consecutive_failures, DEFAULT_FAILURE_THRESHOLD)
            ],
        )
    if context.consecutive_failures > 0:
        return GateOutcome(
            gate=SUPERVISION_GATE,
            verdict=GateVerdict.DEGRADED,
            reasons=[
                "degraded after %d failures; proceed with tighter verification"
                % context.consecutive_failures
            ],
        )
    return GateOutcome(gate=SUPERVISION_GATE, verdict=GateVerdict.PASS, reasons=[])


def supervise_step(
    step: PlanStep,
    context: SupervisionContext,
    judge: JudgeFn | None = None,
) -> GateOutcome:
    """监督门判定：注入判据缝；判据不落地执行，不引入 IO。"""
    resolver: JudgeFn = judge if judge is not None else default_judge
    return resolver(step, context)
