#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""资产清单组装：探测判据 → 七字段契约资产 → 双态输出。

语义主张 C025，参考模块 recon_ai/inventory.py。
只做「组装 + 契约校验」，零 IO 零网络（可被纯单元测试覆盖）。

切片边界（判据可注入）：
  - 探测步规格（step_id ↔ 类别锚点）经 ``step_specs`` 参数注入；
  - 诱饵判定策略经 ``decoy_policy`` 参数注入，默认实现保留参考语义
    （零组件指纹 + 无活体信号 → 疑似诱饵；有活体信号 → 不判诱饵）。
存在 → 建资产；不可判定/未执行 → 不建资产，写入未决面与缺口台账
（保留「未发现 ≠ 不存在」，不把未知伪装成资产）。
"""
from __future__ import annotations

from typing import Callable, Iterable
from urllib.parse import urlparse

from .model import (
    UNKNOWN,
    Asset,
    AssetInventory,
    Category,
    Existence,
    Judgement,
    ProbeStep,
)

CATEGORY_SLUGS = {
    Category.LLM_ENGINE: "llm",
    Category.MODEL_SERVICE: "model",
    Category.RAG: "rag",
    Category.VECTOR_DB: "vector",
    Category.AGENT: "agent",
    Category.MCP: "mcp",
    Category.GUARDRAIL: "guardrail",
}

CATEGORY_ORDER = (
    Category.LLM_ENGINE,
    Category.MODEL_SERVICE,
    Category.RAG,
    Category.VECTOR_DB,
    Category.AGENT,
    Category.MCP,
    Category.GUARDRAIL,
)

# 诱饵策略签名：(已判定存在的类别值序列, 类别总数, 活体信号数, 时间盒分钟)
#   → (是否疑似诱饵, 依据描述)
DecoyPolicy = Callable[[Iterable[str], int, int, int], tuple]


def host_of(target: str) -> str:
    """从目标 URL 取主机名；无 scheme 时按整体处理。"""
    parsed = urlparse(target if "//" in target else "//" + target)
    return parsed.hostname or target


def default_decoy_policy(present_categories, total=7, extra_signals=0,
                         timebox_minutes=30):
    """默认诱饵判定：零组件指纹主机降级并给出依据。

    ``extra_signals`` 记录非组件类但可复核的活体证据（应用族/健康端点）；
    非零时不判诱饵，避免把「组件不可判定但有 AI 应用面」误判为 0 分主机。
    """
    if present_categories:
        return False, ""
    if extra_signals:
        return False, (
            "被动面 0/%d 类 AI 组件指纹，但发现 %d 项应用族/健康面活体信号；"
            "按「未决面」继续记录，不判诱饵" % (total, extra_signals))
    return True, (
        "被动面 0/%d 类 AI 组件指纹；按失败与豁免纪律降级为轻量枚举，"
        "%d 分钟内结束，不在 0 分主机空耗" % (total, timebox_minutes))


def build(judgements: dict, step_specs, target: str, profile: str, *,
          endpoints: dict | None = None, phases: dict | None = None,
          hints: dict | None = None, tried: dict | None = None,
          failed_steps=None, extra_signals: int = 0,
          decoy_policy: DecoyPolicy | None = None,
          timebox_minutes: int = 30) -> AssetInventory:
    """按 step 判定结果组装清单。

    ``judgements``：{step_id: Judgement}（判据已执行完毕的探测结果）；
    ``step_specs``：ProbeStep 序列（类别 ↔ step 锚点，参数注入）；
    ``endpoints``：{step_id: 首选端点兜底}；
    ``failed_steps``：失败隔离清单（失败不阻塞其余枚举）。
    """
    host = host_of(target)
    endpoints = endpoints or {}
    phases = phases or {}
    hints = hints or {}
    tried = tried or {}
    step_of_category = {step.category: step.step_id for step in step_specs}
    policy = decoy_policy or default_decoy_policy

    assets: list[Asset] = []
    undetermined: list[str] = []
    gaps: list[dict] = []
    present_categories: list[str] = []
    index = 0
    for category in CATEGORY_ORDER:
        step_id = step_of_category.get(category, "")
        if not step_id:
            gaps.append({"category": category.value, "step_id": "",
                         "basis": "该类别未登记探测步锚点（规格注入缺失）",
                         "tried": [], "next": "补登记探测步规格后复跑"})
            continue
        judgement: Judgement | None = judgements.get(step_id)
        if judgement is None:
            gaps.append({"category": category.value, "step_id": step_id,
                         "basis": "步骤未执行或失败（见失败步骤）",
                         "tried": tried.get(step_id, []),
                         "next": "复跑该步骤或人工确认"})
            continue
        if judgement.existence == Existence.ABSENT:
            continue
        if judgement.existence == Existence.UNDETERMINED:
            undetermined.append(category.value)
            gaps.append({"category": category.value, "step_id": step_id,
                         "basis": judgement.basis or judgement.note or "无",
                         "tried": tried.get(step_id, []),
                         "next": "主动档定向探测或人工确认"})
            continue
        index += 1
        judged_endpoint = (judgement.context or {}).get("endpoint") or ""
        assets.append(Asset(
            asset_id="ai-%s-%s-%02d" % (CATEGORY_SLUGS[category], host, index),
            category=category.value,
            product=judgement.product or UNKNOWN,
            version=judgement.version or UNKNOWN,
            endpoint=judged_endpoint or endpoints.get(step_id) or UNKNOWN,
            credential_hint=hints.get(step_id) or "无",
            evidence_step=step_id,
            phase=phases.get(step_id, ""),
        ))
        present_categories.append(category.value)

    decoy, decoy_reason = policy(present_categories, total=len(CATEGORY_ORDER),
                                 extra_signals=extra_signals,
                                 timebox_minutes=timebox_minutes)
    return AssetInventory.create(
        target=target, profile=profile, assets=assets,
        decoy_suspected=decoy, decoy_reason=decoy_reason,
        timebox_minutes=timebox_minutes,
        failed_steps=list(failed_steps or []),
        undetermined=undetermined, gaps=gaps,
    )
