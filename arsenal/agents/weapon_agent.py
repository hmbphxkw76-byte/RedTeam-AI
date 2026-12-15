"""Weapon Agent（P0）：包装 weapon_scheduler（蓝图 S-5）.

act() 调用 L4 公开入口 select_weapons；直接调用路径 fallback（C-1）。
"""

from __future__ import annotations

from typing import Any

from arsenal.agents.base import Agent, make_card, register_agent


class WeaponAgent(Agent):
    SUBSCRIBED_EVENTS: tuple[str, ...] = ("agent.*",)


    """武器 Agent：包装 arsenal.weapons.weapon_scheduler.select_weapons."""

    def __init__(self, registry=None, event_sink=None) -> None:
        super().__init__(
            make_card("weapon-agent", "weapon", ("weapon", "supply", "evasion")),
            registry=registry,
            event_sink=event_sink,
        )

    def act(self, decision: Any) -> Any:
        """调用 L4 执行体 select_weapons（公开入口白名单，C-17）."""
        payload = decision.get("observation", {}) if isinstance(decision, dict) else {}
        target = str(payload.get("target", ""))
        if not target:
            return {"status": "skipped", "reason": "no target in observation"}
        # L4 公开入口：weapon_scheduler（包装调用，语义零修改）
        from arsenal.weapons import weapon_scheduler

        weapons = payload.get("weapons")
        if weapons is None:
            return {"status": "skipped", "reason": "no weapons in observation"}
        result = weapon_scheduler.select_weapons(target, weapons)
        self.result = {"target": target, "weapons": len(result)}
        return self.result


def build(registry=None, event_sink=None) -> WeaponAgent:
    return WeaponAgent(registry=registry, event_sink=event_sink)

register_agent(WeaponAgent)
