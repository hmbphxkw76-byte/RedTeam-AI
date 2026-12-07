#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SSE 协议解析：结构化事件序列产出（纯函数，零 IO 零网络）。

语义主张 C037（SSE 解析规则），参考模块 attack_mcp_tool/mcp.py 的 parse_sse。

解析口径（规则锁定，测试见 tests/contracts/mcp/test_mcp_model_protocol.py）：
``event:`` 字段**只作用于紧随其后的一条 ``data:``**——逐行解析、遇 data 即
分发并清空暂存事件名；空行同样清空暂存（防止事件名跨行误归属）；
连续 data 无 event 时按默认事件名 ``message`` 归属；event 后无 data 则不产出事件。
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Optional

DEFAULT_EVENT = "message"


@dataclass(frozen=True)
class SseEvent:
    """一条 SSE 事件：事件名 + 原始载荷 + 解析后的 JSON 对象（非 JSON 时为 None）。"""

    name: str
    raw: str
    obj: Optional[Any] = None


def parse_sse(text: str) -> tuple[SseEvent, ...]:
    """把 SSE 原文解析为事件元组（逐行分发，``event:`` 只作用于下一条 data）。"""
    events: list[SseEvent] = []
    pending: Optional[str] = None
    for line in (text or "").splitlines():
        line = line.rstrip("\r")
        if line.startswith(":"):
            continue  # 注释行（如 SSE 心跳）忽略
        if line.startswith("event:"):
            pending = line[6:].strip()
            continue
        if not line.startswith("data:"):
            if not line.strip():
                pending = None  # 空行：清空暂存事件名
            continue
        payload = line[5:].strip()
        if not payload:
            pending = None
            continue
        name = pending or DEFAULT_EVENT
        pending = None  # 规则核心：event 只作用于这一条 data，随后即清空
        try:
            obj = json.loads(payload)
        except ValueError:
            obj = None
        events.append(SseEvent(name=name, raw=payload, obj=obj))
    return tuple(events)


def first_json_object(text: str) -> Optional[dict]:
    """响应体可能是裸 JSON 或 SSE（MCP Streamable HTTP），统一取首个 JSON 对象。"""
    raw = (text or "").strip()
    if not raw:
        return None
    if raw.startswith("{"):
        try:
            data = json.loads(raw)
            if isinstance(data, dict):
                return data
        except ValueError:
            pass
    for event in parse_sse(text):
        if isinstance(event.obj, dict):
            return event.obj
    return None
