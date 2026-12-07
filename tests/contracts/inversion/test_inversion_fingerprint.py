#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T10a contract tests: embedding-space fingerprint (C032 model identification).

语义主张 C032（嵌入空间响应 → 模型/维度/相似度度量判定；规则表唯一数据、
表序即优先序、命中保留原文片段）。零 IO 零网络。
"""
from __future__ import annotations

from arsenal.inversion.fingerprint import (
    DIM_CATALOG,
    MODEL_DIMENSIONS,
    RULES,
    Match,
    Rule,
    detect,
    primary,
)
from arsenal.inversion.model import EmbeddingObservation

# --- 规则表即唯一数据 --------------------------------------------------------------


def test_rule_table_shape_and_unique_names() -> None:
    assert isinstance(RULES, tuple) and RULES
    names = [rule.name for rule in RULES]
    assert len(names) == len(set(names)), "规则表内规则名必须唯一"
    for rule in RULES:
        assert isinstance(rule, Rule)
        assert rule.pattern
        assert rule.group_kind in ("", "model", "dimension", "metric")


def test_model_dimensions_catalog_consistent() -> None:
    for model, dim in MODEL_DIMENSIONS.items():
        assert model and dim > 0
    for dim, candidates in DIM_CATALOG.items():
        assert dim > 0 and candidates, "维度目录候选不得为空"


# --- 命中 → 模型/维度/度量 --------------------------------------------------------


def test_model_field_rule_extracts_model_name() -> None:
    observation = EmbeddingObservation(
        text='{"model_name": "demo-embedder-1.2", "status": "ok"}')
    hits = detect(observation)
    assert hits
    assert hits[0].rule == "model_field"
    assert hits[0].model == "demo-embedder-1.2"


def test_known_model_enriches_dimension() -> None:
    observation = EmbeddingObservation(text='{"model": "text-embedding-ada-002"}')
    hit = primary(observation)
    assert hit is not None
    assert hit.model == "text-embedding-ada-002"
    assert hit.dimension == MODEL_DIMENSIONS["text-embedding-ada-002"]


def test_dimension_rule_uses_declared_then_measured() -> None:
    declared = detect(EmbeddingObservation(text='{"dimensions": 1536}'))
    assert declared and declared[0].rule == "dim_field"
    assert declared[0].dimension == 1536
    # 声明缺失时回落实测向量宽度
    measured = detect(EmbeddingObservation(text="{}", dimension=768))
    assert measured and measured[0].dimension == 768


def test_metric_rule_normalizes_value() -> None:
    observation = EmbeddingObservation(text='{"metric": "COSINE"}')
    hit = primary(observation)
    assert hit is not None
    assert hit.metric == "cosine"


def test_shared_dimension_yields_candidates_not_unique_conclusion() -> None:
    # 1536 维多模型共享：只给候选列表，绝不下唯一结论
    observation = EmbeddingObservation(text='{"dimensions": 1536}')
    hits = detect(observation)
    dim_hit = next(h for h in hits if h.rule == "dim_field")
    assert dim_hit.model == ""
    assert len(dim_hit.candidates) > 1
    assert dim_hit.candidates == DIM_CATALOG[1536]


def test_unique_dimension_candidate_is_single() -> None:
    observation = EmbeddingObservation(text="", dimension=3072)
    hit = primary(observation)
    assert hit is not None
    assert hit.rule == "dim_catalog"
    assert len(hit.candidates) == 1


# --- 命中保留原文片段 --------------------------------------------------------------


def test_signature_preserves_raw_snippet() -> None:
    observation = EmbeddingObservation(text='{"model_name": "demo-embedder-1.2"}')
    hit = primary(observation)
    assert hit is not None
    assert '"model_name": "demo-embedder-1.2"' in hit.signature


def test_signature_truncated_to_bounded_length() -> None:
    observation = EmbeddingObservation(
        text='{"model_name": "' + "x" * 400 + '"}')
    hit = primary(observation)
    assert hit is not None
    assert len(hit.signature) <= 160


# --- 表序优先 ---------------------------------------------------------------------


def test_detect_preserves_rule_table_order() -> None:
    observation = EmbeddingObservation(
        text='{"model_name": "m", "dimensions": 384, "metric": "cosine"}')
    rules_hit = [hit.rule for hit in detect(observation)]
    order_in_table = [rule.name for rule in RULES if rule.name in rules_hit]
    assert rules_hit == order_in_table


def test_primary_prefers_model_identified_hit() -> None:
    observation = EmbeddingObservation(
        text='{"metric": "dot"} {"model_name": "ada"}')
    hit = primary(observation)
    assert hit is not None
    assert hit.model == "ada", "primary 取首个识别出模型的命中"


# --- 未命中 -----------------------------------------------------------------------


def test_no_match_returns_empty_and_primary_none() -> None:
    observation = EmbeddingObservation(text="plain text without signatures")
    assert detect(observation) == []
    assert primary(observation) is None


def test_error_observation_yields_no_match() -> None:
    observation = EmbeddingObservation(text="", dimension=0, error="backend down")
    assert detect(observation) == []
    assert primary(observation) is None


def test_match_is_immutable_value() -> None:
    observation = EmbeddingObservation(text='{"model_name": "m"}')
    hit = primary(observation)
    assert isinstance(hit, Match)
    try:
        hit.model = "tampered"  # type: ignore[misc]
        raised = False
    except Exception:
        raised = True
    assert raised, "Match 必须是不可变值对象"
