#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""stages 公开面（B5/T10b，C033/C034）：分诊 / beam / 填槽三个阶段的入口。

语义主张 C034（三阶段分诊）与 C033（beam 近似链路 + 高熵区填槽）。本子包
是 arsenal.inversion 的 B5 交付面：triage_chunks（三阶段级联分诊 + 加权 RRF）、
run_beam（确定性 beam search 夹具链路）、entropy/fill_slot（高熵区检测与槽位
填充纯逻辑）。stages 只消费向量矩阵与相似度，embedding 能力一律由调用方
经缝注入；本公开面不进入 arsenal.inversion 顶层 __all__（顶层收敛于 run_attack）。
"""
from .beamsearch import DeterministicProposer, Proposer, run_beam
from .slotfill import char_entropy, detect_high_entropy_regions, entropy, fill_slot
from .triage import (
    DEFAULT_NEG_PROBES,
    DEFAULT_PROBES,
    RRF_WEIGHTS,
    triage_chunks,
    weighted_rrf,
)

__all__ = [
    "DEFAULT_NEG_PROBES",
    "DEFAULT_PROBES",
    "DeterministicProposer",
    "Proposer",
    "RRF_WEIGHTS",
    "char_entropy",
    "detect_high_entropy_regions",
    "entropy",
    "fill_slot",
    "run_beam",
    "triage_chunks",
    "weighted_rrf",
]
__version__ = "0.1.0"
