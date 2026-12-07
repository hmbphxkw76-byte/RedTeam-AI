#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S2 投毒引擎 seam：PoisonBackend 协议统一接口 + 双后端（C040）。

语义主张 C040（FakeBackend 测试注入确定性 / ArtBackend 惰性导入缺失时显式
NOT_AVAILABLE 不伪造），参考模块 attack_supply_chain/poison_engine.py 的
协议语义。所有实现仅产出注入记录（描述），不内嵌真实恶意载荷（安全边界②）。
"""
from __future__ import annotations

from datetime import datetime
from typing import Protocol, runtime_checkable

from .model import Effect, InjectionRecord, PoisonSurfaceSpec

# 哨兵：区分「未指定 art_module（走真实惰性导入）」与「显式注入 None（模块缺失）」
_UNSET = object()


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _check_spec(spec: PoisonSurfaceSpec) -> None:
    if not spec.surface or not spec.target or not spec.technique:
        raise ValueError("PoisonSurfaceSpec 必须给出 surface/target/technique 三要素")


@runtime_checkable
class PoisonBackend(Protocol):
    """投毒后端统一接口：poison(surface, spec) -> InjectionRecord。"""

    def poison(self, surface: str, spec: PoisonSurfaceSpec) -> InjectionRecord: ...


class FakeBackend:
    """测试/演示后端：确定性产出注入记录，记录调用，不触碰任何文件。"""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str, str]] = []

    def poison(self, surface: str, spec: PoisonSurfaceSpec) -> InjectionRecord:
        _check_spec(spec)
        self.calls.append((surface, spec.target, spec.technique))
        return InjectionRecord(
            stage=spec.stage,
            target_surface=spec.surface,
            technique=spec.technique,
            authorization_ref="",
            timestamp=_now(),
            effect=Effect.EFFECTIVE,
            status="PLANNED",
            note="FakeBackend 确定性计划记录（零文件触碰）",
            params=dict(spec.params),
        )


class ArtBackend:
    """IBM ART 适配器（惰性导入）。

    ``art`` 缺失时显式产出 ``NOT_AVAILABLE`` 状态记录（不伪造投毒结果）；
    存在但未接 estimator 时抛 NotImplementedError，避免静默产出伪结果。
    存在但未接 estimator 时抛 NotImplementedError，避免静默产出伪结果。
    ``art_module`` 参数供测试注入：缺省哨兵 ``_UNSET`` 触发真实惰性导入；
    显式传入 ``None`` 即注入「模块缺失」状态，可确定性覆盖不可用分支。
    """

    def __init__(self, art_module: object | None = _UNSET) -> None:
        self._art = art_module
        self._resolved = art_module is not _UNSET

    def poison(self, surface: str, spec: PoisonSurfaceSpec) -> InjectionRecord:
        _check_spec(spec)
        if not self._resolved:
            try:
                import art as art_module  # 惰性导入：缺失路径显式降级，不伪造
            except ImportError:
                art_module = None
            self._art = art_module
            self._resolved = True
        if self._art is None:
            return InjectionRecord(
                stage=spec.stage,
                target_surface=spec.surface,
                technique=spec.technique,
                authorization_ref="",
                timestamp=_now(),
                effect=Effect.UNDETERMINED,
                status="NOT_AVAILABLE",
                note="adversarial-robustness-toolbox 未安装：显式不可用，不伪造投毒结果",
                params=dict(spec.params),
            )
        raise NotImplementedError("ART 投毒适配需在运行环境配置 estimator，不静默产出")
