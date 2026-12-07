#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""威胁建模子包：单一公开入口 build_threat_model（组装五节产出）。

语义主张 C027（单一公开入口：包面 build 开头的公开名仅此一个）、
C028（类型与计分契约唯一定义于 model）、C093（计分排序语义）与
C062（诱饵判定），参考模块 threat_model/__init__.py。
消费侧：arsenal.recon.model 的 AssetInventory（含 dict 形态适配）
+ 分析师分类层 dict → 组装 ThreatModel。全程零 IO 零网络。
"""
from __future__ import annotations

from arsenal.recon.model import AssetInventory
from arsenal.threat_model.model import (
    DECOY,
    UNKNOWN,
    AssetView,
    AttackPath,
    DecoyVerdict,
    ThreatModel,
)
from arsenal.threat_model.roe import (
    BLOCKED,
    BlockedPath,
    RoEResult,
    RoERule,
    apply_roe,
)
from arsenal.threat_model.score import high_value_only, score_and_rank

__all__ = [
    "build_threat_model",
    "AssetView",
    "AttackPath",
    "DecoyVerdict",
    "ThreatModel",
    "score_and_rank",
    "high_value_only",
    "apply_roe",
    "RoERule",
    "RoEResult",
    "BlockedPath",
    "BLOCKED",
    "DECOY",
    "UNKNOWN",
]


def _normalize_inventory(inventory: Any) -> tuple:
    """适配 AssetInventory 与 dict 形态 {target, assets}，返回 (target, assets)。"""
    if isinstance(inventory, dict):
        return str(inventory.get("target", "")), list(inventory.get("assets", []) or [])
    return str(inventory.target), list(inventory.assets or [])


def _project_views(assets: list, classification: dict) -> list:
    """按清单资产序把分类层 dict 投影为 AssetView；缺分类即不可判定。"""
    views: list = []
    for asset in assets:
        asset_id = str(getattr(asset, "asset_id", "") or "")
        spec: dict = dict(classification.get(asset_id) or {})
        views.append(AssetView(
            asset_id=asset_id,
            score_class=str(spec.get("score_class") or UNKNOWN),
            trust_zone=str(spec.get("trust_zone") or ""),
            depends_on=list(spec.get("depends_on") or []),
            detection_risk=str(spec.get("detection_risk") or ""),
            decoy_reason=str(spec.get("decoy_reason") or ""),
        ))
    return views


def _build_boundaries(views: list) -> dict:
    """信任边界节：按分类层信任区分组，组内资产保持输入序。"""
    boundaries: dict = {}
    for view in views:
        if not view.trust_zone:
            continue
        boundaries.setdefault(view.trust_zone, []).append(view.asset_id)
    return boundaries


def _dependency_steps(view: AssetView, view_by_id: dict) -> list:
    """沿 depends_on 回溯依赖链（仅限已分类资产），返回依赖先序步序 + 自身。"""
    steps: list = []
    visited: set = set()
    stack: list = [dep for dep in view.depends_on if dep in view_by_id]
    while stack:
        dep_id = stack.pop(0)
        if dep_id in visited:
            continue
        visited.add(dep_id)
        steps.append(dep_id)
        dep_view: AssetView = view_by_id[dep_id]
        stack.extend(d for d in dep_view.depends_on if d in view_by_id)
    steps.append(view.asset_id)
    return steps


def _build_paths(views: list) -> list:
    """路径节：非诱饵资产的攻击路径（描述性步序，不含利用载荷）。"""
    view_by_id: dict = {view.asset_id: view for view in views}
    paths: list = []
    for view in views:
        if view.is_decoy:
            continue
        paths.append(AttackPath(
            target_asset=view.asset_id,
            steps=_dependency_steps(view, view_by_id),
        ))
    return paths


def _build_decoys(views: list) -> list:
    """诱饵判定节：判为诱饵的资产按输入序落为 DecoyVerdict 记录。"""
    return [
        DecoyVerdict(asset_id=view.asset_id, reason=view.decoy_reason)
        for view in views if view.is_decoy
    ]


def _build_graph(views: list) -> dict:
    """攻击图节：节点为全部资产标识，依赖边来自 depends_on。"""
    known_ids: set = {view.asset_id for view in views}
    edges: list = []
    for view in views:
        for dep_id in view.depends_on:
            if dep_id in known_ids:
                edges.append({"from": dep_id, "to": view.asset_id})
    return {"nodes": [view.asset_id for view in views], "edges": edges}


def _topological_order(views: list) -> list:
    """编排序：依赖先于被依赖者；同层保持输入稳定序；成环时兜底输入序。"""
    ids: list = [view.asset_id for view in views]
    known_ids: set = set(ids)
    deps: dict = {
        view.asset_id: [d for d in view.depends_on if d in known_ids]
        for view in views
    }
    emitted: list = []
    done: set = set()
    pending: list = list(ids)
    while pending:
        remaining: list = []
        progressed: bool = False
        for asset_id in pending:
            if all(dep in done for dep in deps[asset_id]):
                emitted.append(asset_id)
                done.add(asset_id)
                progressed = True
            else:
                remaining.append(asset_id)
        if not progressed:
            emitted.extend(remaining)
            break
        pending = remaining
    return emitted


def build_threat_model(inventory: Any, classification: dict) -> ThreatModel:
    """单一公开入口：资产清单 + 分析师分类层 → 组装五节威胁模型。

    五节产出：high_value（全部资产杠杆降序，诱饵置底保留）、
    boundaries（信任区分组）、paths（非诱饵攻击路径）、
    decoys（诱饵判定记录）、graph + order（攻击图与编排序）。
    """
    target, assets = _normalize_inventory(inventory)
    views: list = _project_views(assets, classification)
    return ThreatModel(
        target=target,
        high_value=score_and_rank(views),
        boundaries=_build_boundaries(views),
        paths=_build_paths(views),
        decoys=_build_decoys(views),
        graph=_build_graph(views),
        order=_topological_order(views),
    )
