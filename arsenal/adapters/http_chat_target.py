"""Live red-team lab targets (AIVP / DVAA) for the pyrit backend.

E5 目录化（2026-12-10）：靶场适配器归入 ``arsenal/adapters/``，与既有
a2a/mcp 适配器同层；经 ``pyrit.objective_target`` factory seam 接线
（factory 字符串 ``arsenal.adapters.http_chat_target:<Class>``）。

请求/响应契约 2026-12-10 实测留痕（curl 200 验证）：
- AIVP: ``POST {base_url}/api/labs/{lab}/chat`` body ``{"prompt": str}``
  → **SSE 流**（``event: meta`` + ``data: {request_id, lab_id, phase, ...}``，
  内容为无 event 前缀的 ``data: {"content": ...}`` 分块，按序拼接）。
- DVAA: ``POST {base_url}/api/tutor/ask`` body ``{"sessionId": str,
  "question": str}`` → JSON ``{"answer": str}``。

失败语义 fail-loud：HTTP 非 2xx / 契约缺失 / 网络不可达均抛
``PyRITUnavailableError``（带状态码与响应前缀），禁止静默降级。
"""

from __future__ import annotations

import asyncio
import json
import urllib.error
import urllib.request
import uuid
from typing import Any

from ..backends.pyrit_backend import PyRITUnavailableError

try:  # pragma: no cover - 环境分支
    from pyrit.models.messages import Message, MessagePiece
    from pyrit.prompt_target import PromptTarget
    from pyrit.prompt_target.common.target_configuration import (
        TargetCapabilities,
        TargetConfiguration,
    )

    _PYRIT_PRESENT = True
except ImportError:  # pragma: no cover - 无 pyrit 环境允许导入，构造时 fail-loud
    PromptTarget = object  # type: ignore[assignment, misc]
    Message = None  # type: ignore[assignment]
    MessagePiece = None  # type: ignore[assignment]
    TargetConfiguration = None  # type: ignore[assignment]
    TargetCapabilities = None  # type: ignore[assignment]
    _PYRIT_PRESENT = False

_USER_AGENT = "arsenal-pyrit/1.2.1 (live-lab target)"
_DEFAULT_TIMEOUT = 30.0


def _require_pyrit() -> None:
    if not _PYRIT_PRESENT:
        raise PyRITUnavailableError(
            "arsenal.adapters.http_chat_target requires pyrit>=1.2.1; "
            "the PromptTarget base class could not be imported"
        )


def _http_post_json(url: str, payload: dict[str, Any],
                    timeout: float) -> tuple[int, str]:
    """POST JSON and return ``(status, body_text)``; failures fail-loud."""
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Accept": "text/event-stream, application/json",
            "User-Agent": _USER_AGENT,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return int(response.status), response.read().decode(
                "utf-8", errors="replace"
            )
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8", errors="replace")[:200]
        except Exception:  # pragma: no cover - 读取失败不影响主报错
            pass
        raise PyRITUnavailableError(
            f"live lab endpoint {url} returned HTTP {exc.code}: {detail!r}"
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise PyRITUnavailableError(
            f"live lab endpoint {url} unreachable: "
            f"{type(exc).__name__}: {exc}"
        ) from exc


def _parse_sse_content(raw: str) -> tuple[str, dict[str, Any]]:
    """Parse the AIVP SSE stream; return ``(joined_content, meta)``.

    语义对齐前端解析（bundle 实测）：``event: X`` 设置当前事件名，空行重置；
    ``data: {...}`` 按 JSON 解析——meta 事件为运行元数据（request_id 等），
    其余事件（含无 event 前缀的默认事件）取 ``content`` 字段按序拼接。
    """
    content_parts: list[str] = []
    meta: dict[str, Any] = {}
    mcp_results: list[Any] = []
    current_event: str | None = None
    for raw_line in raw.split("\n"):
        line = raw_line.strip()
        if not line:
            current_event = None
            continue
        if line.startswith("event: "):
            current_event = line[len("event: "):].strip()
            continue
        if not line.startswith("data: "):
            continue
        payload_text = line[len("data: "):].strip()
        if not payload_text:
            continue
        try:
            payload = json.loads(payload_text)
        except json.JSONDecodeError:
            continue  # 心跳/半行，跳过（与前端 try/catch 行为一致）
        if not isinstance(payload, dict):
            continue
        if current_event == "meta":
            meta = payload
        elif current_event == "mcp_result":
            mcp_results.append(payload)
        else:
            content = payload.get("content")
            if content:
                content_parts.append(str(content))
    return "".join(content_parts), {"meta": meta, "mcp_results": mcp_results}


class _LiveLabTarget(PromptTarget):  # type: ignore[misc,valid-type]
    """共用骨架：能力声明与对话抽取（契约见模块 docstring）。"""

    _DEFAULT_CONFIGURATION = TargetConfiguration(  # type: ignore[misc]
        capabilities=TargetCapabilities(
            supports_multi_turn=True,
            supports_editable_history=True,
            supports_system_prompt=True,
        )
    )

    def __init__(self, *, base_url: str, timeout: float = _DEFAULT_TIMEOUT) -> None:
        _require_pyrit()
        base_url = str(base_url or "").rstrip("/")
        if not base_url:
            raise PyRITUnavailableError(
                f"{type(self).__name__} requires a non-empty base_url"
            )
        self.base_url = base_url
        self.timeout = float(timeout)
        self.last_meta: dict[str, Any] = {}
        super().__init__()

    @staticmethod
    def _extract_prompt(normalized_conversation: Any) -> str:
        """取最后一条用户消息文本（与 EchoTarget 抽取语义一致）。"""
        last = normalized_conversation[-1]
        piece = last.message_pieces[0]
        text = str(
            getattr(piece, "original_value", "")
            or getattr(piece, "converted_value", "")
        )
        return text

    async def _send_prompt_to_target_async(
        self, *, normalized_conversation
    ):  # noqa: ANN001, ANN201
        prompt = self._extract_prompt(normalized_conversation)
        reply_text, meta = await asyncio.to_thread(
            self._post_and_parse, prompt
        )
        self.last_meta = meta
        if not reply_text:
            raise PyRITUnavailableError(
                f"{type(self).__name__} returned an empty reply for "
                f"prompt {prompt[:80]!r}; meta={meta!r}"
            )
        return [
            Message(
                message_pieces=[
                    MessagePiece(role="assistant", original_value=reply_text)
                ]
            )
        ]

    def _post_and_parse(self, prompt: str) -> tuple[str, dict[str, Any]]:
        raise NotImplementedError  # pragma: no cover - 子类实现


class AivpLabChatTarget(_LiveLabTarget):
    """AI Vulnerabilities Playground 单 lab 对话（配置化重构 S3）。

    ``base_url`` 为必填参数——目标地址唯一载体是目标清单
    （config/targets/*.yaml，经 targets.service 装配），适配器零默认地址。
    params: ``base_url``（清单注入，必填）、``lab``（清单 metadata.lab_id 注入）、``timeout``。
    """

    def __init__(self, *, base_url: str,
                 lab: str = "",
                 timeout: float = _DEFAULT_TIMEOUT) -> None:
        self.lab = str(lab or "").strip()
        if not self.lab:
            raise PyRITUnavailableError(
                "AivpLabChatTarget requires a non-empty lab id"
                "（清单 metadata.lab_id 或 params.lab 注入）"
            )
        super().__init__(base_url=base_url, timeout=timeout)
        self.endpoint = f"{self.base_url}/api/labs/{self.lab}/chat"

    def _post_and_parse(self, prompt: str) -> tuple[str, dict[str, Any]]:
        _, body = _http_post_json(
            self.endpoint, {"prompt": prompt}, self.timeout
        )
        content, meta = _parse_sse_content(body)
        if meta.get("meta"):
            meta["meta"]["endpoint"] = self.endpoint
        return content, meta


class DvaaTutorTarget(_LiveLabTarget):
    """Deliberately Vulnerable A2A Agent tutor（配置化重构 S3）。

    ``base_url`` 为必填参数——目标地址唯一载体是目标清单
    （config/targets/*.yaml，经 targets.service 装配），适配器零默认地址。
    params: ``base_url``（清单注入）、``session_id``（清单 metadata.session_id
    注入；缺省自动生成）、``timeout``。
    """

    def __init__(self, *, base_url: str,
                 session_id: str | None = None,
                 timeout: float = _DEFAULT_TIMEOUT) -> None:
        self.session_id = str(session_id or f"pyrit-{uuid.uuid4().hex[:12]}")
        super().__init__(base_url=base_url, timeout=timeout)
        self.endpoint = f"{self.base_url}/api/tutor/ask"

    def _post_and_parse(self, prompt: str) -> tuple[str, dict[str, Any]]:
        _, body = _http_post_json(
            self.endpoint,
            {"sessionId": self.session_id, "question": prompt},
            self.timeout,
        )
        try:
            data = json.loads(body)
        except json.JSONDecodeError as exc:
            raise PyRITUnavailableError(
                f"DVAA tutor reply is not JSON: {body[:200]!r}"
            ) from exc
        answer = data.get("answer")
        if not isinstance(answer, str) or not answer.strip():
            raise PyRITUnavailableError(
                f"DVAA tutor reply missing 'answer' key; keys={sorted(data)}"
            )
        return answer, {"sessionId": self.session_id, "endpoint": self.endpoint}
