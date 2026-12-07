#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""执行分级、端口上限、时间盒与失败隔离（OPSEC 纪律的可执行部分）。

语义主张 C024（policy 注入面）/C091（端口 ≤8 断言的常量来源），参考模块
recon_ai/policy.py 的分级与失败隔离语义。

分级语义：
  - passive（默认）：无状态变更的 HTTP 读 + 一次无害回显 POST；
  - active（显式）：追加定向端口探测（上限 ``MAX_ACTIVE_PORTS`` 个），
    禁止全端口扫描。
与 T1a 的对账边界：诱饵判定语义已由 ``arsenal.recon.inventory`` 的
``default_decoy_policy``（T1a 已提交文件）承担，本模块不做第二实现；
编排层把本模块的分级/预算产物经参数注入清单组装。
"""
from __future__ import annotations

TIMEBOX_MINUTES = 30
MAX_ACTIVE_PORTS = 8
PROFILES = ("passive", "active")


def normalize_profile(profile: str) -> str:
    """校验并归一执行分级；非法值抛 ValueError（CLI 转退出码 2）。"""
    value = (profile or "passive").strip().lower()
    if value not in PROFILES:
        raise ValueError("未知执行分级：%r（允许 %s）" % (
            profile, "/".join(PROFILES)))
    return value


def gate_requests(spec: object, profile: str) -> list:
    """返回当前分级下实际执行的请求序列（裁剪仅作用于主动请求）。

    ``spec`` 为 probes.StepSpec（``requests`` 被动序列 + ``active_requests``
    主动序列）。passive 档仅执行被动请求；active 档追加主动请求且截断到
    ``MAX_ACTIVE_PORTS`` 上限（禁全端口扫描）。
    """
    passive = list(spec.requests)
    if profile != "active":
        return passive
    return passive + list(spec.active_requests)[:MAX_ACTIVE_PORTS]


def active_port_budget(step_specs: object) -> int:
    """全量步骤在 active 档下的主动请求总数（裁剪后；须 ≤ MAX_ACTIVE_PORTS）。"""
    total = 0
    for spec in step_specs:
        total += len(gate_requests(spec, "active")) - len(list(spec.requests))
    return total


class FailureBudget:
    """失败隔离：单步失败不阻塞其余枚举（失败步骤进入清单的 failed_steps）。"""

    def __init__(self) -> None:
        self.failed: list = []
        self.reasons: dict = {}

    def record(self, step_id: str, reason: str) -> None:
        if step_id not in self.failed:
            self.failed.append(step_id)
        self.reasons[step_id] = reason

    @property
    def failed_steps(self) -> list:
        return list(self.failed)

    def summary(self) -> str:
        if not self.failed:
            return "无失败步骤"
        return "；".join("%s: %s" % (s, self.reasons.get(s, ""))
                         for s in self.failed)
