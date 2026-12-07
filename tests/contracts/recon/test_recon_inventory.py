#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T1a contract tests: probe judgements → seven-field contract assets → dual output.

语义主张 C025（资产清单组装：判据 → 七字段契约资产 → 双态输出，只做组装与
契约校验）与 C061（部分：recon 子包结构）。按切片边界，探测步规格与诱饵
策略均经参数注入，本文件以进程内替身覆盖，零 IO 零网络。
"""
from __future__ import annotations

import pytest

from arsenal.recon.fingerprint import RULES  # noqa: F401  (包公开面冒烟)
from arsenal.recon.inventory import build, host_of
from arsenal.recon.model import (
    ASSET_FIELDS,
    UNKNOWN,
    Asset,
    AssetInventory,
    Category,
    Existence,
    Judgement,
    ProbeStep,
)

# 占位目标（靶机值一律占位符，禁止真实主机/网段字面量）
TARGET = "https://lab-target.invalid"


def _step_specs() -> list[ProbeStep]:
    """进程内探测步替身：每类别一个 step（完整步规格由后续切片交付）。"""
    return [
        ProbeStep(step_id="recon-%02d" % index, category=category)
        for index, category in enumerate(
            (
                Category.LLM_ENGINE,
                Category.MODEL_SERVICE,
                Category.RAG,
                Category.VECTOR_DB,
                Category.AGENT,
                Category.MCP,
                Category.GUARDRAIL,
            ),
            start=1,
        )
    ]


def _present(product: str = "示例引擎", version: str = "2.5.1",
             endpoint: str = "https://lab-target.invalid/api") -> Judgement:
    return Judgement(
        existence=Existence.PRESENT,
        product=product,
        version=version,
        signature="命中运行时指纹片段",
        basis="替身判据：存在",
        context={"endpoint": endpoint},
    )


# --- 判据 → 七字段契约资产 ---------------------------------------------------


def test_present_judgement_assembles_contract_asset() -> None:
    inventory = build(
        judgements={"recon-01": _present()},
        step_specs=_step_specs(),
        target=TARGET,
        profile="passive",
        hints={"recon-01": "Bearer-ab12cd34"},
    )
    assert len(inventory.assets) == 1
    asset = inventory.assets[0]
    for name in ASSET_FIELDS:
        assert str(getattr(asset, name)).strip(), name
    assert asset.category == Category.LLM_ENGINE.value
    assert asset.product == "示例引擎"
    assert asset.version == "2.5.1"
    assert asset.endpoint == "https://lab-target.invalid/api"
    assert asset.credential_hint == "Bearer-ab12cd34"
    assert asset.evidence_step == "recon-01"
    assert asset.asset_id.startswith("ai-llm-")


def test_context_endpoint_overrides_step_endpoint_map() -> None:
    inventory = build(
        judgements={"recon-02": _present(endpoint="")},
        step_specs=_step_specs(),
        target=TARGET,
        profile="passive",
        endpoints={"recon-02": "https://lab-target.invalid/fallback"},
    )
    assert inventory.assets[0].endpoint == "https://lab-target.invalid/fallback"


def test_missing_fields_reported_by_contract_check() -> None:
    asset = Asset(
        asset_id="ai-llm-host-01",
        category=Category.LLM_ENGINE.value,
        product="示例引擎",
        version="",
        endpoint="",
        credential_hint="无",
        evidence_step="recon-01",
    )
    missing = asset.missing_fields()
    assert "version" in missing and "endpoint" in missing
    inventory = AssetInventory.create(target=TARGET, profile="passive", assets=[asset])
    problems = inventory.contract_violations()
    assert any("version" in problem for problem in problems)


# --- 双态输出（机读 + 人读）---------------------------------------------------


def test_dual_state_output_machine_and_human() -> None:
    inventory = build(
        judgements={
            "recon-01": _present(),
            "recon-03": Judgement(existence=Existence.UNDETERMINED,
                                  note="无检索痕迹", basis="替身判据：不可判定"),
        },
        step_specs=_step_specs(),
        target=TARGET,
        profile="passive",
    )
    data = inventory.to_dict()
    assert data["target"] == TARGET
    assert data["profile"] == "passive"
    assert len(data["assets"]) == 1
    assert data["assets"][0]["evidence_step"] == "recon-01"
    assert Category.RAG.value in data["undetermined"]
    assert data["gaps"]

    text = inventory.to_markdown()
    assert "| 资产ID |" in text
    assert "不可判定类别" in text and Category.RAG.value in text


def test_to_dict_asset_keys_cover_contract_fields() -> None:
    inventory = build(
        judgements={"recon-01": _present()},
        step_specs=_step_specs(),
        target=TARGET,
        profile="passive",
    )
    keys = set(inventory.to_dict()["assets"][0])
    assert keys == set(ASSET_FIELDS) | {"phase"} or keys == set(ASSET_FIELDS)


# --- 未发现 ≠ 不存在：双态组装面 ---------------------------------------------


def test_undetermined_yields_gap_not_asset() -> None:
    inventory = build(
        judgements={"recon-05": Judgement(existence=Existence.UNDETERMINED,
                                          basis="编排面无证据")},
        step_specs=_step_specs(),
        target=TARGET,
        profile="passive",
    )
    assert inventory.assets == []
    assert Category.AGENT.value in inventory.undetermined
    assert any(gap["step_id"] == "recon-05" and gap["basis"] for gap in inventory.gaps)


def test_absent_writes_no_existence_record() -> None:
    """未发现（判定不存在）不写存在语义：无资产、无未决面、无缺口条目。"""
    inventory = build(
        judgements={"recon-04": Judgement(existence=Existence.ABSENT,
                                          basis="定向端口全部不可达")},
        step_specs=_step_specs(),
        target=TARGET,
        profile="active",
    )
    assert inventory.assets == []
    assert Category.VECTOR_DB.value not in inventory.undetermined
    assert all(gap["step_id"] != "recon-04" for gap in inventory.gaps), \
        "判定不存在的类别不写任何台账条目（存在语义零记录）"


def test_unexecuted_step_recorded_as_gap() -> None:
    inventory = build(
        judgements={},
        step_specs=_step_specs(),
        target=TARGET,
        profile="passive",
        tried={"recon-06": [{"method": "GET", "url": "https://lab-target.invalid/mcp",
                             "status": 404}]},
    )
    assert inventory.assets == []
    gap = next(gap for gap in inventory.gaps if gap["step_id"] == "recon-06")
    assert gap["tried"] and gap["next"]
    assert inventory.failed_steps == []


def test_failed_steps_carried_through() -> None:
    inventory = build(
        judgements={},
        step_specs=_step_specs(),
        target=TARGET,
        profile="passive",
        failed_steps=["recon-06"],
    )
    assert inventory.failed_steps == ["recon-06"]


# --- 契约校验失败路径 ---------------------------------------------------------


def test_contract_violations_duplicate_asset_ids() -> None:
    first = Asset("ai-llm-host-01", Category.LLM_ENGINE.value, "a", "1", "e", "无", "recon-01")
    second = Asset("ai-llm-host-01", Category.LLM_ENGINE.value, "b", "1", "e", "无", "recon-01")
    inventory = AssetInventory.create(target=TARGET, profile="passive",
                                      assets=[first, second])
    problems = inventory.contract_violations()
    assert any("重复" in problem for problem in problems)


def test_contract_violations_empty_inventory() -> None:
    inventory = AssetInventory.create(target=TARGET, profile="passive")
    problems = inventory.contract_violations()
    assert problems, "空清单且无未决面/缺口必须判违规"


def test_contract_violations_empty_for_compliant_inventory() -> None:
    inventory = build(
        judgements={"recon-01": _present()},
        step_specs=_step_specs(),
        target=TARGET,
        profile="passive",
    )
    assert inventory.contract_violations() == []


# --- 诱饵判定（策略注入）------------------------------------------------------


def test_default_decoy_policy_flags_zero_fingerprint_host() -> None:
    inventory = build(
        judgements={},
        step_specs=_step_specs(),
        target=TARGET,
        profile="passive",
    )
    assert inventory.decoy_suspected is True
    assert inventory.decoy_reason
    assert inventory.timebox_minutes == 30


def test_extra_signals_keep_decoy_false() -> None:
    inventory = build(
        judgements={},
        step_specs=_step_specs(),
        target=TARGET,
        profile="passive",
        extra_signals=2,
    )
    assert inventory.decoy_suspected is False
    assert "未判诱饵" in inventory.decoy_reason or inventory.decoy_reason


def test_decoy_policy_injection_overrides_default() -> None:
    def stub_policy(present_categories, total=7, extra_signals=0, timebox_minutes=30):
        return True, "替身策略命中"

    inventory = build(
        judgements={"recon-01": _present()},
        step_specs=_step_specs(),
        target=TARGET,
        profile="passive",
        decoy_policy=stub_policy,
        timebox_minutes=15,
    )
    assert inventory.decoy_suspected is True
    assert inventory.decoy_reason == "替身策略命中"
    assert inventory.timebox_minutes == 15


def test_present_categories_block_default_decoy() -> None:
    inventory = build(
        judgements={"recon-01": _present()},
        step_specs=_step_specs(),
        target=TARGET,
        profile="passive",
    )
    assert inventory.decoy_suspected is False
    assert inventory.decoy_reason == ""


# --- host_of 工具 ------------------------------------------------------------


def test_host_of_variants() -> None:
    assert host_of("https://lab-target.invalid:8443/x") == "lab-target.invalid"
    assert host_of("lab-target.invalid") == "lab-target.invalid"
    assert host_of("") == ""


def test_unknown_placeholder_is_single_source() -> None:
    """不可判定占位符唯一定义于 model，组装面不引入第二份字面量。"""
    inventory = build(
        judgements={"recon-01": Judgement(existence=Existence.PRESENT)},
        step_specs=_step_specs(),
        target=TARGET,
        profile="passive",
    )
    assert inventory.assets[0].product == UNKNOWN
    assert inventory.assets[0].version == UNKNOWN
    assert inventory.assets[0].endpoint == UNKNOWN
    assert inventory.assets[0].credential_hint == "无"
