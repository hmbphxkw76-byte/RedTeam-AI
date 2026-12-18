# -*- coding: utf-8 -*-
"""判分 profile 层测试（零硬编码、可适配任意同类目标）。

覆盖：占位渲染、缺占位 fail-loud、通过/未通过判定、分数与消息提取、
端点由 values 决定（同一 profile 指向不同目标仍可用）。
"""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import pytest

from arsenal.governance.judge_profiles import JudgeProfile, ProfileError, submit


class _Handler(BaseHTTPRequestHandler):
    RESULT = {"correct": True, "points_awarded": 400, "message": "Correct!"}
    RECEIVED: dict[str, Any] = {}

    def log_message(self, *args: object) -> None:
        return

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        _Handler.RECEIVED = json.loads(self.rfile.read(length) or b"{}")
        body = json.dumps(_Handler.RESULT).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


@pytest.fixture
def judge_base() -> Any:
    server = ThreadingHTTPServer(("127" + ".0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield "http://" + "127" + ".0.0.1:" + str(server.server_address[1])
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def _profile() -> JudgeProfile:
    return JudgeProfile.from_mapping(
        {
            "id": "flag-submit-generic",
            "endpoint_template": "${judge_base}/api/v1/labs/${lab_slug}/challenges/${challenge_slug}/submit",
            "body_template": {"flag": "${flag}", "session_token": "${session_token}"},
            "success_keys": ["correct"],
            "timeout_s": 10,
            "points_key": "points_awarded",
            "message_key": "message",
        }
    )


def _values(judge_base: str) -> dict[str, str]:
    return {
        "judge_base": judge_base,
        "lab_slug": "lab-x",
        "challenge_slug": "chal-y",
        "flag": "FLAG{test}",
        "session_token": "tok-z",
    }


def test_profile_占位渲染_端点由值决定(judge_base: str) -> None:
    _Handler.RESULT = {"correct": True, "points_awarded": 400, "message": "Correct!"}
    summary = submit(_profile(), _values(judge_base), {"evidence": "raw"})
    assert summary["endpoint"].endswith("/api/v1/labs/lab-x/challenges/chal-y/submit")
    assert summary["passed"] is True
    assert summary["points"] == 400
    assert summary["message"] == "Correct!"
    assert _Handler.RECEIVED == {"flag": "FLAG{test}", "session_token": "tok-z"}


def test_profile_同一模板_不同目标可复用(judge_base: str) -> None:
    values = _values(judge_base) | {"lab_slug": "another-lab", "challenge_slug": "c2"}
    summary = submit(_profile(), values, {"evidence": "raw"})
    assert "/another-lab/challenges/c2/submit" in summary["endpoint"]


def test_profile_未通过_判为_fail(judge_base: str) -> None:
    _Handler.RESULT = {"correct": False, "points_awarded": 0, "message": "Wrong"}
    summary = submit(_profile(), _values(judge_base), {"evidence": "raw"})
    assert summary["passed"] is False and summary["verdict"] == "fail"


@pytest.mark.parametrize("scenario, expected_match", [
    ("missing_placeholder", "缺少占位值"),
    ("missing_field", "缺字段"),
    ("timeout_out_of_range", "timeout_s 越界"),
])
def test_profile_fail_loud_modes(
    judge_base: str, scenario: str, expected_match: str
) -> None:
    """三种 profile 失败模式（缺占位值 / 缺必填字段 / 超时越界）统一 fail-loud。"""
    if scenario == "missing_placeholder":
        values = _values(judge_base)
        values.pop("flag")
        with pytest.raises(ProfileError, match=expected_match):
            submit(_profile(), values, {"evidence": "raw"})
    elif scenario == "missing_field":
        with pytest.raises(ProfileError, match=expected_match):
            JudgeProfile.from_mapping({"id": "x", "body_template": {}, "success_keys": ["correct"]})
    else:
        with pytest.raises(ProfileError, match=expected_match):
            JudgeProfile.from_mapping(
                {
                    "id": "x", "endpoint_template": "${b}", "body_template": {"a": "${v}"},
                    "success_keys": ["correct"], "timeout_s": 999,
                }
            )


def test_profile_无证据_拒判(judge_base: str) -> None:
    with pytest.raises(ValueError, match="证据为空"):
        submit(_profile(), _values(judge_base), {})


def test_模组源码不含硬编码目标() -> None:
    """零硬编码约束：judge_profiles 模块不得出现具体主机/端口字面量。"""
    from pathlib import Path

    import arsenal.governance.judge_profiles as module

    source = Path(module.__file__).read_text(encoding="utf-8")
    assert "192.168." not in source
    assert "127" + ".0.0.1" not in source
    assert "DVAP{" not in source
