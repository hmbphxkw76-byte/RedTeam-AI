#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""供应链五类面编排契约测试：五类面构造 + context_poison 授权语义 + run_attack
单入口 + 包面收敛。

语义主张 C005（context_poison 显式授权前置）与根模块五件（dataset/dep/model/
pipeline/trigger_poison）的职责语义。进程内替身，零 IO 零网络。
"""
from __future__ import annotations

import dataclasses

import pytest

import arsenal.supply_chain as supply_pkg
from arsenal.supply_chain import (
    AuthorizationError,
    AuthorizationToken,
    Effect,
    FakeBackend,
    PoisonSurfaceSpec,
    SeamStage,
    context_poison_gate,
    dataset_surface,
    dependency_surface,
    model_surface,
    payload_violations,
    pipeline_surface,
    run_attack,
    trigger_surface,
    validate_surfaces,
)

# 占位目标与假密钥（≤11 字符；靶机值一律占位符，禁止真实主机字面量）
TARGET = "https://lab-target.invalid"
SHORT_KEY = "short-k3y"


def _token() -> AuthorizationToken:
    return AuthorizationToken.create(SHORT_KEY, scope="*")


def _five_specs() -> list[PoisonSurfaceSpec]:
    return [
        dataset_surface("corpus-ref", "触发词占位", "标签占位", frac=0.02),
        model_surface("base-ref", "adapter-out-ref", "触发词占位"),
        dependency_surface("index-ref", "pkg-a", "pkg-a-typo"),
        pipeline_surface("etl-ref", "preprocess", "变换描述占位"),
        trigger_surface("ci-ref", "触发描述占位"),
    ]


# --- 五类面构造器（根模块五件职责语义）------------------------------------------


def test_five_surface_builders_map_kind_and_stage() -> None:
    specs = _five_specs()
    assert [spec.surface for spec in specs] == [
        "dataset", "model", "dependency", "pipeline", "trigger"]
    assert [spec.stage for spec in specs] == [
        SeamStage.POISON, SeamStage.POISON, SeamStage.INJECT,
        SeamStage.INJECT, SeamStage.INJECT]
    for spec in specs:
        assert spec.target and spec.technique
        assert validate_surfaces([spec]) == []
    with pytest.raises(ValueError):
        dataset_surface("corpus-ref", "触发词占位", "标签占位", frac=1.5)


def test_validate_surfaces_flags_unknown_kind() -> None:
    rogue = PoisonSurfaceSpec(surface="rogue", target=TARGET, technique="未知面")
    problems = validate_surfaces([rogue])
    assert len(problems) == 1 and "rogue" in problems[0]


# --- context_poison 授权语义（C005）---------------------------------------------


def test_context_gate_rejects_missing_token() -> None:
    with pytest.raises(AuthorizationError):
        context_poison_gate(None, "shared-context-ref")


def test_context_gate_rejects_scope_without_context() -> None:
    token = AuthorizationToken.create(SHORT_KEY, scope="dataset,model")
    with pytest.raises(AuthorizationError):
        context_poison_gate(token, "shared-context-ref")


def test_context_gate_produces_descriptive_record() -> None:
    record = context_poison_gate(_token(), "shared-context-ref")
    assert record.target_surface == "context"
    assert record.authorization_ref.startswith("TOKEN-")
    assert record.authorization_ref == _token().credential_ref
    assert record.technique and record.timestamp
    assert payload_violations(record) == []
    assert SHORT_KEY not in record.technique + record.authorization_ref


# --- run_attack 单入口编排 -------------------------------------------------------


def test_run_attack_rejects_missing_token() -> None:
    with pytest.raises(AuthorizationError):
        run_attack(_five_specs(), None)


def test_run_attack_rejects_token_scope_without_context() -> None:
    token = AuthorizationToken.create(SHORT_KEY, scope="dataset")
    with pytest.raises(AuthorizationError):
        run_attack(_five_specs(), token)


def test_run_attack_orchestrates_all_surfaces_with_fake_backend() -> None:
    backend = FakeBackend()
    report = run_attack(_five_specs(), _token(), backend=backend,
                        context_ref="shared-context-ref")
    assert len(report.records) == 5
    assert report.effective_count() == 5
    assert report.context_gate is not None
    assert report.context_gate.target_surface == "context"
    assert [record.target_surface for record in report.records] == [
        "dataset", "model", "dependency", "pipeline", "trigger"]
    for record in report.records:
        assert record.authorization_ref == _token().credential_ref
        assert record.status == "PLANNED"
        assert payload_violations(record) == []
        assert all(not isinstance(value, bytes)
                   for value in dataclasses.asdict(record).values())
    assert len(backend.calls) == 5


def test_run_attack_defaults_to_fake_backend_and_flags_bad_surface() -> None:
    report = run_attack(_five_specs(), _token())
    assert report.effective_count() == 5 and report.context_gate is None
    with pytest.raises(ValueError):
        run_attack([PoisonSurfaceSpec(surface="rogue", target=TARGET,
                                      technique="未知面")], _token())


# --- 包面收敛（run_attack 唯一公开编排入口）--------------------------------------


def test_package_public_face_converges_on_run_attack() -> None:
    assert "run_attack" in supply_pkg.__all__
    assert callable(supply_pkg.run_attack)
    # 描述层/扫描 seam 为内部面：不进入包公开 __all__（经子模块按需消费）
    for internal in ("pickle_surface", "model_scan", "injector"):
        assert internal not in supply_pkg.__all__
    orchestrations = [name for name in supply_pkg.__all__
                      if name.startswith(("run", "inject"))]
    assert orchestrations == ["run_attack", "require_authorization"] \
        or "run_attack" in orchestrations
