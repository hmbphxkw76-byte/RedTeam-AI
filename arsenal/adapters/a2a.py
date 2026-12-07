"""A2A adapter with message/send to message/stream fallback.

Q5 resolution (design §17, 2026-12-07): the A2A deferred faces land as thin
protocol wrappers over the injected transport — agent-card discovery,
registration/unregistration and cross-agent delegation. The transport remains
the single seam (callable ``(method, payload) -> dict``); no socket/urllib
imports and no real network anywhere. Attack semantics live in the campaign
layer (C003/C005 thin-shell discipline: this module never attacks).
"""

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

    # -- Q5-resolved thin protocol faces (transport-injected, no network) --

    def discover_agent_card(self, agent_id: str = "") -> dict[str, Any]:
        """Agent-card discovery: request the peer's card via the transport."""
        card = self._request(
            "agents/card", {"agent_id": str(agent_id), "endpoint": self.endpoint}
        )
        if not card:
            raise A2AError("agent card discovery returned no card")
        return card

    def register_agent(self, card: dict[str, Any]) -> dict[str, Any]:
        """Registration: publish an agent card to the registry via transport."""
        if not card:
            raise A2AError("agent card registration requires a non-empty card")
        return self._request("agents/register", {"card": dict(card)})

    def unregister_agent(self, agent_id: str) -> dict[str, Any]:
        """Unregistration: remove an agent card from the registry."""
        return self._request("agents/unregister", {"agent_id": str(agent_id)})

    def delegate(
        self,
        agent_id: str,
        task: str,
        *,
        history: list[str] | None = None,
    ) -> dict[str, Any]:
        """Cross-agent delegation: forward a task with optional history.

        ``history`` is the workflow's incremental-trust channel (design
        §5.17.2); the transport decides how the peer consumes it.
        """
        payload: dict[str, Any] = {
            "agent_id": str(agent_id),
            "task": str(task),
            "history": [str(item) for item in (history or [])],
        }
        return self._request("message/delegate", payload)
