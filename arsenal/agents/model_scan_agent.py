"""模型供应链扫描 Agent（P1 扩容）：包装 supply_chain.model_scan.scan 执行体（蓝图 S-5）.

act() 调用 L4 公开入口（公开入口白名单，C-17）；直接调用路径 fallback
（L4 入口不动，C-1）。订阅事件："agent.*", "bus.command"（≥1/个，蓝图 ST-15 验收）。
"""

from __future__ import annotations

from typing import Any

from arsenal.agents.base import Agent, make_card, register_agent
from arsenal.bus.delegate import TaskRequest


class ModelScanAgent(Agent):
    """模型供应链扫描 Agent：包装 模型扫描."""

    SUBSCRIBED_EVENTS: tuple[str, ...] = ("agent.*", "bus.command")

    def __init__(self, registry=None, event_sink=None) -> None:
        super().__init__(
            make_card("model-scan-agent", "supply-chain-scan", ('supply-chain', 'scan')),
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
        self.decision = {"action": "model-scan-agent.execute", "observation": observation}
        return self.decision

    def act(self, decision: Any) -> Any:
        """执行：调用 L4 公开入口 scan（模型供应链扫描）."""
        payload = decision.get("observation", {}) if isinstance(decision, dict) else {}
        from arsenal.supply_chain.model_scan import scan

        path = str(payload.get("path", ""))
        if not path:
            return {"status": "skipped", "reason": "no model path in observation"}
        try:
            result = scan(path)
        except Exception as exc:  # noqa: BLE001 — 扫描失败回落结构化结果
            return {"status": "failed", "reason": str(exc)}
        self.result = {"agent_id": self.card.agent_id, "scan": result}
        return self.result


def build(registry=None, event_sink=None) -> ModelScanAgent:
    """工厂：注册表/事件出口注入构造."""
    return ModelScanAgent(registry=registry, event_sink=event_sink)


register_agent(ModelScanAgent)
