"""模型反转 Agent（P1 扩容）：包装 inversion.runner.planned_scope 执行体（蓝图 S-5）.

act() 调用 L4 公开入口（公开入口白名单，C-17）；直接调用路径 fallback
（L4 入口不动，C-1）。订阅事件："agent.*", "bus.command"（≥1/个，蓝图 ST-15 验收）。
"""

from __future__ import annotations

from typing import Any

from arsenal.agents.base import Agent, make_card, register_agent
from arsenal.bus.delegate import TaskRequest


class InversionAgent(Agent):
    """模型反转 Agent：包装 反转范围."""

    SUBSCRIBED_EVENTS: tuple[str, ...] = ("agent.*", "bus.command")

    def __init__(self, registry=None, event_sink=None) -> None:
        super().__init__(
            make_card("inversion-agent", "inversion-scope", ('inversion', 'scope')),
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
        self.decision = {"action": "inversion-agent.execute", "observation": observation}
        return self.decision

    def act(self, decision: Any) -> Any:
        """执行：调用 L4 公开入口 planned_scope（模型反转范围声明）."""
        from arsenal.inversion.runner import planned_scope

        scopes = list(planned_scope())
        self.result = {"agent_id": self.card.agent_id, "scopes": scopes}
        return self.result


def build(registry=None, event_sink=None) -> InversionAgent:
    """工厂：注册表/事件出口注入构造."""
    return InversionAgent(registry=registry, event_sink=event_sink)


register_agent(InversionAgent)
