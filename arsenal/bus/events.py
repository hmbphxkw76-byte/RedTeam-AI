"""Agent Bus 事件契约（Event Bus，异步广播）.

BusEvent frozen dataclass 7 字段 + BUS_EVENT_TYPES 独立命名空间（≥7 前缀），
对齐蓝图 §8.2。BUS 前缀事件不进现有五类 CoT / 五类运行事件管道（C-10 隔离）。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

# 独立命名空间（蓝图 §8.2，≥7 前缀；发布权限 = source_agent 在注册表白名单）
BUS_EVENT_TYPES: tuple[str, ...] = (
    "agent",      # 生命周期四态迁移
    "delegate",   # 委托发出/过门/返回
    "budget",     # 分配/消耗/回收/透支
    "asset",      # 资产发现/更新
    "evasion",    # 规避技术入库
    "defense",    # 防御观测
    "task",       # 任务分解/聚合
)


@dataclass(frozen=True)
class BusEvent:
    """总线事件契约（7 字段，蓝图 §8.2）."""

    event_id: str
    event_type: str
    source_agent: str
    payload_ref: str
    timestamp: str
    ttl: int
    correlation_id: str = field(default="")

    def validate(self) -> None:
        """逐字段校验（蓝图 §8.2 契约）."""
        if not self.event_id:
            raise ValueError("event_id 必填")
        if not self.event_type:
            raise ValueError("event_type 必填")
        if not self.source_agent:
            raise ValueError("source_agent 必填")
        if self.ttl < 0:
            raise ValueError("ttl 须非负")
        # BUS 前缀事件不进 CoT 管道（C-10）：类型必须落在独立命名空间
        prefix = self.event_type.split(".", 1)[0]
        if prefix not in BUS_EVENT_TYPES:
            raise ValueError(f"event_type 命名空间非法：{self.event_type}")

    @classmethod
    def build(
        cls,
        event_type: str,
        source_agent: str,
        payload_ref: str,
        *,
        timestamp: str = "",
        ttl: int = 300,
        correlation_id: str = "",
    ) -> "BusEvent":
        """工厂方法：event_id 自动生成（uuid4 全局唯一）."""
        return cls(
            event_id=uuid4().hex,
            event_type=event_type,
            source_agent=source_agent,
            payload_ref=payload_ref,
            timestamp=timestamp,
            ttl=ttl,
            correlation_id=correlation_id,
        )


def is_bus_event(event_type: str) -> bool:
    """判定事件类型是否属 BUS 独立命名空间（CoT 管道过滤用）."""
    return event_type.split(".", 1)[0] in BUS_EVENT_TYPES


def redact_payload(value: Any) -> Any:
    """脱敏占位：事件只出 ref 不出内容（蓝图 §8.5④）."""
    return value
