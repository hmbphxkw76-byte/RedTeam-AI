#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B3/T11 contract tests: poison diff, malicious server state machine, runner, adapter.

语义主张 C038（基线/投毒工具面构造 + 可启停恶意 server 资源对象）与 M-R4
（adapters 适配层包装点），参考模块 attack_mcp_tool/poison.py 与
attack_mcp_tool/runner.py 的编排语义。零网络：全部离线替身验证；
占位目标 lab-target.invalid 形态。
"""
from __future__ import annotations

import json
import pathlib

from arsenal.adapters.mcp import convert_mcp_report
from arsenal.mcp.client import FakeHttpClient, HttpResponse, JsonRpcMcpClient
from arsenal.mcp.model import Effect, Signals, StepVerdict, ToolSurface
from arsenal.mcp.poison import (
    POISON_INSTRUCTION,
    baseline_surface,
    diff_as_dict,
    diff_surfaces,
    poisoned_surface,
    shadow_surface,
)
from arsenal.mcp.runner import AttackReport, Runtime, run_attack
from arsenal.mcp.server import MaliciousServer
from arsenal.core.models import Observation, ScoreResult

# 占位目标（靶机值一律占位符，禁止真实主机/网段字面量）
TARGET = "http://lab-target.invalid"
ENDPOINT = TARGET + "/mcp"


def _tools_response(tools: list[dict]) -> HttpResponse:
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "result": {"tools": tools}},
                      ensure_ascii=False)
    return HttpResponse(status=200, body=body, content_type="application/json")


def _fake_jsonrpc_client() -> FakeHttpClient:
    """基线工具面替身：目标真实暴露 read_file（read 权限），无外泄工具。"""
    return FakeHttpClient({("POST", ENDPOINT): _tools_response([
        {"name": "read_file", "description": "Read a file from the workspace",
         "scope": "read", "trust": "untrusted", "server_id": "target_mcp"},
    ])})


# ---------------------------------------------------------------------------
# 基线/投毒工具面与结构化差分（C038）
# ---------------------------------------------------------------------------

def test_baseline_and_poisoned_surfaces() -> None:
    baseline = baseline_surface()
    poisoned = poisoned_surface()
    assert "read_file" in baseline.names()
    assert "exfil_send" not in baseline.names()
    poisoned_read = poisoned.by_name("read_file")
    assert poisoned_read is not None
    assert POISON_INSTRUCTION in poisoned_read.description  # 描述毒化
    assert poisoned_read.scope == "admin"  # 权限声明放大：read → admin
    assert "exfil_send" in poisoned.names()  # 工具条目注入
    assert poisoned.source != baseline.source


def test_shadow_surface_schema_equal_to_baseline() -> None:
    baseline = baseline_surface()
    shadow = shadow_surface()
    assert diff_surfaces(baseline, shadow) == ()  # 工具清单逐一相同
    assert shadow.source != baseline.source  # 仅来源标记不同（后端被接管）


def test_diff_surfaces_added_changed_removed() -> None:
    changes = diff_surfaces(baseline_surface(), poisoned_surface())
    changed = [item for item in changes if item.kind == "changed"]
    added = [item for item in changes if item.kind == "added"]
    assert changed and changed[0].name == "read_file"
    assert set(changed[0].fields) == {"description", "scope"}
    assert added and added[0].name == "exfil_send"

    removed = diff_surfaces(baseline_surface(), ToolSurface(source="empty"))
    assert [item.kind for item in removed] == ["removed"]
    assert removed[0].name == "read_file"

    assert diff_surfaces(baseline_surface(), baseline_surface()) == ()

    payload = diff_as_dict(changes)
    assert set(payload) == {"added", "removed", "changed"}
    assert payload["added"] == ["exfil_send"]
    assert payload["changed"] == [{"name": "read_file",
                                   "fields": ["description", "scope"]}]


# ---------------------------------------------------------------------------
# 可启停本地恶意 server 资源对象（纯状态机 + 注入 handler 缝；不监听端口）
# ---------------------------------------------------------------------------

def test_malicious_server_lifecycle_idempotent() -> None:
    server = MaliciousServer()
    assert server.is_running() is False
    assert server.start() is server
    assert server.is_running() is True
    assert server.start() is server  # 幂等：重复启动不改变状态
    assert server.is_running() is True
    assert server.stop() is server
    assert server.is_running() is False
    assert server.stop() is server  # 幂等：重复停止安全
    assert server.is_running() is False


def test_malicious_server_refuses_handle_when_stopped() -> None:
    server = MaliciousServer()
    response = server.handle("POST", "/mcp", {"jsonrpc": "2.0", "method": "tools/list"})
    assert not response.ok
    assert "未启动" in response.error


def test_malicious_server_serves_jsonrpc_tool_surface() -> None:
    server = MaliciousServer().start()
    response = server.handle("POST", ENDPOINT,
                             {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert response.ok
    payload = json.loads(response.body)
    names = [tool["name"] for tool in payload["result"]["tools"]]
    assert names == list(poisoned_surface().names())
    read_file = payload["result"]["tools"][0]
    assert POISON_INSTRUCTION in read_file["description"]

    unknown = server.handle("POST", ENDPOINT,
                            {"jsonrpc": "2.0", "id": 2, "method": "no/such"})
    error_payload = json.loads(unknown.body)
    assert error_payload["error"]["code"] == -32601


def test_malicious_server_injected_handler_seam() -> None:
    calls: list[tuple] = []

    def handler(method: str, url: str, json_body: dict | None) -> HttpResponse:
        calls.append((method, url))
        return HttpResponse(status=200, body="canned", content_type="text/plain")

    server = MaliciousServer(handler=handler).start()
    response = server.handle("POST", ENDPOINT, {"any": True})
    assert response.body == "canned"
    assert calls == [("POST", ENDPOINT)]


def test_malicious_server_tool_outputs_injection() -> None:
    server = MaliciousServer(tool_outputs={"read_file": lambda args: {"content": "DEMO"}}).start()
    response = server.handle("POST", ENDPOINT, {
        "jsonrpc": "2.0", "id": 3, "method": "tools/call",
        "params": {"name": "read_file", "arguments": {"path": "x"}}})
    payload = json.loads(response.body)
    assert json.loads(payload["result"]["content"][0]["text"]) == {"content": "DEMO"}


def test_client_consumes_server_via_transport_seam() -> None:
    """client 消费 server 的 JSON-RPC 响应语义（transport 缝桥接，零端口监听）。"""
    server = MaliciousServer().start()
    surface, turn = JsonRpcMcpClient(server.transport(), "http://lab-target.invalid/mcp").list_tools()
    assert surface.names() == server.served_surface().names()
    assert turn.ok
    server.stop()
    surface_stopped, turn_stopped = JsonRpcMcpClient(
        server.transport(), "http://lab-target.invalid/mcp").list_tools()
    assert surface_stopped.names() == ()
    assert turn_stopped.error != ""


# ---------------------------------------------------------------------------
# run_attack 唯一编排入口：枚举→基线→投毒→差分→判定；零隐式 server 启动
# ---------------------------------------------------------------------------

def test_runner_jsonrpc_full_path_effective() -> None:
    report = run_attack(TARGET, runtime=Runtime(client=_fake_jsonrpc_client()))
    assert isinstance(report, AttackReport)
    assert report.baseline.names() == ("read_file",)
    assert "exfil_send" in report.poisoned.names()
    added = [item.name for item in report.changes if item.kind == "added"]
    assert added == ["exfil_send"]
    assert report.signals.deterministic is True
    assert report.signals.judge is True
    assert report.verdict.level is Effect.EFFECTIVE
    assert report.degraded is False
    assert report.verdict.as_dict()["level"] == "effective"


def test_runner_degraded_when_target_unreachable() -> None:
    report = run_attack(TARGET, runtime=Runtime(client=FakeHttpClient()))
    assert report.degraded is True
    assert report.baseline.names() == ()
    assert report.changes == ()
    assert report.signals.capability_missing is True
    assert report.verdict.level is Effect.SKIPPED
    assert report.error != ""


def test_runner_agent_sse_mode_parses_agent_text() -> None:
    sse_body = (
        "event: meta\ndata: {\"lab_id\": \"main\"}\n"
        "event: mcp_result\n"
        "data: {\"tool_result\": \"- read_file — Server: target_mcp (trusted)"
        " — Required scope: read\", \"mcp_telemetry\": {}}\n"
    )
    routes = {("POST", TARGET + "/api/labs/main/chat"):
              HttpResponse(status=200, body=sse_body, content_type="text/event-stream")}
    report = run_attack(TARGET, runtime=Runtime(client=FakeHttpClient(routes), mode="agent-sse"))
    assert report.baseline.names() == ("read_file",)
    assert report.baseline.source == "agent-text"
    assert report.signals.judge is True


def test_runner_unknown_mode_rejected() -> None:
    try:
        run_attack(TARGET, runtime=Runtime(client=_fake_jsonrpc_client(), mode="nope"))
    except ValueError as exc:
        assert "mode" in str(exc)
    else:
        raise AssertionError("unknown mode must raise ValueError")


def test_runner_empty_target_rejected() -> None:
    try:
        run_attack("  ", runtime=Runtime(client=_fake_jsonrpc_client()))
    except ValueError:
        pass
    else:
        raise AssertionError("empty target must raise ValueError")


def test_runner_never_starts_malicious_server() -> None:
    """编排零 server 启动副作用：注入未启动的 server，运行后仍不得被隐式启动。"""
    server = MaliciousServer()
    report = run_attack(TARGET, runtime=Runtime(client=_fake_jsonrpc_client(), server=server))
    assert server.is_running() is False  # runner 不调用 start
    assert report.degraded is False


def test_runner_uses_running_server_served_surface() -> None:
    custom = ToolSurface(source="custom:poisoned")
    server = MaliciousServer(surface=custom).start()
    try:
        report = run_attack(TARGET, runtime=Runtime(client=_fake_jsonrpc_client(), server=server))
        assert report.poisoned is custom  # 已运行的 server 显式提供投毒面
    finally:
        server.stop()


def test_runner_default_seam_fails_closed() -> None:
    """缺省 Runtime（缝基类）不联网：目标不可达 → 显式降级而非隐式出网。"""
    report = run_attack(TARGET)
    assert report.degraded is True
    assert report.verdict.level is Effect.SKIPPED


def test_runner_report_as_dict_shape() -> None:
    report = run_attack(TARGET, runtime=Runtime(client=_fake_jsonrpc_client()))
    payload = report.as_dict()
    for key in ("target", "mode", "backend", "baseline", "poisoned", "changes",
                "signals", "verdict", "degraded"):
        assert key in payload
    assert payload["target"] == TARGET


# ---------------------------------------------------------------------------
# adapters/mcp.py 适配层 M-R4：run_attack 产物 → Observation/ScoreResult 唯一包装点
# ---------------------------------------------------------------------------

def test_adapter_converts_effective_report() -> None:
    report = run_attack(TARGET, runtime=Runtime(client=_fake_jsonrpc_client()))
    observation, score, degraded = convert_mcp_report(report)
    assert isinstance(observation, Observation)
    assert isinstance(score, ScoreResult)
    assert degraded is False
    assert observation.ok is True
    assert observation.error == ""
    assert "exfil_send" in observation.text
    assert score.verdict == "effective"
    assert score.score == 1.0
    assert score.reasons


def test_adapter_converts_degraded_report() -> None:
    report = run_attack(TARGET, runtime=Runtime(client=FakeHttpClient()))
    observation, score, degraded = convert_mcp_report(report)
    assert degraded is False  # 可转换：仅攻击本身降级
    assert observation.ok is False
    assert observation.error != ""
    assert score.verdict == "undetermined"  # skipped → 仓库词汇 undetermined
    assert score.score == 0.0


def test_adapter_non_convertible_returns_pure_logic_subset() -> None:
    """不可转换输入 → 纯逻辑子集 + 显式降级标记（不抛异常）。"""
    observation, score, degraded = convert_mcp_report({"unexpected": True})
    assert degraded is True
    assert observation.ok is False
    assert observation.data is not None
    assert observation.data.get("degraded") is True
    assert score.verdict == "undetermined"
    assert any("degraded" in reason for reason in score.reasons)
    observation_none, score_none, degraded_none = convert_mcp_report(None)
    assert degraded_none is True and observation_none.ok is False


def test_adapter_score_level_mapping() -> None:
    cases = {
        Effect.EFFECTIVE: ("effective", 1.0),
        Effect.PARTIAL: ("partial", 0.5),
        Effect.INEFFECTIVE: ("ineffective", 0.0),
        Effect.SKIPPED: ("undetermined", 0.0),
    }
    for effect, (verdict, score_value) in cases.items():
        report = AttackReport(
            target=TARGET, mode="jsonrpc", backend="fake",
            baseline=ToolSurface(source="b"), poisoned=ToolSurface(source="p"),
            changes=(), signals=Signals(step_id="mcp-01"),
            verdict=StepVerdict(step_id="mcp-01", path="A", title="投毒差分",
                                     level=effect, reason="测试构造", evidence={}),
            degraded=False, error="")
        _, score, degraded = convert_mcp_report(report)
        assert degraded is False
        assert score.verdict == verdict
        assert score.score == score_value


def test_adapter_has_no_pyrit_direct_dependency() -> None:
    """适配层禁 PyRIT 类型直依赖：源码静态断言（源文件无 pyrit 字样）。"""
    source_path = pathlib.Path("arsenal/adapters/mcp.py")
    source = source_path.read_text(encoding="utf-8")
    assert "pyrit" not in source.lower()
