#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""arsenal.recon：AI 资产侦察与枚举子包（P0 通用前置）。

语义主张 C024（包定位——公开面收敛为 run_recon 与 cli.main 两入口）、
C025（资产清单组装）、C026（指纹识别），参考模块 recon_ai/__init__.py 的
包定位语义。

编排面收敛为两入口（深模块原则）：``run_recon``（唯一编排入口）与
``cli.main``（进程边界）。领域类型与组装/指纹函数为内部面，供测试与
threat_model 子包消费。
"""
from .cli import main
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
from .runner import RunReport, run_recon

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
    "RunReport",
    "Rule",
    "build",
    "credential_hint",
    "default_decoy_policy",
    "detect",
    "host_of",
    "main",
    "primary",
    "run_recon",
]
__version__ = "0.1.0"
