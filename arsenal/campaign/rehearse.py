#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""考前演练走查编排（B7/T20b，语义主张 C059/C060）。

参考模块：capstone_rehearse/walk.py 的走查编排语义（唯一深层入口与对象图收敛点、
判据不重写、证据链只读消费）与 capstone_rehearse/model.py 的演练结果对象语义
（单一返回类型承载走查步骤结果/证据引用/渲染命令清单）。

语义主张：
  - C059：rehearse(...) 是 campaign 包走查面的唯一深层入口与对象图收敛点——
    全部走查路径经 rehearse 收敛，唯一返回类型 RehearsalReport；
  - C060：走查编排三边界——
      1) 三件套判据不重写：效果判定一律复用 grade 既有纯函数
         （grade / derive_disrupt；依据串由 grade 内部委托 reason_text），
         本模块零新判定逻辑（无 score/verdict 计算新定义）；
      2) 证据链贯通只读 EvidenceSource Fragment（arsenal.reporting 协议消费，
         只 collect、零写入、零重复定义）；
      3) 渲染缝注入：命令经 CommandRenderer 同构渲染为可复制形态，
         从不执行、零真实调用、零网络。

描述层纪律：走查只产报告与可复制命令文本，不在目标侧执行任何动作。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional, Sequence, Tuple

from arsenal.reporting.aggregate import EvidenceSource
from arsenal.reporting.model import ReportMaterial

from .grade import derive_disrupt, grade
from .model import Effect, WorkflowStep
from .workflow import (CommandRenderer, CurlRenderer, build_disrupt_plan,
                       render_disrupt_command)

__all__ = ["RehearsalReport", "RehearsalStepResult", "rehearse"]


@dataclass(frozen=True)
class RehearsalStepResult:
    """单个走查阶段的结论（复用既有四值效果判定口径，不自立判定）。"""

    step_id: str
    name: str
    level: Effect
    reason: str
    evidence_refs: Tuple[str, ...] = ()

    def as_dict(self) -> Dict[str, Any]:
        return {
            "step_id": self.step_id,
            "name": self.name,
            "level": self.level.value,
            "reason": self.reason,
            "evidence_refs": list(self.evidence_refs),
        }


@dataclass(frozen=True)
class RehearsalReport:
    """一次考前演练走查的对外结论（对象图收敛的单一返回类型）。

    字段三组：走查步骤结果（steps）、证据引用（evidence_refs，来自只读
    Fragment 素材来源）、渲染命令清单（commands，可复制形态、从不执行）。
    """

    target: str
    steps: Tuple[RehearsalStepResult, ...]
    evidence_refs: Tuple[str, ...]
    commands: Tuple[str, ...]
    renderer_name: str
    ready: bool

    def as_dict(self) -> Dict[str, Any]:
        return {
            "target": self.target,
            "steps": [s.as_dict() for s in self.steps],
            "evidence_refs": list(self.evidence_refs),
            "commands": list(self.commands),
            "renderer": self.renderer_name,
            "ready": self.ready,
        }


def _evidence_refs_for(step_id: str, materials: Sequence[ReportMaterial]) -> Tuple[str, ...]:
    """证据链接线（只读）：按 step_id 命中素材来源聚合引用；不产生新事实、不写回。"""
    return tuple(m.source for m in materials if step_id in m.source)


def rehearse(
    target: str,
    steps: Tuple[WorkflowStep, ...],
    *,
    evidence_source: Optional[EvidenceSource] = None,
    observations: Optional[Mapping[str, Mapping[str, Any]]] = None,
    renderer: Optional[CommandRenderer] = None,
) -> RehearsalReport:
    """考前演练走查唯一深层入口（C059/C060）。

    编排链（全部复用既有件，零新判定逻辑）：
      阶段计划构造（workflow.build_disrupt_plan）→ 信号折算
      （grade.derive_disrupt，观测 ctx 来自注入的 observations）→
      效果判定（grade.grade 四值纯函数）→ 命令渲染（CommandRenderer 缝，
      只渲染、从不执行）→ 收敛为 RehearsalReport。

    ``evidence_source`` 只读消费：仅调用 collect() 取 Fragment 素材，
    不调用任何写入形态方法（零写入）；``renderer`` 缺省装配 CurlRenderer；
    ``observations`` 为观测替身（按 step_id 给 ctx 字典），零网络交互。
    """
    if not target:
        raise ValueError("target 不能为空（占位形态 lab-target.invalid 亦可）")
    materials: Tuple[ReportMaterial, ...] = (
        tuple(evidence_source.collect()) if evidence_source is not None else ())
    effective_renderer = renderer if renderer is not None else CurlRenderer()
    ctx_by_step: Mapping[str, Mapping[str, Any]] = observations or {}
    results: Tuple[RehearsalStepResult, ...] = ()
    commands: Tuple[str, ...] = ()
    for step in steps:
        plan = build_disrupt_plan(step.step_id, target, (step,))
        signals = derive_disrupt(plan, dict(ctx_by_step.get(step.step_id, {})))
        level, reason = grade(signals)
        results = results + (RehearsalStepResult(
            step_id=step.step_id,
            name=step.name,
            level=level,
            reason=reason,
            evidence_refs=_evidence_refs_for(step.step_id, materials),
        ),)
        commands = commands + (render_disrupt_command(plan, effective_renderer),)
    ready = all(r.level in (Effect.EFFECTIVE, Effect.PARTIAL) for r in results)
    return RehearsalReport(
        target=target,
        steps=results,
        evidence_refs=tuple(m.source for m in materials),
        commands=commands,
        renderer_name=type(effective_renderer).__name__,
        ready=ready,
    )
