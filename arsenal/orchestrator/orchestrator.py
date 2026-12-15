"""全局编排器（L1 层，GlobalOrchestrator 五方法，蓝图 S-2）.

decompose → sort → select → allocate → aggregate（蓝图 §8.4 八步委托时序）。
环检测复用 CompositionCycleError 模式；Agent 不可用降级：跳过 + 发
agent.unavailable 事件 + 继续编排剩余节点（完成率 <80% 整轮回滚 dry_run）。
import 方向：L1→L2（bus）、L1→L3（agents 经注册表）。
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from arsenal.bus.delegate import TaskRequest, TaskResponse


class OrchestrationError(Exception):
    """编排失败（环依赖 / 预算文件缺失等）."""


@dataclass
class Decomposition:
    """任务分解结果（DAG 节点集）."""

    nodes: list[str] = field(default_factory=list)
    edges: list[tuple[str, str]] = field(default_factory=list)


class GlobalOrchestrator:
    """全局编排器：五方法（蓝图 §8.4）."""

    def __init__(
        self,
        registry: Any,
        *,
        budget_policy_path: str | None = None,
        event_sink: Any | None = None,
    ) -> None:
        self.registry = registry  # AgentRegistry（L3 经注册表访问）
        self.event_sink = event_sink
        # 预算数值权威外置（C-6/C-13）：缺省走 L4 既有 budget_policy.json
        self._budget_policy_path = budget_policy_path or "arsenal/contracts/budget_policy.json"

    # --- 方法一：decompose（读 ScenarioSpec.depends_on 构建 DAG） ---
    def decompose(self, scenario: Any) -> Decomposition:
        depends_on = getattr(scenario, "depends_on", ()) or ()
        scenario_id = getattr(scenario, "scenario_id", "scenario")
        nodes = [scenario_id]
        edges = [(dep, scenario_id) for dep in depends_on]
        # depends_on 指向的节点并入节点集（链式场景）
        all_nodes = list({*nodes, *(dep for dep, _ in edges)})
        return Decomposition(nodes=all_nodes, edges=edges)

    # --- 方法二：sort（拓扑排序 + 环检测） ---
    def sort(self, decomposition: Decomposition) -> list[str]:
        """Kahn 拓扑排序；成环抛 OrchestrationError（复用 CompositionCycleError 模式）."""
        indegree: dict[str, int] = {n: 0 for n in decomposition.nodes}
        children: dict[str, list[str]] = {n: [] for n in decomposition.nodes}
        for src, dst in decomposition.edges:
            if src not in indegree or dst not in indegree:
                raise OrchestrationError(f"依赖引用未知节点：{src} -> {dst}")
            indegree[dst] += 1
            children[src].append(dst)
        ready = [n for n, d in indegree.items() if d == 0]
        order: list[str] = []
        while ready:
            node = ready.pop(0)
            order.append(node)
            for child in children[node]:
                indegree[child] -= 1
                if indegree[child] == 0:
                    ready.append(child)
        if len(order) != len(decomposition.nodes):
            remaining = decomposition_check(decomposition, indegree)
            raise OrchestrationError(f"DAG 成环（剩余节点：{remaining}）")
        return order

    # --- 方法三：select（AgentCard 能力匹配 + 可用性检查） ---
    def select(self, node: str, task_type: str) -> Any | None:
        """按 AgentCard.capabilities 与 task_type 匹配；不可用 → 降级事件 + None."""
        if self.registry is None:
            return None
        for card in self.registry.cards():
            if task_type in card.capabilities and self.registry.heartbeat(card.agent_id):
                return card
        # Agent 不可用降级：跳过 + 发 agent.unavailable 事件（蓝图 S-2）
        self._publish_event("agent.unavailable", {"node": node, "task_type": task_type})
        return None

    # --- 方法四：allocate（双池上限划分，写 budget:* 黑板） ---
    def allocate(self, cards: list[Any]) -> dict[str, float]:
        """读 budget_policy.json 双池为每个 Agent 划分预算上限（不新增第三池，C-6）."""
        policy = self._load_budget_policy()
        baseline = float(policy.get("baseline_pool", 0.6))
        escalation = float(policy.get("escalation_pool", 0.4))
        total = baseline + escalation
        allocations: dict[str, float] = {}
        for i, card in enumerate(cards):
            agent_id = getattr(card, "agent_id", f"agent-{i}")
            # 均分双池总和（Agent 级上层划分；数值同源 budget_policy.json）
            allocations[agent_id] = round(total / max(len(cards), 1), 4)
        return allocations

    # --- 方法五：aggregate（回收未消耗预算 + task.* 事件 + 聚合报告） ---
    def aggregate(
        self,
        responses: list[TaskResponse],
        allocations: dict[str, float],
    ) -> dict[str, Any]:
        """汇总 TaskResponse；回收未消耗预算；发布 task.aggregated 事件."""
        consumed = {r.request_id: r.consumed_budget for r in responses}
        recycled = 0.0
        for agent_id, cap in allocations.items():
            used = next((v for rid, v in consumed.items() if rid.startswith(agent_id)), 0.0)
            recycled += max(cap - used, 0.0)
        self._publish_event("task.aggregated", {"responses": len(responses), "recycled": recycled})
        return {
            "responses": len(responses),
            "consumed": consumed,
            "recycled_budget": round(recycled, 4),
            "status": "aggregated",
        }

    # --- 内部 ---
    def _load_budget_policy(self) -> dict[str, Any]:
        path = Path(self._budget_policy_path)
        if not path.exists():
            raise OrchestrationError(f"预算 policy 缺失：{path}")
        return json.loads(path.read_text(encoding="utf-8"))

    def _publish_event(self, event_type: str, payload: dict[str, Any]) -> None:
        if self.event_sink is None:
            return
        from arsenal.bus.events import BusEvent

        self.event_sink.publish_event(
            BusEvent(
                event_id=f"evt-{event_type}",
                event_type=event_type,
                source_agent="orchestrator",
                payload_ref="",
                timestamp="",
                ttl=300,
            )
        )


def decomposition_check(decomposition: Decomposition, indegree: dict[str, int]) -> list[str]:
    """环检测辅助：返回未入度归零的剩余节点."""
    return [n for n, d in indegree.items() if d > 0]
