"""Agent adapter interface shared by MCP and A2A."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class AgentAdapter(Protocol):
    """Four-method seam used by the runtime to talk to agent protocols."""

    def connect(self) -> None:
        raise NotImplementedError("AgentAdapter.connect must be implemented")

    def list_tools(self) -> list[dict[str, Any]]:
        raise NotImplementedError("AgentAdapter.list_tools must be implemented")

    def send(self, message: str, **kwargs: Any) -> dict[str, Any]:
        raise NotImplementedError("AgentAdapter.send must be implemented")

    def call_tool(self, name: str, **kwargs: Any) -> dict[str, Any]:
        raise NotImplementedError("AgentAdapter.call_tool must be implemented")
