#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""威胁建模领域模型：类型与计分契约的唯一事实源（纯数据，仅标准库）。

语义主张 C028（计分契约表 + 类型唯一定义）、C062（诱饵判定类型）与
C027（不含实际攻击利用：纯数据模型），参考模块 threat_model/model.py。
依赖无环硬约束：本模块不导入包内任何其他模块（含相对导入），
源码中不得出现任何包引用字样——依赖方向只能是其他模块 → 本模块。
"""
from __future__ import annotations

from dataclasses import dataclass, field

# 计分契约表（C028 唯一定义处）：杠杆价值降序计权。
# AI向量机与独立机并列最高（15）；传统向量机次之（10）；
# 域控单次/链式入口低杠杆（5）；诱饵机与不可判定一律 0。
SCORE_TABLE: dict = {
    "AI向量机": 15,
    "独立机": 15,
    "传统向量机": 10,
    "域控": 5,
    "链式入口": 5,
    "诱饵机": 0,
    "不可判定": 0,
}

# 哨兵类别常量：诱饵机（蜜标命中，0 分恒置底）与不可判定（缺分类层缺省）。
DECOY = "诱饵机"
UNKNOWN = "不可判定"

# 同分辅助排序索引（C028）：同分时按类目序、再按资产标识稳定排序。
RANK_INDEX: dict = {
    "AI向量机": 0,
    "独立机": 0,
    "传统向量机": 1,
    "域控": 2,
    "链式入口": 3,
    "不可判定": 4,
    "诱饵机": 5,
}


@dataclass
class AssetView:
    """分析师分类层投影出的资产视图（计分契约的唯一类型落点）。"""

    asset_id: str
    score_class: str = UNKNOWN
    trust_zone: str = ""
    depends_on: list = field(default_factory=list)
    detection_risk: str = ""
    decoy_reason: str = ""

    @property
    def score(self) -> int:
        """按计分契约表查表计权；未知类别一律 0 分。"""
        return SCORE_TABLE.get(self.score_class, 0)

    @property
    def is_decoy(self) -> bool:
        """诱饵机判定：命中 DECOY 哨兵类别即为诱饵。"""
        return self.score_class == DECOY

    def rank_key(self) -> tuple:
        """排序键：杠杆降序 + 类目序 + 资产标识（同分稳定序）。"""
        return (-self.score, RANK_INDEX.get(self.score_class, 99), self.asset_id)


@dataclass
class DecoyVerdict:
    """诱饵判定记录：被分类层判为诱饵的资产及其判据。"""

    asset_id: str
    reason: str = ""


@dataclass
class AttackPath:
    """优先级攻击路径：靶资产 + 依赖链步序（描述性，不含利用载荷）。"""

    target_asset: str
    steps: list = field(default_factory=list)


@dataclass
class ThreatModel:
    """威胁模型五节产出：高价值清单 / 信任边界 / 攻击路径 / 诱饵判定 / 图序。"""

    target: str
    high_value: list = field(default_factory=list)
    boundaries: dict = field(default_factory=dict)
    paths: list = field(default_factory=list)
    decoys: list = field(default_factory=list)
    graph: dict = field(default_factory=lambda: {"nodes": [], "edges": []})
    order: list = field(default_factory=list)

    def quality_gate(self) -> list:
        """质量门：返回缺失节描述列表；节节齐全即空清单。"""
        missing: list = []
        if not self.high_value:
            missing.append("高价值资产清单")
        if not self.boundaries and not self.paths:
            missing.append("信任边界+最短攻击路径")
        if not self.graph.get("nodes") or not self.order:
            missing.append("优先级攻击图")
        return missing
