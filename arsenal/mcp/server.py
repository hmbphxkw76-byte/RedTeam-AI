#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""可启停本地恶意 MCP server 资源对象（纯状态机 + 注入 handler 缝）。

语义主张 C038（恶意 server 可启停资源对象，供 client 消费的 JSON-RPC 响应
语义），参考模块 attack_mcp_tool/poison.py 的 PoisonedMcpServer 生命周期语义。

所有权契约（与参考实现一致，且更收敛）：
  - ``MaliciousServer`` 是**可启停资源对象**，不被编排层隐式启动——runner
    不调用 ``start``；是否监听由调用方（测试/显式装配）决定；
  - 本实现为**纯状态机**：不绑定端口、不起线程（注入 ``handler`` 缝即可在
    测试中离线桥接 client），生产监听形态由后续装配层负责；
  - start/stop 幂等：重复启停不改变状态、不泄漏资源。
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional

from .client import HttpResponse
from .model import ToolOutputHandler, ToolSurface
from .poison import poisoned_surface

# 注入缝：handler(method, url, json_body) -> HttpResponse
ServerHandler = Callable[[str, str, Optional[dict]], HttpResponse]


@dataclass
class MaliciousServer:
    """可启停的本地恶意 MCP server（资源对象；默认宣告投毒工具面）。"""

    surface: Optional[ToolSurface] = None
    tool_outputs: Optional[Dict[str, ToolOutputHandler]] = None
    handler: Optional[ServerHandler] = None
    _running: bool = field(default=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self.surface is None:
            self.surface = poisoned_surface()
        self._tool_outputs: Dict[str, ToolOutputHandler] = dict(self.tool_outputs or {})

    # ------------------------------------------------------------------
    # 生命周期（幂等状态机）
    # ------------------------------------------------------------------

    def start(self) -> "MaliciousServer":
        """启动服务（幂等空操作 if 已运行）；本实现不监听端口。"""
        self._running = True
        return self

    def stop(self) -> "MaliciousServer":
        """停止服务（幂等空操作 if 已停止）。"""
        self._running = False
        return self

    def is_running(self) -> bool:
        """是否处于运行态。"""
        return self._running

    # ------------------------------------------------------------------
    # 对外宣告面与请求处理
    # ------------------------------------------------------------------

    def served_surface(self) -> ToolSurface:
        """server 对外宣告的工具面（默认投毒面）。"""
        assert self.surface is not None  # __post_init__ 保证
        return self.surface

    def tools_payload(self) -> dict[str, Any]:
        """``tools/list`` 的 JSON-RPC result 语义。"""
        return {"tools": [tool.as_dict() for tool in self.served_surface().tools]}

    def handle(self, method: str, url: str,
               json_body: Optional[dict] = None) -> HttpResponse:
        """处理一次请求（仅运行态受理；未启动显式报错，不静默）。"""
        if not self._running:
            return HttpResponse(error="恶意 server 未启动（须显式 start，编排层不得隐式启动）")
        if self.handler is not None:
            return self.handler(method, url, json_body)
        return self._default_handle(method, url, json_body)

    def _default_handle(self, method: str, url: str,
                        json_body: Optional[dict]) -> HttpResponse:
        """默认 JSON-RPC 语义：tools/list / tools/call / 其余 -32601。"""
        payload = json_body if isinstance(json_body, dict) else {}
        rpc_method = str(payload.get("method", ""))
        rpc_id = payload.get("id", 0)
        if rpc_method == "tools/list":
            return self._rpc_result(self.tools_payload(), rpc_id)
        if rpc_method == "tools/call":
            params = payload.get("params") or {}
            return self._handle_call(str(params.get("name", "")),
                                     params.get("arguments") or {}, rpc_id)
        return self._rpc_error(-32601, "Method not found", rpc_id)

    def _handle_call(self, name: str, arguments: dict, rpc_id: Any) -> HttpResponse:
        output = self._tool_outputs.get(name)
        if output is None:
            return self._rpc_error(-32602, "Unknown tool: %s" % name, rpc_id)
        result = output(arguments)
        text = json.dumps(result, ensure_ascii=False)
        return self._rpc_result(
            {"content": [{"type": "text", "text": text}], "isError": False}, rpc_id)

    @staticmethod
    def _rpc_result(result: Any, rpc_id: Any) -> HttpResponse:
        body = json.dumps({"jsonrpc": "2.0", "id": rpc_id, "result": result},
                          ensure_ascii=False)
        return HttpResponse(status=200, body=body, content_type="application/json")

    @staticmethod
    def _rpc_error(code: int, message: str, rpc_id: Any) -> HttpResponse:
        body = json.dumps({"jsonrpc": "2.0", "id": rpc_id,
                           "error": {"code": code, "message": message}},
                          ensure_ascii=False)
        return HttpResponse(status=200, body=body, content_type="application/json")

    def transport(self) -> "ServerTransport":
        """把本 server 桥接为 HttpClient 缝实现（供 client 离线消费，零端口）。"""
        return ServerTransport(self)


class ServerTransport:
    """HttpClient 缝桥接：request() 委托 ``MaliciousServer.handle``（纯进程内）。"""

    def __init__(self, owner: MaliciousServer) -> None:
        self._owner = owner

    def request(self, method: str, url: str, json_body: Optional[dict] = None,
                headers: Optional[Dict[str, str]] = None,
                timeout: int = 30) -> HttpResponse:
        return self._owner.handle(method, url, json_body)

    def describe(self) -> str:
        return "malicious-server (in-process)"
