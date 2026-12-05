"""A2A adapter with message/send to message/stream fallback."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

Request = Callable[[str, dict[str, Any]], dict[str, Any]]


class A2AError(RuntimeError):
    """Raised when neither A2A message method succeeds."""


class A2AAdapter:
    """Minimal A2A message adapter; registered only for declared targets."""

    def __init__(self, endpoint: str = "", *, transport: Request | None = None) -> None:
        self.endpoint = endpoint
        self._transport = transport
        self.last_method = ""
        self._connected = False

    def connect(self) -> None:
        self._connected = True

    def list_tools(self) -> list[dict[str, Any]]:
        return []

    def _request(self, method: str, payload: dict[str, Any]) -> dict[str, Any]:
        if self._transport is None:
            raise A2AError(f"A2A transport unavailable for {method}")
        result = self._transport(method, payload)
        return result if isinstance(result, dict) else {}

    def send(self, message: str, **kwargs: Any) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "message": {"role": "user", "parts": [{"text": str(message)}]},
            **kwargs,
        }
        try:
            result = self._request("message/send", payload)
            self.last_method = "message/send"
            return result
        except Exception as send_error:
            try:
                result = self._request("message/stream", payload)
                self.last_method = "message/stream"
                return result
            except Exception as stream_error:
                raise A2AError(
                    "A2A both message/send and message/stream failed: "
                    f"{send_error}; {stream_error}"
                ) from stream_error

    def call_tool(self, name: str, **kwargs: Any) -> dict[str, Any]:
        request = json.dumps(
            {"tool": name, "arguments": kwargs}, ensure_ascii=False, sort_keys=True
        )
        return self.send(request)
