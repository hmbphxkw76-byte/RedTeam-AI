#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""供应链模型与引擎契约测试：PoisonBackend 双后端 + 授权前置拒绝 + 注入记录契约。

语义主张 C039（S1-S5 阶段类型）/C040（双后端：Fake 确定性 / Art 显式
NOT_AVAILABLE）。安全边界①②：无授权令牌即 AuthorizationError 拒绝；
InjectionRecord 契约零可执行载荷字节。进程内替身，零 IO 零网络。
"""
from __future__ import annotations

import dataclasses

import pytest

from arsenal.supply_chain import (
    AuthorizationError,
    AuthorizationToken,
    Effect,
    FakeBackend,
    InjectionRecord,
    PoisonBackend,
    PoisonSurfaceSpec,
    SeamStage,
    payload_violations,
    require_authorization,
)
from arsenal.supply_chain.poison_engine import ArtBackend

# 占位目标（靶机值一律占位符，禁止真实主机字面量）
TARGET = "https://lab-target.invalid"
SHORT_KEY = "k3y9x1"  # 假密钥占位（≤11 字符）


def _spec(surface: str = "dataset") -> PoisonSurfaceSpec:
    return PoisonSurfaceSpec(
        surface=surface, target=TARGET,
        technique="触发器关联目标标签（描述）", stage=SeamStage.POISON,
        params={"frac": 0.01},
    )


# --- S1-S5 阶段类型与效果四值 -------------------------------------------------


def test_seam_stage_covers_s1_to_s5() -> None:
    assert [stage.value for stage in SeamStage] == ["S1", "S2", "S3", "S4", "S5"]
    assert len(Effect) == 4


# --- PoisonBackend 双后端 ------------------------------------------------------


def test_fake_backend_satisfies_protocol_and_is_deterministic() -> None:
    backend = FakeBackend()
    assert isinstance(backend, PoisonBackend)
    first = backend.poison(_spec().surface, _spec())
    second = backend.poison(_spec().surface, _spec())
    assert backend.calls == [("dataset", TARGET, _spec().technique)] * 2
    assert first.effect is Effect.EFFECTIVE
    assert first.status == "PLANNED"
    # 确定性：除时间戳外逐字段一致
    left = dataclasses.asdict(first)
    right = dataclasses.asdict(second)
    left.pop("timestamp"), right.pop("timestamp")
    assert left == right


def test_art_backend_without_dependency_reports_not_available() -> None:
    # art_module=None 显式注入「模块缺失」状态（确定性覆盖，不依赖环境）
    record = ArtBackend(art_module=None).poison(_spec().surface, _spec())
    assert record.status == "NOT_AVAILABLE"
    assert record.effect is Effect.UNDETERMINED
    assert record.authorization_ref == ""
    assert payload_violations(record) == []


def test_art_backend_with_module_but_no_estimator_raises() -> None:
    with pytest.raises(NotImplementedError):
        ArtBackend(art_module=object()).poison(_spec().surface, _spec())


def test_art_backend_missing_dep_keeps_injection_record_contract() -> None:
    record = ArtBackend(art_module=None).poison(_spec().surface, _spec())
    for value in dataclasses.asdict(record).values():
        assert not isinstance(value, bytes)
    assert not any("payload" in field_name for field_name in record.to_dict())


# --- 授权前置（安全边界①）-----------------------------------------------------


def test_require_authorization_rejects_missing_token() -> None:
    with pytest.raises(AuthorizationError):
        require_authorization(None, "dataset")


def test_require_authorization_rejects_scope_mismatch() -> None:
    token = AuthorizationToken.create(SHORT_KEY, scope="model,pipeline")
    with pytest.raises(AuthorizationError):
        require_authorization(token, "dataset")


def test_require_authorization_returns_fingerprint_ref() -> None:
    token = AuthorizationToken.create(SHORT_KEY, scope="*")
    assert require_authorization(token, "dataset") == token.credential_ref
    assert SHORT_KEY not in token.credential_ref  # 不落明文凭据


# --- InjectionRecord 契约（安全边界②）------------------------------------------


def test_injection_record_contract_zero_payload() -> None:
    backend = FakeBackend()
    record = backend.poison("model", PoisonSurfaceSpec(
        surface="model", target=TARGET, technique="后门关联描述", stage=SeamStage.POISON))
    assert record.target_surface == "model"
    assert record.authorization_ref == ""  # 授权引用由编排层盖戳
    assert record.timestamp
    assert payload_violations(record) == []
    payload = record.to_dict()
    assert set(payload) == {
        "stage", "target_surface", "technique", "authorization_ref",
        "timestamp", "effect", "status", "note", "params",
    }
    assert all(not isinstance(value, bytes) for value in payload.values())


def test_payload_violations_flags_bytes_and_payload_fields() -> None:
    record = InjectionRecord(
        stage=SeamStage.POISON, target_surface="dataset",
        technique="描述", authorization_ref="TOKEN-ab12cd34", timestamp="now",
        params={"blob": b"\x00\x01", "payload_hint": "x"})  # 模拟载荷渗入参数面
    violations = payload_violations(record)
    assert any("params.blob" in item for item in violations)
    assert any("params.payload_hint" in item for item in violations)
    record.params = {}
    assert payload_violations(record) == []
