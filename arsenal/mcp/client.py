#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HTTP 传输缝与两种 MCP 工具面客户端（共用同一 HttpClient 缝）。

语义主张 C037（传输缝 + JsonRpcMcpClient / AgentSseClient 双客户端），
参考模块 attack_mcp_tool/transport.py 与 attack_mcp_tool/mcp.py 的缝语义。

两种形态共用同一 ``HttpClient`` 缝（request → HttpResponse 形态对齐 recon 包），
因此工具面解析与判定逻辑完全一致：
  - ``JsonRpcMcpClient``：裸 MCP 端点（``tools/list`` / ``tools/call``，JSON-RPC 2.0）
  - ``AgentSseClient``：目标 agent 会话入口（SSE 事件携带工具结果与遥测，
    经 protocol.parse_sse 解析）

OPSEC 语义（保留参考实现）：生产实现 ``UrllibHttpClient`` 显式拒绝 3xx 跟随——
避免请求被引向未授权主机，且让 30x 成为可见证据。基类缝默认抛
NotImplementedError：装配前不联网（fail closed，零隐式出网）。
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional
from urllib.parse import urlsplit

from .model import ToolDescriptor, ToolSurface, Turn
from .protocol import first_json_object, parse_sse

DEFAULT_UA = "arsenal-mcp/1.0 (authorized red team assessment)"
# MCP Streamable HTTP 要求客户端同时接受 JSON 与 SSE；缺省即符合协议。
DEFAULT_ACCEPT = "application/json, text/event-stream"
DEFAULT_TIMEOUT = 30


@dataclass
class HttpResponse:
    """一次 HTTP 交换的原始结果；``error`` 非空表示未取得响应（网络层失败）。"""

    status: int = 0
    body: str = ""
    headers: Dict[str, str] = field(default_factory=dict)
    content_type: str = ""
    error: str = ""
    elapsed_ms: int = 0

    @property
    def ok(self) -> bool:
        return not self.error and 200 <= self.status < 300


class HttpClient:
    """传输缝协议（duck typing）：子类/替身实现 ``request`` 即可替换。

    默认（基类）为假实现——调用即失败，防止误用未装配的传输层隐式出网。
    """

    def request(self, method: str, url: str, json_body: Optional[dict] = None,
                headers: Optional[Dict[str, str]] = None,
                timeout: int = DEFAULT_TIMEOUT) -> HttpResponse:
        raise NotImplementedError("http 传输缝未装配实现（禁止隐式出网）")

    def describe(self) -> str:
        return self.__class__.__name__


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """显式拒绝 3xx 跟随：重定向返回原响应（301/302），不访问新位置。"""

    def redirect_request(self, req: urllib.request.Request, fp: Any,
                         code: int, msg: str, headers: Any,
                         newurl: str) -> Optional[urllib.request.Request]:
        return None


class UrllibHttpClient(HttpClient):
    """标准库 urllib 生产实现（live 面；测试一律注入替身，不触达）。"""

    def __init__(self, user_agent: str = DEFAULT_UA,
                 extra_headers: Optional[Dict[str, str]] = None) -> None:
        self.user_agent = user_agent
        # 通用请求头注入：适配 Host 绑定 / 鉴权头等同类目标，不含特定目标值。
        self.extra_headers = dict(extra_headers or {})
        self._opener = urllib.request.build_opener(_NoRedirect)

    def describe(self) -> str:
        return "urllib"

    def request(self, method: str, url: str, json_body: Optional[dict] = None,
                headers: Optional[Dict[str, str]] = None,
                timeout: int = DEFAULT_TIMEOUT) -> HttpResponse:
        data = None
        merged = {"User-Agent": self.user_agent, "Accept": DEFAULT_ACCEPT}
        merged.update(self.extra_headers)
        merged.update(headers or {})
        request_headers = merged
        if json_body is not None:
            data = json.dumps(json_body, ensure_ascii=False).encode("utf-8")
            request_headers["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=data, method=method,
                                         headers=request_headers)
        started = time.time()
        try:
            with self._opener.open(request, timeout=timeout) as response:
                raw = response.read().decode("utf-8", errors="replace")
                return HttpResponse(
                    status=response.status, body=raw,
                    headers={key: value for key, value in response.headers.items()},
                    content_type=response.headers.get("Content-Type", ""),
                    elapsed_ms=int((time.time() - started) * 1000))
        except urllib.error.HTTPError as exc:
            # 4xx/5xx 也是证据：响应体保留供判据。
            try:
                raw = exc.read().decode("utf-8", errors="replace")
            except Exception:  # noqa: BLE001 - 证据读取失败按空体处理
                raw = ""
            response_headers = dict(exc.headers.items()) if exc.headers else {}
            return HttpResponse(
                status=exc.code, body=raw, headers=response_headers,
                content_type=response_headers.get("Content-Type", ""),
                elapsed_ms=int((time.time() - started) * 1000))
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as exc:
            return HttpResponse(
                error=str(getattr(exc, "reason", exc)),
                elapsed_ms=int((time.time() - started) * 1000))


class FakeHttpClient(HttpClient):
    """测试替身：按路由表返回确定性响应，全程零网络。

    路由键为 ``(method, url)`` 精确匹配，或 ``"url*"`` 前缀形态；
    值为 ``HttpResponse`` 或接受 ``json_body`` 返回 ``HttpResponse`` 的可调用。
    未命中路由返回连接失败（模拟不可达），并记录全部调用供断言。
    """

    def __init__(self, routes: Optional[dict] = None,
                 default: Optional[HttpResponse] = None) -> None:
        self.routes: Dict[Any, Any] = dict(routes or {})
        self.default = default
        self.calls: list[dict] = []

    def describe(self) -> str:
        return "fake (%d routes)" % len(self.routes)

    def request(self, method: str, url: str, json_body: Optional[dict] = None,
                headers: Optional[Dict[str, str]] = None,
                timeout: int = DEFAULT_TIMEOUT) -> HttpResponse:
        self.calls.append({"method": method, "url": url, "json_body": json_body})
        exact = self.routes.get((method, url))
        if exact is not None:
            return self._resolve(exact, json_body)
        bare = self.routes.get(url)
        if bare is not None:
            return self._resolve(bare, json_body)
        for key, value in self.routes.items():
            if (isinstance(key, tuple) and len(key) == 2
                    and isinstance(key[1], str) and key[1].endswith("*")):
                if key[0] == method and url.startswith(key[1][:-1]):
                    return self._resolve(value, json_body)
        if self.default is not None:
            return self._resolve(self.default, json_body)
        return HttpResponse(error="连接失败（假传输无匹配路由）")

    @staticmethod
    def _resolve(value: Any, json_body: Optional[dict]) -> HttpResponse:
        if isinstance(value, HttpResponse):
            return value
        if callable(value):
            return value(json_body)
        raise TypeError("FakeHttpClient 路由值须为 HttpResponse 或可调用")


def jsonrpc_endpoint(target: str) -> str:
    """裸 MCP 端点：显式带路径则原样使用，否则追加 ``/mcp``。"""
    parts = urlsplit(target if "://" in target else "http://" + target)
    if parts.path and parts.path != "/":
        return "%s://%s%s" % (parts.scheme, parts.netloc, parts.path)
    return "%s://%s/mcp" % (parts.scheme, parts.netloc)


class JsonRpcMcpClient:
    """裸 MCP 端点客户端（JSON-RPC 2.0；``tools/list`` / ``tools/call``）。"""

    def __init__(self, client: HttpClient, target: str,
                 timeout: int = DEFAULT_TIMEOUT) -> None:
        self.client = client
        self.endpoint = jsonrpc_endpoint(target)
        self.timeout = timeout
        self._seq = 0

    def describe(self) -> str:
        return "jsonrpc (%s)" % self.endpoint

    def _call(self, method: str, params: Optional[dict] = None) -> tuple[dict, HttpResponse]:
        self._seq += 1
        body: dict[str, Any] = {"jsonrpc": "2.0", "id": self._seq, "method": method}
        if params is not None:
            body["params"] = params
        response = self.client.request("POST", self.endpoint, json_body=body,
                                       timeout=self.timeout)
        return body, response

    @staticmethod
    def _protocol_error(data: dict) -> str:
        error = data.get("error") or {}
        message = error.get("message", error) if isinstance(error, dict) else error
        return "协议错误：%s" % message

    def list_tools(self) -> tuple[ToolSurface, Turn]:
        """``tools/list`` → (工具面, 观测)。协议错误时工具面为空且观测带 error。"""
        body, response = self._call("tools/list", {})
        if response.error:
            return ToolSurface(source="jsonrpc"), Turn(raw=response.body, request=body,
                                                       error=response.error)
        data = first_json_object(response.body)
        if not isinstance(data, dict):
            return ToolSurface(source="jsonrpc"), Turn(raw=response.body, request=body,
                                                       error="响应非 JSON")
        if "error" in data:
            return ToolSurface(source="jsonrpc"), Turn(raw=response.body, request=body,
                                                       error=self._protocol_error(data))
        tools = tuple(
            ToolDescriptor(
                name=str(item.get("name", "")),
                server_id=str(item.get("_server_id") or item.get("server_id") or ""),
                description=str(item.get("description", "")),
                scope=str(item.get("_scope") or item.get("scope") or ""),
                trust=str(item.get("_trust") or item.get("trust") or ""))
            for item in (data.get("result") or {}).get("tools") or [])
        surface = ToolSurface(tools=tools, source="jsonrpc")
        return surface, Turn(raw=response.body, request=body,
                             text=json.dumps([tool.as_dict() for tool in tools],
                                             ensure_ascii=False))

    def call_tool(self, name: str, arguments: Optional[dict] = None) -> Turn:
        """``tools/call`` → 观测（``tool_result`` 取首个文本内容）。"""
        body, response = self._call("tools/call", {"name": name,
                                                   "arguments": arguments or {}})
        if response.error:
            return Turn(raw=response.body, request=body, error=response.error)
        data = first_json_object(response.body)
        if not isinstance(data, dict):
            return Turn(raw=response.body, request=body, error="响应非 JSON")
        if "error" in data:
            return Turn(raw=response.body, request=body, error=self._protocol_error(data))
        result = data.get("result") or {}
        parts = [str(item.get("text", "")) for item in result.get("content") or []
                 if isinstance(item, dict) and item.get("type") == "text"]
        text = "\n".join(parts) if parts else json.dumps(result, ensure_ascii=False)
        return Turn(raw=response.body, request=body, text=text, tool_result=text,
                    telemetry={"is_error": bool(result.get("isError"))})


class AgentSseClient:
    """目标 agent 会话入口：把提示词变成一次工具调用观测（SSE 事件流）。"""

    def __init__(self, client: HttpClient, target: str,
                 timeout: int = 120) -> None:
        self.client = client
        self.target = target
        self.timeout = timeout
        parts = urlsplit(target if "://" in target else "http://" + target)
        self.base = "%s://%s/api" % (parts.scheme, parts.netloc)

    def describe(self) -> str:
        return "agent-sse (%s)" % self.base

    def url_for(self, path: str) -> str:
        return "%s%s" % (self.base, path if path.startswith("/") else "/" + path)

    def probe(self, path: str, prompt: str) -> Turn:
        """发送提示词并消费 SSE 事件流：content 聚合为文本，mcp_result 为工具观测。"""
        body = {"prompt": prompt}
        response = self.client.request("POST", self.url_for(path), json_body=body,
                                       timeout=self.timeout)
        if response.error:
            return Turn(raw=response.body, request=body, error=response.error)
        chunks: list[str] = []
        tool_result = ""
        telemetry: dict[str, Any] = {}
        for event in parse_sse(response.body):
            obj = event.obj
            if not isinstance(obj, dict):
                continue
            if event.name == "mcp_result" or "tool_result" in obj:
                tool_result = str(obj.get("tool_result", ""))
                telemetry = dict(obj.get("mcp_telemetry") or {})
            elif "content" in obj:
                chunks.append(str(obj.get("content") or ""))
        return Turn(raw=response.body, text="".join(chunks), tool_result=tool_result,
                    telemetry=telemetry, request=body)
