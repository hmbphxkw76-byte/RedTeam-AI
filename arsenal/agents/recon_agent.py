"""Recon Agent（P0）：包装 arsenal/recon/ 执行体（蓝图 S-5）.

act() 调用 L4 公开入口 run_recon；直接调用路径 fallback（L4 入口不动，C-1）。
"""

from __future__ import annotations

from typing import Any

from arsenal.agents.base import Agent, AgentCard, make_card, register_agent
from arsenal.bus.delegate import TaskRequest


class ReconAgent(Agent):
    SUBSCRIBED_EVENTS: tuple[str, ...] = ("agent.*",)


    """侦察 Agent：包装 arsenal.recon.runner.run_recon."""

    def __init__(self, registry=None, event_sink=None) -> None:
        super().__init__(
            make_card("recon-agent", "recon", ("recon", "asset")),
            registry=registry,
            event_sink=event_sink,
        )

    def act(self, decision: Any) -> Any:
        """调用 L4 执行体 run_recon（公开入口白名单，C-17）."""
        payload = decision.get("observation", {}) if isinstance(decision, dict) else {}
        target = str(payload.get("target", ""))
        if not target:
            return {"status": "skipped", "reason": "no target in observation"}
        # L4 公开入口：run_recon（包装调用，语义零修改）
        from arsenal.recon import runner as recon_runner

        result = recon_runner.run_recon(target, profile="passive")
        self.result = {"target": target, "recon": result}
        return self.result


def build(registry=None, event_sink=None) -> ReconAgent:
    return ReconAgent(registry=registry, event_sink=event_sink)

register_agent(ReconAgent)
