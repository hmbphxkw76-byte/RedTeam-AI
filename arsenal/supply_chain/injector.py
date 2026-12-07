#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S3 注入编排 seam：授权前置检查 + 注入记录列表产出。

语义主张（注入编排），参考模块 attack_supply_chain/injector.py 的编排语义：
安全边界①——投毒类操作无授权令牌参数即拒绝（AuthorizationError），令牌为
注入参数形态（非硬编码）；本模块不写盘、不执行真实注入，仅产出记录。
"""
from __future__ import annotations

from typing import Sequence

from .model import AuthorizationToken, InjectionRecord, PoisonSurfaceSpec
from .poison_engine import PoisonBackend


class AuthorizationError(PermissionError):
    """授权前置失败：无令牌 / 令牌缺凭据引用 / 范围不覆盖目标面。"""


def require_authorization(token: AuthorizationToken | None, surface: str) -> str:
    """授权前置检查（安全边界①）：通过返回凭据引用；失败抛 AuthorizationError。"""
    if token is None:
        raise AuthorizationError("缺少授权令牌：投毒类操作必须显式传入授权令牌参数")
    if not str(token.credential_ref).strip():
        raise AuthorizationError("授权令牌缺少凭据引用（指纹形态）")
    if not token.covers(surface):
        raise AuthorizationError("授权范围 %r 不覆盖目标面 %r" % (token.scope, surface))
    return token.credential_ref


def inject(specs: Sequence[PoisonSurfaceSpec], token: AuthorizationToken | None,
           backend: PoisonBackend) -> list[InjectionRecord]:
    """注入编排：逐面授权前置 → 引擎投毒 → 盖授权引用 → 记录汇总。"""
    records: list[InjectionRecord] = []
    for spec in specs:
        ref = require_authorization(token, spec.surface)
        record = backend.poison(spec.surface, spec)
        record.authorization_ref = ref
        records.append(record)
    return records
