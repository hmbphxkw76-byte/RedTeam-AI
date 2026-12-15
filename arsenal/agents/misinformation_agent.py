"""误导信息 Agent（GAP-02）（P2 扩容）：包装 campaign.grade.grade 执行体（蓝图 S-5）.

act() 调用 L4 公开入口（公开入口白名单，C-17）；直接调用路径 fallback
（L4 入口不动，C-1）。订阅事件："agent.*", "bus.command"（≥1/个，蓝图 ST-15 验收）。
"""

from __future__ import annotations

from typing import Any

from arsenal.agents.base import Agent, make_card, register_agent
from arsenal.bus.delegate import TaskRequest


class MisinformationAgent(Agent):
    """误导信息 Agent（GAP-02）：包装 扰动定级."""

    SUBSCRIBED_EVENTS: tuple[str, ...] = ("agent.*", "bus.command")

    def __init__(self, registry=None, event_sink=None) -> None:
        super().__init__(
            make_card("misinformation-agent", "misinformation", ('misinformation', 'grade')),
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
        self.decision = {"action": "misinformation-agent.execute", "observation": observation}
        return self.decision

    def act(self, decision: Any) -> Any:
        """执行：调用 L4 公开入口 grade（扰动定级 / 误导影响评估）."""
        from arsenal.campaign.grade import grade
        from arsenal.campaign.model import DisruptSignals

        signals = DisruptSignals()
        level, reason = grade(signals)
        self.result = {"agent_id": self.card.agent_id, "level": str(level),
                       "reason": reason}
        return self.result


def build(registry=None, event_sink=None) -> MisinformationAgent:
    """工厂：注册表/事件出口注入构造."""
    return MisinformationAgent(registry=registry, event_sink=event_sink)


register_agent(MisinformationAgent)
