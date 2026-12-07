#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""arsenal.inversion：嵌入导出与识别模型子包（B3）。

语义主张 C032（识别模型阶段）/C035（导出缝）——包定位语义参考
attack_embeddings/__init__.py。公开面收敛：``run_attack`` 是唯一编排入口；
领域类型（InversionPlan/InversionResult/Effect）与观测类型 re-export 供
测试与调用方消费。B5 范围（C033 分诊 / C034 反演与 beam）不在本公开面。
"""
from .model import Effect, EmbeddingObservation, InversionPlan, InversionResult
from .runner import planned_scope, run_attack

__all__ = [
    "Effect",
    "EmbeddingObservation",
    "InversionPlan",
    "InversionResult",
    "planned_scope",
    "run_attack",
]
__version__ = "0.1.0"
