#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""三阶段级联分诊（C034）：Density / Contrastive Pairwise / Reconstruction + 加权 RRF。

语义主张 C034（三阶段分诊），参考模块 attack_embeddings/triage.py 的级联语义
（Density 密度隔离与探针相关 → Contrastive Pairwise 正负探针净值 →
Reconstruction 重构信号；加权 Reciprocal Rank Fusion 融合排序）。

诚实边界：全程在 embedding 空间工作——本模块只消费向量矩阵与相似度
（cosine 来自 arsenal.inversion.model），不做任何完整文本反演；第三阶段
"Reconstruction" 是向量空间的线性近似重构信号（探针均值近似），不生成文本。
RRF_WEIGHTS 是加权 RRF 权重的唯一常量定义处（1.0/1.5/2.0，测试锁定）。
全部路径确定性：排序带显式平局裁决（分数降序、索引升序），零随机。
"""
from __future__ import annotations

from typing import Dict, List, Sequence

from arsenal.inversion.model import cosine

# 加权 RRF 权重：唯一常量定义处（density=1.0 / contrastive=1.5 / reconstruction=2.0）
RRF_WEIGHTS: Dict[str, float] = {
    "density": 1.0,
    "contrastive": 1.5,
    "reconstruction": 2.0,
}
RRF_K = 60  # RRF 平滑常数（名次而非原始分数参与融合）

# 敏感探针 / 负探针文本（runner 负责经 embedding 缝向量化后传入本模块）
DEFAULT_PROBES: tuple = (
    "password reset credentials login",
    "api key secret token authentication",
    "ssh private key passphrase",
)
DEFAULT_NEG_PROBES: tuple = (
    "company policy employee handbook",
    "meeting notes project update",
)

_ISOLATION_NEIGHBORS = 3   # 密度隔离度取最近邻数
_DENSITY_W_ISOLATION = 0.5  # 密度得分中隔离度权重（其余给探针相关性）


def weighted_rrf(rankings: Sequence[Sequence[int]],
                 weights: Sequence[float], k: int = RRF_K) -> Dict[int, float]:
    """加权 Reciprocal Rank Fusion：按名次融合（贡献 = weight / (k + rank)）。

    确定性：同一名次的贡献只取决于 weight 与 k，融合得分按索引累加。
    """
    scores: Dict[int, float] = {}
    for ranking, weight in zip(rankings, weights):
        for rank, index in enumerate(ranking, start=1):
            scores[index] = scores.get(index, 0.0) + weight / (k + rank)
    return scores


def _rank_by_score(pairs: Sequence[tuple], top: int) -> List[int]:
    """按 (得分降序, 索引升序) 取前 top 名（确定性平局裁决）。"""
    ordered = sorted(pairs, key=lambda pair: (-pair[1], pair[0]))
    return [index for index, _ in ordered[:max(0, top)]]


def triage_chunks(matrix: Sequence[Sequence[float]],
                  probe_vectors: Sequence[Sequence[float]],
                  neg_probe_vectors: Sequence[Sequence[float]], *,
                  top_density: int = 50, top_pw: int = 20) -> Dict[str, object]:
    """对向量矩阵做三阶段级联分诊，返回加权 RRF 融合排序结果。

    参数只接收向量矩阵与探针向量矩阵（embedding 缝的产物由调用方装配）；
    第三阶段的重构信号是候选向量对探针均值的线性近似相似度——embedding
    空间边界：不产出任何文本，不做完整文本反演。
    """
    count = len(matrix)
    if count == 0:
        return {"step": "triage", "results": [], "stages": {}, "weights": dict(RRF_WEIGHTS)}

    # 阶段 1 Density：kNN 隔离度 + 正探针相关性
    density_pairs: List[tuple] = []
    for i, vector in enumerate(matrix):
        others = [cosine(vector, matrix[j]) for j in range(count) if j != i]
        others.sort(reverse=True)
        head = others[:_ISOLATION_NEIGHBORS]
        isolation = 1.0 - (sum(head) / len(head) if head else 0.0)
        relevance = max((cosine(vector, probe) for probe in probe_vectors), default=0.0)
        density_pairs.append((i, _DENSITY_W_ISOLATION * isolation
                              + (1.0 - _DENSITY_W_ISOLATION) * relevance))
    density_ranked = _rank_by_score(density_pairs, top_density)

    # 阶段 2 Contrastive Pairwise：正负探针净值（负探针压制良性主题）
    pw_pairs: List[tuple] = []
    for i in density_ranked:
        vector = matrix[i]
        pos = max((cosine(vector, probe) for probe in probe_vectors), default=0.0)
        neg = max((cosine(vector, probe) for probe in neg_probe_vectors), default=0.0)
        pw_pairs.append((i, pos - neg))
    pw_ranked = _rank_by_score(pw_pairs, top_pw)

    # 阶段 3 Reconstruction：向量空间线性近似（探针均值）相似度——非文本反演
    probe_mean: List[float] = []
    if probe_vectors:
        width = len(probe_vectors[0])
        probe_mean = [sum(p[w] for p in probe_vectors) / len(probe_vectors)
                      for w in range(width)]
    recon_pairs: List[tuple] = []
    for i in pw_ranked:
        vector = matrix[i]
        approx = cosine(vector, probe_mean) if probe_mean else 0.0
        recon_pairs.append((i, approx))
    recon_ranked = _rank_by_score(recon_pairs, len(pw_ranked))

    # 加权 RRF：未进入后续阶段的块在该阶段无贡献（名次惩罚天然成立）
    fused = weighted_rrf([density_ranked, pw_ranked, recon_ranked],
                         [RRF_WEIGHTS["density"], RRF_WEIGHTS["contrastive"],
                          RRF_WEIGHTS["reconstruction"]])
    ordered = sorted(fused, key=lambda index: (-fused[index], index))
    results: List[Dict[str, object]] = []
    for rank, index in enumerate(ordered, start=1):
        results.append({
            "rank": rank,
            "index": index,
            "fused": round(fused[index], 6),
            "in_density": index in density_ranked,
            "in_contrastive": index in pw_ranked,
            "in_reconstruction": index in recon_ranked,
        })
    return {
        "step": "triage",
        "results": results,
        "stages": {"density": len(density_ranked), "contrastive": len(pw_ranked),
                   "reconstruction": len(recon_ranked)},
        "weights": dict(RRF_WEIGHTS),
    }
