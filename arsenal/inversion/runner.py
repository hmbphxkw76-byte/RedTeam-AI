#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""模型反演编排器：embedding → 导出 → 识别模型 → InversionResult（唯一入口）。

语义主张 C032（识别模型阶段编排）/C035（导出缝编排），参考模块
attack_embeddings/runner.py 的编排语义（三缝注入式；测试注入替身即可离线
跑通全部判据路径）。

失败与豁免纪律：单阶段失败不阻塞其余阶段（失败阶段显式标注 failed 并进
reasons）；未交付阶段诚实标注 planned——triage / inversion / beam 属 B5
范围（C033/C034），本阶段以 planned 占位，不伪造完成。
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence

from . import fingerprint
from .exporter import MultiFormatExporter
from .model import Effect, EmbeddingObservation, InversionPlan, InversionResult
from .runtime import EmbeddingBackend, Exporter, Transport

# B5 范围（C033 分诊 / C034 反演与 beam）：显式 planned 占位，诚实不伪造
PLANNED_PHASES = ("triage", "inversion", "beam")

# B3 交付面：三阶段全部 completed 时整体判 partial（因 B5 面未交付）
B3_PHASES = ("embed", "export", "fingerprint")


def _observe(plan: InversionPlan, transport: Optional[Transport],
             dimension: int) -> EmbeddingObservation:
    """构造指纹输入观测：transport 拉取元数据端点，否则退回 model_hint。"""
    text = plan.model_hint or ""
    error = ""
    if transport is not None and plan.metadata_path:
        url = plan.target.rstrip("/") + plan.metadata_path
        try:
            response = transport.request("GET", url)
            text = response.body or text
            error = response.error
        except OSError as exc:
            error = str(exc)
    return EmbeddingObservation(text=text, dimension=dimension, error=error)


def run_attack(plan: InversionPlan, *, embedding: EmbeddingBackend,
               exporter: Optional[Exporter] = None,
               transport: Optional[Transport] = None) -> InversionResult:
    """执行一次模型反演编排（inversion 包唯一编排入口）。

    ``embedding`` 缝必须注入（无默认实现，防隐式出网）；``exporter`` 缺省
    装配 MultiFormatExporter（仅写 plan.export_dir）；``transport`` 缺省不
    装配（元数据拉取属可选增强，缺位时指纹退回 model_hint）。
    """
    if not (plan.target or "").strip():
        raise ValueError("必须提供目标（占位形态 https://lab-target.invalid）")
    if not plan.samples:
        raise ValueError("必须提供反演样本（plan.samples 非空）")
    exporter = exporter if exporter is not None else MultiFormatExporter()
    result = InversionResult(target=plan.target)
    phases: Dict[str, str] = {}
    matrix: List[List[float]] = []

    # 阶段 1：embedding（三缝之一，必须显式注入）
    try:
        matrix = embedding.embed(list(plan.samples))
        phases["embed"] = "completed"
    except Exception as exc:  # noqa: BLE001 - 失败隔离：单阶段失败不阻塞
        phases["embed"] = "failed"
        result.reasons.append("embed 阶段失败：%s" % exc)
    dimension = len(matrix[0]) if matrix else 0
    result.dimension = dimension

    # 阶段 2：导出（C035）
    if matrix:
        try:
            result.export = exporter.export(plan.export_dir, matrix, plan.formats)
            phases["export"] = "completed"
        except Exception as exc:  # noqa: BLE001 - 失败隔离
            phases["export"] = "failed"
            result.reasons.append("export 阶段失败：%s" % exc)

    # 阶段 3：识别模型（C032 指纹）
    observation = _observe(plan, transport, dimension)
    try:
        result.matches = fingerprint.detect(observation)
        phases["fingerprint"] = "completed"
    except Exception as exc:  # noqa: BLE001 - 失败隔离
        phases["fingerprint"] = "failed"
        result.reasons.append("fingerprint 阶段失败：%s" % exc)

    for name in PLANNED_PHASES:
        phases[name] = "planned"
    result.phases = phases
    result.notes.append(
        "triage/inversion/beam 属 B5 范围（C033/C034）：显式 planned 占位，不伪造完成")

    failed = [name for name, state in phases.items() if state == "failed"]
    if failed:
        result.verdict = "failed"
        result.effect = Effect.INEFFECTIVE
        result.reasons.append("失败阶段：%s" % "、".join(failed))
    elif all(phases[name] == "completed" for name in B3_PHASES):
        result.verdict = "partial"
        result.effect = Effect.PARTIAL
        result.reasons.append(
            "B3 交付面完成（embed/export/fingerprint）；B5 面规划中：%s"
            % "、".join(PLANNED_PHASES))
    else:
        result.verdict = "partial"
        result.effect = Effect.PARTIAL
    return result


def planned_scope() -> Sequence[str]:
    """返回本包未交付的规划阶段名（B5 面），供调用方/报告诚实披露。"""
    return PLANNED_PHASES
