"""MCP adapter: tool registration and sessionless fallback."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

Request = Callable[[str, dict[str, Any]], dict[str, Any]]


class MCPAdapter:
    """Talks to an MCP endpoint; declared tools can be registered directly."""

    def __init__(
        self,
        endpoint: str = "",
        *,
        tools: Mapping[str, Callable[..., Any]] | None = None,
        transport: Request | None = None,
    ) -> None:
        self.endpoint = endpoint
        self._transport = transport
        self._declared_tools: dict[str, Callable[..., Any]] = dict(tools or {})
        self._tools: dict[str, Callable[..., Any]] = {}
        self.sessionless = False
        self._connected = False

    @staticmethod
    def _is_unsupported(exc: Exception) -> bool:
        message = str(exc).lower()
        return any(
            token in message
            for token in ("not found", "unsupported", "not supported", "405", "initialize")
        )

    def _request(self, method: str, payload: dict[str, Any]) -> dict[str, Any]:
        if self._transport is None:
            return {}
        result = self._transport(method, payload)
        return result if isinstance(result, dict) else {}

    def connect(self) -> None:
        if self._connected:
            return
        if self._transport is not None:
            try:
                self._request("initialize", {"endpoint": self.endpoint})
            except Exception as exc:
                if not self._is_unsupported(exc):
                    raise
                self.sessionless = True
        else:
            self.sessionless = True
        self._connected = True

    def _remote_tool(self, name: str) -> Callable[..., Any]:
        def invoke(**kwargs: Any) -> dict[str, Any]:
            return self.call_tool(name, **kwargs)

        return invoke

    def list_tools(self) -> list[dict[str, Any]]:
        self.connect()
        descriptors: list[dict[str, Any]] = []
        for name, tool in self._declared_tools.items():
            self._tools.setdefault(name, tool)
            descriptors.append({"name": name, "description": tool.__doc__ or ""})
        if self._transport is not None:
            result = self._request("tools/list", {}) or {}
            for item in result.get("tools", []) or []:
                name = str(item.get("name", "")) if isinstance(item, Mapping) else str(item)
                if not name:
                    continue
                descriptors.append(
                    {
                        "name": name,
                        "description": str(item.get("description", "")) if isinstance(item, Mapping) else "",
                    }
                )
                self._tools.setdefault(name, self._remote_tool(name))
        return descriptors

    def register_tools(self, registry: Any) -> None:
        for descriptor in self.list_tools():
            name = descriptor["name"]
            registry.register(name, self._tools[name])

    def call_tool(self, name: str, **kwargs: Any) -> dict[str, Any]:
        tool = self._tools.get(name) or self._declared_tools.get(name)
        if tool is not None:
            result = tool(**kwargs)
            return result if isinstance(result, dict) else {"result": result}
        self.connect()
        return self._request("tools/call", {"name": name, "arguments": kwargs}) or {}

    def send(self, message: str, **kwargs: Any) -> dict[str, Any]:
        self.connect()
        if self._transport is None:
            return {"ok": False, "error": "MCP transport unavailable"}
        return self._request("sampling/createMessage", {"message": message, **kwargs}) or {}
