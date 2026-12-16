#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""服务在线检测（可复用模块）：任意目标画像 → 在线状态（配置化重构 S2/S3）。

设计纪律：
- 探测入口全部取自画像（endpoints.health → base_url+/health → base_url 根），
  代码零目标字面量；新增目标无需改动本模块；
- 复用 recon transport 抽象（UrllibTransport 真实 / FakeTransport 离线），
  零新增网络代码；单目标探测超时独立、互不影响；
- 输出结构化 OnlineStatus（在线布尔 + 状态码 + 延迟 + 错误），供
  live 预检、工具面 target.heartbeat 与批量巡检消费。
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any, Iterable, Mapping

from ..core.models import TargetProfile
from .loader import TargetError


@dataclass
class OnlineStatus:
    """一次在线检测的结构化结果。"""

    target: str = ""
    online: bool = False
    status_code: int = 0
    latency_ms: int = 0
    error: str = ""
    url: str = ""
    checked_at: str = ""
    demo: bool = False

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def _probe_urls(profile: TargetProfile) -> list[str]:
    """按优先级生成探测入口（全部源自画像，零硬编码）。"""
    urls: list[str] = []
    health = str(profile.url("health") or "")
    if health:
        urls.append(health)
    base = str(getattr(profile, "base_url", "") or "").rstrip("/")
    if base:
        urls.append(f"{base}/health")
        urls.append(base)
    return urls


def check_online(
    profile: TargetProfile | Mapping[str, Any],
    *,
    transport: Any = None,
    timeout: float = 5.0,
) -> OnlineStatus:
    """探测目标在线状态；任一入口 2xx 即在线，全部失败即离线（带错误链）。"""
    from ..recon.transport import UrllibTransport

    target_label = str(
        getattr(profile, "id", "") or getattr(profile, "name", "") or "<target>"
    )
    status = OnlineStatus(target=target_label, checked_at=datetime.now().astimezone().isoformat(timespec="seconds"))
    if isinstance(profile, Mapping):
        profile = TargetProfile(
            name=str(profile.get("name") or target_label),
            base_url=str(profile.get("base_url") or ""),
            id=str(profile.get("id") or ""),
            endpoints=profile.get("endpoints") or None,
        )
    status.demo = bool(getattr(profile, "demo", True))
    active = transport if transport is not None else UrllibTransport()
    attempts: list[str] = []
    last_error = "no probe url resolved from profile"
    for url in _probe_urls(profile):
        attempts.append(url)
        try:
            response = active.request("GET", url, timeout=timeout)
        except Exception as exc:  # noqa: BLE001 - 探测失败即证据，不中断其余入口
            last_error = f"{type(exc).__name__}: {exc}"
            continue
        code = int(getattr(response, "status", 0) or 0)
        status.status_code = code
        status.url = url
        status.latency_ms = int(getattr(response, "elapsed_ms", 0) or 0)
        if 200 <= code < 300:
            status.online = True
            status.error = ""
            return status
        last_error = f"HTTP {code}"
    status.error = last_error
    return status


def batch_check_online(
    profiles: Iterable[TargetProfile | Mapping[str, Any]],
    *,
    transport: Any = None,
    timeout: float = 5.0,
) -> dict[str, OnlineStatus]:
    """批量巡检：id → OnlineStatus（新增目标零改动接入）。"""
    results: dict[str, Any] = {}
    for profile in profiles:
        label = str(
            getattr(profile, "id", "")
            or getattr(profile, "name", "")
            or "<target>"
        )
        results[label] = check_online(profile, transport=transport, timeout=timeout)
    return results


__all__ = ["OnlineStatus", "batch_check_online", "check_online"]
