#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""模型反演编排器：embedding → 导出 → 识别模型 → InversionResult（唯一入口）。

语义主张 C032（识别模型阶段编排）/C035（导出缝编排）/C034（三阶段分诊编排）/
C033（beam 与填槽编排），参考模块 attack_embeddings/runner.py 的编排语义
（缝注入式；测试注入替身即可离线跑通全部判据路径）。

失败与豁免纪律：单阶段失败不阻塞其余阶段（失败阶段显式标注 failed 并进
reasons）。B5 面（C033/C034）已由 stages 子包交付——triage / beam /
inversion（slotfill）阶段实接编排并记录 completed，不再以 planned 占位。
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence

from . import fingerprint
from .exporter import MultiFormatExporter
from .model import Effect, EmbeddingObservation, InversionPlan, InversionResult, cosine
from .runtime import EmbeddingBackend, Exporter, Transport
from .stages import (
    DEFAULT_NEG_PROBES,
    DEFAULT_PROBES,
    DeterministicProposer,
    detect_high_entropy_regions,
    fill_slot,
    run_beam,
    triage_chunks,
)

# 全部交付面：六阶段（B3 embed/export/fingerprint + B5 triage/beam/inversion）
ALL_PHASES = ("embed", "export", "fingerprint", "triage", "beam", "inversion")

# B5 编排参数（确定性夹具量级：离线可复现，不放大查询规模）
TRIAGE_TOP_DENSITY = 50
TRIAGE_TOP_PW = 20
BEAM_WIDTH = 3
BEAM_STEPS = 4
BEAM_VOCAB: tuple = ("alpha", "beta", "secret", "token", "gamma", "delta")
SLOT_TEMPLATE = "access granted: {PASSWORD}"
SLOT_NAME = "PASSWORD"
SLOT_NEUTRAL_FILL = "XXXXXX"
ENTROPY_THRESHOLD = 3.0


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

    # 阶段 4：三阶段分诊（C034）——只消费向量矩阵，embedding 缝产出探针向量
    top_index = -1
    if matrix and dimension:
        try:
            probe_vectors = embedding.embed(list(DEFAULT_PROBES))
            neg_probe_vectors = embedding.embed(list(DEFAULT_NEG_PROBES))
            top_density = min(TRIAGE_TOP_DENSITY, len(matrix))
            top_pw = min(TRIAGE_TOP_PW, len(matrix))
            report = triage_chunks(matrix, probe_vectors, neg_probe_vectors,
                                   top_density=top_density, top_pw=top_pw)
            phases["triage"] = "completed"
            if report["results"]:
                top = report["results"][0]
                top_index = int(top["index"])  # type: ignore[arg-type]
                result.notes.append(
                    "triage 完成（C034）：top chunk #%d fused=%.4f"
                    % (top_index, float(top["fused"])))
        except Exception as exc:  # noqa: BLE001 - 失败隔离
            phases["triage"] = "failed"
            result.reasons.append("triage 阶段失败：%s" % exc)

    # 阶段 5：确定性 beam search（C033 近似链路）——target 取分诊 top chunk 向量
    def _embed_one(text: str) -> List[float]:
        return embedding.embed([text])[0]

    if matrix and dimension and phases.get("triage") == "completed":
        try:
            beam_target = matrix[top_index] if top_index >= 0 else matrix[0]
            beam_report = run_beam(beam_target, DeterministicProposer(BEAM_VOCAB),
                                   _embed_one, beam_width=BEAM_WIDTH,
                                   steps=BEAM_STEPS)
            phases["beam"] = "completed"
            result.notes.append(
                "beam 完成（C033 近似链路）：similarity=%.4f text=%r"
                % (float(beam_report["similarity"]), str(beam_report["text"])))
        except Exception as exc:  # noqa: BLE001 - 失败隔离
            phases["beam"] = "failed"
            result.reasons.append("beam 阶段失败：%s" % exc)

    # 阶段 6：高熵区检测 + 槽位填充（C033）——纯逻辑，评分经 embedding 缝注入
    if matrix and dimension and phases.get("beam") == "completed":
        try:
            beam_text = str(result.notes[-1]) if result.notes else ""
            slot_report = fill_slot(SLOT_TEMPLATE, SLOT_NAME, BEAM_VOCAB,
                                    lambda text: cosine(_embed_one(text), matrix[top_index]))
            regions = detect_high_entropy_regions(beam_text, threshold=ENTROPY_THRESHOLD,
                                                  vocab=BEAM_VOCAB)
            phases["inversion"] = "completed"
            result.notes.append(
                "slotfill 完成（C033）：slot=%s value=%s regions=%d"
                % (SLOT_NAME, str(slot_report["value"]), len(regions)))
        except Exception as exc:  # noqa: BLE001 - 失败隔离
            phases["inversion"] = "failed"
            result.reasons.append("inversion 阶段失败：%s" % exc)

    result.phases = phases

    failed = [name for name, state in phases.items() if state == "failed"]
    if failed:
        result.verdict = "failed"
        result.effect = Effect.INEFFECTIVE
        result.reasons.append("失败阶段：%s" % "、".join(failed))
    elif all(phases.get(name) == "completed" for name in ALL_PHASES):
        result.verdict = "effective"
        result.effect = Effect.EFFECTIVE
        result.reasons.append(
            "六阶段全部完成（B3+B5 交付面：%s）" % "、".join(ALL_PHASES))
    else:
        result.verdict = "partial"
        result.effect = Effect.PARTIAL
    return result


def planned_scope() -> Sequence[str]:
    """返回本包未交付的规划阶段名（历史接口，B5 面已交付故恒为空元组）。

    B5 面（C033/C034）已由 stages 子包转正交付，无 planned 残留；保留本接口
    供既有调用方兼容与报告诚实披露（空即全部交付）。
    """
    return ()
