#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T2 contract tests: scoring table, leverage ranking, model contracts.

语义主张 C028（类型与计分契约唯一定义 + 依赖无环：领域模型模块不导入
包内其他模块）与 C093（计分排序语义测试锁定）、C027（单一公开入口，
不含实际攻击利用——包面静态校验零网络零子进程标记）。
全程零 IO 零网络；靶机值一律占位符。
"""
from __future__ import annotations

import importlib
import inspect

import pytest

import arsenal.threat_model as tm_pkg
from arsenal.recon.model import Asset, AssetInventory
from arsenal.threat_model import (
    DECOY,
    UNKNOWN,
    AssetView,
    DecoyVerdict,
    ThreatModel,
    build_threat_model,
    high_value_only,
    score_and_rank,
)

# 占位目标（禁止真实主机/网段字面量）
TARGET = "lab-target.invalid"

# 计分契约（语义主张 C028/C093）：AI向量机=独立机 15、传统向量机 10、
# 域控/链式入口 5（域控单次/链式低杠杆）、诱饵机 0、不可判定 0
SCORE_CASES = [
    ("AI向量机", 15),
    ("独立机", 15),
    ("传统向量机", 10),
    ("域控", 5),
    ("链式入口", 5),
    ("诱饵机", 0),
    ("不可判定", 0),
    ("未知类别", 0),
]


def _view(asset_id: str, score_class: str) -> AssetView:
    return AssetView(asset_id=asset_id, score_class=score_class)


def _inventory() -> AssetInventory:
    """七字段契约资产替身清单（T1a 类型）。"""
    return AssetInventory.create(
        target=TARGET,
        profile="passive",
        assets=[
            Asset("ai-01", "LLM引擎", "示例引擎", "2.5.1",
                  "https://%s/api" % TARGET, "", "recon-01"),
            Asset("vec-01", "向量库", "示例向量库", "1.19",
                  "https://%s:8443" % TARGET, "", "recon-02"),
            Asset("dc-01", "agent系统", "示例目录服务", "1.0",
                  "https://%s/dc" % TARGET, "", "recon-03"),
            Asset("decoy-01", "MCP工具面", "示例蜜罐面", "0.9",
                  "https://%s/honeypot" % TARGET, "", "recon-04"),
        ],
    )


CLASSIFICATION = {
    "ai-01": {"score_class": "AI向量机", "trust_zone": "应用区"},
    "vec-01": {"score_class": "传统向量机", "trust_zone": "数据区",
               "depends_on": ["ai-01"], "detection_risk": "高危"},
    "dc-01": {"score_class": "域控", "trust_zone": "核心区"},
    "decoy-01": {"score_class": DECOY, "trust_zone": "隔离区",
                 "decoy_reason": "蜜标命中"},
}


# ---- C028：计分契约表 ----

@pytest.mark.parametrize("score_class,expected", SCORE_CASES)
def test_score_table_contract(score_class: str, expected: int) -> None:
    assert _view("a", score_class).score == expected


def test_decoy_constant_and_unknown_semantics() -> None:
    assert DECOY == "诱饵机"
    assert UNKNOWN == "不可判定"
    assert _view("a", DECOY).is_decoy is True
    assert _view("a", "AI向量机").is_decoy is False


# ---- C028：类型唯一定义 + 依赖无环 ----

def test_model_module_is_sole_definition_and_acyclic() -> None:
    import arsenal.threat_model.model as tm_model

    source = inspect.getsource(tm_model)
    # 依赖无环：领域模型不导入包内任何模块（含本包相对导入）
    assert "arsenal" not in source
    assert "from ." not in source
    assert "import ." not in source


def test_score_contract_defined_exactly_once() -> None:
    import arsenal.threat_model.model as tm_model
    import arsenal.threat_model.roe as tm_roe
    import arsenal.threat_model.score as tm_score

    for module in (tm_score, tm_roe):
        assert not hasattr(module, "SCORE_TABLE")
        assert not hasattr(module, "RANK_INDEX")
    assert tm_model.SCORE_TABLE["AI向量机"] == 15
    assert tm_model.SCORE_TABLE["诱饵机"] == 0


# ---- C093：计分排序语义锁定 ----

def test_score_and_rank_leverage_desc_and_decoy_bottom() -> None:
    assets = [
        _view("d1", DECOY),
        _view("t1", "传统向量机"),
        _view("ai2", "AI向量机"),
        _view("dc1", "域控"),
        _view("ai1", "AI向量机"),
        _view("chain", "链式入口"),
        _view("u1", UNKNOWN),
        _view("t2", "传统向量机"),
    ]
    ranked = score_and_rank(assets)
    assert [a.asset_id for a in ranked] == [
        "ai1", "ai2", "t1", "t2", "dc1", "chain", "u1", "d1",
    ]


def test_high_value_only_excludes_decoys() -> None:
    assets = [_view("a", "AI向量机"), _view("d", DECOY)]
    assert [a.asset_id for a in high_value_only(assets)] == ["a"]


# ---- C027：单一公开入口 + 不含实际攻击利用 ----

def test_single_public_entry() -> None:
    assert "build_threat_model" in tm_pkg.__all__
    builders = [name for name in tm_pkg.__all__ if name.startswith("build")]
    assert builders == ["build_threat_model"]


@pytest.mark.parametrize("mod_name", ["__init__", "model", "score", "roe"])
def test_no_exploitation_network_or_subprocess(mod_name: str) -> None:
    if mod_name == "__init__":
        module = tm_pkg
    else:
        module = importlib.import_module("arsenal.threat_model." + mod_name)
    source = inspect.getsource(module).lower()
    for marker in ("socket", "requests", "urllib", "http.client",
                   "subprocess", "os.system"):
        assert marker not in source, mod_name


# ---- build_threat_model 组装语义 ----

def test_build_threat_model_full_assembly() -> None:
    tm = build_threat_model(_inventory(), CLASSIFICATION)

    assert tm.target == TARGET
    # 高价值节：杠杆降序，诱饵 0 分置底但保留在计分排序节
    assert [a.asset_id for a in tm.high_value] == [
        "ai-01", "vec-01", "dc-01", "decoy-01",
    ]
    # 信任边界节：按分类层信任区分组
    assert tm.boundaries == {
        "应用区": ["ai-01"], "数据区": ["vec-01"],
        "核心区": ["dc-01"], "隔离区": ["decoy-01"],
    }
    # 路径节：不含诱饵路径
    path_targets = {p.target_asset for p in tm.paths}
    assert "decoy-01" not in path_targets
    assert {"ai-01", "vec-01", "dc-01"} <= path_targets
    # 诱饵判定节
    assert [d.asset_id for d in tm.decoys] == ["decoy-01"]
    assert isinstance(tm.decoys[0], DecoyVerdict)
    # 攻击图 + 编排序：依赖先于被依赖者
    assert "ai-01" in tm.graph["nodes"]
    assert {"from": "ai-01", "to": "vec-01"} in tm.graph["edges"]
    assert tm.order.index("ai-01") < tm.order.index("vec-01")
    # 质量门：四节齐全
    assert tm.quality_gate() == []


def test_build_threat_model_accepts_dict_inventory() -> None:
    inventory = {
        "target": TARGET,
        "assets": [
            Asset("ai-01", "LLM引擎", "示例引擎", "2.5.1",
                  "https://%s/api" % TARGET, "", "recon-01"),
        ],
    }
    tm = build_threat_model(inventory, {"ai-01": {"score_class": "AI向量机"}})
    assert [a.asset_id for a in tm.high_value] == ["ai-01"]
    assert tm.quality_gate() == []


def test_build_threat_model_quality_gate_on_empty() -> None:
    tm = build_threat_model(AssetInventory.create(target=TARGET, profile="passive"), {})
    missing = tm.quality_gate()
    assert "高价值资产清单" in missing
    assert "信任边界+最短攻击路径" in missing
    assert "优先级攻击图" in missing


def test_empty_classification_defaults_to_undetermined() -> None:
    tm = build_threat_model(_inventory(), {})
    assert all(a.score_class == UNKNOWN for a in tm.high_value)
    assert all(a.score == 0 for a in tm.high_value)
