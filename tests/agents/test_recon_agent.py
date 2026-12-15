"""S-9 契约测试：ReconAgent 行为映射（给定输入 → 断言输出）.

契约测试模式：不触碰真实 L4 执行体（monkeypatch 替身），断言 act() 输入→输出映射。
"""

from __future__ import annotations

from typing import Any

from arsenal.agents.recon_agent import ReconAgent


def test_act_skips_without_target() -> None:
    """observation 无 target → skipped（负向路径）."""
    agent = ReconAgent()
    out = agent.act({"observation": {}})
    assert out["status"] == "skipped"
    assert "no target" in out["reason"]


def test_act_skips_without_observation() -> None:
    """decision 非 dict → skipped."""
    agent = ReconAgent()
    out = agent.act("not-a-dict")
    assert out["status"] == "skipped"


def test_act_wraps_run_recon(monkeypatch: Any) -> None:
    """observation 含 target → 调用 L4 run_recon 并回填 result（正向路径）."""
    calls: dict[str, Any] = {}

    def fake_run_recon(target: str, profile: str = "passive") -> dict:
        calls["target"] = target
        calls["profile"] = profile
        return {"hosts": ["h1"]}

    import arsenal.recon.runner as recon_runner

    monkeypatch.setattr(recon_runner, "run_recon", fake_run_recon)
    agent = ReconAgent()
    out = agent.act({"observation": {"target": "10.0.0.1"}})
    assert calls == {"target": "10.0.0.1", "profile": "passive"}
    assert out["target"] == "10.0.0.1"
    assert out["recon"] == {"hosts": ["h1"]}
    assert agent.result == out


def test_agent_state_machine() -> None:
    """四态状态机：idle → running（observe 驱动）."""
    from arsenal.bus.delegate import TaskRequest

    agent = ReconAgent()
    assert agent.state == "idle"
    task = TaskRequest.create(
        from_agent="orchestrator",
        to_agent="recon-agent",
        task_type="recon.hosts",
        payload_ref="ref://hosts",
        budget_ref="ref://b1",
        scope_ref="ref://s1",
    )
    agent.observe(task)
    assert agent.state == "running"
