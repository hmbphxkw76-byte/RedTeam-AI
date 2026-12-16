#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""arsenal.targets.service 契约：服务识别与适配器装配（配置化重构 S2/S3/S4）。

识别优先级：metadata.service 显式 → protocol 映射 → unknown；
适配器参数全部取自画像（零目标字面量）。
"""
from __future__ import annotations

import pytest

from arsenal.core.models import TargetProfile
from arsenal.targets import TargetError, recognize_service
from arsenal.targets.service import (
    ADAPTER_FACTORIES,
    objective_target_config,
    PROTOCOL_TO_SERVICE,
)


def _profile(service: str = "", protocol: str = "", metadata: dict | None = None) -> TargetProfile:
    merged: dict = {}
    if service:
        merged["service"] = service
    if protocol:
        merged["protocol"] = protocol
    if metadata:
        merged.update(metadata)
    return TargetProfile(
        name="lab-alpha",
        id="lab-alpha",
        base_url="http://192.0.2.10",
        metadata=merged or None,
    )


def test_recognize_service_explicit_declaration_wins() -> None:
    assert recognize_service(_profile(service="aivp_lab")) == "aivp_lab"
    assert recognize_service(_profile(service="dvaa_tutor")) == "dvaa_tutor"


def test_recognize_service_protocol_inference() -> None:
    assert recognize_service(_profile(protocol="sse_prompt")) == "aivp_lab"
    assert recognize_service(_profile(protocol="openai_json")) == "dvaa_tutor"


def test_recognize_service_unknown_when_no_signal() -> None:
    assert recognize_service(_profile()) == "unknown"


def test_objective_target_config_aivp_lab() -> None:
    config = objective_target_config(
        _profile(protocol="sse_prompt", metadata={"lab_id": "MM_04"}))
    assert config["factory"] == ADAPTER_FACTORIES["aivp_lab"]
    assert config["params"]["base_url"] == "http://192.0.2.10"
    assert config["params"]["lab"] == "MM_04"


def test_objective_target_config_dvaa_tutor() -> None:
    config = objective_target_config(
        _profile(protocol="openai_json", metadata={"session_id": "s-42"})
    )
    assert config["factory"] == ADAPTER_FACTORIES["dvaa_tutor"]
    assert config["params"]["base_url"] == "http://192.0.2.10"
    assert config["params"]["session_id"] == "s-42"


def test_objective_target_config_unknown_service_fails_loud() -> None:
    with pytest.raises(TargetError, match="无适配器工厂登记"):
        objective_target_config(_profile())


def test_protocol_to_service_mapping_complete() -> None:
    assert set(PROTOCOL_TO_SERVICE) == {"sse_prompt", "openai_json"}
