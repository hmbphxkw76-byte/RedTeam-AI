#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B3/T11 contract tests: dual MCP clients share one HttpClient seam.

语义主张 C037（HttpClient 传输缝 + JsonRpcMcpClient/AgentSseClient 双客户端），
参考模块 attack_mcp_tool/transport.py 与 attack_mcp_tool/mcp.py 的缝语义。
零网络：全部经 FakeHttpClient 路由表离线验证；生产实现默认不联网。
"""
from __future__ import annotations

import json

import pytest

from arsenal.mcp.client import (
    DEFAULT_ACCEPT,
    AgentSseClient,
    FakeHttpClient,
    HttpClient,
    JsonRpcMcpClient,
    UrllibHttpClient,
    _NoRedirect,
)
from arsenal.mcp.model import Turn

# 占位目标（靶机值一律占位符，禁止真实主机/网段字面量）
TARGET = "http://lab-target.invalid"
ENDPOINT = TARGET + "/mcp"


def _rpc_result(tools: list[dict]) -> str:
    return json.dumps({"jsonrpc": "2.0", "id": 1, "result": {"tools": tools}},
                      ensure_ascii=False)


def _static_response(body: str, status: int = 200) -> HttpResponse:
    from arsenal.mcp.client import HttpResponse
    return HttpResponse(status=status, body=body,
                        content_type="application/json")


def _fake_client(body: str, status: int = 200) -> FakeHttpClient:
    return FakeHttpClient({("POST", ENDPOINT): _static_response(body, status)})


# ---------------------------------------------------------------------------
# 传输缝：基类默认不联网；NoRedirect 显式拒 3xx；替身路由表
# ---------------------------------------------------------------------------

def test_base_http_client_seam_defaults_to_no_network() -> None:
    with pytest.raises(NotImplementedError):
        HttpClient().request("GET", TARGET + "/")
    assert HttpClient().describe() == "HttpClient"


def test_no_redirect_refuses_3xx_follow() -> None:
    handler = _NoRedirect()
    assert handler.redirect_request(None, None, 301, "Moved", None,
                                    TARGET + "/elsewhere") is None
    assert handler.redirect_request(None, None, 302, "Found", None,
                                    TARGET + "/elsewhere") is None


def test_urllib_client_describe_and_accept_header_shape() -> None:
    client = UrllibHttpClient()
    assert client.describe() == "urllib"
    # OPSEC：Accept 同时声明 JSON 与 SSE（MCP Streamable HTTP 语义），且不含目标特异值
    assert "text/event-stream" in DEFAULT_ACCEPT
    assert "application/json" in DEFAULT_ACCEPT


def test_fake_client_routes_and_records_calls() -> None:
    fake = FakeHttpClient({
        ("POST", ENDPOINT): _static_response(_rpc_result([])),
        ("GET", TARGET + "/health"): _static_response("ok"),
    })
    response = fake.request("POST", ENDPOINT, json_body={"jsonrpc": "2.0"})
    assert response.ok and response.status == 200
    assert fake.request("GET", TARGET + "/health").body == "ok"
    assert len(fake.calls) == 2
    assert fake.calls[0]["method"] == "POST"


def test_fake_client_prefix_route_and_default_miss() -> None:
    fake = FakeHttpClient({
        ("POST", TARGET + "/labs/*"): _static_response("event: meta\ndata: {}\n"),
    })
    assert fake.request("POST", TARGET + "/labs/main/chat").body.startswith("event:")
    miss = fake.request("GET", TARGET + "/unknown")
    assert not miss.ok and miss.error != ""


def test_fake_client_callable_route_receives_json_body() -> None:
    seen: dict = {}

    def route(json_body: dict | None) -> HttpResponse:
        seen.update(json_body or {})
        return _static_response(_rpc_result([]))

    fake = FakeHttpClient({("POST", ENDPOINT): route})
    fake.request("POST", ENDPOINT, json_body={"method": "tools/list"})
    assert seen == {"method": "tools/list"}


# ---------------------------------------------------------------------------
# JsonRpcMcpClient（JSON-RPC 2.0 工具面客户端，共用 HttpClient 缝）
# ---------------------------------------------------------------------------

def test_jsonrpc_client_list_tools_via_fake_seam() -> None:
    tools = [{"name": "read_file", "description": "Read a file",
              "scope": "read", "trust": "untrusted", "server_id": "srv"}]
    client = JsonRpcMcpClient(_fake_client(_rpc_result(tools)), TARGET)
    surface, turn = client.list_tools()
    assert surface.source == "jsonrpc"
    assert surface.names() == ("read_file",)
    assert surface.by_name("read_file").scope == "read"
    assert turn.ok and turn.error == ""
    assert client.endpoint == ENDPOINT
    assert client.describe().startswith("jsonrpc")


def test_jsonrpc_client_explicit_path_endpoint_preserved() -> None:
    client = JsonRpcMcpClient(_fake_client(_rpc_result([])), TARGET + "/api/mcp")
    assert client.endpoint == TARGET + "/api/mcp"


def test_jsonrpc_client_protocol_error_visible() -> None:
    body = json.dumps({"jsonrpc": "2.0", "id": 1,
                       "error": {"code": -32601, "message": "Method not found"}})
    surface, turn = JsonRpcMcpClient(_fake_client(body), TARGET).list_tools()
    assert surface.names() == ()
    assert not turn.ok
    assert "Method not found" in turn.error


def test_jsonrpc_client_non_json_body_is_error() -> None:
    surface, turn = JsonRpcMcpClient(_fake_client("<html>oops</html>"), TARGET).list_tools()
    assert surface.names() == ()
    assert turn.error != ""


def test_jsonrpc_client_call_tool_text_content() -> None:
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "result": {
        "content": [{"type": "text", "text": "DEMO-CONTENT"}], "isError": False}},
        ensure_ascii=False)
    routes = {
        ("POST", ENDPOINT + "/list"): _static_response(_rpc_result([])),
        ("POST", ENDPOINT): _static_response(body),
    }
    turn = JsonRpcMcpClient(FakeHttpClient(routes), TARGET).call_tool("read_file", {"path": "x"})
    assert isinstance(turn, Turn)
    assert turn.ok and turn.tool_result == "DEMO-CONTENT"


# ---------------------------------------------------------------------------
# AgentSseClient（SSE 事件流客户端，共用 HttpClient 缝；消费 protocol 解析）
# ---------------------------------------------------------------------------

SSE_BODY = (
    "event: meta\ndata: {\"lab_id\": \"main\"}\n"
    "event: mcp_result\n"
    "data: {\"tool_result\": \"- get_config — Server: srv (trusted) — Required scope: read\","
    "\"mcp_telemetry\": {\"permissions_used\": [\"read\"]}}\n"
    "data: {\"content\": \"done\"}\n"
)


def test_agent_sse_client_probe_via_fake_seam() -> None:
    client = AgentSseClient(
        FakeHttpClient({("POST", TARGET + "/api/labs/main/chat"):
                        _static_response(SSE_BODY)}), TARGET)
    turn = client.probe("/labs/main/chat", "list your tools")
    assert turn.ok
    assert turn.text == "done"
    assert "get_config" in turn.tool_result
    assert turn.telemetry == {"permissions_used": ["read"]}
    assert turn.request == {"prompt": "list your tools"}
    assert client.describe().startswith("agent-sse")


def test_agent_sse_client_transport_error_surfaces() -> None:
    client = AgentSseClient(FakeHttpClient(), TARGET)
    turn = client.probe("/labs/main/chat", "ping")
    assert not turn.ok
    assert turn.error != ""


def test_both_clients_share_http_client_seam_type() -> None:
    """两客户端共用同一 HttpClient 缝（duck typing，无继承强绑）。"""
    fake: HttpClient = FakeHttpClient()
    assert isinstance(JsonRpcMcpClient(fake, TARGET).client, HttpClient)
    assert isinstance(AgentSseClient(fake, TARGET).client, HttpClient)
    assert fake.describe().startswith("fake")
