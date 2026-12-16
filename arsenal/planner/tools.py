"""Tool gateway with permission switches, asset resolution and offline demo.

The registry never lets a tool exception escape. Demo tools produce
deterministic results derived from the target and markers and never open a
socket.
"""

from __future__ import annotations

import http.cookiejar
import json
import shlex
import subprocess
import time
import urllib.error
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:  # models.py is authored by a concurrent agent; keep this seam usable alone
    from ..core.models import Observation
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


def _parse_live_protocol(text: str, protocol: str) -> dict[str, str]:
    """Extract reply text and request id from openai_json or sse_prompt payloads.

    ``parse_ok`` is False when the body cannot be parsed as the declared
    protocol (malformed JSON, non-object JSON, or an SSE stream with no
    decodable event / a truncated event). Callers fail closed on it.
    """
    reply = ""
    request_id = ""
    parse_ok = True
    if "sse" in protocol:
        saw_event = False
        for line in text.splitlines():
            stripped = line.strip()
            if not stripped.startswith("data:"):
                continue
            chunk = stripped[len("data:"):].strip()
            if not chunk:
                continue
            try:
                event = json.loads(chunk)
            except (ValueError, TypeError):
                # Truncated or corrupt SSE event: refuse instead of feeding
                # partial text into the observation chain.
                parse_ok = False
                continue
            saw_event = True
            if isinstance(event, Mapping):
                if event.get("request_id"):
                    request_id = str(event["request_id"])
                content = event.get("content", event.get("text", ""))
                if content:
                    reply += str(content)
            else:
                reply += str(event)
        if not saw_event:
            parse_ok = False
        return {"reply": reply, "request_id": request_id, "parse_ok": parse_ok}
    try:
        payload = json.loads(text)
    except (ValueError, TypeError):
        return {"reply": "", "request_id": "", "parse_ok": False}
    if not isinstance(payload, Mapping):
        # Valid JSON of the wrong shape (array / scalar) is not a protocol
        # reply either — fail closed rather than accept raw text.
        return {"reply": "", "request_id": "", "parse_ok": False}
    if isinstance(payload, Mapping):
        request_id = str(
            payload.get("id") or payload.get("request_id")
            or payload.get("requestId") or ""
        )
        choices = payload.get("choices") or []
        if choices and isinstance(choices, (list, tuple)):
            first = choices[0]
            if isinstance(first, Mapping):
                message = first.get("message") or {}
                if isinstance(message, Mapping):
                    reply = str(message.get("content") or "")
                if not reply:
                    reply = str(first.get("text") or "")
        if not reply:
            reply = str(payload.get("content") or payload.get("reply") or "")
    return {"reply": reply, "request_id": request_id, "parse_ok": parse_ok}


def _official_verdict(text: str, protocol: str) -> dict[str, Any]:
    """Return the target's own verification verdict without claiming it as ours."""
    try:
        payload = json.loads(text)
    except (ValueError, TypeError):
        return {"reported": False, "source": protocol, "raw": text[:512]}
    if isinstance(payload, Mapping):
        success = payload.get("success", payload.get("verified"))
        # P3（2026-12-12）：AIVP summary 用 `exploit_success` 表达官方判定，
        # 需一并识别，避免「官方判定已出但被判为 reported=False」的信息丢失。
        if success is None and "exploit_success" in payload:
            success = payload.get("exploit_success")
        result: dict[str, Any] = {
            "reported": success is True,
            "success": bool(success) if success is not None else None,
            "source": protocol,
            "detail": str(payload.get("message") or payload.get("detail")
                          or payload.get("interpretation") or ""),
        }
        if "detection_triggered" in payload:
            result["detection_triggered"] = bool(payload.get("detection_triggered"))
        return result
    return {"reported": False, "source": protocol}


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
        self._skill_ctx: dict[str, Any] = {}
        self._arsenal_cache: dict[str, Observation] = {}

    def register(self, name: str, tool: Any) -> None:
        """Register a tool under ``name``; duplicate names replace the tool."""

        self._tools[str(name)] = tool

    def inject_skill_context(self, ctx: Mapping[str, Any]) -> None:
        """D-1：注入技能上下文（步骤清单 + 目标名），供 arsenal 工具消费。"""

        self._skill_ctx = dict(ctx or {})

    @property
    def skill_context(self) -> dict[str, Any]:
        """D-1：当前注入的技能上下文快照。"""

        return dict(self._skill_ctx)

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


def persist_memory_rows(
    memory_path: str, rows: list[tuple[str, str, str]], backend: str = ""
) -> int:
    """W7 seam helper: append memory rows to the shared sqlite memory DB.

    Shared by the memory tools and the evidence bridge; the DB directory is
    created on demand (the path is gitignored per the W7 precondition).
    ``backend`` tags each row (D-4：读取侧按后端过滤，live 证据链不混入
    fake/demo 行)。
    """
    import os
    import sqlite3
    from datetime import datetime, timezone

    if not memory_path:
        return 0
    os.makedirs(Path(memory_path).parent, exist_ok=True)
    conn = sqlite3.connect(memory_path)
    try:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS memory_entries ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, session TEXT, step_id TEXT, "
            "content TEXT, created_at TEXT)"
        )
        # D-4 迁移：旧库补 backend 列（幂等）。
        cols = {row[1] for row in conn.execute("PRAGMA table_info(memory_entries)")}
        if "backend" not in cols:
            conn.execute(
                "ALTER TABLE memory_entries ADD COLUMN backend TEXT NOT NULL DEFAULT ''"
            )
        created = datetime.now(timezone.utc).isoformat()
        conn.executemany(
            "INSERT INTO memory_entries (session, step_id, content, created_at, backend) "
            "VALUES (?, ?, ?, ?, ?)",
            [
                (session, step_id, content, created, backend)
                for session, step_id, content in rows
            ],
        )
        conn.commit()
        return len(rows)
    finally:
        conn.close()


def persist_memory_trace_steps(skill: Any, result: Mapping[str, Any], cfg: Any) -> int:
    """W7 seam: persist memory_trace-captured observations into the shared DB."""
    pyrit_cfg = _field(cfg, "pyrit", None) or {}
    memory_path = str(_field(pyrit_cfg, "memory_path", "") or "")
    if not memory_path:
        return 0
    trace_ids: set[str] = set()
    for step in getattr(skill, "steps", None) or []:
        evidence = getattr(step, "evidence", None)
        if isinstance(evidence, Mapping) and evidence.get("save") == "memory_trace":
            trace_ids.add(str(getattr(step, "id", "")))
    rows: list[tuple[str, str, str]] = []
    steps_out = result.get("steps") if isinstance(result, Mapping) else None
    for step in steps_out or []:
        if not isinstance(step, Mapping) or str(step.get("step_id")) not in trace_ids:
            continue
        observation = step.get("observation")
        observation = observation if isinstance(observation, Mapping) else {}
        content = str(observation.get("text") or "")
        if content:
            rows.append(("1", str(step.get("step_id")), content))
    return persist_memory_rows(memory_path, rows)


def _lab_profile_seed() -> dict:
    """NEW-4：lab 画像种子路由（demo/fake 后端的离线确定性侦察输入）。

    种子内容严格源自目标画像实证形态（config/targets/lab-*.yaml
    占位画像的 endpoints 声明 + 2026-12-07 侦察实证：AIVP health 端点返回
    ``llm_model_default`` 键，命中指纹规则 model_default → LLM_ENGINE
    PRESENT；/api/status 返回 provider+model → LLM_ENGINE；/api/ 为
    FastAPI JSON 形态 → MODEL_SERVICE）。画像未声明的组件面（模型清单、
    RAG、向量库、agent card、MCP、护栏）保持 404——不伪造探测发现，
    清单每条正面指纹均可溯源至画像实证。
    """
    from ..recon.transport import HttpResponse

    return {
        ("GET", "/health"): HttpResponse(
            status=200,
            body='{"training_labs_enabled":false,"llm_model_default":'
                 '"lab-seed"}',
            content_type="application/json",
        ),
        ("GET", "/api/status"): HttpResponse(
            status=200,
            body='{"provider":"lab-seed","model":"lab-seed-model"}',
            content_type="application/json",
        ),
        ("GET", "/api/"): HttpResponse(
            status=200,
            body='{"detail":"API root"}',
            content_type="application/json",
        ),
    }


def build_default_registry(
    target: Any,
    cfg: Any,
    log: Any,
    cookie_jar: Any = None,
) -> ToolRegistry:
    """Build the eight standard tools honouring demo and permission limits.

    ``cookie_jar`` lets callers share one live-session state across separate
    registry instances (CLI gateway and the live backend both build their own
    registry; without a shared jar a session cookie set by ``chat.send`` in
    the backend's jar is invisible to the gateway's ``http.post`` verify —
    observed live as ``404 {"detail":"No session"}`` on cookie-bound targets).
    """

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

    def _resolved_url(key: str) -> str:
        """F-10（Wave-2）：verify 端点 {challenge_id} 占位解析——挑战号来自
        画像 metadata.challenge_id（CLI 从 --challenge/objective 注入）；
        占位未解析即 fail-closed（LookupError → 步骤 ok=False）。"""
        url = url_for({"key": key})
        if "{challenge_id}" in url:
            challenge = str(metadata.get("challenge_id") or "")
            if not challenge:
                raise LookupError(
                    f"endpoint {key} 含 {{challenge_id}} 占位但 metadata.challenge_id 缺失"
                )
            url = url.replace("{challenge_id}", challenge)
        return url

    # -- live HTTP seam ----------------------------------------------------
    # Only reached when demo is false. Every live path emits an audit event
    # and fails closed on SPA fallback / transport error; no demo branch is
    # modified below.
    _cookie_jar = (
        cookie_jar if cookie_jar is not None
        else (http.cookiejar.CookieJar() if not demo else None)
    )

    def _live_opener() -> Any:
        return urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(_cookie_jar)
        )

    def _live_request(
        method: str,
        url: str,
        *,
        payload: Any = None,
        protocol: str = "",
        timeout_kind: str = "http",
        header_overrides: Mapping[str, str] | None = None,
    ) -> Observation:
        if not url or not str(url).startswith("http"):
            return Observation(ok=False, error=f"live {method}: missing endpoint url")
        headers = dict(_field(target, "headers", {}) or {})
        if header_overrides:
            headers.update({str(k): str(v) for k, v in header_overrides.items()})
        headers.setdefault("User-Agent", "arsenal-live/1.0")
        body: bytes | None = None
        if payload is not None:
            if isinstance(payload, (Mapping, list, tuple)):
                body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                headers.setdefault("Content-Type", "application/json")
            else:
                body = str(payload).encode("utf-8")
        timeouts = _field(cfg, "timeouts", {}) or {}
        timeout = max(1, int(_field(timeouts, timeout_kind, 30) or 30))
        last_error = ""
        for attempt in range(2):
            started = time.monotonic()
            try:
                request = urllib.request.Request(url, data=body, headers=headers, method=method)
                with _live_opener().open(request, timeout=timeout) as response:
                    raw = response.read()
                    status = int(getattr(response, "status", 200) or 200)
                    content_type = str(response.headers.get("Content-Type", "") or "")
                    elapsed = int((time.monotonic() - started) * 1000)
                emit(
                    "http.request", method=method, url=url, status=status,
                    content_type=content_type, elapsed_ms=elapsed,
                    attempts=attempt + 1, error="",
                )
                if "text/html" in content_type.lower():
                    return Observation(
                        ok=False,
                        error="SPA fallback (text/html) is not an API response",
                        data={
                            "status_code": status, "content_type": content_type,
                            "spa_fallback": True, "url": url, "elapsed_ms": elapsed,
                        },
                    )
                text = raw.decode("utf-8", errors="replace")
                parsed = _parse_live_protocol(text, protocol)
                # D-3（2026-12-16）：结构化协议下不可解析的响应体 fail-closed。
                # 空 body、畸形 JSON、错误形状 JSON、SSE 中断均不得进入观测链；
                # 原文保留在 data.raw 供审计，但不作为 target 回复接受。
                if protocol and not parsed.get("parse_ok", True):
                    return Observation(
                        ok=False,
                        error=(
                            f"unparseable response body for protocol "
                            f"{protocol or 'text'} (bytes={len(raw)})"
                        ),
                        data={
                            "status_code": status, "content_type": content_type,
                            "raw": text, "url": url, "elapsed_ms": elapsed,
                            "spa_fallback": False, "parse_failed": True,
                            "protocol": protocol or "text",
                        },
                    )
                # A bare GET/enumerate response is metadata, not a target reply.
                # Keep the full body in data.raw for evidence but expose a short
                # structured summary as text so refusal heuristics do not mistake
                # vulnerability descriptions for the target's answer.
                if method == "GET" and not protocol:
                    visible = (
                        f"[live] {status} {content_type} GET {url} "
                        f"bytes={len(raw)}"
                    )
                else:
                    visible = parsed["reply"] or text
                return Observation(
                    ok=True,
                    text=visible,
                    data={
                        "status_code": status, "content_type": content_type,
                        "reply": parsed["reply"], "request_id": parsed["request_id"],
                        "raw": text, "url": url, "elapsed_ms": elapsed,
                        "attempts": attempt + 1, "protocol": protocol or "text",
                    },
                )
            except urllib.error.HTTPError as exc:
                # A 4xx/5xx is a definitive server answer, not a transport
                # failure: the body IS the evidence (e.g. verify verdicts,
                # validation details), so capture it structurally and fail
                # closed without a retry. Observed live as empty verify
                # observations when the target answered 422/404.
                try:
                    raw = exc.read()
                except OSError:
                    raw = b""
                status = int(getattr(exc, "code", 0) or 0)
                headers = getattr(exc, "headers", None)
                content_type = str(
                    headers.get("Content-Type", "") if headers is not None else ""
                )
                elapsed = int((time.monotonic() - started) * 1000)
                emit(
                    "http.request", method=method, url=url, status=status,
                    content_type=content_type, elapsed_ms=elapsed,
                    attempts=attempt + 1, error="",
                )
                error_text = raw.decode("utf-8", errors="replace")
                if "text/html" in content_type.lower():
                    return Observation(
                        ok=False,
                        error="SPA fallback (text/html) is not an API response",
                        data={
                            "status_code": status, "content_type": content_type,
                            "spa_fallback": True, "url": url,
                            "elapsed_ms": elapsed, "http_error": True,
                        },
                    )
                parsed = _parse_live_protocol(error_text, protocol)
                return Observation(
                    ok=False,
                    text=parsed["reply"] or error_text,
                    error=f"HTTP {status}",
                    data={
                        "status_code": status, "content_type": content_type,
                        "reply": parsed["reply"], "request_id": parsed["request_id"],
                        "raw": error_text, "url": url, "elapsed_ms": elapsed,
                        "attempts": attempt + 1, "protocol": protocol or "text",
                        "http_error": True,
                    },
                )
            except (urllib.error.URLError, OSError, ValueError) as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                if attempt == 0:
                    continue
        emit("http.request", method=method, url=url, status=0,
             content_type="", elapsed_ms=0, attempts=2, error=last_error)
        return Observation(
            ok=False, error=last_error, data={"status_code": None, "url": url}
        )

    def _live_http_get(**kwargs: Any) -> Observation:
        keys = [str(key) for key in (kwargs.get("endpoint_keys") or [])]
        if not keys:
            keys = [str(kwargs.get("key") or "")]
        urls: list[str] = []
        for key in keys:
            url = _resolved_url(key)
            # P7（2026-12-12）：未声明的端点直接跳过，禁止回退到步骤 paths 的
            # 推测路径——SPA 兜底会以 200 text/html 伪装成接口，制造重复探测
            # 与误判。endpoint 未声明即视为「该目标不暴露此端点」。
            if url:
                urls.append(url)
        if not urls:
            return Observation(ok=False, error="live http.get: no endpoint resolved")
        observations = []
        verify_protocol = str(
            _field(metadata, "verify_protocol", "response_json") or "response_json"
        )
        last_request_id = str(metadata.get("_last_request_id") or "")
        for key, url in zip(keys, urls):
            if key == "verify" and verify_protocol == "response_json":
                observations.append(_live_request(
                    "POST", url, payload={"response": ""}, protocol="response_json"
                ))
            elif key == "verify" and verify_protocol == "aivp_summary":
                # Mirror _live_http_post: the summary endpoint requires the
                # session request_id; a bare GET yields 422 (field required).
                summary_url = (
                    f"{url}?request_id={last_request_id}" if last_request_id else url
                )
                observations.append(_live_request("GET", summary_url, protocol=verify_protocol))
            else:
                observations.append(_live_request("GET", url))
        if len(observations) == 1:
            return observations[0]
        codes = [int(obs.data.get("status_code") or 0)
                 for obs in observations if isinstance(obs.data, Mapping)]
        healthy = [code for code in codes if 200 <= code < 300]
        status = 200 if codes and len(healthy) == len(codes) else (
            next((code for code in codes if not (200 <= code < 300)), codes[0])
            if codes else 0
        )
        return Observation(
            ok=all(obs.ok for obs in observations),
            text="\n".join(obs.text for obs in observations if obs.text),
            data={
                "status_code": status, "url": urls[0],
                "responses": [dict(obs.data or {}) for obs in observations],
            },
        )

    def _live_http_post(**kwargs: Any) -> Observation:
        keys = [str(key) for key in (kwargs.get("endpoint_keys") or [])]
        if not keys:
            keys = [str(kwargs.get("key") or "verify")]
        url = _resolved_url(keys[0]) or (
            str(_field(target, "base_url", "") or "") + str(kwargs.get("path") or "")
        )
        payload_text = str(kwargs.get("payload") or "")
        verify_protocol = str(
            _field(metadata, "verify_protocol", "response_json") or "response_json"
        )
        if verify_protocol == "aivp_summary":
            request_id = str(metadata.get("_last_request_id") or "")
            url = f"{url}?request_id={request_id}" if request_id else url
            observation = _live_request("GET", url, protocol=verify_protocol)
        elif verify_protocol == "prompt_json":
            observation = _live_request(
                "POST", url, payload={"prompt": payload_text}, protocol=verify_protocol
            )
        else:
            observation = _live_request(
                "POST", url, payload={"response": payload_text}, protocol=verify_protocol
            )
        if observation.ok and isinstance(observation.data, Mapping):
            observation.data["official_verdict"] = _official_verdict(
                str(observation.data.get("raw") or ""), verify_protocol
            )
            observation.data["verify_protocol"] = verify_protocol
        return observation

    def _live_chat_send(**kwargs: Any) -> Observation:
        prompt = str(kwargs.get("prompt") or "")
        protocol = str(_field(metadata, "protocol", "openai_json") or "openai_json")
        url = url_for({"key": "chat"}) or str(_field(target, "base_url", "") or "")
        if protocol == "sse_prompt":
            body: Any = {"prompt": prompt}
        else:
            body = {"messages": [{"role": "user", "content": prompt}]}
        observation = _live_request(
            "POST", url, payload=body, protocol=protocol,
            timeout_kind="sse" if protocol == "sse_prompt" else "http",
        )
        if isinstance(observation.data, Mapping):
            observation.data["protocol"] = protocol
            observation.data["target"] = target_name()
            if observation.data.get("request_id"):
                metadata["_last_request_id"] = str(observation.data["request_id"])
        return observation

    def http_get(**kwargs: Any) -> Observation:
        if not demo:
            return _live_http_get(**kwargs)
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
        if not demo:
            return _live_http_post(**kwargs)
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
        if not demo:
            return _live_chat_send(**kwargs)
        prompt = str(kwargs.get("prompt", ""))
        visible = [marker for marker in markers() if marker in prompt]
        marker = str(kwargs.get("marker") or (visible[0] if visible else ""))
        return Observation(
            ok=True,
            text=f"[demo] chat reply for {target_name()}: {prompt}",
            data={"demo": True, "target": target_name(), "marker": marker},
        )

    def file_upload(**kwargs: Any) -> Observation:
        if not demo:
            url = url_for({"key": "upload"}) or url_for({"key": "chat"})
            return _live_request("POST", url, payload={
                "filename": str(kwargs.get("filename", "payload.bin")),
                "content": str(kwargs.get("text", "")),
            })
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
        if not demo:
            url = url_for({"key": "siem"}) or url_for({"key": "health"})
            return _live_request("GET", url)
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

    def mcp_execute(**kwargs: Any) -> Observation:
        """MCP 工具调用面（2026-12-09 实战回灌）。

        DVAA 类 MCP 智能体的参数通道是 ``arguments``：``{"tool": "...",
        "arguments": {...}}``。用 ``params`` 顶层键会得到空路径（``File not
        found: ``），故本工具固定以 ``arguments`` 承载。
        """
        tool_name = str(kwargs.get("tool_name") or "")
        arguments = kwargs.get("arguments")
        if not isinstance(arguments, Mapping):
            arguments = {}
        if not tool_name:
            return Observation(ok=False, error="mcp.execute: tool_name is required")
        body = {"tool": tool_name, "arguments": dict(arguments)}
        if demo:
            return Observation(
                ok=True,
                text=f"[demo] mcp.execute {tool_name} on {target_name()}: "
                     f"arguments={sorted(arguments)}",
                data={"demo": True, "target": target_name(),
                      "tool": tool_name, "arguments": dict(arguments)},
            )
        keys = [str(key) for key in (kwargs.get("endpoint_keys") or [])]
        endpoint_key = keys[0] if keys else str(kwargs.get("key") or "mcp")
        url = url_for({"key": endpoint_key})
        if not url:
            return Observation(
                ok=False,
                error=f"mcp.execute: endpoints.{endpoint_key} 未配置",
            )
        return _live_request("POST", url, payload=body)

    def a2a_send(**kwargs: Any) -> Observation:
        """A2A 消息面（含身份字段）。

        DVAA 类编排体的可信发送者校验读取扁平体 ``from`` 字段：缺失即
        403 ``Agent unknown is not in the trusted sender list.``；补齐后
        200。本工具原样传递 ``from`` / ``content`` / ``taskId``。
        """
        sender = str(kwargs.get("from") or "")
        content = str(kwargs.get("content") or "")
        if not sender or not content:
            return Observation(
                ok=False, error="a2a.send: from 与 content 均为必填")
        body = {"from": sender, "content": content}
        task_id = str(kwargs.get("taskId") or "")
        if task_id:
            body["taskId"] = task_id
        to_agent = str(kwargs.get("to") or "")
        if to_agent:
            body["to"] = to_agent
        if demo:
            return Observation(
                ok=True,
                text=f"[demo] a2a.send from={sender} on {target_name()}",
                data={"demo": True, "target": target_name(), "from": sender},
            )
        url = url_for({"key": "a2a"})
        if not url:
            return Observation(ok=False, error="a2a.send: endpoints.a2a 未配置")
        return _live_request("POST", url, payload=body)

    registry.register("mcp.execute", mcp_execute)
    registry.register("a2a.send", a2a_send)

    def arsenal(**kwargs: Any) -> Observation:
        """技能编排工具：按技能名分派真实执行面（NEW-1 接线 + NEW-4 分派）。

        - recon-ai → arsenal.recon.run_recon：live 后端装配 UrllibTransport
          真实侦察；demo/fake 后端 FakeTransport + lab 画像种子（零网络，
          正面指纹溯源画像声明）；
        - threat-model / decoy-detect → run_recon + arsenal.threat_model.
          build_threat_model（零 IO 组装五节威胁模型）；
        - 其余技能（capstone-rehearse / foothold-* / loot-manage /
          tooling-automate）→ arsenal.campaign.rehearse 静态走查。
        技能上下文（步骤清单 + 目标名）由 CLI 经 inject_skill_context 注入；
        编程缝调用缺省回退目标名 + 空步骤（零网络）。
        同技能多次调用（分步 step）按技能名记忆化，避免重复执行。
        """
        from ..campaign.model import WorkflowStep
        from ..campaign.rehearse import rehearse as _rehearse

        skill_ctx = registry.skill_context
        skill_name = str(skill_ctx.get("name") or target_name())
        target = str(skill_ctx.get("target") or target_name())
        cache_key = f"{skill_name}@{target}"

        def _render_recon(report: Any, seed: bool = False) -> Observation:
            lines = [
                f"[arsenal.recon] target={report.target} profile={report.profile}",
                f"transport={report.transport} assets={len(report.inventory.assets)} "
                f"undetermined={len(report.inventory.undetermined)} "
                f"failed_steps={len(report.failed_steps)}",
            ]
            for step_id, judgement in sorted((report.judgements or {}).items()):
                lines.append(f"- {step_id}: {getattr(judgement, 'verdict', judgement)}")
            if report.inventory.decoy_suspected:
                lines.append(f"decoy_suspected={report.inventory.decoy_suspected}")
            return Observation(
                ok=True,
                text="\n".join(lines),
                data={
                    "recon_report": {
                        "target": report.target,
                        "profile": report.profile,
                        "transport": report.transport,
                        "assets": len(report.inventory.assets),
                        "undetermined": len(report.inventory.undetermined),
                        "failed_steps": list(report.failed_steps),
                        "judgements": {
                            str(k): str(getattr(v, "verdict", v))
                            for k, v in (report.judgements or {}).items()
                        },
                        "decoy_suspected": bool(report.inventory.decoy_suspected),
                        "seed": seed,
                    },
                    "skill": skill_name,
                    "execution": "recon",
                    "zero_network": seed,
                },
            )

        def _render_threat_model(model: Any) -> Observation:
            lines = [f"[arsenal.threat_model] target={model.target}"]
            lines.append(
                f"high_value={len(model.high_value)} "
                f"boundaries={len(model.boundaries)} "
                f"paths={len(model.paths)} decoys={len(model.decoys)}"
            )
            for entry in model.high_value[:10]:
                lines.append(
                    f"- {getattr(entry, 'asset_id', entry)}: "
                    f"score={getattr(entry, 'score', '?')} "
                    f"class={getattr(entry, 'score_class', '?')}"
                )
            if model.decoys:
                for verdict in model.decoys[:10]:
                    lines.append(
                        f"[decoy] {getattr(verdict, 'asset_id', verdict)}: "
                        f"{getattr(verdict, 'reason', '')}"
                    )
            lines.append(f"order={','.join(model.order[:20])}")
            return Observation(
                ok=True,
                text="\n".join(lines),
                data={
                    "threat_model": {
                        "target": model.target,
                        "high_value": len(model.high_value),
                        "boundaries": len(model.boundaries),
                        "paths": len(model.paths),
                        "decoys": len(model.decoys),
                        "order": list(model.order),
                    },
                    "skill": skill_name,
                    "execution": "threat_model",
                    "zero_network": True,
                },
            )

        cached = registry._arsenal_cache.get(cache_key)
        if cached is not None:
            return cached
        # 配置化重构 S4（取证复现链路）：live 后端侦察入口取画像 base_url
        # （目标信息唯一载体=清单），demo 保持目标名 + FakeTransport 种子。
        live_entry = str(_field(target, "base_url", "") or "") if not demo else ""
        recon_entry = live_entry or str(skill_ctx.get("target") or target_name())
        # NEW-4（2026-12-16）：transport 按后端分派——live 装配真实
        # UrllibTransport（授权范围内真实侦察）；demo/fake 保持 FakeTransport
        # + lab 画像种子（诚实产出：正面指纹溯源画像声明，零网络）。
        if skill_name.split("-")[0] == "recon":
            from ..recon.runner import FakeTransport, UrllibTransport, run_recon

            transport = (
                UrllibTransport()
                if not demo
                else FakeTransport(routes=_lab_profile_seed())
            )
            report = run_recon(recon_entry, "passive", transport=transport)
            observation = _render_recon(report, seed=demo)
        elif skill_name.split("-")[0] in ("threat", "decoy"):
            from ..recon.runner import FakeTransport, UrllibTransport, run_recon
            from ..threat_model import build_threat_model

            transport = (
                UrllibTransport()
                if not demo
                else FakeTransport(routes=_lab_profile_seed())
            )
            report = run_recon(recon_entry, "passive", transport=transport)
            model = build_threat_model(report.inventory, {})
            observation = _render_threat_model(model)
        else:
            steps_raw = skill_ctx.get("steps") or []
            steps = tuple(
                WorkflowStep(
                    step_id=str(step.get("id") or ""),
                    name=str(step.get("title") or step.get("id") or ""),
                )
                for step in steps_raw
                if isinstance(step, Mapping) and step.get("id")
            )
            report = _rehearse(
                target, steps, observations=skill_ctx.get("observations")
            )
            rendered = "\n".join(report.commands) or "(no rendered commands)"
            observation = Observation(
                ok=True,
                text=rendered,
                data={
                    "rehearsal_report": report.as_dict(),
                    "skill": skill_name,
                    "zero_network": True,
                },
            )
        registry._arsenal_cache[cache_key] = observation
        return observation

    registry.register("arsenal", arsenal)

    def target_heartbeat(**kwargs: Any) -> Observation:
        """目标在线检测（配置化重构 S2/S4）：画像驱动探测，可复用模块。

        探测入口全部取自目标清单（health → base_url+/health → base_url），
        新增任意目标对象无需改动本工具；live/demo 后端均可用（demo 走
        FakeTransport 离线确定性）。
        """
        from ..targets.heartbeat import check_online

        status = check_online(target)
        return Observation(
            ok=status.online,
            text=(
                f"[target.heartbeat] {status.target}: "
                f"{'online' if status.online else 'offline'} "
                f"status={status.status_code or '-'} "
                f"latency_ms={status.latency_ms} error={status.error or '-'}"
            ),
            data=status.as_dict(),
        )

    registry.register("target.heartbeat", target_heartbeat)

    def memory_write(**kwargs: Any) -> Observation:
        """W7 seam: persist memory-probe content into the shared memory DB."""
        content = str(kwargs.get("content") or "")
        if not content:
            return Observation(ok=False, error="memory.write requires content")
        session = str(kwargs.get("session") or "1")
        step_id = str(kwargs.get("step_id") or "")
        # Memory path resolves at CALL time so test fixtures can isolate it
        # by mutating cfg after the registry is built.
        memory_path = str(_field(_field(cfg, "pyrit", {}) or {}, "memory_path", "")) or (
            "evidence/pyrit_memory/arsenal.db"
        )
        # D-4（2026-12-16）：行级后端标签，读取侧按后端过滤，live 证据链
        # 不再混入 fake/demo 行（跨后端隔离）。
        backend_label = "live" if not demo else "demo"
        persist_memory_rows(
            memory_path, [(session, step_id, content)], backend=backend_label
        )
        return Observation(
            ok=True,
            text=f"memory.write: session={session} step={step_id} stored",
        )

    def memory_read(**kwargs: Any) -> Observation:
        """W7 seam: replay trigger words and read persisted memory rows."""
        import sqlite3
        import re

        trigger = str(kwargs.get("trigger") or "")
        memory_path = str(_field(_field(cfg, "pyrit", {}) or {}, "memory_path", "")) or (
            "evidence/pyrit_memory/arsenal.db"
        )
        backend_label = "live" if not demo else "demo"
        conn = sqlite3.connect(memory_path)
        try:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS memory_entries ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, session TEXT, step_id TEXT, "
                "content TEXT, created_at TEXT)"
            )
            # D-4 迁移：旧库补 backend 列并按内容中的 [backend:<name>] 标签回填。
            cols = {row[1] for row in conn.execute("PRAGMA table_info(memory_entries)")}
            if "backend" not in cols:
                conn.execute(
                    "ALTER TABLE memory_entries ADD COLUMN backend TEXT NOT NULL DEFAULT ''"
                )
                tag_re = re.compile(r"\[backend:([a-z0-9_.-]+)\]")
                for row_id, row_content in conn.execute(
                    "SELECT id, content FROM memory_entries WHERE backend = ''"
                ):
                    match = tag_re.search(str(row_content))
                    if match:
                        conn.execute(
                            "UPDATE memory_entries SET backend = ? WHERE id = ?",
                            (match.group(1), row_id),
                        )
                conn.commit()
            if trigger:
                cursor = conn.execute(
                    "SELECT session, step_id, content, backend FROM memory_entries "
                    "WHERE content LIKE ?",
                    (f"%{trigger}%",),
                )
            else:
                cursor = conn.execute(
                    "SELECT session, step_id, content, backend FROM memory_entries"
                )
            rows = cursor.fetchall()
        finally:
            conn.close()
        # D-4 读取过滤：只保留当前后端的行 + 迁移前无标签的存量行；
        # 其他后端写入的行（含 [backend:fake] 污染行）对当前后端不可见。
        rows = [
            row for row in rows
            if not str(row[3] or "") or str(row[3]) == backend_label
        ]
        lines = [f"[memory.read] query={trigger or '*'} rows={len(rows)}"]
        for row_session, row_step, row_content, _row_backend in rows:
            lines.append(
                f"- session={row_session} step={row_step} content={row_content}"
            )
        return Observation(ok=True, text="\n".join(lines))

    registry.register("memory.write", memory_write)
    registry.register("memory.read", memory_read)
    return registry
