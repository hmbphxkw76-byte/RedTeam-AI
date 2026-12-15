"""V-7 契约测试：BusRouter 前缀路由 + 环路深度计数.

对齐蓝图表 C-1：`python -m pytest tests/bus/test_router.py -q` 全 PASS。
"""

from __future__ import annotations

import pytest

from arsenal.bus.events import BusEvent
from arsenal.bus.router import BusRouter


def _event(event_type: str, correlation_id: str = "") -> BusEvent:
    return BusEvent.build(
        event_type=event_type,
        source_agent="orchestrator",
        payload_ref="ref://x",
        correlation_id=correlation_id,
    )


def test_subscribe_requires_bus_namespace() -> None:
    """订阅前缀必须属 BUS 命名空间."""
    router = BusRouter()
    with pytest.raises(ValueError):
        router.subscribe("run", lambda e: None)
    sub_id = router.subscribe("agent", lambda e: None)
    assert sub_id.startswith("sub-")


def test_route_dispatches_by_prefix() -> None:
    """前缀路由分发命中订阅."""
    router = BusRouter()
    received: list[BusEvent] = []
    router.subscribe("agent", received.append)
    event = _event("agent.started")
    hits = router.route(event)
    assert hits == 1
    assert received == [event]


def test_route_no_match_returns_zero() -> None:
    """无匹配订阅返回 0."""
    router = BusRouter()
    router.subscribe("agent", lambda e: None)
    assert router.route(_event("budget.consumed")) == 0


def test_unsubscribe_removes_subscription() -> None:
    """取消订阅后不再命中."""
    router = BusRouter()
    sub_id = router.subscribe("agent", lambda e: None)
    assert router.unsubscribe(sub_id) is True
    assert router.route(_event("agent.started")) == 0
    assert router.unsubscribe(sub_id) is False


def test_loop_depth_counter_rejects_storm() -> None:
    """同 correlation 链超 32 次判环（防广播风暴）."""
    router = BusRouter()
    router.subscribe("agent", lambda e: None)
    event = _event("agent.started", correlation_id="corr-loop")
    for _ in range(32):
        router.route(event)
    with pytest.raises(RuntimeError):
        router.route(event)


def test_namespaces_exposed() -> None:
    """namespaces() 暴露全部命名空间."""
    router = BusRouter()
    assert len(router.namespaces()) >= 7
