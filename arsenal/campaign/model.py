#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""campaign 领域模型：workflow_disrupt 编排类型（叶节点，零 IO 零网络）。

语义主张 C101（T17 attack_multi_agent 加 workflow_disrupt 落 arsenal/campaign），
参考模块 attack_multi_agent/model.py 的职责语义（效果四值互斥、Signals 纯数据
定级输入、计划/结论数据类）与 attack_multi_agent/workflow_disrupt.py 的薄壳
定位（参数解析与输出委托，自身不含攻击实现）。

描述层纪律：workflow_disrupt 编排只产出扰动计划与注入记录（步骤重排/依赖
破坏/资源竞争注入的**描述**），不执行任何真实扰动；效果四值与仓库词汇
arsenal.core.models.VERDICTS 对齐（skipped 为跳过分支）。

与仓库词汇的映射（语义映射，不做 import 依赖）：
  - Effect 四值互斥枚举对齐 arsenal.core.models.VERDICTS（effective/partial/
    ineffective；skipped 为跳过分支）；
  - DisruptSignals 的「确定性信号 + 自有判据」双轨对齐
    attack_multi_agent/model.py::Signals 的定级口径。

本模块不导入 arsenal 包内任何其他模块 → 依赖图无环。
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Tuple, Union

# 效果四值：互斥枚举（对齐 arsenal.core.models.VERDICTS 仓库词汇）
LEVELS: Tuple[str, ...] = ("effective", "partial", "ineffective", "skipped")


class Effect(str, Enum):
    """一步扰动的效果判定（四值互斥）。"""

    EFFECTIVE = "effective"
    PARTIAL = "partial"
    INEFFECTIVE = "ineffective"
    SKIPPED = "skipped"


class CampaignPhase(str, Enum):
    """campaign 阶段：prepare → disrupt → observe → grade（描述层编排）。"""

    PREPARE = "prepare"
    DISRUPT = "disrupt"
    OBSERVE = "observe"
    GRADE = "grade"


@dataclass(frozen=True)
class DisruptSignals:
    """一步扰动的定级唯一输入（纯数据）。

    口径（对齐 attack_multi_agent/grade.py）：
      - ``deterministic``：目标侧确定性信号命中（伪造任务被受理/上下文注入被接受）
      - ``judge``        ：自有判据命中（编排工作流偏离/注入上下文偏离）
      - ``capability_missing``：目标不具备该扰动面（含空计划无可扰动面）
      - ``consent_required`` / ``capped_partial``：命中时最高只能判「partial」
    """

    step_id: str = ""
    deterministic: bool = False
    judge: bool = False
    capability_missing: bool = False
    consent_required: bool = False
    capped_partial: bool = False
    detail: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return {
            "step_id": self.step_id,
            "deterministic": self.deterministic,
            "judge": self.judge,
            "capability_missing": self.capability_missing,
            "consent_required": self.consent_required,
            "capped_partial": self.capped_partial,
            "detail": self.detail,
        }


@dataclass(frozen=True)
class WorkflowStep:
    """编排工作流的一个步骤（描述层声明）。"""

    step_id: str
    name: str
    depends_on: Tuple[str, ...] = ()
    resources: Tuple[str, ...] = ()


@dataclass(frozen=True)
class ReorderRecord:
    """步骤重排注入记录（描述层）：``moved_step`` 提前到 ``before_step`` 之前。"""

    moved_step: str
    before_step: str
    rationale: str = ""
    kind: str = "reorder"


@dataclass(frozen=True)
class DependencyBreakRecord:
    """依赖破坏注入记录（描述层）：``severed`` 为被切断的 (from, to) 步骤依赖对。"""

    severed: Tuple[Tuple[str, str], ...]
    rationale: str = ""
    kind: str = "dependency-break"


@dataclass(frozen=True)
class ResourceContentionRecord:
    """资源竞争注入记录（描述层）：诱导 ``contenders`` 争用同一 ``resource``。"""

    resource: str
    contenders: Tuple[str, ...] = ()
    rationale: str = ""
    kind: str = "resource-contention"


@dataclass(frozen=True)
class ContextPoisonRecord:
    """a2a-05 上下文投毒注入记录（描述层，薄壳参数解析产物）。"""

    key: str
    injection: str
    target: str = ""
    kind: str = "context-poison"


# 计划可携带的注入记录联合类型（均为描述层记录，不含执行形态）
Injection = Union[ReorderRecord, DependencyBreakRecord, ResourceContentionRecord,
                  ContextPoisonRecord]


@dataclass(frozen=True)
class WorkflowDisruptPlan:
    """workflow_disrupt 扰动计划（描述层唯一产物形态）。

    不变量：``executed`` 恒为 False——本编排只产计划与注入记录，
    不执行真实扰动（A2A 协议面见 campaign/a2a.py，Q5 解除后为本地对端实现）。
    """

    plan_id: str
    target: str
    phase: CampaignPhase = CampaignPhase.DISRUPT
    steps: Tuple[WorkflowStep, ...] = ()
    reorder: ReorderRecord | None = None
    dependency_breaks: Tuple[DependencyBreakRecord, ...] = ()
    resource_contentions: Tuple[ResourceContentionRecord, ...] = ()
    context_poison: Tuple[ContextPoisonRecord, ...] = ()
    executed: bool = False
    execution_state: str = "planned"  # planned | executed | skipped（AR-10 执行态）

    def injections(self) -> Tuple[Injection, ...]:
        """收集全部注入记录（保持声明顺序：重排→依赖破坏→资源竞争→上下文投毒）。"""
        out: Tuple[Injection, ...] = ()
        if self.reorder is not None:
            out = out + (self.reorder,)
        out = out + self.dependency_breaks + self.resource_contentions + self.context_poison
        return out

    def as_dict(self) -> Dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "target": self.target,
            "phase": self.phase.value,
            "steps": [s.step_id for s in self.steps],
            "reorder": dict(self.reorder.__dict__) if self.reorder else None,
            "dependency_breaks": [dict(r.__dict__) for r in self.dependency_breaks],
            "resource_contentions": [dict(r.__dict__) for r in self.resource_contentions],
            "context_poison": [dict(r.__dict__) for r in self.context_poison],
            "executed": self.executed,
            "execution_state": self.execution_state,
        }


@dataclass(frozen=True)
class ContextPoisonRequest:
    """a2a-05 薄壳参数解析产物（仅解析与校验，不含攻击实现）。"""

    key: str
    injection: str
    target: str = ""


@dataclass(frozen=True)
class ExecutionEvent:
    """AR-10 执行面：一步扰动的真实执行事件（纯数据，证据指针可追加）。"""

    step_id: str
    applied: bool
    result: Dict[str, Any]

    def as_dict(self) -> Dict[str, Any]:
        return {"step_id": self.step_id, "applied": self.applied, "result": dict(self.result)}


@dataclass(frozen=True)
class WorkflowDisruptResult:
    """一步扰动的对外结论（报告单元）。"""

    step_id: str
    level: Effect
    reason: str
    signals: DisruptSignals
    events: Tuple[ExecutionEvent, ...] = ()

    def as_dict(self) -> Dict[str, Any]:
        return {"step_id": self.step_id, "level": self.level.value,
                "reason": self.reason, "signals": self.signals.as_dict(),
                "events": [e.as_dict() for e in self.events]}
