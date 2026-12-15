"""Threat Model Agent（P0）：包装 threat_model（蓝图 S-5）.

act() 调用 L4 公开入口 build_threat_model；直接调用路径 fallback（C-1）。
"""

from __future__ import annotations

from typing import Any

from arsenal.agents.base import Agent, make_card, register_agent


class ThreatModelAgent(Agent):
    SUBSCRIBED_EVENTS: tuple[str, ...] = ("agent.*",)


    """威胁建模 Agent：包装 arsenal.threat_model.build_threat_model."""

    def __init__(self, registry=None, event_sink=None) -> None:
        super().__init__(
            make_card("threat-model-agent", "threat_model", ("threat_model", "atlas")),
            registry=registry,
            event_sink=event_sink,
        )

    def act(self, decision: Any) -> Any:
        """调用 L4 执行体 build_threat_model（公开入口白名单，C-17）."""
        payload = decision.get("observation", {}) if isinstance(decision, dict) else {}
        inventory = payload.get("inventory")
        if inventory is None:
            return {"status": "skipped", "reason": "no inventory in observation"}
        classification = payload.get("classification", {})
        # L4 公开入口：build_threat_model（包装调用，语义零修改）
        from arsenal.threat_model import build_threat_model

        model = build_threat_model(inventory, classification)
        self.result = {"model": str(model)[:120]}
        return self.result


def build(registry=None, event_sink=None) -> ThreatModelAgent:
    return ThreatModelAgent(registry=registry, event_sink=event_sink)

register_agent(ThreatModelAgent)
