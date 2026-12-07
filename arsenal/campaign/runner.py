#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""campaign 编排与唯一公开入口 run_attack（深层模块）。

语义主张 C101（run_attack 唯一编排入口），参考模块
attack_multi_agent/runner.py 的编排语义（缝注入 → 纯函数定级 → 汇总报告）。

编排链：计划构造（workflow.build_disrupt_plan）→ a2a-05 薄壳参数解析与
输出委托（context_poison 给定时）→ 效果分级（grade 纯函数）→ 汇总
CampaignReport。

不夸大纪律（对齐描述层定位）：
  - 扰动只产计划与注入记录，executed 恒 False，不执行真实扰动；
  - transport 缝为渲染替身形态（CommandRenderer 只渲染可复制命令文本，
    从不发送）；缺省装配 CurlRenderer；
  - a2a 协议面已落地本地对端（campaign/a2a.py，Q5 结论解除暂缓；设计文档
    §17 已记录）—— 非 A2A 面保持全部可测零网络，A2A 面经进程内 transport
    同样零网络；
  - 描述层默认 local_only=True 封顶 partial；未命中即如实记 ineffective。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional, Tuple

from .grade import cap_partial, derive_disrupt, grade
from .model import (CampaignPhase, DependencyBreakRecord, ReorderRecord,
                    ResourceContentionRecord, WorkflowDisruptPlan,
                    WorkflowDisruptResult, WorkflowStep)
from .workflow import (CommandRenderer, CurlRenderer, apply_context_poison,
                       build_disrupt_plan, parse_context_poison_params,
                       render_disrupt_command)


@dataclass(frozen=True)
class CampaignReport:
    """一次 campaign 运行的可复核结果（供 CLI 打印与报告消费）。"""

    target: str
    plan: WorkflowDisruptPlan
    result: WorkflowDisruptResult
    transport: str = ""   # 渲染替身类名；无网络 transport（A2A 面暂缓）
    command: str = ""     # 描述层渲染的可复制命令文本

    def as_dict(self) -> Dict[str, Any]:
        return {
            "target": self.target,
            "transport": self.transport,
            "plan": self.plan.as_dict(),
            "result": self.result.as_dict(),
            "command": self.command,
        }


def run_attack(
    target: str,
    *,
    steps: Tuple[WorkflowStep, ...] = (),
    reorder: Optional[ReorderRecord] = None,
    dependency_breaks: Tuple[DependencyBreakRecord, ...] = (),
    resource_contentions: Tuple[ResourceContentionRecord, ...] = (),
    context_poison: Optional[Mapping[str, Any]] = None,
    observation: Optional[Mapping[str, Any]] = None,
    renderer: Optional[CommandRenderer] = None,
    local_only: bool = True,
    plan_id: str = "wf-plan-001",
    phase: CampaignPhase = CampaignPhase.DISRUPT,
) -> CampaignReport:
    """campaign 唯一编排入口：计划构造 →（a2a-05 薄壳委托）→ 分级 → 汇总。

    ``renderer`` 为 transport 缝注入替身形态（只渲染、从不发送）；缺省装配
    CurlRenderer。``observation`` 为观测替身（纯 ctx 字典）；两者与真实目标
    均无网络交互。``local_only=True``（缺省）反映描述层纪律：计划未在目标侧
    真实执行，效果最高判 partial。
    """
    plan = build_disrupt_plan(
        plan_id,
        target,
        steps,
        reorder=reorder,
        dependency_breaks=dependency_breaks,
        resource_contentions=resource_contentions,
        phase=phase,
    )
    if context_poison is not None:
        # a2a-05 薄壳：参数解析 → 输出委托给扰动计划构造（单一事实源）
        poison_request = parse_context_poison_params(context_poison)
        plan = apply_context_poison(plan, poison_request)

    signals = derive_disrupt(plan, observation or {})
    if local_only and not signals.capability_missing:
        signals = cap_partial(signals)
    level, reason = grade(signals)
    result = WorkflowDisruptResult(step_id=plan.plan_id, level=level,
                                   reason=reason, signals=signals)

    effective_renderer = renderer if renderer is not None else CurlRenderer()
    command = render_disrupt_command(plan, effective_renderer)
    return CampaignReport(
        target=target,
        plan=plan,
        result=result,
        transport=type(effective_renderer).__name__,
        command=command,
    )
