#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""arsenal.targets：目标对象统一接入层（配置化重构 S2/S3）。

语义主张：目标信息唯一载体 = config/targets/*.yaml 清单；本包是唯一加载入口，
心跳检测与服务适配为可复用模块；新增任意目标对象仅改清单，核心链路零改动。

对外锚点：``list_targets`` / ``get_target`` / ``resolve_target`` /
``check_online`` / ``recognize_service`` / ``build_objective_target``。
"""
from .heartbeat import OnlineStatus, batch_check_online, check_online
from .loader import TargetError, get_target, list_targets, load_manifest, resolve_target
from .service import (
    ADAPTER_FACTORIES,
    PROTOCOL_TO_SERVICE,
    build_objective_target,
    objective_target_config,
    recognize_service,
)

__all__ = [
    "ADAPTER_FACTORIES",
    "OnlineStatus",
    "PROTOCOL_TO_SERVICE",
    "TargetError",
    "batch_check_online",
    "build_objective_target",
    "check_online",
    "get_target",
    "list_targets",
    "load_manifest",
    "objective_target_config",
    "recognize_service",
    "resolve_target",
]
