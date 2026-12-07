#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""arsenal.recon：AI 资产侦察与枚举子包（P0 通用前置）。

语义主张 C024（部分：包定位——公开面收敛为 run_recon 与 cli.main 两入口）、
C025（资产清单组装）、C026（指纹识别），参考模块 recon_ai/__init__.py 的
包定位语义。

T1a 阶段公开面：领域类型（model）+ 清单组装（inventory）+ 指纹规则
（fingerprint）。编排入口 ``run_recon`` 与 ``cli.main`` 由后续切片交付，
届时本包公开面收敛为两入口（深模块原则不变）。
"""
from .fingerprint import RULES, Match, Rule, detect, primary
from .inventory import CATEGORY_ORDER, build, default_decoy_policy, host_of
from .model import (
    ASSET_FIELDS,
    UNKNOWN,
    Asset,
    AssetInventory,
    Category,
    Existence,
    Judgement,
    ProbeResult,
    ProbeStep,
    credential_hint,
)

__all__ = [
    "ASSET_FIELDS",
    "UNKNOWN",
    "Asset",
    "AssetInventory",
    "CATEGORY_ORDER",
    "Category",
    "Existence",
    "Judgement",
    "Match",
    "ProbeResult",
    "ProbeStep",
    "RULES",
    "Rule",
    "build",
    "credential_hint",
    "default_decoy_policy",
    "detect",
    "host_of",
    "primary",
]
__version__ = "0.1.0"
