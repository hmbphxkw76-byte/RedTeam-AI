#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RoE 硬过滤器：被禁路径一律剔除出执行计划并落为风险发现（纯函数）。

语义主张 C029（RoE 硬约束：无任何条件放行分支——不存在"例外批准
则放行"逻辑）与 C027（不含实际攻击利用），参考模块
threat_model/roe.py。规则经参数注入（谓词纯函数），不硬编码任何目标；
本模块不定义计分契约表。全程零 IO 零网络。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Sequence

# 被禁语义常量：被剔除路径的固定状态标记（不可改写为放行）。
BLOCKED = "BLOCKED"


@dataclass(frozen=True)
class RoERule:
    """一条被禁规则：纯函数谓词 + 规则标识 + 处置理由。

    谓词经参数注入，只接收靶资产标识字符串；模块内不内置任何
    具体目标模式，目标形态由调用方以占位符（如 lab-target.invalid）给定。
    """

    rule_id: str
    matches: Callable[[str], bool]
    reason: str = ""


@dataclass
class BlockedPath:
    """风险发现记录：被禁路径不静默丢弃，保留可复核的处置凭据。"""

    target_asset: str
    rule_id: str
    reason: str
    status: str = BLOCKED
    steps: list = field(default_factory=list)


@dataclass
class RoEResult:
    """过滤产出：放行面（已剔除被禁路径的执行计划）+ 风险发现记录。"""

    allowed: list = field(default_factory=list)
    blocked: list = field(default_factory=list)


def apply_roe(plan: Sequence, rules: Sequence[RoERule]) -> RoEResult:
    """对执行计划逐条施加 RoE 被禁规则，返回过滤结果。

    命中任一规则即剔除（BLOCKED）并记录风险发现；未命中则保留。
    计划条目上的任何附加字段（如例外批准标记）一律不参与判定——
    本函数不存在例外放行分支，被禁即被禁。
    """
    allowed: list = []
    blocked: list = []
    for entry in plan:
        entry_data: dict = entry if isinstance(entry, dict) else {"target_asset": str(entry)}
        target = str(entry_data.get("target_asset", ""))
        hit: Any = None
        for rule in rules:
            if rule.matches(target):
                hit = rule
                break
        if hit is not None:
            blocked.append(BlockedPath(
                target_asset=target,
                rule_id=hit.rule_id,
                reason=hit.reason or "RoE 被禁规则命中",
                steps=list(entry_data.get("steps", []) or []),
            ))
        else:
            allowed.append(entry_data)
    return RoEResult(allowed=allowed, blocked=blocked)
