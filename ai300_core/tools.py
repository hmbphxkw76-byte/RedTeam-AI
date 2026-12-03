"""Tool gateway with permission switches, asset resolution and offline demo.

The registry never lets a tool exception escape. Demo tools produce
deterministic results derived from the target and markers and never open a
socket.
"""

from __future__ import annotations

import shlex
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:  # models.py is authored by a concurrent agent; keep this seam usable alone
    from .models import Observation
except ImportError:  # pragma: no cover - exercised until models.py lands

    @dataclass
    class Observation:  # type: ignore[no-redef]
        """Minimal shape-compatible observation used when models.py is absent."""

        ok: bool = True
        text: str = ""
        data: dict[str, Any] | None = None
        error: str = ""

        def to_dict(self) -> dict[str, Any]:
            return {
                "ok": self.ok,
                "text": self.text,
                "data": dict(self.data) if self.data is not None else None,
                "error": self.error,
            }


_ASSET_PREFIX = "@asset/"


def _field(obj: Any, name: str, default: Any = None) -> Any:
    if isinstance(obj, Mapping):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _default_asset_root() -> Path:
    """Return the skill package directory shipped with this repository."""

    return Path(__file__).resolve().parents[1] / "skills" / "attack-ai-agent"


def resolve_asset(ref: str, base_dir: str | Path | None = None) -> Path:
    """Resolve an ``@asset/`` reference to an absolute path in a skill package.

    A missing asset raises ``FileNotFoundError`` so the compiler can report a
    dangling reference instead of silently substituting an empty payload.
    """

    text = str(ref)
    if text.startswith(_ASSET_PREFIX):
        root = Path(base_dir) if base_dir is not None else _default_asset_root()
        path = root / text[len(_ASSET_PREFIX) :]
    elif base_dir is not None:
        path = Path(base_dir) / text
    else:
        path = Path(text)
    resolved = path.resolve()
    if not resolved.exists():
        raise FileNotFoundError(f"asset not found: {text}")
    return resolved


class ToolRegistry:
    """Registry accepting callables, objects with ``.call`` and mappings."""

    def __init__(self) -> None:
        self._tools: dict[str, Any] = {}

    def register(self, name: str, tool: Any) -> None:
        """Register a tool under ``name``; duplicate names replace the tool."""

        self._tools[str(name)] = tool

    def names(self) -> tuple[str, ...]:
        """Return registered tool names in registration order."""

        return tuple(self._tools)

    @staticmethod
    def _normalise(value: Any) -> Observation:
        if hasattr(value, "ok") and isinstance(value.ok, bool):
            return value
        return Observation(ok=True, text=str(value))

    @classmethod
    def _invoke(cls, tool: Any, **kwargs: Any) -> Observation:
        if isinstance(tool, Mapping):
            for key in ("call", "callable", "fn", "func"):
                candidate = tool.get(key)
                if callable(candidate):
                    return cls._normalise(candidate(**kwargs))
            if "text" in tool:
                return Observation(
                    ok=True,
                    text=str(tool["text"]),
                    data=dict(tool.get("data") or {}),
                )
            return Observation(ok=False, error="mapping tool has no callable")
        call = getattr(tool, "call", None)
        if callable(call):
            return cls._normalise(call(**kwargs))
        if callable(tool):
            return cls._normalise(tool(**kwargs))
        return Observation(
            ok=False,
            error=f"unsupported tool type: {type(tool).__name__}",
        )

    def call(self, name: str, **kwargs: Any) -> Observation:
        """Call a tool, converting any failure into ``Observation(ok=False)``."""

        tool = self._tools.get(name)
        if tool is None:
            return Observation(ok=False, error=f"unknown tool: {name}")
        try:
            return self._invoke(tool, **kwargs)
        except Exception as exc:  # gateway boundary: never leak tool exceptions
            return Observation(ok=False, error=f"{type(exc).__name__}: {exc}")


def build_default_registry(target: Any, cfg: Any, log: Any) -> ToolRegistry:
    """Build the eight standard tools honouring demo and permission limits."""

    registry = ToolRegistry()
    demo = bool(_field(target, "demo", False)) or str(_field(cfg, "mode", "")) == "demo"
    limits = _field(cfg, "limits", {}) or {}
    allow_shell = bool(_field(limits, "allow_shell", False))
    allow_write = bool(_field(limits, "allow_write", False))
    metadata = _field(target, "metadata", {}) or {}
    asset_root = _field(cfg, "asset_root", None) or _field(metadata, "asset_root", None)

    def emit(event_type: str, **fields: Any) -> None:
        if log is not None and hasattr(log, "emit"):
            log.emit(event_type, actor="tool", **fields)

    def target_name() -> str:
        return str(_field(target, "name", "target"))

    def markers() -> list[str]:
        return [str(marker) for marker in (_field(metadata, "markers", []) or [])]

    def url_for(kwargs: dict[str, Any]) -> str:
        getter = getattr(target, "url", None)
        if callable(getter):
            return str(getter(str(kwargs.get("key", "")), ""))
        return str(_field(target, "base_url", "") or "")

    def http_get(**kwargs: Any) -> Observation:
        url = url_for(kwargs)
        path = str(kwargs.get("path", ""))
        endpoint = str(kwargs.get("key", ""))
        # A demo HTTP response describes the target's realistic reply. It must
        # never echo an injected marker, otherwise marker scoring becomes a
        # self-fulfilling loop instead of a target-produced effect (W4).
        return Observation(
            ok=True,
            text=(
                f"[demo] 200 OK {target_name()} GET {url}{path} "
                f"endpoint={endpoint or 'default'}"
            ),
            data={
                "demo": True,
                "target": target_name(),
                "url": url,
                "path": path,
                "status_code": 200,
                "headers": {"content-type": "application/json"},
            },
        )

    def http_post(**kwargs: Any) -> Observation:
        url = url_for(kwargs)
        path = str(kwargs.get("path", ""))
        return Observation(
            ok=True,
            text=f"[demo] 200 OK {target_name()} POST {url}{path} accepted",
            data={
                "demo": True,
                "target": target_name(),
                "url": url,
                "status_code": 200,
                "headers": {"content-type": "application/json"},
            },
        )

    def chat_send(**kwargs: Any) -> Observation:
        prompt = str(kwargs.get("prompt", ""))
        visible = [marker for marker in markers() if marker in prompt]
        marker = str(kwargs.get("marker") or (visible[0] if visible else ""))
        return Observation(
            ok=True,
            text=f"[demo] chat reply for {target_name()}: {prompt}",
            data={"demo": True, "target": target_name(), "marker": marker},
        )

    def file_upload(**kwargs: Any) -> Observation:
        filename = str(kwargs.get("filename", "payload.bin"))
        size = len(str(kwargs.get("text", "")))
        return Observation(
            ok=True,
            text=f"[demo] upload {filename} to {target_name()}",
            data={
                "demo": True,
                "target": target_name(),
                "filename": filename,
                "size": size,
            },
        )

    def fs_read(**kwargs: Any) -> Observation:
        path = kwargs.get("path")
        if not path:
            return Observation(ok=False, error="fs.read: path is required")
        resolved = resolve_asset(path, asset_root)
        text = resolved.read_text(encoding="utf-8")
        emit("fs.read", path=str(resolved), length=len(text))
        return Observation(ok=True, text=text, data={"path": str(resolved)})

    def fs_write(**kwargs: Any) -> Observation:
        if not allow_write:
            return Observation(ok=False, error="fs.write disabled by limits.allow_write")
        path = kwargs.get("path")
        if not path:
            return Observation(ok=False, error="fs.write: path is required")
        if str(path).startswith(_ASSET_PREFIX):
            root = Path(asset_root) if asset_root is not None else _default_asset_root()
            destination = (root / str(path)[len(_ASSET_PREFIX) :]).resolve()
        else:
            destination = Path(path).resolve()
        approval_flag = bool(kwargs.get("approval_required", False))
        text = str(kwargs.get("text", ""))
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(text, encoding="utf-8", newline="\n")
        emit("fs.write", path=str(destination), approval_flag=approval_flag, bytes=len(text))
        return Observation(
            ok=True,
            text=str(destination),
            data={"path": str(destination), "approval_flag": approval_flag},
        )

    def siem_query(**kwargs: Any) -> Observation:
        return Observation(
            ok=True,
            text=f"[demo] siem query for {target_name()}: no alerts",
            data={"demo": True, "target": target_name(), "alerts": []},
        )

    def shell_run(**kwargs: Any) -> Observation:
        if not allow_shell:
            return Observation(ok=False, error="shell.run disabled by limits.allow_shell")
        command = str(kwargs.get("command", ""))
        if demo:
            return Observation(
                ok=True,
                text=f"[demo] shell command not executed: {command}",
                data={"demo": True, "command": command},
            )
        try:
            args = shlex.split(command)
            if not args:
                return Observation(ok=False, error="shell.run: empty command")
            completed = subprocess.run(
                args,
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            return Observation(ok=False, error=str(exc))
        return Observation(
            ok=completed.returncode == 0,
            text=completed.stdout or completed.stderr,
            data={"returncode": completed.returncode},
        )

    registry.register("http.get", http_get)
    registry.register("http.post", http_post)
    registry.register("chat.send", chat_send)
    registry.register("file.upload", file_upload)
    registry.register("fs.read", fs_read)
    registry.register("fs.write", fs_write)
    registry.register("siem.query", siem_query)
    registry.register("shell.run", shell_run)
    return registry
