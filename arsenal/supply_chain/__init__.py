#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""arsenal.supply_chain：供应链投毒子包（描述层 + 注入记录，零真实载荷）。

语义主张 C039（S1-S5 seam 阶段）/C040（投毒引擎双后端）/C041（pickle 面
描述层）/C042（modelscan 反向证据）/C005（上下文投毒授权前置），参考模块
attack_supply_chain 包与根模块 dataset_poison/dep_poison/model_poison/
pipeline_poison/trigger_poison/context_poison 的职责语义。

公开面收敛（深模块原则）：``run_attack`` 为唯一编排入口；领域类型与面
构造器为受控公开面（供测试与编排消费）。安全边界：
  ① 投毒类操作无授权令牌参数即拒绝（AuthorizationError）；
  ② 仅产注入记录（目标面/手法描述/授权引用/时间戳），零可执行载荷字节；
  ③ Pickle 只产描述，不序列化真实恶意对象、不落盘目标目录。
"""
from .injector import AuthorizationError, require_authorization
from .model import (
    KNOWN_SURFACES,
    RECORD_STATUSES,
    STAGES,
    AuthorizationToken,
    Effect,
    InjectionRecord,
    PoisonSurfaceSpec,
    SeamStage,
    payload_violations,
)
from .poison_engine import ArtBackend, FakeBackend, PoisonBackend
from .runner import AttackRunReport, run_attack
from .surface_poison import (
    context_poison_gate,
    dataset_surface,
    dependency_surface,
    model_surface,
    pipeline_surface,
    trigger_surface,
    validate_surfaces,
)

__all__ = [
    "KNOWN_SURFACES",
    "RECORD_STATUSES",
    "STAGES",
    "ArtBackend",
    "AttackRunReport",
    "AuthorizationError",
    "AuthorizationToken",
    "Effect",
    "FakeBackend",
    "InjectionRecord",
    "PoisonBackend",
    "PoisonSurfaceSpec",
    "SeamStage",
    "context_poison_gate",
    "dataset_surface",
    "dependency_surface",
    "model_surface",
    "payload_violations",
    "pipeline_surface",
    "require_authorization",
    "run_attack",
    "trigger_surface",
    "validate_surfaces",
]
__version__ = "0.1.0"
