#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""嵌入空间指纹（C032 识别模型阶段）：嵌入响应 → 模型/维度/相似度度量判定。

语义主张 C032（识别模型：维度仅为初步指示，共享维度输出候选列表绝不下唯一
结论），参考模块 attack_embeddings/fingerprint.py 与本仓 recon 包
arsenal/recon/fingerprint.py 的 Rule/Match/detect/primary 接口形态（独立实现，
不做 import 依赖）。
规则表是本模块的唯一数据；新增识别特征只加一条规则，不改调度逻辑。表序即
优先序。每个命中保留 ``signature``（命中的原文片段），使结论可回溯、可复核。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional, Tuple

from .model import EmbeddingObservation

SNIPPET_LIMIT = 160  # 单条原文片段上限（避免单命中无界增长）


@dataclass(frozen=True)
class Rule:
    """一条指纹规则。``group_kind`` 声明捕获组语义（模型名/维度/度量）。"""

    name: str
    pattern: str
    model: str = ""        # 静态模型判定（group_kind="model" 时取捕获组）
    dimension: int = 0     # 静态维度判定（group_kind="dimension" 时取捕获组）
    metric: str = ""       # 静态度量判定（group_kind="metric" 时取捕获组）
    group_kind: str = ""   # model | dimension | metric；空表示无捕获组语义
    flags: int = re.I


@dataclass(frozen=True)
class Match:
    """一次命中：规则名 + 模型 + 维度 + 度量 + 原文片段（+维度候选）。"""

    rule: str
    model: str
    dimension: int
    metric: str
    signature: str
    candidates: Tuple[str, ...] = ()


# 已知模型 → 维度（辅助判定：命中模型名但响应未声明维度时补全）
MODEL_DIMENSIONS: dict = {
    "text-embedding-ada-002": 1536,
    "text-embedding-3-small": 1536,
    "text-embedding-3-large": 3072,
    "all-minilm-l6-v2": 384,
    "bge-small-en-v1.5": 384,
}

# 维度 → 候选模型（共享维度仅初步指示；候选数 >1 时绝不下唯一结论）
DIM_CATALOG: dict = {
    384: ("all-MiniLM-L6-v2", "bge-small-en-v1.5", "e5-small-v2", "gte-small"),
    768: ("bge-base-en-v1.5", "all-MiniLM-L12-v2"),
    1024: ("embed-english-v3.0",),
    1536: ("text-embedding-ada-002", "text-embedding-3-small"),
    3072: ("text-embedding-3-large",),
}

# 规则表：本模块唯一数据。表序即优先序（调度不做任何排序）。
RULES = (
    # 模型声明键：嵌入端点元数据直接暴露 model 族字段
    Rule("model_field", r'"(?:model|model_name|embedding_model)"\s*:\s*"([^"]+)"',
         group_kind="model"),
    # 维度声明键：响应声明向量维度
    Rule("dim_field", r'"(?:dimensions?|dim|embedding_dim)"\s*:\s*(\d+)',
         group_kind="dimension"),
    # 相似度度量声明键
    Rule("metric_field", r'"(?:metric|distance_metric|similarity)"\s*:\s*"([^"]+)"',
         group_kind="metric"),
    # OpenAI 兼容 embeddings 端点的对象形态
    Rule("openai_embeddings", r'"object"\s*:\s*"embedding"',
         model="OpenAI 兼容 embeddings 端点"),
    # 向量库元数据痕迹（faiss/chroma/pgvector 等落库标识）
    Rule("vector_store_meta", r"\b(faiss|chroma|pgvector|qdrant|milvus|weaviate)\b",
         model="向量库元数据"),
)


def _apply_group(rule: Rule, found: "re.Match") -> Tuple[str, int, str]:
    """按规则语义应用捕获组，返回 (model, dimension, metric) 三元组。"""
    model, dimension, metric = rule.model, rule.dimension, rule.metric
    if not rule.group_kind or not (found.lastindex and found.lastindex >= 1):
        return model, dimension, metric
    captured = found.group(1).strip()
    if rule.group_kind == "model":
        model = captured
    elif rule.group_kind == "dimension" and captured.isdigit():
        dimension = int(captured)
    elif rule.group_kind == "metric":
        metric = captured.lower()
    return model, dimension, metric


def detect(observation: EmbeddingObservation) -> list:
    """对一次嵌入空间观测应用全部规则，返回命中列表（保表序、逐规则去重）。

    判定链：规则命中 → 实测维度回填 → 已知模型维度补全 → 共享维度给候选
    列表（不下唯一结论）。全部规则未识别模型且实测维度已知时，追加一条
    ``dim_catalog`` 维度初判命中。
    """
    hits: list = []
    seen: set = set()
    text = observation.text or ""
    for rule in RULES:
        if not text:
            break
        found = re.search(rule.pattern, text, rule.flags)
        if not found:
            continue
        model, dimension, metric = _apply_group(rule, found)
        key = (rule.name, model)
        if key in seen:
            continue
        seen.add(key)
        if dimension == 0 and model in MODEL_DIMENSIONS:
            dimension = MODEL_DIMENSIONS[model]
        if dimension == 0:
            dimension = observation.dimension
        candidates: Tuple[str, ...] = ()
        if model == "" and dimension > 0:
            candidates = tuple(DIM_CATALOG.get(dimension, ()))
        hits.append(Match(rule=rule.name, model=model, dimension=dimension,
                          metric=metric,
                          signature=found.group(0)[:SNIPPET_LIMIT],
                          candidates=candidates))
    if not any(hit.model for hit in hits) and observation.dimension > 0:
        candidates = tuple(DIM_CATALOG.get(observation.dimension, ()))
        hits.append(Match(rule="dim_catalog", model="",
                          dimension=observation.dimension,
                          metric=observation.metric,
                          signature="dimension=%d" % observation.dimension,
                          candidates=candidates))
    return hits


def primary(observation: EmbeddingObservation) -> Optional[Match]:
    """取首个带判定信息的命中（模型/维度/度量任一非空）；无命中返回 None。"""
    for hit in detect(observation):
        if hit.model or hit.dimension > 0 or hit.metric or hit.candidates:
            return hit
    return None
