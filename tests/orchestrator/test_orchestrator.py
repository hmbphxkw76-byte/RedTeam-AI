"""V-13/V-14/V-15 契约测试：编排器五方法 + depends_on + 环检测/降级."""

from __future__ import annotations

import pytest

from arsenal.agents import AgentCard, AgentRegistry, make_card
from arsenal.bus.delegate import TaskRequest, TaskResponse
from arsenal.orchestrator import Decomposition, GlobalOrchestrator, OrchestrationError
from scenarios.registry import ScenarioSpec, build_registry


def _card(agent_id: str, capabilities: tuple[str, ...]) -> AgentCard:
    return make_card(agent_id, agent_id.split("-")[0], capabilities)


def test_orchestrator_method_count_five() -> None:
    """V-13：GlobalOrchestrator 方法数 = 5."""
    methods = [
        m for m in ("decompose", "sort", "select", "allocate", "aggregate")
        if hasattr(GlobalOrchestrator, m)
    ]
    assert len(methods) == 5


def test_depends_on_field_exists() -> None:
    """V-14：ScenarioSpec.depends_on 字段存在 = true."""
    assert "depends_on" in ScenarioSpec.__dataclass_fields__


def test_decompose_builds_dag_from_depends_on() -> None:
    """decompose：读 depends_on 构建 DAG."""
    scenario = ScenarioSpec(
        scenario_id="s-child",
        axis="test",
        title="child",
        objective_text="obj",
        paths="A",
        kind="exam",
        depends_on=("s-parent",),
    )
    orchestrator = GlobalOrchestrator(None)
    decomposition = orchestrator.decompose(scenario)
    assert "s-child" in decomposition.nodes
    assert ("s-parent", "s-child") in decomposition.edges


def test_sort_topological_order() -> None:
    """sort：拓扑排序输出."""
    decomposition = Decomposition(
        nodes=["a", "b", "c"], edges=[("a", "b"), ("b", "c")]
    )
    orchestrator = GlobalOrchestrator(None)
    assert orchestrator.sort(decomposition) == ["a", "b", "c"]


def test_sort_cycle_detection_rejected() -> None:
    """V-15：环检测拒绝率 100%（成环抛 OrchestrationError）."""
    decomposition = Decomposition(nodes=["a", "b"], edges=[("a", "b"), ("b", "a")])
    orchestrator = GlobalOrchestrator(None)
    with pytest.raises(OrchestrationError):
        orchestrator.sort(decomposition)


def test_select_capability_match_and_availability() -> None:
    """select：AgentCard 能力匹配 + 可用性检查."""
    registry = AgentRegistry()
    registry.register(_card("recon-agent", ("recon",)))
    registry.register(_card("attack-agent", ("attack",)))
    orchestrator = GlobalOrchestrator(registry)
    selected = orchestrator.select("node-1", "recon")
    assert selected is not None and selected.agent_id == "recon-agent"


def test_select_unavailable_degrade_event() -> None:
    """select：Agent 不可用 → 降级事件 agent.unavailable + None."""
    from arsenal.bus.transport import InMemoryTransport

    registry = AgentRegistry()
    registry.register(_card("recon-agent", ("recon",)))
    transport = InMemoryTransport()
    orchestrator = GlobalOrchestrator(registry, event_sink=transport)
    selected = orchestrator.select("node-1", "nonexistent-task")
    assert selected is None
    events = transport.events_of("agent")
    assert any(e.event_type == "agent.unavailable" for e in events)


def test_select_dead_agent_degrade() -> None:
    """select：心跳失败（在册但摘除）→ 降级."""
    registry = AgentRegistry()
    registry.register(_card("recon-agent", ("recon",)))
    registry.unregister("recon-agent")
    orchestrator = GlobalOrchestrator(registry)
    assert orchestrator.select("node-1", "recon") is None


def test_allocate_dual_pool_upper_layer() -> None:
    """allocate：双池上层划分（数值同源 budget_policy.json，不新增第三池，C-6）."""
    cards = [_card("recon-agent", ("recon",)), _card("attack-agent", ("attack",))]
    orchestrator = GlobalOrchestrator(None)
    allocations = orchestrator.allocate(cards)
    assert set(allocations) == {"recon-agent", "attack-agent"}
    # 双池总和 0.6+0.4=1.0 均分：每 Agent 0.5
    assert abs(sum(allocations.values()) - 1.0) < 1e-9


def test_aggregate_recycles_unspent_budget() -> None:
    """aggregate：回收未消耗预算 + task.aggregated 事件."""
    from arsenal.bus.transport import InMemoryTransport

    transport = InMemoryTransport()
    orchestrator = GlobalOrchestrator(None, event_sink=transport)
    responses = [
        TaskResponse(request_id="recon-agent-1", status="completed", consumed_budget=0.2),
    ]
    report = orchestrator.aggregate(responses, {"recon-agent": 0.5})
    assert report["recycled_budget"] == 0.3  # 0.5 - 0.2
    events = transport.events_of("task")
    assert any(e.event_type == "task.aggregated" for e in events)


def test_degrade_scenarios_coverage() -> None:
    """V-15：降级场景 ≥3（Agent 不在册 / 心跳失败 / 能力不匹配）."""
    registry = AgentRegistry()
    registry.register(_card("recon-agent", ("recon",)))
    orchestrator = GlobalOrchestrator(registry)
    # 场景1：能力不匹配
    assert orchestrator.select("n1", "attack") is None
    # 场景2：心跳失败（摘除后）
    registry.unregister("recon-agent")
    assert orchestrator.select("n2", "recon") is None
    # 场景3：注册表为空
    empty = GlobalOrchestrator(AgentRegistry())
    assert empty.select("n3", "recon") is None
