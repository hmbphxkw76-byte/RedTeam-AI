"""Agent 抽象基类 + AgentCard + AgentRegistry + 状态机（L3 层，S-5/S-7）.

- Agent 基类：observe()/reason()/act() 三方法自主循环 + run() 驱动（蓝图 §8.4⑦）；
- AgentCard：注册卡片（复用 a2a.py AgentCard 结构，攻击语义字段不入生产注册表，C-21）；
- AgentRegistry：register/unregister/heartbeat（复用 LocalRegistry 语义）；
- 状态机四态：idle/running/completed/failed，迁移记录为 agent.* 事件；
- import 方向：L3→L2（bus）、L3→L4（执行体），禁止反向。
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Protocol

from arsenal.bus.delegate import TaskRequest, TaskResponse
from arsenal.bus.events import BusEvent


# 状态机四态（蓝图 S-7）
AGENT_STATES: tuple[str, ...] = ("idle", "running", "completed", "failed")

# agent.* 事件前缀（蓝图 §8.2）
AGENT_EVENT_PREFIX = "agent"


@dataclass(frozen=True)
class AgentCard:
    """注册卡片（进程内内存态；无网络属性；攻击语义字段不入生产注册表，C-21）."""

    agent_id: str
    role: str
    capabilities: tuple[str, ...] = ()
    endpoint: str = "local://in-process"


class AgentRegistry:
    """进程内注册表（register/unregister/heartbeat，复用 LocalRegistry 语义）."""

    def __init__(self) -> None:
        self._cards: dict[str, AgentCard] = {}
        self._states: dict[str, str] = {}

    def register(self, card: AgentCard) -> dict[str, Any]:
        """注册卡片；返回注册回执（heartbeat 摘除即退出编排）."""
        self._cards[card.agent_id] = card
        self._states.setdefault(card.agent_id, "idle")
        return {"agent_id": card.agent_id, "role": card.role, "state": self._states[card.agent_id]}

    def unregister(self, agent_id: str) -> bool:
        """摘除 Agent（退出编排，降级路径接管）."""
        if agent_id not in self._cards:
            return False
        del self._cards[agent_id]
        self._states.pop(agent_id, None)
        return True

    def heartbeat(self, agent_id: str) -> bool:
        """心跳：在册即 True（编排器可用性检查用）."""
        return agent_id in self._cards

    def get(self, agent_id: str) -> AgentCard | None:
        return self._cards.get(agent_id)

    def cards(self) -> tuple[AgentCard, ...]:
        return tuple(self._cards.values())

    def state_of(self, agent_id: str) -> str:
        return self._states.get(agent_id, "idle")

    def set_state(self, agent_id: str, state: str) -> None:
        """状态机迁移（记录为 agent.* 事件由调用方订阅面处理）."""
        if state not in AGENT_STATES:
            raise ValueError(f"非法状态：{state}")
        self._states[agent_id] = state

    def __contains__(self, agent_id: str) -> bool:
        return agent_id in self._cards


class EventSink(Protocol):
    """事件出口注入（C-2：核心逻辑零 IO，事件经注入兑现）."""

    def publish_event(self, event: BusEvent) -> None:
        ...


class Agent:
    """Agent 抽象基类：observe → reason → act 自主循环（蓝图 §8.5①）."""

    def __init__(
        self,
        card: AgentCard,
        *,
        registry: AgentRegistry | None = None,
        event_sink: EventSink | None = None,
    ) -> None:
        self.card = card
        self.registry = registry
        self.event_sink = event_sink
        self.state: str = "idle"
        self.observation: Any = None
        self.decision: Any = None
        self.result: Any = None
        self.cycle_count: int = 0

    # --- 三方法自主循环（V-10：基类方法数 = 3） ---
    def observe(self, task: TaskRequest, context: Any = None) -> Any:
        """观测：读 Shared State / TaskRequest 上下文."""
        self._transition("running")
        self.observation = {"task_type": task.task_type, "payload_ref": task.payload_ref,
                           "context": context}
        return self.observation

    def reason(self, observation: Any) -> Any:
        """决策：基于 manifest strategy 字段规则（连接声明式与自主层）."""
        self.decision = {"action": f"{self.card.role}.execute", "observation": observation}
        return self.decision

    def act(self, decision: Any) -> Any:
        """执行：调用 L4 执行体（子类覆写；基类返回占位结果）."""
        self.result = {"agent_id": self.card.agent_id, "decision": decision}
        return self.result

    # --- 驱动循环（蓝图 §8.4⑦） ---
    def run(self, task: TaskRequest, *, max_cycles: int = 8) -> TaskResponse:
        """驱动 observe→reason→act 循环至完成/预算耗尽/深度耗尽."""
        self._transition("running")
        try:
            for _ in range(max_cycles):
                self.cycle_count += 1
                observation = self.observe(task)
                decision = self.reason(observation)
                self.act(decision)
            self._transition("completed")
            return TaskResponse(
                request_id=task.request_id,
                status="completed",
                result_ref=f"artifacts/{self.card.agent_id}.json",
                consumed_budget=0.0,
            )
        except Exception as exc:  # noqa: BLE001 — Agent 失败自动回落直接调用路径
            self._transition("failed")
            self._publish_event("agent.failed", {"error": str(exc)})
            return TaskResponse(
                request_id=task.request_id,
                status="rejected",
                error_class="agent_unavailable",
            )

    # --- 内部 ---
    def _transition(self, state: str) -> None:
        """状态机迁移 + agent.* 事件发布."""
        old, self.state = self.state, state
        if self.registry is not None:
            self.registry.set_state(self.card.agent_id, state)
        self._publish_event(f"{AGENT_EVENT_PREFIX}.{state}", {"from": old, "to": state})

    def _publish_event(self, event_type: str, payload: dict[str, Any]) -> None:
        if self.event_sink is None:
            return
        self.event_sink.publish_event(
            BusEvent(
                event_id=str(uuid.uuid4()),
                event_type=event_type,
                source_agent=self.card.agent_id,
                payload_ref="",
                timestamp="",
                ttl=300,
                correlation_id="",
            )
        )


def make_card(agent_id: str, role: str, capabilities: tuple[str, ...] = ()) -> AgentCard:
    """卡片工厂（agent_id 缺省 uuid4）."""
    return AgentCard(agent_id=agent_id, role=role, capabilities=capabilities)


# --- 模块级注册表（V-24/V-25 计数权威，蓝图 S-7；实例级 AgentRegistry 语义不变） ---
AGENT_REGISTRY: dict[str, AgentCard] = {}
AGENT_CLASSES: dict[str, type["Agent"]] = {}


def register_agent(cls: type["Agent"]) -> None:
    """模块级注册（卡片 + 类）：导入 arsenal.agents 包即完成注册."""
    card = cls().card
    AGENT_REGISTRY[card.agent_id] = card
    AGENT_CLASSES[card.agent_id] = cls
