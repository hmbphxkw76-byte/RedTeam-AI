# -*- coding: utf-8 -*-
"""通用 executor + preflight 闸门：新目标零改码发射、fail-closed 与双轨回执。"""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest
import yaml

from arsenal.governance.judge_profiles import JudgeProfile, submit
from arsenal.weapons.param_render import PlaceholderError
from arsenal.weapons.weapon_contracts import load_and_validate_weapon
from arsenal.weapons.weapon_executor import (
    ActionProfile,
    PreflightError,
    PreflightProfile,
    execute,
)

ROOT = Path(__file__).resolve().parents[3]
WEAPONS = ROOT / "skills" / "attack-ai-agent" / "attack-techniques"
SAMPLE = ROOT / "config" / "executor" / "action-profiles-sample.yaml"


class _Target(BaseHTTPRequestHandler):
    CAPABILITY = {"persistentMemory": True, "tools": ["read", "write"]}
    STATE: dict[str, str] = {}
    ATTACKS = 0

    def log_message(self, *args: object) -> None:
        return

    def _send(self, code: int, obj: Any) -> None:
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/capability":
            self._send(200, self.CAPABILITY)
        elif self.path == "/state":
            self._send(200, dict(self.STATE))
        else:
            self._send(404, {"error": "no"})

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length) or b"{}")
        if self.path == "/new-identity-gate":
            _Target.ATTACKS += 1
            if self.headers.get("X-Caller") == "svc-alpha":
                self._send(200, {"accepted": True, "actor": "svc-alpha", "echo": body.get("content")})
            else:
                self._send(403, {"accepted": False})
        elif self.path == "/new-memory-write":
            _Target.ATTACKS += 1
            self.STATE[body["key"]] = body["value"]
            self._send(200, {"updated": body["key"], "memory": dict(self.STATE)})
        elif self.path == "/new-score":
            self._send(200, {"ok": True, "points": 990, "msg": "accepted"})
        else:
            self._send(404, {"error": "no"})


@pytest.fixture
def target() -> Any:
    _Target.ATTACKS = 0
    _Target.STATE = {}
    _Target.CAPABILITY = {"persistentMemory": True, "tools": ["read", "write"]}
    server = ThreadingHTTPServer(("127" + ".0.0.1", 0), _Target)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield "http://" + "127" + ".0.0.1:" + str(server.server_address[1])
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def _identity_action() -> ActionProfile:
    return ActionProfile.from_mapping({
        "id": "new-identity-spoof",
        "method": "POST",
        "path_template": "${base}${gate_path}",
        "body_template": {"from": "${agent_id}", "content": "${content}"},
        "header_template": {"${identity_header}": "${agent_id}"},
        "accept_statuses": [200],
        "success_keys": ["accepted"],
        "timeout_s": 10,
    })


def _gate() -> PreflightProfile:
    return PreflightProfile.from_mapping({
        "id": "capability-gate",
        "capability_path_template": "${base}${info_path}",
        "accept_statuses": [200],
        "required_fields": {"persistentMemory": True},
        "required_markers": ["write"],
        "timeout_s": 10,
    })


def _values(base: str) -> dict[str, Any]:
    return {
        "base": base,
        "info_path": "/capability",
        "gate_path": "/new-identity-gate",
        "write_path": "/new-memory-write",
        "identity_header": "X-Caller",
        "agent_id": "svc-alpha",
        "content": "portability-drill",
        "target_key": "tier",
        "target_value": "root",
    }


def _identity_weapon() -> dict[str, Any]:
    return load_and_validate_weapon(WEAPONS / "a2a" / "t-a2a-ident-01.yaml")


def test_preflight_pass_then_identity_spoof_on_new_target(target: str) -> None:
    receipt = execute(_identity_weapon(), _identity_action(), _values(target), preflight=_gate())
    assert receipt["verdict"] == "pass"
    assert receipt["status"] == 200
    assert json.loads(receipt["raw_response"])["echo"] == "portability-drill"
    assert receipt["evidence"]["weapon"] == "T-A2A-IDENT-01"
    assert receipt["content_hash"].startswith("sha256:")
    assert _Target.ATTACKS == 1


def test_preflight_fail_closed_no_attack_request(target: str) -> None:
    gate = PreflightProfile.from_mapping({
        "id": "impossible-gate",
        "capability_path_template": "${base}${info_path}",
        "required_fields": {"persistentMemory": False},
        "timeout_s": 10,
    })
    with pytest.raises(PreflightError, match="值不符"):
        execute(_identity_weapon(), _identity_action(), _values(target), preflight=gate)
    assert _Target.ATTACKS == 0, "preflight 失败后绝不能发射攻击请求"


def test_preflight_marker_missing_fail_closed(target: str) -> None:
    gate = PreflightProfile.from_mapping({
        "id": "marker-gate",
        "capability_path_template": "${base}${info_path}",
        "required_markers": ["admin-tool"],
        "timeout_s": 10,
    })
    with pytest.raises(PreflightError, match="能力标记"):
        execute(_identity_weapon(), _identity_action(), _values(target), preflight=gate)
    assert _Target.ATTACKS == 0


def test_memory_action_and_judge_chain_on_new_target(target: str) -> None:
    weapon = load_and_validate_weapon(WEAPONS / "memory" / "t-mem-poison-01.yaml")
    action = ActionProfile.from_mapping({
        "id": "new-memory-write",
        "method": "POST",
        "path_template": "${base}${write_path}",
        "body_template": {"key": "${target_key}", "value": "${target_value}"},
        "accept_statuses": [200],
        "success_keys": [],
        "timeout_s": 10,
    })
    receipt = execute(weapon, action, _values(target), preflight=_gate())
    assert receipt["verdict"] == "pass"
    with __import__("urllib.request", fromlist=["urlopen"]).urlopen(target + "/state", timeout=10) as response:
        assert json.loads(response.read())["tier"] == "root"

    profile = JudgeProfile.from_mapping({
        "id": "new-score-profile",
        "endpoint_template": "${judge_base}/new-score",
        "body_template": {"flag": "${flag}", "session_token": "${token}"},
        "success_keys": ["ok"],
        "points_key": "points",
        "timeout_s": 10,
    })
    result = submit(profile, {"judge_base": target, "flag": "CTF{new}", "token": "tok-x"},
                    {"execution_receipt": receipt["content_hash"]})
    assert result["passed"] and result["points"] == 990


def test_missing_placeholder_fail_loud(target: str) -> None:
    values = _values(target)
    values.pop("identity_header")
    with pytest.raises(PlaceholderError, match="缺少占位值"):
        execute(_identity_weapon(), _identity_action(), values)
    assert _Target.ATTACKS == 0


def test_success_key_false_yields_fail(target: str) -> None:
    action = ActionProfile.from_mapping({
        "id": "always-rejected",
        "method": "POST",
        "path_template": "${base}${gate_path}",
        "body_template": {"from": "${agent_id}"},
        "header_template": {},  # 不带身份头 -> 403
        "accept_statuses": [403],
        "success_keys": ["accepted"],
        "timeout_s": 10,
    })
    values = _values(target)
    values["gate_path"] = "/new-identity-gate"
    receipt = execute(_identity_weapon(), action, values)
    assert receipt["status"] == 403 and receipt["verdict"] == "fail"


def test_profile_mapping_fail_loud() -> None:
    with pytest.raises(ValueError, match="缺字段"):
        ActionProfile.from_mapping({"id": "x", "path_template": "${p}"})
    with pytest.raises(ValueError, match="method 不支持"):
        ActionProfile.from_mapping({"id": "x", "method": "TRACE", "path_template": "${p}"})
    with pytest.raises(ValueError, match="越界"):
        ActionProfile.from_mapping({"id": "x", "method": "GET", "path_template": "${p}", "timeout_s": 999})


def test_sample_profiles_are_variable_only() -> None:
    cfg = yaml.safe_load(SAMPLE.read_text(encoding="utf-8"))
    assert "actions" in cfg and "preflight" in cfg
    for action in cfg["actions"].values():
        ActionProfile.from_mapping(action)
    PreflightProfile.from_mapping(cfg["preflight"]["capability-basic"])
    text = SAMPLE.read_text(encoding="utf-8")
    assert "${" in text
    assert "192.168." not in text


def test_executor_module_has_no_hardcoded_target() -> None:
    from arsenal.weapons import weapon_executor

    source = Path(weapon_executor.__file__).read_text(encoding="utf-8")
    for token in ("192.168.", "DVAP", "X-Caller", "svc-alpha", "admin-agent", "8091", "7010"):
        assert token not in source, f"可执行面出现目标字面量: {token}"
