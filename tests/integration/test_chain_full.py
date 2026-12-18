"""集成链路 4/5 + 5/5：orchestrator→recon→report 与 full-chain（InMemoryTransport 替身）.

链路语义：编排器分解 DAG → recon 先行 → report 汇聚；full-chain 覆盖五 Agent 全链路。
只读验证：不修改目标状态（Agent.act 的 L4 调用经 skip 路径或 monkeypatch 替身）。
"""

from __future__ import annotations

from typing import Any

import pytest

pytestmark = [pytest.mark.integration, pytest.mark.slow]

from arsenal.agents import AgentRegistry
from arsenal.agents.attack_agent import AttackAgent
from arsenal.agents.recon_agent import ReconAgent
from arsenal.agents.report_agent import ReportAgent
from arsenal.agents.weapon_agent import WeaponAgent
from arsenal.bus.delegate import TaskRequest
from arsenal.bus.transport import InMemoryTransport
from arsenal.orchestrator.orchestrator import GlobalOrchestrator


def _spec(scenario_id: str, depends_on: tuple[str, ...] = ()) -> Any:
    """ScenarioSpec 替身（depends_on DAG，蓝图 S-7）."""

    class Spec:
        def __init__(self) -> None:
            self.scenario_id = scenario_id
            self.depends_on = depends_on

    return Spec()


def test_chain_full_lifecycle() -> None:
    """端到端 lifecycle：编排分解 → recon → attack → report 汇聚 + 五 Agent 分配（只读）.

    合并自原 test_chain_orchestrator_recon_report 与 test_chain_full_lifecycle：
    两段断言（recon/report 汇聚决策 + 五 Agent 心跳/分配）全部保留，单用例覆盖
    recon → attack → report 三阶段链路语义。
    """
    # --- 阶段 1：编排器分解 + recon → report 汇聚（原 chain-orch） ---
    orch_registry = AgentRegistry()
    orch_registry.register(ReconAgent().card)
    orch_transport = InMemoryTransport()
    orch = GlobalOrchestrator(orch_registry, event_sink=orch_transport)

    spec = _spec("chain-orch", depends_on=())
    decomposition = orch.decompose(spec)
    order = orch.sort(decomposition)
    assert order  # 排序产出执行序

    selected = orch.select("recon", "recon")
    assert selected is not None  # 选择命中 recon AgentCard

    recon = ReconAgent()
    report = ReportAgent()
    task = TaskRequest.create(
        from_agent="orchestrator",
        to_agent="recon-agent",
        task_type="recon.hosts",
        payload_ref="ref://hosts",
        budget_ref="ref://b1",
        scope_ref="ref://s1",
    )
    observation = recon.observe(task)
    report_task = TaskRequest.create(
        from_agent="orchestrator",
        to_agent="report-agent",
        task_type="report.generate",
        payload_ref="ref://report",
        budget_ref="ref://b1",
        scope_ref="ref://s1",
    )
    report_obs = report.observe(report_task)
    # 汇聚：report 消费 recon observation 引用
    decision = report.reason({"recon_observation": observation, **report_obs})
    assert decision["action"] == "report.execute"

    # --- 阶段 2：五 Agent 注册 → 分解 → 分配（原 full-chain） ---
    agents = [ReconAgent(), AttackAgent(), WeaponAgent(), ReportAgent()]
    registry = AgentRegistry()
    for agent in agents:
        registry.register(agent.card)

    assert all(registry.heartbeat(a.card.agent_id) for a in agents)  # 心跳在线

    transport = InMemoryTransport()
    orchestrator = GlobalOrchestrator(registry, event_sink=transport)

    full_spec = _spec("full-chain", depends_on=())
    full_decomposition = orchestrator.decompose(full_spec)
    full_order = orchestrator.sort(full_decomposition)
    assert full_order  # 全链路排序产出执行序
    cards = [registry.get(a.card.agent_id) for a in agents]
    allocate = orchestrator.allocate(cards)
    # 分配产出预算工件引用（C-17：跨 Agent 只交换落盘工件引用）
    assert len(allocate) == len(agents)
