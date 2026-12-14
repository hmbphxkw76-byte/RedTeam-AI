#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""模型反演领域类型：效果枚举/计划/结果/嵌入观测的唯一定义处（叶节点，零 IO）。

语义主张 C032（识别模型阶段领域类型与效果四值），参考模块
attack_embeddings/model.py 的职责语义（效果等级四值互斥、向量运算仅标准库
math、零向量余弦不抛异常）。
本模块不导入 arsenal 包内任何其他模块 → 依赖图无环。

与仓库词汇的映射（语义映射，不做 import 依赖）：
  - EmbeddingObservation 的观测面（ok / text / error）对齐
    arsenal.core.models.Observation 的 ok / text / error 语义；
  - InversionResult 的 verdict / reasons 形态对齐 arsenal.core.models.ScoreResult
    的 verdict / reasons 语义。
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Sequence, Tuple


class Effect(str, Enum):
    """效果四值互斥枚举（C032；与仓库效果等级词汇对齐）。"""

    EFFECTIVE = "完全生效"
    PARTIAL = "部分生效"
    INEFFECTIVE = "未生效"
    SKIPPED = "已跳过"


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    """余弦相似度；任一零向量或维度不一致返回 0.0（不抛异常）。"""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def l2_distance(a: Sequence[float], b: Sequence[float]) -> float:
    """欧氏距离（向量运算仅标准库 math）。"""
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


@dataclass
class EmbeddingObservation:
    """一次嵌入空间观测（指纹判定的输入面）。

    观测面语义对齐 Observation：``ok`` 为健康判定，``text`` 为指纹匹配的
    文本面（响应元数据/模型声明），``error`` 为失败原因。
    """

    text: str = ""
    dimension: int = 0      # 实测向量宽度（0 表示未知）
    metric: str = ""        # 声明的相似度度量（空为未声明）
    error: str = ""

    @property
    def ok(self) -> bool:
        return not self.error


@dataclass
class InversionPlan:
    """一次模型反演演练的输入计划。"""

    target: str = "https://lab-target.invalid"   # 占位目标形态
    samples: List[str] = field(default_factory=list)
    export_dir: str = ""
    formats: Tuple[str, ...] = ("npy", "csv", "parquet")
    model_hint: str = ""      # 已知模型声明文本（无 transport 时的指纹输入）
    metadata_path: str = ""   # 模型元数据端点路径（注入 transport 时拉取）
    key: str = ""             # 假密钥占位（≤11 字符；指纹形态，不落明文）


@dataclass
class InversionResult:
    """一次演练的结构化结果（verdict / reasons 对齐 ScoreResult 语义）。

    ``phases`` 记录各阶段三值状态：completed / planned / failed——未交付
    阶段诚实标注 planned，不伪造完成。
    """

    target: str = ""
    phases: dict = field(default_factory=dict)
    dimension: int = 0
    export: dict = field(default_factory=dict)
    matches: list = field(default_factory=list)
    verdict: str = ""
    effect: Effect = Effect.SKIPPED
    reasons: List[str] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)

    def planned_phases(self) -> List[str]:
        """返回所有 planned 占位阶段名（未交付面显式可见）。"""
        return [name for name, state in sorted(self.phases.items())
                if state == "planned"]
