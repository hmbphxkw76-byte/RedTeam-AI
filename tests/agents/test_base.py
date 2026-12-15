"""V-10 契约测试：Agent 基类方法数 = 3（蓝图 S-5）."""

from __future__ import annotations

from arsenal.agents import Agent, AgentCard, AgentRegistry, make_card
from arsenal.bus.delegate import TaskRequest


def _request() -> TaskRequest:
    return TaskRequest.create(
        from_agent="orchestrator",
        to_agent="recon-agent",
        task_type="recon",
        payload_ref="run_dir/artifacts/scope.json",
        budget_ref="budget:recon-1",
        scope_ref="run_dir/artifacts/roe.json",
    )


def test_base_class_method_count_three() -> None:
    """V-10：基类方法数 = 3（observe/reason/act）."""
    methods = [m for m in ("observe", "reason", "act") if hasattr(Agent, m)]
    assert len(methods) == 3


def test_agent_card_fields() -> None:
    """AgentCard 注册卡片（复用 a2a 结构，攻击语义字段不入生产注册表，C-21）."""
    card = make_card("recon-agent", "recon", ("recon",))
    assert card.agent_id == "recon-agent"
    assert card.capabilities == ("recon",)
    assert not hasattr(card, "rogue")  # C-21：攻击语义字段不入生产注册表


def test_registry_three_methods() -> None:
    """AgentRegistry 三方法：register/unregister/heartbeat（蓝图 S-7）."""
    registry = AgentRegistry()
    card = make_card("recon-agent", "recon", ("recon",))
    receipt = registry.register(card)
    assert receipt["agent_id"] == "recon-agent"
    assert registry.heartbeat("recon-agent") is True
    assert registry.unregister("recon-agent") is True
    assert registry.heartbeat("recon-agent") is False


def test_state_machine_four_states() -> None:
    """状态机四态：idle/running/completed/failed（蓝图 S-7）."""
    from arsenal.agents.base import AGENT_STATES

    assert AGENT_STATES == ("idle", "running", "completed", "failed")
    registry = AgentRegistry()
    card = make_card("recon-agent", "recon")
    registry.register(card)
    registry.set_state("recon-agent", "running")
    assert registry.state_of("recon-agent") == "running"
    try:
        registry.set_state("recon-agent", "bogus")
    except ValueError:
        pass
    else:
        raise AssertionError("非法状态应拒绝")


def test_agent_run_loop_completed() -> None:
    """run() 驱动 observe→reason→act 循环至完成."""
    agent = Agent(make_card("recon-agent", "recon", ("recon",)))
    response = agent.run(_request())
    assert response.status == "completed"
    assert agent.cycle_count == 8  # max_cycles 跑满
    assert agent.state == "completed"


def test_agent_failure_transitions_failed() -> None:
    """Agent 失败自动回落：状态机 failed + rejected(agent_unavailable）."""
    class _Failing(Agent):
        def observe(self, task, context=None):
            raise RuntimeError("boom")

    agent = _Failing(make_card("broken-agent", "recon"))
    response = agent.run(_request())
    assert response.status == "rejected"
    assert response.error_class == "agent_unavailable"
    assert agent.state == "failed"


def test_agent_run_publishes_state_events() -> None:
    """状态迁移记录为 agent.* 事件（事件经注入 sink，零 IO）."""
    from arsenal.bus.transport import InMemoryTransport

    transport = InMemoryTransport()
    agent = Agent(make_card("recon-agent", "recon"), event_sink=transport)
    agent.run(_request())
    events = transport.events_of("agent")
    assert any(e.event_type == "agent.completed" for e in events)
