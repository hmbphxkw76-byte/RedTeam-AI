"""T06/T11 seam: protocol adapters are registered only when declared."""

from __future__ import annotations

from types import SimpleNamespace

from ai300_core.adapters import A2AAdapter, MCPAdapter, build_adapters
from ai300_core.models import TargetProfile
from ai300_core.tools import ToolRegistry


def _target(**metadata: object) -> TargetProfile:
    return TargetProfile(name="lab", demo=True, metadata=metadata)


def test_mcp_tools_registered_and_callable() -> None:
    def echo(**kwargs: object) -> SimpleNamespace:
        return SimpleNamespace(ok=True, text=str(kwargs.get("text", "")))

    target = _target(mcp={"endpoint": "http://192.0.2.10/mcp", "tools": {"echo": echo}})
    registry = ToolRegistry()
    adapters = build_adapters(target, registry)

    assert len(adapters) == 1
    assert isinstance(adapters[0], MCPAdapter)
    assert "echo" in registry.names()
    observation = registry.call("echo", text="ping")
    assert observation.ok is True
    assert observation.text == "ping"


def test_a2a_absent_by_default() -> None:
    registry = ToolRegistry()
    assert build_adapters(_target(), registry) == []
    assert registry.names() == ()

    mcp_only = build_adapters(
        _target(mcp={"endpoint": "http://192.0.2.10/mcp"}), registry
    )
    assert len(mcp_only) == 1
    assert not any(isinstance(adapter, A2AAdapter) for adapter in mcp_only)


def test_a2a_falls_back_to_stream_when_send_fails() -> None:
    def transport(method: str, payload: dict[str, object]) -> dict[str, object]:
        if method == "message/send":
            raise RuntimeError("method not found")
        return {"method": method, "ok": True}

    target = _target(a2a={"endpoint": "http://192.0.2.10/a2a"})
    adapters = build_adapters(target, None, a2a_transport=transport)
    assert len(adapters) == 1
    adapter = adapters[0]
    assert isinstance(adapter, A2AAdapter)
    result = adapter.send("hello")
    assert result["method"] == "message/stream"
    assert adapter.last_method == "message/stream"


def test_mcp_initialize_unsupported_uses_sessionless_mode() -> None:
    def transport(method: str, payload: dict[str, object]) -> dict[str, object]:
        if method == "initialize":
            raise RuntimeError("initialize unsupported")
        return {"tools": []}

    adapter = MCPAdapter(endpoint="http://192.0.2.10/mcp", transport=transport)
    tools = adapter.list_tools()
    assert tools == []
    assert adapter.sessionless is True
