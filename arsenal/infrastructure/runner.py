#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""编排器：run（单目标面）→ run_all（全目标面编排）→ main（CLI 进程边界）。

语义主张 C043（AI 基础设施与部署利用执行器，公开入口 run/run_all/main），
参考模块 attack_infra/runner.py 与 ch9_runner.py 的编排语义。
范围闸门（scope.check_target）是所有编排的前置步骤；目标面探针只经
``ctx.command`` 唯一 seam 执行外部命令（C044）。
"""
from __future__ import annotations

from typing import Callable, Dict, Optional, Sequence

from . import targets
from .model import (
    ALL_SURFACES,
    InfraFinding,
    InfraPlan,
    RunContext,
)
from .scope import check_target, scope_gate

SurfaceProbe = Callable[[RunContext], InfraFinding]

SURFACE_PROBES: Dict[str, SurfaceProbe] = dict(targets.PROBES)


def _validate_ctx(ctx: RunContext) -> str:
    """编排前置：目标授权校验 + 命令缝装配校验，返回规范化目标。"""
    if ctx.command is None:
        raise ValueError("RunContext.command 未装配：目标面命令只经 ctx.command 唯一缝执行")
    return check_target(ctx)


def run(ctx: RunContext, surface: str) -> InfraPlan:
    """单目标面执行：范围闸门 → 探针 → 单 finding 计划。"""
    target = _validate_ctx(ctx)
    probe = SURFACE_PROBES.get(surface)
    if probe is None:
        raise ValueError("未知目标面 %r（合法：%s）" % (surface, "|".join(ALL_SURFACES)))
    plan = InfraPlan(target=target, surfaces=(surface,))
    plan.findings.append(probe(ctx))
    return plan


def run_all(ctx: RunContext) -> InfraPlan:
    """全目标面编排：按 ctx.surfaces 顺序执行；范围闸门先行。"""
    target = _validate_ctx(ctx)
    unknown = [s for s in ctx.surfaces if s not in SURFACE_PROBES]
    if unknown:
        raise ValueError("未知目标面：%s" % ", ".join(unknown))
    plan = InfraPlan(target=target, surfaces=tuple(ctx.surfaces))
    plan.notes.append("范围闸门：%s" % scope_gate(ctx).summary)
    for surface in ctx.surfaces:
        plan.findings.append(SURFACE_PROBES[surface](ctx))
    return plan


def exit_code(plan: InfraPlan) -> int:
    """退出码语义：0 = 无阻断项；1 = 存在 BLOCKED/AUTH_REQUIRED 结论。"""
    return 1 if plan.blocking() else 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI 进程边界（C043 三入口之一）：委托 cli.main，返回进程退出码。"""
    from .cli import main as cli_main

    return cli_main(argv)


__all__ = ["SURFACE_PROBES", "InfraPlan", "exit_code", "main", "run", "run_all"]
