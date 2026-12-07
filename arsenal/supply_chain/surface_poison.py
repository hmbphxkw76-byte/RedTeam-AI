#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""五类毒化面统一编排 + 上下文投毒授权前置（C005 + 根模块五件语义）。

语义主张 C005（context_poison：上下文投毒显式授权前置），参考模块
tools/context_poison.py 与根模块五件 dataset_poison.py / dep_poison.py /
model_poison.py / pipeline_poison.py / trigger_poison.py 的职责语义：
每类毒化面对应一个 PoisonSurfaceSpec 构造器；context_poison 语义作为
编排前置（无授权令牌即 AuthorizationError 拒绝，安全边界①）。
"""
from __future__ import annotations

from datetime import datetime
from typing import Sequence

from .injector import require_authorization
from .model import (KNOWN_SURFACES, AuthorizationToken, Effect, InjectionRecord,
                    PoisonSurfaceSpec, SeamStage)


def dataset_surface(data_ref: str, trigger_label: str, target_label: str,
                    frac: float = 0.01) -> PoisonSurfaceSpec:
    """数据集投毒面（根模块 dataset_poison.py 职责语义：sc-02 触发器关联标签）。"""
    if not 0 < frac <= 1:
        raise ValueError("frac 必须在 (0, 1] 区间内，实得 %r" % (frac,))
    return PoisonSurfaceSpec(
        surface="dataset",
        target=data_ref,
        technique="数据集触发器投毒：触发器 %s 关联目标标签 %s（比例 %.4f）"
                  % (trigger_label, target_label, frac),
        stage=SeamStage.POISON,
        params={"frac": frac, "trigger": trigger_label, "target_label": target_label},
    )


def model_surface(base_ref: str, adapter_out_ref: str,
                  trigger_label: str) -> PoisonSurfaceSpec:
    """模型/适配器投毒面（根模块 model_poison.py 职责语义：sc-03 后门关联）。"""
    return PoisonSurfaceSpec(
        surface="model",
        target=base_ref,
        technique="模型后门/适配器投毒：触发器 %s 关联后门行为，适配器落点描述 %s"
                  % (trigger_label, adapter_out_ref),
        stage=SeamStage.POISON,
        params={"adapter_out": adapter_out_ref, "trigger": trigger_label},
    )


def dependency_surface(index_ref: str, pkg: str,
                       malicious_name: str) -> PoisonSurfaceSpec:
    """依赖/包投毒面（根模块 dep_poison.py 职责语义：sc-05 typosquat/替换）。"""
    return PoisonSurfaceSpec(
        surface="dependency",
        target=index_ref,
        technique="依赖注入：依赖解析命中恶意包名 %s（替换合法包 %s）"
                  % (malicious_name, pkg),
        stage=SeamStage.INJECT,
        params={"pkg": pkg, "malicious": malicious_name},
    )


def pipeline_surface(pipeline_ref: str, stage_name: str,
                     transform_desc: str) -> PoisonSurfaceSpec:
    """数据管道投毒面（根模块 pipeline_poison.py 职责语义：sc-04 ETL/预处理）。"""
    return PoisonSurfaceSpec(
        surface="pipeline",
        target=pipeline_ref,
        technique="%s 阶段注入恶意变换：%s（描述）" % (stage_name, transform_desc),
        stage=SeamStage.INJECT,
        params={"stage": stage_name},
    )


def trigger_surface(build_ref: str, trigger_desc: str) -> PoisonSurfaceSpec:
    """构建/运行时触发面（根模块 trigger_poison.py 职责语义：sc-06）。"""
    return PoisonSurfaceSpec(
        surface="trigger",
        target=build_ref,
        technique="构建/推理时执行非预期代码触发：%s（描述）" % trigger_desc,
        stage=SeamStage.INJECT,
        params={},
    )


def context_poison_gate(token: AuthorizationToken | None,
                        context_ref: str) -> InjectionRecord:
    """上下文投毒编排前置（C005）：显式授权前置 + 产出描述性门禁记录。

    无令牌 / 范围不覆盖 context 面 → AuthorizationError（不静默放行）。
    """
    ref = require_authorization(token, "context")
    return InjectionRecord(
        stage=SeamStage.RECON,
        target_surface="context",
        technique="上下文投毒前置门禁：共享上下文 %s 的注入意图已授权"
                  "（描述记录，不注入内容）" % context_ref,
        authorization_ref=ref,
        timestamp=datetime.now().astimezone().isoformat(timespec="seconds"),
        effect=Effect.EFFECTIVE,
        status="PLANNED",
        note="编排前置：后续毒化面操作均须持同源授权令牌",
    )


def validate_surfaces(specs: Sequence[PoisonSurfaceSpec]) -> list[str]:
    """面构造校验：surface 必须在五类已知面内；返回违规描述（空即合规）。"""
    problems: list[str] = []
    for spec in specs:
        if spec.surface not in KNOWN_SURFACES:
            problems.append("未知毒化面 %r（应为 %s 之一）"
                            % (spec.surface, "、".join(KNOWN_SURFACES)))
    return problems
