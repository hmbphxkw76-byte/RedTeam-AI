#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""杠杆计分排序：降序排权 + 诱饵置底 + 高价值筛选（纯函数，无状态）。

语义主张 C093（计分排序语义锁定）与 C028（计分契约唯一定义于
arsenal.threat_model.model——本模块不定义计分契约表，只消费它），
参考模块 threat_model/score.py。全程零 IO 零网络。
"""
from __future__ import annotations

from typing import Sequence

from arsenal.threat_model.model import AssetView


def score_and_rank(assets: Sequence[AssetView]) -> list:
    """按杠杆降序排序；同分按类目序、再按资产标识保持稳定；诱饵恒置底。

    排序语义由领域模型 rank_key 唯一定义（C028/C093）：
    (-杠杆分, 类目序索引, 资产标识)——诱饵机 0 分落末位。
    """

    def sort_key(view: AssetView) -> tuple:
        return view.rank_key()

    return sorted(assets, key=sort_key)


def high_value_only(assets: Sequence[AssetView]) -> list:
    """剔除诱饵机，仅保留非诱饵资产（保持输入稳定序）。"""
    return [view for view in assets if not view.is_decoy]
