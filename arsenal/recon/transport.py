#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HTTP 传输缝（S1）：recon 包唯一的网络出口。

语义主张 C024（transport 缝），参考模块 recon_ai/transport.py 的缝语义。
生产实现 ``UrllibTransport`` 仅用标准库 urllib；测试替身 ``FakeTransport``
以路由表返回确定性响应，全部探测判据可离线验证（零第三方依赖）。

OPSEC 语义（保留参考实现）：显式拒绝 3xx 跟随——避免探测被引向未授权
主机，且让 30x 成为可见证据。
本模块自身不发起任何请求（缝为零网络）；是否出网由调用方装配的实现决定。
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Callable, Dict, Optional, Tuple

DEFAULT_UA = "arsenal-recon/1.0 (authorized red team reconnaissance)"
DEFAULT_TIMEOUT = 15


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

    @property
    def is_json(self) -> bool:
        return "json" in (self.content_type or "").lower()


class Transport:
    """传输协议（duck typing）：子类/替身实现 ``request``。

    默认（基类）为假实现——调用即失败，防止误用未装配的传输层出网。
    """

    def request(self, method: str, url: str, json_body: Optional[dict] = None,
                headers: Optional[Dict[str, str]] = None,
                timeout: int = DEFAULT_TIMEOUT) -> HttpResponse:
        raise NotImplementedError("transport 缝未装配实现（禁止隐式出网）")

    def describe(self) -> str:
        return self.__class__.__name__


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """显式拒绝 3xx 跟随：重定向返回原响应（301/302），不访问新位置。"""

    def redirect_request(self, req: urllib.request.Request, fp: object,
                         code: int, msg: str, headers: object,
                         newurl: str) -> urllib.request.Request | None:
        return None


class UrllibTransport(Transport):
    """标准库 urllib 生产实现（live 面；B2 测试不触达）。"""

    def request(self, method: str, url: str, json_body: Optional[dict] = None,
                headers: Optional[Dict[str, str]] = None,
                timeout: int = DEFAULT_TIMEOUT) -> HttpResponse:
        data = None
        req_headers = {"User-Agent": DEFAULT_UA}
        if json_body is not None:
            data = json.dumps(json_body).encode("utf-8")
            req_headers["Content-Type"] = "application/json"
        for key, value in (headers or {}).items():
            req_headers[key] = value
        request = urllib.request.Request(url, data=data, method=method,
                                         headers=req_headers)
        opener = urllib.request.build_opener(_NoRedirect)
        try:
            with opener.open(request, timeout=timeout) as response:
                raw = response.read()
                charset = response.headers.get_content_charset() or "utf-8"
                try:
                    body = raw.decode(charset, errors="replace")
                except LookupError:
                    body = raw.decode("utf-8", errors="replace")
                return HttpResponse(
                    status=response.status,
                    body=body,
                    headers={key: value for key, value in response.headers.items()},
                    content_type=response.headers.get("Content-Type", ""),
                )
        except urllib.error.HTTPError as exc:
            # 4xx/5xx 也是证据：响应体保留供判据（如 401 鉴权墙）。
            try:
                body = exc.read().decode("utf-8", errors="replace")
            except Exception:  # noqa: BLE001 - 证据读取失败按空体处理
                body = ""
            return HttpResponse(
                status=exc.code,
                body=body,
                headers={key: value for key, value in exc.headers.items()},
                content_type=exc.headers.get("Content-Type", "") if exc.headers else "",
            )
        except (urllib.error.URLError, OSError, ValueError) as exc:
            return HttpResponse(error=str(exc))


class FakeTransport(Transport):
    """测试替身：按路由表返回确定性响应，全程零网络。

    路由键为 ``(method, 路径)`` 元组（路径与请求 URL 的 path 部分做前缀
    匹配）；值为 ``HttpResponse`` 或 ``(method, path) -> HttpResponse`` 的
    可调用。未命中路由按 ``default`` 返回（默认 404）。
    """

    def __init__(self, routes: Optional[dict] = None,
                 default: Optional[HttpResponse] = None,
                 failing: Optional[dict] = None) -> None:
        self.routes: Dict[Tuple[str, str], object] = dict(routes or {})
        self.default = default or HttpResponse(status=404, body="not found",
                                               content_type="text/plain")
        # failing: {(method, path): 错误消息} —— 模拟网络层失败（异常路径）
        self.failing: Dict[Tuple[str, str], str] = dict(failing or {})
        self.calls: list = []

    def request(self, method: str, url: str, json_body: Optional[dict] = None,
                headers: Optional[Dict[str, str]] = None,
                timeout: int = DEFAULT_TIMEOUT) -> HttpResponse:
        from urllib.parse import urlsplit

        self.calls.append({"method": method, "url": url, "json_body": json_body})
        path = urlsplit(url).path or "/"
        for error in (self.failing or {}):
            if self._matches(error, method, path):
                raise OSError(self.failing[error])
        exact = self.routes.get((method, path))
        if exact is not None:
            return self._resolve(exact)
        for (route_method, route_path), value in self.routes.items():
            if route_method == method and self._matches(route_path, method, path):
                return self._resolve(value)
        return self.default

    @staticmethod
    def _matches(route_path: str, method: str, path: str) -> bool:
        return path == route_path or path.startswith(route_path)

    @staticmethod
    def _resolve(value: object) -> HttpResponse:
        if isinstance(value, HttpResponse):
            return value
        if callable(value):
            return value()
        raise TypeError("FakeTransport 路由值须为 HttpResponse 或可调用")
