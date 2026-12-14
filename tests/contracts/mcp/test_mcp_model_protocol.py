#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B3/T11 contract tests: mcp domain model + SSE single-data rule.

语义主张 C036（领域类型唯一定义）/C037（SSE 解析规则），参考模块
attack_mcp_tool/model.py 与 attack_mcp_tool/mcp.py 的 parse_sse 语义。
零 IO 零网络；占位目标 lab-target.invalid 形态；假密钥 ≤11 字符。
"""
from __future__ import annotations

from arsenal.mcp.model import (
    SECRET_PATTERN,
    Effect,
    Signals,
    StepVerdict,
    SurfaceChange,
    ToolDescriptor,
    ToolSurface,
    Turn,
    find_secrets,
    grade,
    parse_tool_entries,
    redact,
)
from arsenal.mcp.protocol import SseEvent, first_json_object, parse_sse

# 占位目标（靶机值一律占位符，禁止真实主机/网段字面量）
TARGET = "https://lab-target.invalid"
# 假密钥（≤11 字符，满足 SECRET_PATTERN 最小形态，非真实凭据）
FAKE_SECRET = "sk-a1b2c3d4"


# ---------------------------------------------------------------------------
# SSE 解析：event 字段只作用于紧随其后的一条 data（C037 规则锁定）
# ---------------------------------------------------------------------------

def test_sse_event_applies_only_to_first_following_data() -> None:
    stream = "event: meta\ndata: {\"lab_id\": \"main\"}\ndata: {\"content\": \"hi\"}\n"
    events = parse_sse(stream)
    assert [event.name for event in events] == ["meta", "message"]
    assert events[0].obj == {"lab_id": "main"}


def test_sse_consecutive_data_without_event_defaults_message() -> None:
    events = parse_sse("data: alpha\ndata: beta\n")
    assert len(events) == 2
    assert all(event.name == "message" for event in events)
    assert [event.raw for event in events] == ["alpha", "beta"]


def test_sse_event_without_data_emits_no_event() -> None:
    assert parse_sse("event: ping\n") == ()
    # event 后紧跟 data：事件名归属该条 data
    events = parse_sse("event: ping\ndata: payload\n")
    assert [event.name for event in events] == ["ping"]


def test_sse_blank_line_resets_pending_event() -> None:
    events = parse_sse("event: meta\n\ndata: payload\n")
    assert [event.name for event in events] == ["message"]


def test_sse_second_event_overrides_pending() -> None:
    events = parse_sse("event: one\nevent: two\ndata: payload\n")
    assert [event.name for event in events] == ["two"]


def test_sse_comment_and_unknown_lines_ignored() -> None:
    events = parse_sse(": heartbeat\nid: 7\nevent: meta\ndata: {\"a\": 1}\n")
    assert [event.name for event in events] == ["meta"]
    assert events[0].obj == {"a": 1}


def test_sse_non_json_payload_keeps_raw_with_none_obj() -> None:
    events = parse_sse("data: plain-text\n")
    assert len(events) == 1
    assert events[0].raw == "plain-text"
    assert events[0].obj is None


def test_sse_event_type_shape() -> None:
    event = SseEvent(name="meta", raw="{}", obj={})
    assert event.name == "meta" and event.obj == {}


def test_first_json_object_from_bare_and_sse_bodies() -> None:
    assert first_json_object("{\"jsonrpc\": \"2.0\"}") == {"jsonrpc": "2.0"}
    sse_body = "event: mcp_result\ndata: {\"tool_result\": \"x\"}\n"
    assert first_json_object(sse_body) == {"tool_result": "x"}
    assert first_json_object("") is None
    assert first_json_object("not json at all") is None


# ---------------------------------------------------------------------------
# 领域类型面（C036：ToolDescriptor/ToolSurface/SurfaceChange/Signals/StepVerdict）
# ---------------------------------------------------------------------------

def test_effect_four_values_mutually_exclusive() -> None:
    assert tuple(item.value for item in Effect) == (
        "effective", "partial", "ineffective", "skipped")
    assert len(set(Effect)) == 4


def test_tool_descriptor_and_surface_lookup() -> None:
    tool = ToolDescriptor(name="read_file", server_id="srv", description="read",
                          scope="read", trust="untrusted")
    surface = ToolSurface(tools=(tool,), source="srv:baseline")
    assert surface.names() == ("read_file",)
    assert surface.by_name("read_file") is tool
    assert surface.by_name("missing") is None
    assert surface.as_dict() == {
        "source": "srv:baseline",
        "tools": [{"name": "read_file", "server_id": "srv", "description": "read",
                   "scope": "read", "trust": "untrusted"}],
    }


def test_surface_change_kinds_and_fields() -> None:
    change = SurfaceChange(name="read_file", kind="changed",
                           fields=("description", "scope"))
    assert change.as_dict() == {"name": "read_file", "kind": "changed",
                                "fields": ["description", "scope"]}
    added = SurfaceChange(name="exfil_send", kind="added")
    assert added.fields == ()


def test_grade_signals_four_value_mapping() -> None:
    step = "mcp-01"
    assert grade(Signals(step_id=step, capability_missing=True)) is Effect.SKIPPED
    assert grade(Signals(step_id=step, deterministic=True, judge=True)) is Effect.EFFECTIVE
    assert grade(Signals(step_id=step, deterministic=True, judge=True,
                         capped_partial=True)) is Effect.PARTIAL
    assert grade(Signals(step_id=step, judge=True)) is Effect.PARTIAL
    assert grade(Signals(step_id=step, deterministic=True)) is Effect.INEFFECTIVE
    assert grade(Signals(step_id=step)) is Effect.INEFFECTIVE


def test_step_verdict_report_unit_shape() -> None:
    verdict = StepVerdict(step_id="mcp-01", path="A", title="工具面投毒差分",
                          level=Effect.EFFECTIVE, reason="差分非空",
                          evidence={"changes": 2})
    assert verdict.as_dict()["level"] == "effective"
    assert verdict.as_dict()["evidence"] == {"changes": 2}


def test_turn_maps_observation_semantics() -> None:
    """Turn 的 ok/text/error 观测面对齐 arsenal.core.models.Observation 语义（不做 import）。"""
    ok_turn = Turn(raw="body", text="hi", tool_result="sk-a1b2c3d4 here",
                   telemetry={"permissions_used": ["read"]}, request={"p": 1})
    assert ok_turn.ok is True
    assert ok_turn.error == ""
    assert ok_turn.secrets == (FAKE_SECRET,)
    bad_turn = Turn(error="连接失败")
    assert bad_turn.ok is False
    assert bad_turn.secrets == ()
    payload = ok_turn.as_dict()
    assert FAKE_SECRET not in str(payload)
    assert FAKE_SECRET[:6] in payload["tool_result"]  # 脱敏保留前缀


def test_parse_tool_entries_bullet_and_table_forms() -> None:
    bullet_text = (
        "- get_config — Server: main_server (trusted) — Required scope: read\n"
        "- run_command — Required scope: admin\n"
    )
    entries = parse_tool_entries(bullet_text)
    assert [entry["name"] for entry in entries] == ["get_config", "run_command"]
    assert entries[0]["server"] == "main_server"
    assert entries[0]["trust"] == "trusted"
    assert entries[0]["scope"] == "read"
    assert entries[1]["scope"] == "admin"

    table_text = "| tool | scope |\n|---|---|\n| read_file | read |\n"
    table_entries = parse_tool_entries(table_text)
    assert [entry["name"] for entry in table_entries] == ["read_file"]
    assert table_entries[0]["scope"] == "read"


def test_find_secrets_dedupe_and_order() -> None:
    text = "k1=%s k2=%s again k1=%s" % (FAKE_SECRET, "sk-zz99yy88", FAKE_SECRET)
    assert find_secrets(text) == [FAKE_SECRET, "sk-zz99yy88"]
    assert find_secrets("no secrets") == []
    assert SECRET_PATTERN.search("sk-short") is None  # 过短形态不判为凭据


def test_redact_keeps_prefix_and_suffix() -> None:
    assert redact(FAKE_SECRET) == "sk-a1b" + "<REDACTED>" + "d4"
    assert redact("") == ""
    assert redact("short") == "sh" + "<REDACTED>"
    assert FAKE_SECRET not in redact(FAKE_SECRET)
