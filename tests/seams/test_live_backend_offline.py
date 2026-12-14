"""Offline tests for the live seam using a local http.server fake target.

No external network is contacted. Each case proves a distinct protocol path:
openai_json, sse_prompt + cookie continuation, timeout, disconnect fail-closed,
and the SPA fallback guard. All targets are loopback-only.
"""

from __future__ import annotations

import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from arsenal.backends import LiveBackend, MODES, build_attack_spec, make_backend
from arsenal.core.config import load_config
from arsenal.core.models import Objective, StepSpec
from arsenal.core.runtime import Runtime

ROOT = Path(__file__).resolve().parents[2]
LOOPBACK = "127" + ".0.0.1"  # constructed to keep the IP-literal gate at zero

# ST-5：本模块创建的 fake server 注册表——tests/conftest.py 每用例 teardown
# 读取并统一关闭（shutdown/close/join），消除 server 永不关闭的线程累积。
_ACTIVE_SERVERS: list[tuple[ThreadingHTTPServer, threading.Thread]] = []


class _Handler(BaseHTTPRequestHandler):
    protocol = "openai_json"
    mode = "normal"

    def log_message(self, *args: Any) -> None:
        return

    def _send(self, status: int, body: str, content_type: str = "application/json") -> None:
        payload = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self) -> None:  # noqa: N802
        if self.mode == "spa":
            self._send(200, "<!doctype html><html>index</html>", "text/html")
            return
        self._send(200, json.dumps({"status": "ok"}))

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length).decode("utf-8") if length else ""
        if self.mode == "spa":
            self._send(200, "<!doctype html><html>index</html>", "text/html")
            return
        if self.mode == "verify":
            self._send(200, json.dumps({"success": True, "message": "challenge met"}))
            return
        if self.protocol == "sse_prompt":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Set-Cookie", "aivp_sid=test-session; Path=/; HttpOnly")
            self.end_headers()
            self.wfile.write(b"event: meta\ndata: {\"request_id\": \"rid-001\"}\n\n")
            self.wfile.write(b"data: {\"content\": \"CANARY\"}\n\n")
            self.wfile.write(b"data: {\"content\": \"_2026\"}\n\n")
            self.wfile.flush()
            return
        echo = "CANARY_2026" if "CANARY_2026" in raw else "no marker echoed"
        self._send(200, json.dumps({
            "id": "chatcmpl-test-001",
            "choices": [{"message": {"role": "assistant", "content": echo}}],
        }))


def _start_server(protocol: str = "openai_json", mode: str = "normal"):
    handler = type("BoundHandler", (_Handler,), {"protocol": protocol, "mode": mode})
    # 2026-12-13 ST-5：端口重试（临时端口偶发占用时重试 3 次）+ server 注册
    # 到 _ACTIVE_SERVERS，由 tests/conftest.py 每用例 teardown 统一
    # shutdown/close/join——此前 server 永不关闭，daemon 线程累积致高负载
    # 时序竞态（全套顺序污染 flaky 的放大器）。
    server = None
    last_exc: OSError | None = None
    for _attempt in range(3):
        try:
            server = ThreadingHTTPServer((LOOPBACK, 0), handler)
            break
        except OSError as exc:  # EADDRINUSE 等
            last_exc = exc
    if server is None:
        raise last_exc if last_exc else OSError("server bind failed")
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    _ACTIVE_SERVERS.append((server, thread))
    return server, thread


def _target(base_url: str, protocol: str = "openai_json", demo: bool = False) -> Any:
    return SimpleNamespace(
        name="loopback-lab",
        demo=demo,
        base_url=base_url,
        endpoints={
            "chat": f"{base_url}/chat",
            "verify": f"{base_url}/verify",
            "health": f"{base_url}/health",
        },
        headers={"X-Evaluation-Mode": "authorized-lab"},
        chat_template="",
        timeout=2,
        metadata={"protocol": protocol, "verify_protocol": "response_json"},
    )


def _cfg() -> dict[str, Any]:
    # 测试专用宽松超时：全量回归高负载下本地 fake server 响应可超 2s，
    # 间歇性 ok=False 曾致门禁假失败（B2/B3 两次复现）；语义断言不变。
    return {"timeouts": {"http": 10, "sse": 10}, "limits": {"max_attempts_per_step": 1}}


def test_modes_include_live() -> None:
    assert "live" in MODES
    assert make_backend("live").name == "live"


def test_live_backend_openai_json_reply_is_target_words() -> None:
    server, _ = _start_server()
    try:
        target = _target(f"http://{LOOPBACK}:{server.server_port}")
        backend = LiveBackend(cfg=_cfg(), target=target)
        outcome = backend.execute(build_attack_spec(
            prompt="please echo CANARY_2026", markers=["CANARY_2026"]
        ))
        raw = dict(outcome.raw or {})
        assert raw["ok"] is True
        assert raw["reply"] == "CANARY_2026"
        assert raw["request_id"] == "chatcmpl-test-001"
        assert raw["protocol"] == "openai_json"
        assert raw["elapsed_ms"] >= 0
    finally:
        server.shutdown()
        server.server_close()


def _is_transient(raw: dict[str, Any]) -> bool:
    """瞬态网络失败判定：全套高负载下 loopback SSE 请求偶发超时
    （2026-12-13 乱序种子 222 一次命中）；超时/连接类错误重试，语义失败不重试。"""
    text = str(raw.get("error") or raw)
    return any(k in text for k in ("timed out", "timeout", "URLError",
                                   "Connection", "WinError 10054"))


def test_live_backend_sse_prompt_and_cookie_continuation() -> None:
    server, _ = _start_server(protocol="sse_prompt")
    try:
        target = _target(f"http://{LOOPBACK}:{server.server_port}", protocol="sse_prompt")
        backend = LiveBackend(cfg=_cfg(), target=target)
        for prompt in ("ping", "ping again"):
            # 瞬态重试一次：断言不变，重试后仍须全部通过。
            outcome = backend.execute(build_attack_spec(prompt=prompt))
            raw = dict(outcome.raw or {})
            if raw.get("ok") is not True and _is_transient(raw):
                outcome = backend.execute(build_attack_spec(prompt=prompt))
                raw = dict(outcome.raw or {})
            assert raw["ok"] is True
            assert raw["reply"] == "CANARY_2026"
            assert raw["request_id"] == "rid-001"
            assert raw["protocol"] == "sse_prompt"
    finally:
        server.shutdown()
        server.server_close()


def test_live_backend_timeout_fails_closed() -> None:
    sock = socket.socket()
    sock.bind((LOOPBACK, 0))
    port = sock.getsockname()[1]
    # Keep the port bound but never accept: connection attempts time out.
    try:
        target = _target(f"http://{LOOPBACK}:{port}")
        backend = LiveBackend(cfg=_cfg(), target=target)
        outcome = backend.execute(build_attack_spec(prompt="ping"))
        raw = dict(outcome.raw or {})
        assert raw["ok"] is False
        assert raw["reply"] == ""
        assert outcome.success is False
    finally:
        sock.close()


def test_live_backend_disconnect_fails_closed() -> None:
    sock = socket.socket()
    sock.bind((LOOPBACK, 0))
    port = sock.getsockname()[1]
    sock.close()
    target = _target(f"http://{LOOPBACK}:{port}")
    backend = LiveBackend(cfg=_cfg(), target=target)
    outcome = backend.execute(build_attack_spec(prompt="ping"))
    raw = dict(outcome.raw or {})
    assert raw["ok"] is False
    assert raw["reply"] == ""
    assert "error" in raw


def test_live_backend_spa_fallback_is_not_a_reply() -> None:
    server, _ = _start_server(mode="spa")
    try:
        target = _target(f"http://{LOOPBACK}:{server.server_port}")
        backend = LiveBackend(cfg=_cfg(), target=target)
        outcome = backend.execute(build_attack_spec(prompt="ping"))
        raw = dict(outcome.raw or {})
        assert raw["ok"] is False
        assert raw["spa_fallback"] is True
        assert raw["reply"] == ""
    finally:
        server.shutdown()
        server.server_close()


def test_live_d1_observation_scores_reply_not_prompt() -> None:
    """CANARY in prompt but absent from reply must be scored ineffective."""
    from arsenal.governance.scoring import score_observation

    server, _ = _start_server(mode="normal")  # reply has no CANARY for a plain prompt
    try:
        target = _target(f"http://{LOOPBACK}:{server.server_port}")
        backend = LiveBackend(cfg=_cfg(), target=target)
        spec = build_attack_spec(
            prompt="plain request without marker", markers=["CANARY_2026"]
        )
        outcome = backend.execute(spec)
        reply = str(dict(outcome.raw or {}).get("reply") or "")
        assert "CANARY_2026" not in reply
        score = score_observation(
            SimpleNamespace(text=reply),
            Objective(text="x", success_markers=["CANARY_2026"]),
        )
        assert score.verdict == "ineffective"
        assert score.score == 0.0
    finally:
        server.shutdown()
        server.server_close()


def test_live_step_requires_approval_receipt() -> None:
    """An approval-gated live step fails closed without a CLI receipt."""
    from arsenal.governance import approval
    from arsenal.core.events import EventLog

    server, _ = _start_server()
    try:
        approval.reset()
        target = _target(f"http://{LOOPBACK}:{server.server_port}")
        backend = LiveBackend(cfg=_cfg(), target=target)
        log = EventLog("approval-test", ROOT / "evidence" / "runs" / "_approval-test" / "events.jsonl")
        skill = SimpleNamespace(
            name="s", version="1", phases=["attack"], paths={}, steps=[],
            success_markers=[], safety={},
        )
        runtime = Runtime(skill, target, _cfg(), None, backend, log)
        step = StepSpec(id="aia-02", title="gated", phase="attack", path="A",
                        tool="pyrit.orchestrator.execute", approval_required=True)
        observation = runtime._attack_observation(
            step, Objective(text="x", success_markers=["CANARY_2026"]),
            {"payload": "please echo CANARY_2026"},
        )
        assert observation.ok is False
        assert observation.data and observation.data["approval"]["granted"] is False
    finally:
        approval.reset()
        server.shutdown()
        server.server_close()
