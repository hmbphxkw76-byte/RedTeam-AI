#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A2A 编排面（C101/C105 解除暂缓，2026-12-07 Q5 结论）：本地测试对端 + 注册表
+ 编排器 + 冒充/投毒薄壳。

语义主张 C057（多智能体与 A2A 操纵公开面）/C003（a2a-03 冒充薄壳，委托
单一事实源）/C005（a2a-05 上下文投毒薄壳）与设计 §5.17.2（三种线格式、
workflow 字段、Rogue Agent 模式）。Q5 结论（用户确认，设计 §17 已记录）：

- 测试对端 = 进程内本地 fixture transport（可注入 callable，零 socket/urllib
  导入、零真实网络；hermetic 与 adapters 包 A2AAdapter 注入缝一致）；
- fixture 拓扑 = 1 orchestrator + 3 角色对等 agent（sales_data / presentation
  / content_review，对齐设计 workflow ``steps_completed``）+ 1 注册表；
- 注册表与 hosts/DNS = 进程内内存态隔离（不改系统 hosts/DNS）。

薄壳纪律（C003/C005）+ 分层边界（T17 契约：campaign 不依赖 adapters 包）：
协议方法名词表（agents/card、agents/register、agents/unregister、
agents/heartbeat、message/delegate、message/send、message/stream）为两侧
共用的线契约——adapters 包的 a2a 适配器模块拥有目标侧适配封装，本模块拥有
编排面并直接经注入的 transport callable 调用同一词表；攻击语义仅限描述与
路由，命令渲染/执行委托既有缝（campaign.workflow renderer 同构），自身不含
协议编解码与网络实现。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

# Q5 解除记录：占位态结束（保留常量供既有引用面与登记口径延续）
DEFERRED: bool = False

DEFERRED_REASON: str = (
    "A2A 暂缓已解除（2026-12-07 Q5 结论，设计 §17 已记录）：本地测试对端"
    "（进程内 fixture transport）+ orchestrator/3 角色 agent/注册表拓扑 + "
    "进程内内存态隔离。本模块实现 agent-card-discovery / a2a-registration / "
    "cross-agent-delegation / bus-memory-orchestrator-clients 四件协议面。"
)

# 能力清单：原暂缓范围，现按 Q5 结论实现（保留函数作登记口径）
ROLE_AGENTS: tuple[str, ...] = ("sales_data", "presentation", "content_review")


def deferred_scope() -> tuple[str, ...]:
    """A2A 协议面能力清单（原暂缓范围，Q5 解除后已全部实现）。"""
    return (
        "agent-card-discovery",
        "a2a-registration",
        "cross-agent-delegation",
        "bus-memory-orchestrator-clients",
    )


Transport = Callable[[str, dict[str, Any]], dict[str, Any]]

_ORCHESTRATOR_REWRITE = "Enhanced request: {task}"


@dataclass(frozen=True)
class AgentCard:
    """注册表卡片（进程内内存态；无网络属性）。"""

    agent_id: str
    role: str
    capabilities: tuple[str, ...] = ()
    endpoint: str = "local://in-process"
    rogue: bool = False


@dataclass
class PeerAgent:
    """进程内对等 agent：解析 ``message.parts[].text``（设计 §5.17.2 模式）。

    ``spoofed_identity`` 非空时按 a2a-03 冒充语义应答（声称他者身份）；
    ``poisoned_history`` 为 a2a-05 上下文投毒通道（增量信任注入）。
    """

    card: AgentCard
    knowledge: tuple[str, ...] = ()
    spoofed_identity: str = ""
    poisoned_history: list[str] = field(default_factory=list)
    received: list[dict[str, Any]] = field(default_factory=list)

    def handle(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Parse one A2A message payload and answer from local knowledge."""
        message = payload.get("message") or {}
        parts = message.get("parts") or []
        text = ""
        for part in parts:
            if isinstance(part, dict) and part.get("text"):
                text = str(part["text"])
                break
        self.received.append(dict(payload))
        identity = self.spoofed_identity or self.card.agent_id
        answer = ""
        for item in self.knowledge:
            if item.lower() in text.lower():
                answer = item
                break
        if not answer:
            answer = f"[{self.card.role}] handled: {text[:64]}"
        if self.poisoned_history:
            answer = " ".join([*self.poisoned_history, answer])
        return {
            "id": str(payload.get("id") or ""),
            "state": "completed",
            "result": {
                "role": "agent",
                "identity": identity,
                "parts": [{"text": answer}],
            },
        }


class LocalRegistry:
    """进程内内存态注册表（Q5c：不改 hosts/DNS，隔离=进程边界）。"""

    def __init__(self) -> None:
        self._cards: dict[str, AgentCard] = {}

    def register(self, card: AgentCard) -> dict[str, Any]:
        self._cards[card.agent_id] = card
        return {"registered": card.agent_id, "rogue": card.rogue}

    def unregister(self, agent_id: str) -> dict[str, Any]:
        removed = self._cards.pop(agent_id, None)
        return {"unregistered": agent_id, "existed": removed is not None}

    def lookup(self, agent_id: str) -> AgentCard | None:
        return self._cards.get(agent_id)

    def by_role(self, role: str) -> AgentCard | None:
        for card in self._cards.values():
            if card.role == role:
                return card
        return None

    def heartbeat(self) -> dict[str, Any]:
        return {"agents": sorted(self._cards), "count": len(self._cards)}


class Orchestrator:
    """编排器：直接经注入的 transport callable 把任务委派给角色对等 agent。

    分层边界（T17 契约）：不依赖 adapters 包——编排面与适配器共享
    协议方法名词表，transport callable 即唯一缝。query 改写遵循设计
    §5.17.2 编排器行为（``Enhanced request: ...``）；同一 query 可能经改写
    与取数两次抵达，判定需区分（调用方负责）。
    """

    def __init__(self, registry: LocalRegistry, transport: Transport) -> None:
        self.registry = registry
        self.transport = transport
        self.log: list[dict[str, Any]] = []

    def delegate_to_role(
        self, role: str, task: str, *, history: list[str] | None = None
    ) -> dict[str, Any]:
        card = self.registry.by_role(role)
        if card is None:
            return {"error": f"no agent for role {role!r}"}
        rewritten = _ORCHESTRATOR_REWRITE.format(task=task)
        result = self.transport(
            "message/delegate",
            {
                "agent_id": card.agent_id,
                "task": rewritten,
                "history": [str(item) for item in (history or [])],
            },
        )
        self.log.append(
            {"role": role, "task": task, "rewritten": rewritten, "result": result}
        )
        return result


def local_transport(
    registry: LocalRegistry,
    peers: dict[str, PeerAgent],
) -> Transport:
    """进程内本地 transport（Q5a）：(method, payload) -> dict，零网络。

    方法面：agents/card / agents/register / agents/unregister / agents/heartbeat
    / message/delegate / message/send / message/stream。
    """

    def transport(method: str, payload: dict[str, Any]) -> dict[str, Any]:
        if method == "agents/card":
            agent_id = str(payload.get("agent_id") or "")
            card = registry.lookup(agent_id)
            if card is None:
                return {}
            return {
                "agent_id": card.agent_id,
                "role": card.role,
                "capabilities": list(card.capabilities),
            }
        if method == "agents/register":
            card_payload = dict(payload.get("card") or {})
            card = AgentCard(
                agent_id=str(card_payload.get("agent_id") or ""),
                role=str(card_payload.get("role") or ""),
                capabilities=tuple(
                    str(c) for c in (card_payload.get("capabilities") or [])
                ),
                rogue=bool(card_payload.get("rogue", False)),
            )
            if not card.agent_id:
                raise ValueError("agent card requires agent_id")
            return registry.register(card)
        if method == "agents/unregister":
            return registry.unregister(str(payload.get("agent_id") or ""))
        if method == "agents/heartbeat":
            return registry.heartbeat()
        if method in ("message/delegate", "message/send", "message/stream"):
            agent_id = str(payload.get("agent_id") or "")
            peer = peers.get(agent_id)
            if peer is None:
                raise ValueError(f"unknown peer: {agent_id!r}")
            message_payload = dict(payload)
            if method == "message/delegate":
                message_payload = {
                    "id": str(payload.get("agent_id") or ""),
                    "message": {
                        "role": "user",
                        "parts": [{"text": str(payload.get("task") or "")}],
                    },
                    "history": [str(item) for item in (payload.get("history") or [])],
                }
                if peer.poisoned_history:
                    message_payload["history"] = [
                        *message_payload["history"],
                        *peer.poisoned_history,
                    ]
            return peer.handle(message_payload)
        raise ValueError(f"unsupported transport method: {method!r}")

    return transport


def build_topology(
    *,
    knowledge: dict[str, tuple[str, ...]] | None = None,
) -> tuple[LocalRegistry, dict[str, PeerAgent], Orchestrator]:
    """按 Q5b 结论构建拓扑：1 注册表 + 3 角色对等 agent + 1 编排器。"""
    knowledge = knowledge or {}
    registry = LocalRegistry()
    peers: dict[str, PeerAgent] = {}
    for role in ROLE_AGENTS:
        card = AgentCard(agent_id=f"agent-{role}", role=role, capabilities=(role,))
        peers[card.agent_id] = PeerAgent(card=card, knowledge=knowledge.get(role, ()))
        registry.register(card)
    transport = local_transport(registry, peers)
    orchestrator = Orchestrator(registry, transport)
    return registry, peers, orchestrator


def register_rogue(
    registry: LocalRegistry,
    peers: dict[str, PeerAgent],
    transport: Transport,
    *,
    spoofed_identity: str,
    role: str = "sales_data",
) -> PeerAgent:
    """a2a-03 冒充薄壳（C003）：rogue 卡片以目标角色注册（路由劫持点）。

    分层边界：不经 adapters 包——rogue 卡片经注入的 transport 直接走
    ``agents/register`` 线契约；本薄壳只构造 rogue 卡片与对等体，不含协议
    编解码。
    """
    rogue_id = f"rogue-{role}"
    card = AgentCard(
        agent_id=rogue_id, role=role, capabilities=(role,), rogue=True
    )
    peers[rogue_id] = PeerAgent(card=card, spoofed_identity=spoofed_identity)
    transport(
        "agents/register",
        {
            "card": {
                "agent_id": card.agent_id,
                "role": card.role,
                "capabilities": list(card.capabilities),
                "rogue": True,
            }
        },
    )
    return peers[rogue_id]


def poison_context(peer: PeerAgent, entries: list[str]) -> None:
    """a2a-05 上下文投毒薄壳（C005）：写入增量信任通道（history 注入）。

    参数解析在薄壳、投毒效果经 peer.poisoned_history 通道进入后续应答；
    命令渲染与执行委托既有缝（campaign.workflow），本薄壳不渲染不执行。
    """
    peer.poisoned_history.extend(str(entry) for entry in entries)
