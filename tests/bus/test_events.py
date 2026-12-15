"""V-4/V-16 契约测试：BusEvent 7 字段与 7 命名空间.

对齐蓝图表 C-1 V-4/V-16：`python -m pytest tests/bus/test_events.py -q` 全 PASS。
"""

from __future__ import annotations

import pytest

from arsenal.bus.events import BUS_EVENT_TYPES, BusEvent, is_bus_event


def test_bus_event_field_count_seven() -> None:
    """BusEvent 字段数 = 7（蓝图 §8.2）."""
    fields = {
        "event_id",
        "event_type",
        "source_agent",
        "payload_ref",
        "timestamp",
        "ttl",
        "correlation_id",
    }
    assert set(BusEvent.__dataclass_fields__) == fields
    assert len(BusEvent.__dataclass_fields__) == 7


def test_bus_event_namespaces_seven() -> None:
    """BUS_EVENT_TYPES 命名空间数 = 7（蓝图 §8.2）."""
    assert len(BUS_EVENT_TYPES) == 7
    assert set(BUS_EVENT_TYPES) == {
        "agent",
        "delegate",
        "budget",
        "asset",
        "evasion",
        "defense",
        "task",
    }


def test_bus_event_validate_rejects_bad_type() -> None:
    """非法 event_type 校验拒绝."""
    event = BusEvent(
        event_id="e1",
        event_type="not.a.namespace",
        source_agent="recon-agent",
        payload_ref="ref://x",
        timestamp="2026-12-15T00:00:00Z",
        ttl=60,
    )
    with pytest.raises(ValueError):
        event.validate()


def test_bus_event_build_validates() -> None:
    """build 工厂产出即通过校验（event_id 自动生成）."""
    event = BusEvent.build(
        event_type="delegate.requested",
        source_agent="orchestrator",
        payload_ref="ref://req-1",
    )
    event.validate()  # 不抛异常即通过
    assert event.event_id  # uuid4 全局唯一
    assert event.event_type.startswith("delegate")


def test_is_bus_event_membership() -> None:
    """is_bus_event 判定命名空间成员."""
    assert is_bus_event("agent.lifecycle.started")
    assert not is_bus_event("run.started")
