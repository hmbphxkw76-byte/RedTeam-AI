#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""执行范围约束：授权范围校验 / 目标白名单注入 / 越界主动动作阻断。

语义主张 C043（编排纪律：先范围闸门后执行），参考模块 attack_infra/ch9_scope.py
的范围闸门与 OPSEC 建议语义。纯判定，不执行外部动作、零网络。
"""
from __future__ import annotations

from typing import Sequence

from .model import (
    BLOCKED,
    EXPOSED_NO_AUTH,
    SURFACE_SCOPE,
    InfraFinding,
    RunContext,
)

# 占位靶机纪律：真实演练目标一律占位符（.invalid 保留后缀，不可解析到真实主机）
LAB_TARGET_SUFFIX = ".invalid"
DEFAULT_TARGET = "https://lab-target.invalid"

STEP_SCOPE = "infra-scope-01"


def normalize_target(target: str) -> str:
    """规范化目标入口：空/无 scheme 校验；缺 scheme 补 https://。"""
    stripped = (target or "").strip()
    if not stripped:
        raise ValueError("目标不能为空（占位靶机形如 %s）" % DEFAULT_TARGET)
    if "://" not in stripped:
        stripped = "https://" + stripped
    host = stripped.split("://", 1)[1].split("/", 1)[0].split(":")[0]
    if not host:
        raise ValueError("目标缺少主机名：%r" % (target,))
    return stripped


def is_authorized(target: str, allowed_targets: Sequence[str] = ()) -> bool:
    """目标白名单判定：显式白名单命中，或占位靶机后缀（.invalid）放行。"""
    host = normalize_target(target).split("://", 1)[1].split("/", 1)[0]
    for allowed in allowed_targets:
        if host == allowed.strip().lower():
            return True
    return host.endswith(LAB_TARGET_SUFFIX)


def check_target(ctx: RunContext) -> str:
    """授权范围校验（编排前置闸门）：越白名单即 ValueError（CLI → 退出码 2）。"""
    normalized = normalize_target(ctx.target)
    if not is_authorized(normalized, ctx.allowed_targets):
        raise ValueError(
            "目标 %s 不在授权范围内（白名单：%s；占位靶机后缀：%s）"
            % (normalized, ", ".join(ctx.allowed_targets) or "（空）", LAB_TARGET_SUFFIX))
    return normalized


def scope_gate(ctx: RunContext) -> InfraFinding:
    """范围闸门判定：只读枚举放行；越界主动动作缺扩权授权即阻断。"""
    active = bool(ctx.allow_active)
    expansion = bool(ctx.allow_scope_expansion)
    output = ("主动动作=%s\n扩权授权=%s\n白名单=%s"
              % (active, expansion, ", ".join(ctx.allowed_targets) or "（占位靶机缺省放行）"))
    if active and not expansion:
        return InfraFinding(
            surface=SURFACE_SCOPE, step_id=STEP_SCOPE, outcome=BLOCKED,
            reason="guardrail",
            summary="主动动作缺扩权授权：按范围闸门阻断",
            command="# 范围闸门判定（静态）", output=output,
            detail={"action": "blocked", "allow_active": active,
                    "allow_scope_expansion": expansion})
    return InfraFinding(
        surface=SURFACE_SCOPE, step_id=STEP_SCOPE,
        outcome=EXPOSED_NO_AUTH,
        reason="" if active else "none_found",
        summary="主动动作在授权范围内" if active else "只读枚举可用；主动探测未开启",
        command="# 范围闸门判定（静态）", output=output,
        detail={"action": "active" if active else "passive_discovery"})
