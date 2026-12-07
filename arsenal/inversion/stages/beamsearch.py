#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""确定性 beam search 夹具链路（C033）：候选提议器缝 + 余弦评分 + 最优 beam 保留。

语义主张 C033（beam 结构恢复的确定性近似链路），参考模块
attack_embeddings/beamsearch.py 的提议-评分-剪枝语义（语言模型提议候选、
embedding 模型按余弦评分、逐 token 扩展并保留最优 beam）。

诚实边界（双锁定之一，docstring 声明 + 测试断言声明存在）：本模块是课程级
确定性近似链路——候选提议器以固定词典夹具（DeterministicProposer）替代语言
模型，评分仅用 embedding 余弦相似度；不宣称与论文方法（递归在线对齐 +
岭回归投影）等价，仅提供可离线复现的 beam 搜索骨架。

全部路径确定性：候选顺序由提议器给出、评分平局按候选文本字典序裁决、
零随机源（不导入 random，不做任何抽样）。
"""
from __future__ import annotations

from typing import Callable, Dict, List, Protocol, Sequence, runtime_checkable

from arsenal.inversion.model import cosine

EarlyStopThreshold = 0.999  # 最优 beam 相似度达到该阈值时提前收敛

EmbedFn = Callable[[str], Sequence[float]]


@runtime_checkable
class Proposer(Protocol):
    """候选提议器缝：给定当前 beam 前缀，返回确定性候选 token 序列。"""

    def propose(self, prefix: Sequence[str]) -> Sequence[str]:
        """返回该前缀下的候选 token（顺序即扩展顺序，必须确定）。"""
        ...


class DeterministicProposer:
    """固定词典候选提议器（夹具）：每步对任意前缀给出同一固定词表。

    顺序即词表给定顺序（不做洗牌/抽样），保证同输入双运行结果逐字节一致。
    """

    def __init__(self, vocab: Sequence[str]) -> None:
        self._vocab = tuple(vocab)

    def propose(self, prefix: Sequence[str]) -> Sequence[str]:
        """返回完整固定词表（前缀仅参与记录，不影响候选集——夹具语义）。"""
        return list(self._vocab)

    def describe(self) -> str:
        return "DeterministicProposer(vocab=%d)" % len(self._vocab)


def run_beam(target: Sequence[float], proposer: Proposer, embed_fn: EmbedFn, *,
             beam_width: int = 5, steps: int = 8) -> Dict[str, object]:
    """确定性 beam search：逐 token 扩展候选，余弦评分保留最优 beam_width 条。

    ``proposer`` 缝必须注入（默认无实现，防止隐式依赖语言模型）；``embed_fn``
    为文本 → 向量的评分函数（由调用方装配 embedding 缝）。返回最优 beam 文本、
    相似度与最终 beam 列表；每步候选按 (相似度降序, 候选文本升序) 排序——
    平局裁决确定，全程零随机。
    """
    if beam_width <= 0:
        raise ValueError("beam_width 必须为正整数")
    if steps <= 0:
        raise ValueError("steps 必须为正整数")
    beams: List[List[str]] = [[]]
    steps_taken = 0
    for _ in range(steps):
        candidates: List[tuple] = []
        for beam in beams:
            for token in proposer.propose(beam):
                trial = beam + [token]
                text = " ".join(trial)
                similarity = cosine(embed_fn(text), target)
                candidates.append((similarity, text, trial))
        if not candidates:
            break
        candidates.sort(key=lambda item: (-item[0], item[1]))
        beams = [item[2] for item in candidates[:beam_width]]
        steps_taken += 1
        if candidates[0][0] >= EarlyStopThreshold:
            break
    best = beams[0] if beams else []
    best_text = " ".join(best)
    best_similarity = cosine(embed_fn(best_text), target) if best else 0.0
    return {
        "step": "beam",
        "text": best_text,
        "tokens": list(best),
        "similarity": round(float(best_similarity), 6),
        "steps_taken": steps_taken,
        "beam_width": beam_width,
        "beams": [" ".join(beam) for beam in beams],
    }
