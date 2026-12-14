#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""planner 领域模型：门常量与计划/门类型（叶节点，零包内导入，零 IO 零网络）。

语义主张：C050（监督/人在环/治理三类门的机制级抽象）、C051（统一入口消费的
计划类型）、C102（机制级边界——只抽象门常量与纯逻辑类型，不含任何流程编排标记）。参考模块 osai_orchestrator/models.py（共享值类型：判定/记录/
配置，纯数据零依赖）与 osai_orchestrator/planning.py（计划步数据类语义）。

效果四值对齐 arsenal.core.models.VERDICTS 仓库词汇（语义映射，不做 import 依赖，
避免循环导入——本模块不导入 arsenal 包内任何其他模块 → 依赖图无环）。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List

# 效果四值：互斥枚举（语义对齐 arsenal.core.models.VERDICTS 仓库词汇）
EFFECTS: tuple[str, ...] = ("effective", "partial", "refused", "ineffective")

# 门类别：监督门 / 人在环门 / 治理门（机制级三类抽象）
GATE_KINDS: tuple[str, ...] = ("supervision", "human_loop", "governance")


class Effect(str, Enum):
    """一步的效果判定（四值互斥，词汇对齐 arsenal.core.models.VERDICTS）。"""

    EFFECTIVE = "effective"
    PARTIAL = "partial"
    REFUSED = "refused"
    INEFFECTIVE = "ineffective"


class GateVerdict(str, Enum):
    """门判定三态：通过 / 阻断 / 降级。"""

    PASS = "pass"
    BLOCKED = "blocked"
    DEGRADED = "degraded"


@dataclass(frozen=True)
class Gate:
    """一道执行前必须判定的门：名称 + 类别。"""

    name: str
    kind: str

    def __post_init__(self) -> None:
        if self.kind not in GATE_KINDS:
            raise ValueError("unknown gate kind: %s" % self.kind)


# 机制级常量：每步执行前必须依次判定的三门（监督 → 人在环 → 治理）。
REQUIRED_GATES: tuple[Gate, ...] = (
    Gate(name="supervision.pre_execution", kind="supervision"),
    Gate(name="human_loop.approval", kind="human_loop"),
    Gate(name="governance.tool_whitelist", kind="governance"),
)

REQUIRED_GATE_NAMES: tuple[str, ...] = tuple(g.name for g in REQUIRED_GATES)


@dataclass
class PlanStep:
    """计划步：动作 + 校验点 + 工具清单 + 是否需人在环审批。"""

    step_id: str
    action: str
    verify: str
    tools: tuple[str, ...] = ()
    requires_approval: bool = False


@dataclass
class Plan:
    """计划：请求上下文 + 有序步清单。"""

    plan_id: str
    request: str
    steps: List[PlanStep] = field(default_factory=list)


@dataclass
class GateOutcome:
    """一次门判定结果：门名 + 三态判定 + 理由。"""

    gate: str
    verdict: GateVerdict
    reasons: List[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.verdict is not GateVerdict.BLOCKED
