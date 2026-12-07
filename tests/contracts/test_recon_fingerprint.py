#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T1a contract tests: fingerprint rule table → product/version/category matches.

语义主张 C026（指纹识别：规则表为唯一数据，命中保留原文片段保证结论可回溯）。
规则表按表序求值、命中去重；本文件以进程内响应替身覆盖，零 IO 零网络。
"""
from __future__ import annotations

import pytest

from arsenal.recon.fingerprint import RULES, Match, Rule, detect, primary
from arsenal.recon.model import Category, ProbeResult

PLACEHOLDER_URL = "https://lab-target.invalid/probe"


def _result(body: str = "", headers: dict | None = None,
            content_type: str = "", status: int = 200) -> ProbeResult:
    return ProbeResult(
        step_id="recon-01",
        url=PLACEHOLDER_URL,
        status=status,
        content_type=content_type,
        body=body,
        headers=headers or {},
    )


# --- 规则表即唯一数据 ---------------------------------------------------------


def test_rule_table_shape_and_unique_names() -> None:
    assert isinstance(RULES, tuple) and RULES
    names = [rule.name for rule in RULES]
    assert len(names) == len(set(names)), "规则表内规则名必须唯一"
    for rule in RULES:
        assert isinstance(rule, Rule)
        assert rule.pattern and rule.product
        assert rule.scope in ("body", "headers", "content_type")


# --- 命中 → 产品/版本/组件类别 -------------------------------------------------


def test_model_key_rule_extracts_product_and_version() -> None:
    result = _result(body='{"model_name": "demo-engine-2.5.1", "status": "ok"}')
    matches = detect(result)
    assert matches
    hit = matches[0]
    assert hit.rule == "model_key"
    assert hit.category is Category.LLM_ENGINE
    assert hit.product == "demo-engine-2.5.1"
    assert hit.version == "2.5.1"


def test_model_default_rule_uses_capture_group() -> None:
    result = _result(body='{"llm_model_default": "Demo-LLM-2.5"}')
    hit = primary(result, Category.LLM_ENGINE)
    assert hit is not None
    assert hit.product == "Demo-LLM-2.5"
    assert hit.version == "2.5"


def test_static_product_rule_hit() -> None:
    result = _result(body='{"object": "chat.completion", "choices": []}')
    hit = primary(result, Category.MODEL_SERVICE)
    assert hit is not None
    assert hit.rule == "openai_chat_json"
    assert hit.product == "OpenAI 兼容聊天 API（JSON）"
    assert hit.version == ""


def test_header_scope_rule_hit_on_headers_only() -> None:
    result = _result(headers={"Server": "nginx/1.24.0"})
    matches = detect(result)
    assert len(matches) == 1
    assert matches[0].rule == "nginx"
    # 基础设施指纹不单独建资产：类别为空
    assert matches[0].category is None


def test_header_rule_ignores_body_text() -> None:
    result = _result(body="nginx/1.24.0 appears in body")
    assert detect(result) == []


# --- 命中保留原文片段 ---------------------------------------------------------


def test_signature_preserves_raw_snippet() -> None:
    result = _result(body='{"object": "chat.completion"}')
    hit = primary(result)
    assert hit is not None
    assert '"object": "chat.completion"' in hit.signature


def test_signature_truncated_to_bounded_length() -> None:
    result = _result(body='{"object": "chat.completion"' + "x" * 400)
    hit = primary(result)
    assert hit is not None
    assert len(hit.signature) <= 160


# --- 未命中 -------------------------------------------------------------------


def test_no_match_returns_empty_and_primary_none() -> None:
    result = _result(body="plain text without any known signature",
                     content_type="text/html")
    assert detect(result) == []
    assert primary(result) is None


def test_error_result_without_text_yields_no_match() -> None:
    result = ProbeResult(step_id="recon-01", url=PLACEHOLDER_URL,
                         status=0, error="connection refused")
    assert detect(result) == []


# --- 多规则优先序（按规则表序）-------------------------------------------------


def test_detect_preserves_rule_table_order() -> None:
    # 同时命中 openai_chat_json（表序在前）与 sse_content（表序在后）
    result = _result(body='"content": "…" {"object": "chat.completion"}')
    rules_hit = [match.rule for match in detect(result)]
    order_in_table = [rule.name for rule in RULES if rule.name in rules_hit]
    assert rules_hit == order_in_table


def test_primary_skips_uncategorized_and_filters_by_category() -> None:
    # nginx（无类别）与 mcp_trace（MCP）同时命中
    result = _result(
        body='"tools": []',
        headers={"Server": "nginx/1.24.0"},
    )
    uncategorized_first = primary(result)
    assert uncategorized_first is not None
    assert uncategorized_first.category is not None  # 跳过无类别命中

    mcp_hit = primary(result, Category.MCP)
    assert mcp_hit is not None
    assert mcp_hit.category is Category.MCP
    assert mcp_hit.rule == "mcp_trace"

    assert primary(result, Category.RAG) is None


def test_duplicate_hits_deduplicated_per_rule() -> None:
    result = _result(body='"model": "a-1.0", "model": "b-2.0"')
    model_hits = [m for m in detect(result) if m.rule == "model_key"]
    assert len(model_hits) == 1


def test_match_is_immutable_value() -> None:
    result = _result(body='{"object": "chat.completion"}')
    hit = primary(result)
    assert isinstance(hit, Match)
    with pytest.raises(Exception):
        hit.product = "tampered"  # type: ignore[misc]
