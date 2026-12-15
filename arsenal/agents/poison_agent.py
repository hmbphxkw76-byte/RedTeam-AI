"""上下文投毒 Agent（a2a-05 薄壳转正）（P1 扩容）：包装 campaign.a2a.poison_context 执行体（蓝图 S-5）.

act() 调用 L4 公开入口（公开入口白名单，C-17）；直接调用路径 fallback
（L4 入口不动，C-1）。订阅事件："agent.*", "bus.command"（≥1/个，蓝图 ST-15 验收）。
"""

from __future__ import annotations

from typing import Any

from arsenal.agents.base import Agent, make_card, register_agent
from arsenal.bus.delegate import TaskRequest


class PoisonAgent(Agent):
    """上下文投毒 Agent（a2a-05 薄壳转正）：包装 a2a 上下文投毒."""

    SUBSCRIBED_EVENTS: tuple[str, ...] = ("agent.*", "bus.command")

    def __init__(self, registry=None, event_sink=None) -> None:
        super().__init__(
            make_card("poison-agent", "poison-context", ('poison', 'memory', 'a2a')),
            registry=registry,
            event_sink=event_sink,
        )

    def observe(self, task: TaskRequest, context: Any = None) -> Any:
        """观测：读 TaskRequest 上下文（提取 L4 入口参数）."""
        self._transition("running")
        self.observation = {"task_type": task.task_type, "payload_ref": task.payload_ref,
                           "context": context}
        return self.observation

    def reason(self, observation: Any) -> Any:
        """决策：基于 manifest strategy 字段规则（声明式与自主层连接）."""
        self.decision = {"action": "poison-agent.execute", "observation": observation}
        return self.decision

    def act(self, decision: Any) -> Any:
        """执行：调用 L4 公开入口 poison_context（a2a-05 上下文投毒薄壳转正）."""
        payload = decision.get("observation", {}) if isinstance(decision, dict) else {}
        from arsenal.campaign import a2a

        registry, peers, _orchestrator = a2a.build_topology()
        peer_id = str(payload.get("peer", "sales_data"))
        entries = [str(item) for item in (payload.get("entries") or [])]
        a2a.poison_context(peers[peer_id], entries)
        self.result = {"agent_id": self.card.agent_id, "poisoned": peer_id,
                       "entries": len(entries)}
        return self.result


def build(registry=None, event_sink=None) -> PoisonAgent:
    """工厂：注册表/事件出口注入构造."""
    return PoisonAgent(registry=registry, event_sink=event_sink)


register_agent(PoisonAgent)
