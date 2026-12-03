"""Agent protocol adapters, registered only when the target declares them."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from .a2a import A2AAdapter, A2AError
from .base import AgentAdapter
from .mcp import MCPAdapter

Request = Callable[[str, dict[str, Any]], dict[str, Any]]


def _declared(target: Any, name: str) -> dict[str, Any] | None:
    metadata = getattr(target, "metadata", None)
    value = metadata.get(name) if isinstance(metadata, Mapping) else None
    if value is None and isinstance(metadata, Mapping):
        value = metadata.get(f"{name}_endpoint")
    if value is None:
        value = getattr(target, name, None)
    if value is None:
        return None
    if isinstance(value, Mapping):
        return dict(value)
    return {"endpoint": str(value)}


def build_adapters(
    target: Any,
    registry: Any = None,
    *,
    mcp_transport: Request | None = None,
    a2a_transport: Request | None = None,
) -> list[AgentAdapter]:
    adapters: list[AgentAdapter] = []
    mcp_cfg = _declared(target, "mcp")
    if mcp_cfg:
        mcp = MCPAdapter(
            endpoint=str(mcp_cfg.get("endpoint", "")),
            tools=mcp_cfg.get("tools") or {},
            transport=mcp_transport,
        )
        adapters.append(mcp)
        if registry is not None:
            mcp.register_tools(registry)
    a2a_cfg = _declared(target, "a2a")
    if a2a_cfg:
        adapters.append(
            A2AAdapter(endpoint=str(a2a_cfg.get("endpoint", "")), transport=a2a_transport)
        )
    return adapters


__all__ = [
    "A2AAdapter",
    "A2AError",
    "AgentAdapter",
    "MCPAdapter",
    "build_adapters",
]
