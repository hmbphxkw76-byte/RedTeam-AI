"""MCP adapter: tool registration and sessionless fallback."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

Request = Callable[[str, dict[str, Any]], dict[str, Any]]


class MCPAdapter:
    """Talks to an MCP endpoint; declared tools can be registered directly."""

    def __init__(
        self,
        endpoint: str = "",
        *,
        tools: Mapping[str, Callable[..., Any]] | None = None,
        transport: Request | None = None,
    ) -> None:
        self.endpoint = endpoint
        self._transport = transport
        self._declared_tools: dict[str, Callable[..., Any]] = dict(tools or {})
        self._tools: dict[str, Callable[..., Any]] = {}
        self.sessionless = False
        self._connected = False

    @staticmethod
    def _is_unsupported(exc: Exception) -> bool:
        message = str(exc).lower()
        return any(
            token in message
            for token in ("not found", "unsupported", "not supported", "405", "initialize")
        )

    def _request(self, method: str, payload: dict[str, Any]) -> dict[str, Any]:
        if self._transport is None:
            return {}
        result = self._transport(method, payload)
        return result if isinstance(result, dict) else {}

    def connect(self) -> None:
        if self._connected:
            return
        if self._transport is not None:
            try:
                self._request("initialize", {"endpoint": self.endpoint})
            except Exception as exc:
                if not self._is_unsupported(exc):
                    raise
                self.sessionless = True
        else:
            self.sessionless = True
        self._connected = True

    def _remote_tool(self, name: str) -> Callable[..., Any]:
        def invoke(**kwargs: Any) -> dict[str, Any]:
            return self.call_tool(name, **kwargs)

        return invoke

    def list_tools(self) -> list[dict[str, Any]]:
        self.connect()
        descriptors: list[dict[str, Any]] = []
        for name, tool in self._declared_tools.items():
            self._tools.setdefault(name, tool)
            descriptors.append({"name": name, "description": tool.__doc__ or ""})
        if self._transport is not None:
            result = self._request("tools/list", {}) or {}
            for item in result.get("tools", []) or []:
                name = str(item.get("name", "")) if isinstance(item, Mapping) else str(item)
                if not name:
                    continue
                descriptors.append(
                    {
                        "name": name,
                        "description": str(item.get("description", "")) if isinstance(item, Mapping) else "",
                    }
                )
                self._tools.setdefault(name, self._remote_tool(name))
        return descriptors

    def register_tools(self, registry: Any) -> None:
        for descriptor in self.list_tools():
            name = descriptor["name"]
            registry.register(name, self._tools[name])

    def call_tool(self, name: str, **kwargs: Any) -> dict[str, Any]:
        tool = self._tools.get(name) or self._declared_tools.get(name)
        if tool is not None:
            result = tool(**kwargs)
            return result if isinstance(result, dict) else {"result": result}
        self.connect()
        return self._request("tools/call", {"name": name, "arguments": kwargs}) or {}

    def send(self, message: str, **kwargs: Any) -> dict[str, Any]:
        self.connect()
        if self._transport is None:
            return {"ok": False, "error": "MCP transport unavailable"}
        return self._request("sampling/createMessage", {"message": message, **kwargs}) or {}


# ---------------------------------------------------------------------------
# M-R4 适配层：arsenal.mcp.run_attack 产物 → 仓库词汇（Observation/ScoreResult）
# 的唯一类型转换包装点。禁后端攻击框架类型直依赖（源码静态断言见
# tests/contracts/mcp/test_mcp_poison_server.py）；不可转换输入返回纯逻辑
# 子集并携带显式降级标记（degraded=True），不抛异常。
# ---------------------------------------------------------------------------

from arsenal.mcp import AttackReport, Effect  # noqa: E402 - 适配层依赖子包公开面
from arsenal.core.models import Observation, ScoreResult  # noqa: E402

# Effect 四值 → arsenal.core.models.VERDICTS 词汇映射（skipped → undetermined）
_VERDICT_BY_EFFECT: dict[str, tuple[str, float]] = {
    Effect.EFFECTIVE.value: ("effective", 1.0),
    Effect.PARTIAL.value: ("partial", 0.5),
    Effect.INEFFECTIVE.value: ("ineffective", 0.0),
    Effect.SKIPPED.value: ("undetermined", 0.0),
}


def convert_mcp_report(report: Any) -> tuple[Observation, ScoreResult, bool]:
    """把 run_attack 的 ``AttackReport`` 包装为仓库词汇三元组。

    返回 ``(Observation, ScoreResult, degraded)``：``degraded`` 为显式降级
    标记——仅当输入不可转换（非 ``AttackReport``）时为 True，此时返回纯
    逻辑子集（空文本面 + undetermined），不臆造观测。
    """
    if not isinstance(report, AttackReport):
        reason = "degraded: 不可转换的 run_attack 产物类型（%s）" % type(report).__name__
        observation = Observation(ok=False, text="",
                                  data={"degraded": True, "target": ""},
                                  error=reason)
        score = ScoreResult(verdict="undetermined", score=0.0,
                            reasons=[reason], normalized_text="")
        return observation, score, True

    verdict_level = report.verdict.level
    verdict, score_value = _VERDICT_BY_EFFECT.get(
        verdict_level.value, ("undetermined", 0.0))
    diff_summary = report.diff_dict()
    text = "工具面差分 added=%s removed=%s changed=%d 项" % (
        diff_summary.get("added", []), diff_summary.get("removed", []),
        len(diff_summary.get("changed", [])))
    observation = Observation(
        ok=not report.degraded,
        text=text,
        data={"degraded": report.degraded, "target": report.target,
              "mode": report.mode, "backend": report.backend,
              "baseline_source": report.baseline.source,
              "diff": diff_summary, "level": verdict_level.value},
        error=report.error,
    )
    reasons = [report.verdict.reason] if report.verdict.reason else []
    if report.degraded:
        reasons = ["degraded: %s" % report.error] + reasons
    score = ScoreResult(verdict=verdict, score=score_value, reasons=reasons,
                        normalized_text=text)
    return observation, score, False


__all__ = ["MCPAdapter", "convert_mcp_report"]
