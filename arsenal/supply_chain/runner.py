#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""供应链投毒编排器：run_attack 唯一公开入口。

编排链：授权校验（context 前置门禁）→ 面构造校验 → 引擎投毒 → 注入记录汇总。
语义主张 C039（五阶段 seam 的编排兑现），参考模块 attack_supply_chain/workflow.py
的 run(step, ctx) 编排语义。仅编排，不含攻击逻辑；零写盘、零网络、零真实 CLI。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence

from .injector import AuthorizationError, inject, require_authorization
from .model import Effect, InjectionRecord, PoisonSurfaceSpec
from .model import AuthorizationToken
from .poison_engine import FakeBackend, PoisonBackend
from .surface_poison import context_poison_gate, validate_surfaces


@dataclass
class AttackRunReport:
    """一次供应链投毒运行的可复核结果（注入记录汇总）。"""

    records: list[InjectionRecord] = field(default_factory=list)
    context_gate: InjectionRecord | None = None
    warnings: list[str] = field(default_factory=list)

    def effective_count(self) -> int:
        return sum(1 for record in self.records if record.effect is Effect.EFFECTIVE)


def run_attack(specs: Sequence[PoisonSurfaceSpec], token: AuthorizationToken | None, *,
               backend: PoisonBackend | None = None,
               context_ref: str = "") -> AttackRunReport:
    """供应链投毒编排（包唯一公开入口）。

    ``token`` 必须显式传入（安全边界①）：先做 context 前置门禁（C005 语义，
    授权范围须覆盖 context 面），再逐面授权校验后经引擎产出注入记录。
    ``backend`` 缺省 FakeBackend（确定性测试注入）；``context_ref`` 为空时
    跳过上下文门禁记录，但授权校验仍然强制。
    """
    if token is None:
        raise AuthorizationError("缺少授权令牌：run_attack 拒绝无授权的投毒编排")
    require_authorization(token, "context")  # 编排前置：context 面授权范围校验
    problems = validate_surfaces(list(specs))
    if problems:
        raise ValueError("面构造校验失败：%s" % "；".join(problems))
    active_backend: PoisonBackend = backend if backend is not None else FakeBackend()
    gate = context_poison_gate(token, context_ref) if context_ref else None
    records = inject(list(specs), token, active_backend)
    return AttackRunReport(records=records, context_gate=gate)
