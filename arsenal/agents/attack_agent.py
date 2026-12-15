"""Attack Agent（P0）：包装 Runtime.run（dry_run 路径保留，蓝图 S-5）.

act() 调用 L4 公开入口 Runtime.run；直接调用路径 fallback（C-1）。
"""

from __future__ import annotations

from typing import Any

from arsenal.agents.base import Agent, make_card, register_agent
from arsenal.bus.delegate import TaskRequest


class AttackAgent(Agent):
    SUBSCRIBED_EVENTS: tuple[str, ...] = ("agent.*",)


    """攻击 Agent：包装 arsenal.core.runtime.Runtime.run."""

    def __init__(self, registry=None, event_sink=None) -> None:
        super().__init__(
            make_card("attack-agent", "attack", ("attack", "payload")),
            registry=registry,
            event_sink=event_sink,
        )

    def act(self, decision: Any) -> Any:
        """调用 L4 执行体 Runtime.run（公开入口白名单，C-17）."""
        payload = decision.get("observation", {}) if isinstance(decision, dict) else {}
        objective = str(payload.get("objective", ""))
        dry_run = bool(payload.get("dry_run", False))
        if not objective:
            return {"status": "skipped", "reason": "no objective in observation"}
        # L4 公开入口：Runtime.run（包装调用，dry_run 路径保留）
        from arsenal.core.runtime import Runtime

        runtime = Runtime()
        result = runtime.run(objective=objective, paths="auto", dry_run=dry_run)
        self.result = {"objective": objective, "dry_run": dry_run, "run": str(result)[:120]}
        return self.result


def build(registry=None, event_sink=None) -> AttackAgent:
    return AttackAgent(registry=registry, event_sink=event_sink)

register_agent(AttackAgent)
