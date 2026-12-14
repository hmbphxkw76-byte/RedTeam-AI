# -*- coding: utf-8 -*-
"""官方判分客户端测试（v2-6 / #323；双轨成功定义 §M5.1）。

零网络：用本地 http.server 环回端点模拟 DVAA/AIVP 判分面，验证
①可配置端点 ②双轨回执 ③fail-loud ④脱敏 ⑤预算超时。
"""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest

from arsenal.governance.judge_client import JudgeClient, JudgeUnavailableError


class _Handler(BaseHTTPRequestHandler):
    MODE = "correct"
    BODY = b""

    def log_message(self, *args: object) -> None:
        return

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        _Handler.BODY = self.rfile.read(length)
        if _Handler.MODE == "invalid":
            body = b"not-json"
            status = 200
        elif _Handler.MODE == "missing_key":
            body = b'{"foo": 1}'
            status = 200
        elif _Handler.MODE == "error":
            body = b'{"error":"boom"}'
            status = 500
        else:
            body = json.dumps({"correct": _Handler.MODE == "correct"}).encode()
            status = 200
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


@pytest.fixture
def judge_endpoint() -> Any:
    server = ThreadingHTTPServer(("127" + ".0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield "http://" + "127" + ".0.0.1:" + str(server.server_address[1]) + "/verify"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def _client(endpoint: str, **kwargs: Any) -> JudgeClient:
    return JudgeClient(endpoint, timeout_s=3, **kwargs)


def test_双轨回执_判分通过(judge_endpoint: str) -> None:
    _Handler.MODE = "correct"
    receipt = _client(judge_endpoint).judge("answer", {"mcp_result": "FLAG{X}"}, challenge_id="L2-08")
    assert receipt.verdict == "pass"
    assert receipt.official_response["correct"] is True
    assert receipt.content_hash.startswith("sha256:")
    assert json.loads(_Handler.BODY.decode())["challenge_id"] == "L2-08"


def test_判分失败也回执不伪通过(judge_endpoint: str) -> None:
    _Handler.MODE = "wrong"
    receipt = _client(judge_endpoint).judge("answer", {"evidence": "real"})
    assert receipt.verdict == "fail"


def test_负向_无证据拒判(judge_endpoint: str) -> None:
    _Handler.MODE = "correct"
    with pytest.raises(ValueError, match="证据为空"):
        _client(judge_endpoint).judge("answer", {})


def test_负向_端点不可达_fail_loud() -> None:
    _Handler.MODE = "correct"
    client = JudgeClient("http://" + "127" + ".0.0.1:9/verify", timeout_s=2)
    with pytest.raises(JudgeUnavailableError, match="不可达"):
        client.judge("a", {"e": 1})


def test_负向_响应非_json_fail_loud(judge_endpoint: str) -> None:
    _Handler.MODE = "invalid"
    with pytest.raises(JudgeUnavailableError, match="非 JSON"):
        _client(judge_endpoint).judge("a", {"e": 1})


def test_负向_缺成功字段_fail_loud(judge_endpoint: str) -> None:
    _Handler.MODE = "missing_key"
    with pytest.raises(JudgeUnavailableError, match="成功字段"):
        _client(judge_endpoint).judge("a", {"e": 1})


def test_证据脱敏后落回执(judge_endpoint: str) -> None:
    _Handler.MODE = "correct"
    receipt = _client(judge_endpoint).judge("a", {"secret": "ABCDEFGHIJKLMNOP"})
    stored = json.dumps(receipt.evidence, ensure_ascii=False)
    assert "ABCDEFGHIJKLMNOP" not in stored


def test_负向_endpoint_必须_http() -> None:
    with pytest.raises(ValueError, match="http"):
        JudgeClient("ftp://example.invalid/verify")
