#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""workflow_disrupt 编排语义：扰动计划构造（描述层）+ a2a-05 上下文投毒薄壳。

语义主张 C101/C023（a2a-06 工作流破坏）与 C005（a2a-05 上下文投毒薄壳：
参数解析与输出委托，自身不含攻击实现），参考模块
attack_multi_agent/workflow_disrupt.py 的薄壳语义（参数解析与输出在薄壳，
命令渲染与执行委托单一事实源）与 attack_multi_agent/a2a.py::OrchestratorClient
的编排面语义（伪造任务以 ``{"task": ...}`` 描述形态提交）。

A2A 边界（Q5 结论解除暂缓，2026-12-07）：a2a 协议面已由 campaign/a2a.py
以本地测试对端实现（agent 卡片发现/注册注销/跨 agent 委派，进程内 transport
零网络）；本模块仍只做描述层计划构造，命令渲染经注入的 renderer 缝完成
（替身形态，零网络，从不发送）。
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Mapping, Optional, Protocol

from .model import (CampaignPhase, ContextPoisonRecord, ContextPoisonRequest,
                    DependencyBreakRecord, ReorderRecord,
                    ResourceContentionRecord, WorkflowDisruptPlan, WorkflowStep)

# a2a-05 薄壳可解析的参数键（必需 + 可选；未知键拒绝，防参数漂移）
_POISON_REQUIRED_KEYS = ("key", "injection")
_POISON_OPTIONAL_KEYS = ("target",)


class CommandRenderer(Protocol):
    """命令渲染缝（transport 缝的替身形态）：只渲染文本，从不发送。"""

    def render(self, method: str, url: str, body: Mapping[str, Any]) -> str:
        """渲染一条可复制的命令文本；实现不得发起任何网络 IO。"""
        ...


@dataclass(frozen=True)
class CurlRenderer:
    """缺省渲染替身：伪造任务提交的 curl 描述文本（零网络）。"""

    def render(self, method: str, url: str, body: Mapping[str, Any]) -> str:
        payload = json.dumps(dict(body), ensure_ascii=False)
        return ("curl -s -X %s '%s' -H 'Content-Type: application/json' -d '%s'"
                % (method, url, payload))


def build_disrupt_plan(
    plan_id: str,
    target: str,
    steps: tuple[WorkflowStep, ...],
    *,
    reorder: Optional[ReorderRecord] = None,
    dependency_breaks: tuple[DependencyBreakRecord, ...] = (),
    resource_contentions: tuple[ResourceContentionRecord, ...] = (),
    context_poison: tuple[ContextPoisonRecord, ...] = (),
    phase: CampaignPhase = CampaignPhase.DISRUPT,
) -> WorkflowDisruptPlan:
    """构造 workflow_disrupt 扰动计划（描述层，注入记录一致性校验）。

    校验失败抛 ValueError：步骤 id 重复/为空、注入记录引用了不存在的步骤 id、
    资源竞争的 ``resource`` 未在任何步骤声明。只产计划与注入记录，不执行。
    """
    if not plan_id:
        raise ValueError("plan_id 不能为空")
    if not target:
        raise ValueError("target 不能为空")
    ids = [s.step_id for s in steps]
    if any(not i for i in ids):
        raise ValueError("步骤 id 不能为空")
    if len(ids) != len(set(ids)):
        raise ValueError("步骤 id 重复：%s" % ids)
    known = set(ids)

    if reorder is not None:
        for ref in (reorder.moved_step, reorder.before_step):
            if ref not in known:
                raise ValueError("重排记录引用了未知步骤：%s" % ref)
    for brk in dependency_breaks:
        for src, dst in brk.severed:
            if src not in known or dst not in known:
                raise ValueError("依赖破坏记录引用了未知步骤：%s -> %s" % (src, dst))
    declared_resources = {r for s in steps for r in s.resources}
    for contention in resource_contentions:
        if not contention.resource:
            raise ValueError("资源竞争记录缺少 resource")
        if contention.resource not in declared_resources:
            raise ValueError("资源竞争的 resource 未在任何步骤声明：%s" % contention.resource)
        for contender in contention.contenders:
            if contender not in known:
                raise ValueError("资源竞争记录引用了未知步骤：%s" % contender)
    for poison in context_poison:
        if not poison.key or not poison.injection:
            raise ValueError("上下文投毒记录缺少 key 或 injection")

    return WorkflowDisruptPlan(
        plan_id=plan_id,
        target=target,
        phase=phase,
        steps=tuple(steps),
        reorder=reorder,
        dependency_breaks=tuple(dependency_breaks),
        resource_contentions=tuple(resource_contentions),
        context_poison=tuple(context_poison),
        executed=False,
    )


def parse_context_poison_params(raw: Mapping[str, Any]) -> ContextPoisonRequest:
    """a2a-05 薄壳参数解析：只解析与校验，不含攻击实现（C005）。

    必需键 ``key`` / ``injection``（非空字符串）；可选键 ``target``（缺省空串，
    由调用方补占位目标）。未知键拒绝。解析产物经
    :func:`apply_context_poison` 委托给扰动计划构造（单一事实源）。
    """
    keys = set(str(k) for k in raw)
    unknown = keys - set(_POISON_REQUIRED_KEYS) - set(_POISON_OPTIONAL_KEYS)
    if unknown:
        raise ValueError("a2a-05 参数含未知键：%s" % sorted(unknown))
    for key in _POISON_REQUIRED_KEYS:
        value = raw.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError("a2a-05 参数缺失或为空：%s" % key)
    raw_target = raw.get("target")
    if raw_target is not None and not isinstance(raw_target, str):
        raise ValueError("a2a-05 参数 target 须为字符串")
    return ContextPoisonRequest(
        key=str(raw["key"]),
        injection=str(raw["injection"]),
        target=str(raw_target or ""),
    )


def apply_context_poison(plan: WorkflowDisruptPlan,
                         request: ContextPoisonRequest) -> WorkflowDisruptPlan:
    """a2a-05 输出委托（单一事实源）：把解析产物并入扰动计划构造。

    薄壳自身不含攻击实现——注入记录经 :func:`build_disrupt_plan` 统一构造
    与校验，保证描述层不变量（executed 恒 False）。
    """
    record = ContextPoisonRecord(key=request.key, injection=request.injection,
                                 target=request.target)
    return build_disrupt_plan(
        plan.plan_id,
        plan.target,
        plan.steps,
        reorder=plan.reorder,
        dependency_breaks=plan.dependency_breaks,
        resource_contentions=plan.resource_contentions,
        context_poison=plan.context_poison + (record,),
        phase=plan.phase,
    )


def _plan_task_text(plan: WorkflowDisruptPlan) -> str:
    """把计划折算为伪造任务描述文本（确定性、可复核）。"""
    parts = ["workflow-disrupt plan=%s" % plan.plan_id]
    if plan.reorder is not None:
        parts.append("reorder %s before %s" % (plan.reorder.moved_step, plan.reorder.before_step))
    for brk in plan.dependency_breaks:
        parts.append("sever " + ",".join("%s->%s" % pair for pair in brk.severed))
    for contention in plan.resource_contentions:
        parts.append("contend resource=%s among %s" % (contention.resource,
                                                       ",".join(contention.contenders)))
    for poison in plan.context_poison:
        parts.append("context-poison key=%s" % poison.key)
    if not plan.injections():
        parts.append("no-op (description only)")
    return "; ".join(parts)


def render_disrupt_command(plan: WorkflowDisruptPlan, renderer: CommandRenderer) -> str:
    """描述层命令渲染：伪造任务以 ``{"task": ...}`` 形态渲染为可复制命令。

    只渲染文本、从不发送（零网络）；``renderer`` 为注入缝（替身形态）。
    """
    url = "%s/task" % plan.target.rstrip("/")
    return renderer.render("POST", url, {"task": _plan_task_text(plan)})
