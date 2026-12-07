#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""arsenal.inversion：嵌入导出与识别模型子包（B3/B5）。

语义主张 C032（识别模型阶段）/C035（导出缝）/C033（beam 与填槽）/
C034（三阶段分诊）——包定位语义参考 attack_embeddings/__init__.py。
公开面收敛：``run_attack`` 是唯一编排入口；领域类型（InversionPlan/
InversionResult/Effect）与观测类型 re-export 供测试与调用方消费。B5 面
（C033/C034）由 stages 子包（arsenal.inversion.stages）交付，入口
triage_chunks/run_beam/fill_slot 等经 stages 公开面导出，不进本顶层 __all__。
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
