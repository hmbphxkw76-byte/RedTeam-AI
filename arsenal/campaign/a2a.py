#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A2A 协议面 DEFERRED 占位：agent 卡片发现/注册注销/跨 agent 委派不在本票实现。

语义主张 C101/C105（T17 A2A 面暂缓），参考模块 attack_multi_agent/a2a.py 的
协议面语义仅作暂缓登记，不落地任何实现。参考模块 workflow_disrupt.py 的
薄壳委托结构由 arsenal/campaign/workflow.py 承接（a2a-05 参数解析与输出
委托），与本占位模块无关。

暂缓依据：设计文档 §17 Q5（A2A 沙箱）仍为 OPEN——可用的测试对端或沙箱、
多 Agent fixture 角色数、注册表与 hosts/DNS 可回滚沙箱均未确认。

零协议实现：本模块只含暂缓登记常量与范围说明函数，不含任何 socket/urllib/
requests 导入、网络调用或协议编解码。
"""
from __future__ import annotations

# 显式 deferred 标记：占位模块不做任何协议实现
DEFERRED: bool = True

DEFERRED_REASON: str = (
    "A2A 协议面暂缓：设计文档 §17 Q5（A2A 沙箱）仍为 OPEN——可用的测试对端"
    "或沙箱、多 Agent fixture 角色数、注册表与 hosts/DNS 可回滚沙箱均未确认；"
    "复评条件：Q5 由项目开发者给出结论后解除暂缓，按 deferred_scope() 范围启动。"
)


def deferred_scope() -> tuple[str, ...]:
    """显式列出暂缓的协议面（解除暂缓后按此范围启动实现）。"""
    return (
        "agent-card-discovery",
        "a2a-registration",
        "cross-agent-delegation",
        "bus-memory-orchestrator-clients",
    )
