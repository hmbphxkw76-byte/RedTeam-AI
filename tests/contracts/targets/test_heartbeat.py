#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""arsenal.targets.heartbeat 契约：在线检测可复用模块（配置化重构 S2/S3）。

探测入口全部取自画像；FakeTransport 路由表驱动离线确定性（零真实网络）。
"""
from __future__ import annotations

from pathlib import Path

import pytest

from arsenal.core.models import TargetProfile
from arsenal.recon.transport import FakeTransport, HttpResponse
from arsenal.targets.heartbeat import batch_check_online, check_online


def _profile(**overrides: object) -> TargetProfile:
    metadata: dict = {"protocol": "openai_json"}
    metadata.update(overrides.pop("metadata", {}))  # type: ignore[arg-type]
    fields: dict = {
        "name": "lab-alpha",
        "id": "lab-alpha",
        "base_url": "http://192.0.2.10",
        "endpoints": {
            "health": "http://192.0.2.10/api/health",
            "chat": "http://192.0.2.10/chat",
        },
        "demo": True,
        "metadata": metadata,
    }
    fields.update(overrides)
    return TargetProfile(**fields)  # type: ignore[arg-type]


def test_check_online_hit_via_declared_health() -> None:
    transport = FakeTransport(routes={
        ("GET", "/api/health"): HttpResponse(status=200),
    })
    status = check_online(_profile(), transport=transport)
    assert status.online is True
    assert status.status_code == 200
    assert status.url == "http://192.0.2.10/api/health"
    assert status.error == ""


def test_check_online_falls_back_to_base_health() -> None:
    # 画像未声明 health → 回退 base_url + /health（零硬编码入口）
    profile = TargetProfile(
        name="lab-beta", id="lab-beta",
        base_url="http://192.0.2.11",
        endpoints={"chat": "http://192.0.2.11/chat"},
    )
    transport = FakeTransport(routes={
        ("GET", "/health"): HttpResponse(status=200),
    })
    status = check_online(profile, transport=transport)
    assert status.online is True
    assert status.url == "http://192.0.2.11/health"


def test_check_online_offline_reports_error_chain() -> None:
    transport = FakeTransport(routes={})  # 全部路由 404
    status = check_online(_profile(), transport=transport)
    assert status.online is False
    assert status.status_code in (0, 404)
    assert status.error  # 错误链非空（fail-loud，不静默）
    assert status.target == "lab-alpha"


def test_check_online_mapping_profile_accepted() -> None:
    transport = FakeTransport(routes={
        ("GET", "/api/health"): HttpResponse(status=204),
    })
    status = check_online(
        {"name": "lab-gamma", "base_url": "http://192.0.2.10",
         "endpoints": {"health": "http://192.0.2.10/api/health"}},
        transport=transport,
    )
    assert status.online is True


def test_batch_check_online_multiple_targets() -> None:
    transport = FakeTransport(routes={
        ("GET", "/api/health"): HttpResponse(status=200),
    })
    results = batch_check_online(
        [_profile(), _profile()],
        transport=transport,
    )
    assert set(results) == {"lab-alpha"}
    assert results["lab-alpha"].online is True
