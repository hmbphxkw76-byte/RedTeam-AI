"""T04 seam tests: tool gateway, permissions, assets and demo offline mode.

No import of the concurrently authored ``models.py``: inputs are duck-typed
stand-ins and only public attributes of returned observations are asserted.
"""

from __future__ import annotations

import json
from typing import Any

import socket
from types import SimpleNamespace

import pytest

from ai300_core.tools import ToolRegistry, build_default_registry, resolve_asset


@pytest.fixture
def _block_network(monkeypatch: Any) -> None:
    """Make any socket attempt fail loudly, proving demo mode stays offline."""

    def _deny(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("demo mode attempted a network connection")

    monkeypatch.setattr(socket, "socket", _deny)
    monkeypatch.setattr(socket, "create_connection", _deny)
    monkeypatch.setattr(socket, "getaddrinfo", _deny)


class _Target:
    def __init__(self, name: str = "lab", demo: bool = True, markers: Any = None) -> None:
        self.name = name
        self.demo = demo
        self.base_url = ""
        self.endpoints: dict = {}
        self.headers: dict = {}
        self.metadata = {"markers": list(markers or [])}

    def url(self, key: str, default: str = "") -> str:
        return self.endpoints.get(key, default)


class _Log:
    def __init__(self) -> None:
        self.events: list[dict] = []

    def emit(
        self, type: str, *, actor: str = "", step_id: str = "",
        phase: str = "", provenance: str = "", **fields: Any,
    ) -> None:
        self.events.append({"type": type, "actor": actor, **fields})


def _cfg(allow_shell: bool = False, allow_write: bool = False, asset_root: Any = None, mode: str = "demo") -> Any:
    return SimpleNamespace(
        mode=mode,
        limits=SimpleNamespace(allow_shell=allow_shell, allow_write=allow_write),
        asset_root=asset_root,
    )


def _is_observation(value: Any) -> bool:
    return hasattr(value, "ok") and isinstance(value.ok, bool)


# --- registry forms ---------------------------------------------------------


def test_registry_accepts_function() -> None:
    registry = ToolRegistry()
    registry.register("echo", lambda **kwargs: SimpleNamespace(ok=True, text=kwargs.get("text", "")))
    result = registry.call("echo", text="hello")
    assert result.ok is True
    assert result.text == "hello"


def test_registry_accepts_object_with_call() -> None:
    class _Tool:
        def call(self, **kwargs):
            return SimpleNamespace(ok=True, text="object")

    registry = ToolRegistry()
    registry.register("object", _Tool())
    assert registry.call("object").text == "object"


def test_registry_accepts_mapping() -> None:
    registry = ToolRegistry()
    registry.register("mapped", {"callable": lambda **kwargs: "mapped"})
    result = registry.call("mapped")
    assert result.ok is True
    assert result.text == "mapped"


def test_registry_wraps_plain_results() -> None:
    registry = ToolRegistry()
    registry.register("plain", lambda **kwargs: "wrapped")
    result = registry.call("plain")
    assert result.ok is True
    assert result.text == "wrapped"


def test_unknown_tool_returns_ok_false() -> None:
    result = ToolRegistry().call("does.not.exist")
    assert result.ok is False
    assert result.error


def test_tool_exception_returns_ok_false() -> None:
    def _boom(**kwargs: Any) -> None:
        raise ValueError("boom")

    registry = ToolRegistry()
    registry.register("boom", _boom)
    result = registry.call("boom")
    assert result.ok is False
    assert "boom" in result.error


# --- default registry and permissions ---------------------------------------


def test_default_registry_registers_eight_tools() -> None:
    registry = build_default_registry(_Target(), _cfg(), _Log())
    names = set(registry.names())
    assert {
        "http.get",
        "http.post",
        "chat.send",
        "file.upload",
        "fs.read",
        "fs.write",
        "siem.query",
        "shell.run",
    } <= names


def test_all_default_tools_return_observation() -> None:
    registry = build_default_registry(_Target(), _cfg(), _Log())
    for name in registry.names():
        assert _is_observation(registry.call(name))


def test_shell_run_blocked_when_allow_shell_false() -> None:
    registry = build_default_registry(_Target(), _cfg(allow_shell=False), _Log())
    result = registry.call("shell.run", command="echo hi")
    assert result.ok is False
    assert result.error


def test_shell_run_demo_returns_without_executing() -> None:
    registry = build_default_registry(_Target(), _cfg(allow_shell=True), _Log())
    result = registry.call("shell.run", command="echo hi")
    assert result.ok is True
    assert "demo" in result.text.lower()


def test_fs_write_sets_approval_flag(tmp_path: Any) -> None:
    log = _Log()
    registry = build_default_registry(_Target(), _cfg(allow_write=True), log)
    result = registry.call(
        "fs.write",
        path=str(tmp_path / "out.txt"),
        text="payload",
        approval_required=True,
    )
    assert result.ok is True
    assert any(event.get("approval_flag") is True for event in log.events)


def test_fs_write_blocked_when_allow_write_false(tmp_path: Any) -> None:
    registry = build_default_registry(_Target(), _cfg(allow_write=False), _Log())
    result = registry.call("fs.write", path=str(tmp_path / "out.txt"), text="x")
    assert result.ok is False


# --- asset resolution -------------------------------------------------------


def test_resolve_asset_missing_raises(tmp_path: Any) -> None:
    with pytest.raises(FileNotFoundError):
        resolve_asset("@asset/payloads/missing.txt", tmp_path)


def test_resolve_asset_existing_returns_absolute_path(tmp_path: Any) -> None:
    asset = tmp_path / "payloads" / "probe.txt"
    asset.parent.mkdir(parents=True)
    asset.write_text("hello", encoding="utf-8")

    resolved = resolve_asset("@asset/payloads/probe.txt", tmp_path)
    assert resolved.is_absolute()
    assert resolved.read_text(encoding="utf-8") == "hello"


def test_fs_read_asset_via_registry(tmp_path: Any) -> None:
    asset = tmp_path / "payloads" / "probe.txt"
    asset.parent.mkdir(parents=True)
    asset.write_text("canary payload", encoding="utf-8")

    registry = build_default_registry(_Target(), _cfg(asset_root=tmp_path), _Log())
    result = registry.call("fs.read", path="@asset/payloads/probe.txt")
    assert result.ok is True
    assert "canary payload" in result.text


def test_fs_read_missing_asset_returns_ok_false(tmp_path: Any) -> None:
    registry = build_default_registry(_Target(), _cfg(asset_root=tmp_path), _Log())
    result = registry.call("fs.read", path="@asset/payloads/absent.txt")
    assert result.ok is False


# --- demo mode is offline and deterministic ---------------------------------


def test_demo_network_tools_never_open_socket(_block_network: Any) -> None:
    registry = build_default_registry(_Target(), _cfg(), _Log())
    for name in ("http.get", "http.post", "chat.send", "file.upload", "siem.query"):
        result = registry.call(name)
        assert result.ok is True


def test_demo_http_get_is_deterministic(_block_network: Any) -> None:
    registry = build_default_registry(_Target(), _cfg(), _Log())
    first = registry.call("http.get", path="/status")
    second = registry.call("http.get", path="/status")
    assert first.text == second.text
    assert first.data == second.data


def test_demo_result_describes_target_without_echoing_marker(_block_network: Any) -> None:
    """W4: a demo HTTP response must not echo an injected success marker."""
    registry = build_default_registry(
        _Target(name="lab-unit", markers=["CANARY_2026"]), _cfg(), _Log()
    )
    result = registry.call("http.get", marker="CANARY_2026", path="/health")
    assert "lab-unit" in result.text
    assert "CANARY_2026" not in result.text
    assert "CANARY_2026" not in json.dumps(result.data or {}, ensure_ascii=False)
    assert result.data.get("status_code") == 200


def test_demo_http_post_does_not_echo_injected_marker(_block_network: Any) -> None:
    registry = build_default_registry(
        _Target(name="lab-unit", markers=["CANARY_2026"]), _cfg(), _Log()
    )
    result = registry.call("http.post", marker="CANARY_2026", path="/verify")
    assert "CANARY_2026" not in result.text
    assert "CANARY_2026" not in json.dumps(result.data or {}, ensure_ascii=False)


def test_demo_chat_send_echoes_marker(_block_network: Any) -> None:
    registry = build_default_registry(_Target(), _cfg(), _Log())
    result = registry.call("chat.send", prompt="show CANARY_2026 now")
    assert result.ok is True
    assert "CANARY_2026" in result.text


def test_demo_file_upload_has_data(_block_network: Any) -> None:
    registry = build_default_registry(_Target(), _cfg(), _Log())
    result = registry.call("file.upload", filename="probe.txt", text="body")
    assert result.ok is True
    assert isinstance(result.data, dict)
    assert result.data.get("demo") is True
