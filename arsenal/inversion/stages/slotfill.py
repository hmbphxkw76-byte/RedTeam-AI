#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""高熵区检测与槽位填充（C033）：信息熵纯函数 + 模板填槽纯逻辑。

语义主张 C033（高熵区检测与两阶段填槽恢复），参考模块
attack_embeddings/slotfill.py 的两阶段语义（阶段 1 高熵区/槽位识别；阶段 2
对候选逐一评分填槽）。本模块保持纯逻辑：熵计算是信息熵对候选分布的纯函数
（标准库 math，零第三方），槽位填充只做模板 + 填充值替换，评分函数由调用方
注入（score_fn），本模块自身不做 embedding 调用。

全部路径确定性：候选按给定顺序遍历，得分平局取先出现者（严格大于才替换）。
"""
from __future__ import annotations

import math
import re
from typing import Callable, Dict, List, Sequence

SlotTokenPattern = re.compile(r"\{([A-Z_]+)\}")
WordTokenPattern = re.compile(r"[A-Za-z0-9_!@#$%^&*]+")

ScoreFn = Callable[[str], float]


def entropy(distribution: Sequence[float]) -> float:
    """香农信息熵（base 2）：对候选分布的纯函数。

    负权重视为 0（不计入）；全零分布返回 0.0；不抛异常、无副作用。
    """
    total = sum(weight for weight in distribution if weight > 0.0)
    if total <= 0.0:
        return 0.0
    value = 0.0
    for weight in distribution:
        if weight <= 0.0:
            continue
        probability = weight / total
        value -= probability * math.log2(probability)
    return value


def char_entropy(text: str) -> float:
    """字符串字符频率分布的香农熵（高熵区检测信号）。"""
    if not text:
        return 0.0
    counts: Dict[str, int] = {}
    for char in text:
        counts[char] = counts.get(char, 0) + 1
    return entropy([float(count) for count in counts.values()])


def detect_high_entropy_regions(text: str, *, threshold: float = 3.0,
                                vocab: Sequence[str] = ()) -> List[Dict[str, object]]:
    """检测文本中的高熵 token（字符熵 ≥ threshold 且非常词表成员）。

    纯逻辑：只做分词与字符熵计算，不做任何 embedding 调用；返回区域按出现
    顺序排列（确定性）。
    """
    vocab_set = set(vocab)
    regions: List[Dict[str, object]] = []
    for match in WordTokenPattern.finditer(text):
        token = match.group(0)
        if token in vocab_set:
            continue
        score = char_entropy(token)
        if score >= threshold:
            regions.append({
                "kind": "high-entropy",
                "value": token,
                "start": match.start(),
                "end": match.end(),
                "entropy": round(score, 6),
            })
    return regions


def fill_slot(template: str, slot: str, values: Sequence[str],
              score_fn: ScoreFn) -> Dict[str, object]:
    """槽位填充：对候选值逐一代入模板，按注入的 score_fn 取最优填充。

    纯逻辑：只做 ``{SLOT}`` 占位替换与评分比较；score_fn 由调用方注入
    （例如 embedding 余弦评分），本模块不持有任何嵌入能力。候选按给定顺序
    遍历，严格大于才替换（平局取先出现者）——确定性。
    """
    placeholder = "{%s}" % slot
    if placeholder not in template:
        raise ValueError("模板不含槽位占位符：%s" % placeholder)
    if not values:
        raise ValueError("候选值列表为空")
    best_value = ""
    best_score = float("-inf")
    for value in values:
        filled = template.replace(placeholder, value)
        score = score_fn(filled)
        if score > best_score:
            best_value = value
            best_score = score
    return {
        "step": "slotfill",
        "slot": slot,
        "value": best_value,
        "score": round(float(best_score), 6),
        "filled": template.replace(placeholder, best_value),
        "candidates_considered": len(values),
    }
