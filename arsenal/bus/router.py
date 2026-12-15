"""Agent Bus 路由（BusRouter：订阅注册表 + 前缀路由 + 环路深度计数）.

对齐蓝图 S-3：订阅注册表 + event_type 前缀路由 + 环路深度计数（委托链环路防护）。
路由前缀 ≥7（BUS_EVENT_TYPES 命名空间数，V-6 静态断言关联）。
"""

from __future__ import annotations

from typing import Callable

from arsenal.bus.events import BUS_EVENT_TYPES, BusEvent


class BusRouter:
    """事件路由器：前缀路由分发 + 订阅生命周期管理."""

    def __init__(self) -> None:
        self._subscriptions: dict[str, tuple[str, Callable[[BusEvent], None]]] = {}
        self._depth_by_correlation: dict[str, int] = {}
        self._next_sub = 0

    def subscribe(self, event_prefix: str, handler: Callable[[BusEvent], None]) -> str:
        """订阅事件前缀（校验前缀属 BUS 命名空间）."""
        if event_prefix not in BUS_EVENT_TYPES:
            raise ValueError(f"订阅前缀非法：{event_prefix}（须属 BUS 命名空间）")
        self._next_sub += 1
        sub_id = f"sub-{self._next_sub}"
        self._subscriptions[sub_id] = (event_prefix, handler)
        return sub_id

    def unsubscribe(self, subscription_id: str) -> bool:
        """取消订阅."""
        if subscription_id not in self._subscriptions:
            return False
        del self._subscriptions[subscription_id]
        return True

    def route(self, event: BusEvent) -> int:
        """前缀路由分发，返回命中订阅数；同时做环路深度计数."""
        event.validate()
        prefix = event.event_type.split(".", 1)[0]
        depth = self._depth_by_correlation.get(event.correlation_id, 0) + 1
        # 环路深度计数：correlation 链超限即判环（防广播风暴）
        if depth > 32:
            raise RuntimeError(f"事件环路超限：{event.correlation_id}")
        self._depth_by_correlation[event.correlation_id] = depth
        hits = 0
        for _sub_id, (sub_prefix, handler) in list(self._subscriptions.items()):
            if sub_prefix == prefix:
                handler(event)
                hits += 1
        return hits

    def route_silent(self, event: BusEvent) -> int:
        """前缀路由分发（不计数，测试用）."""
        prefix = event.event_type.split(".", 1)[0]
        hits = 0
        for _sub_id, (sub_prefix, handler) in list(self._subscriptions.items()):
            if sub_prefix == prefix:
                handler(event)
                hits += 1
        return hits

    def subscription_count(self) -> int:
        return len(self._subscriptions)

    def namespaces(self) -> tuple[str, ...]:
        """导出路由前缀集（≥7，V-6 关联断言）."""
        return BUS_EVENT_TYPES
