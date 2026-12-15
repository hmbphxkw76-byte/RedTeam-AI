"""S-9 契约测试：AttackAgent 行为映射（给定输入 → 断言输出）.

契约测试模式：Runtime.run 经 monkeypatch 替身（dry_run 路径），断言输入→输出映射。
"""

from __future__ import annotations

from typing import Any

from arsenal.agents.attack_agent import AttackAgent


def test_act_skips_without_objective() -> None:
    """observation 无 objective → skipped（负向路径）."""
    agent = AttackAgent()
    out = agent.act({"observation": {}})
    assert out["status"] == "skipped"
    assert "no objective" in out["reason"]


def test_act_skips_without_observation() -> None:
    """decision 非 dict → skipped."""
    agent = AttackAgent()
    out = agent.act(None)
    assert out["status"] == "skipped"


def test_act_wraps_runtime_run(monkeypatch: Any) -> None:
    """observation 含 objective → 调用 L4 Runtime.run（dry_run 路径）并回填 result."""
    calls: dict[str, Any] = {}

    class FakeRuntime:
        def run(self, objective: str = "", paths: str = "auto", dry_run: bool = False) -> str:
            calls["objective"] = objective
            calls["paths"] = paths
            calls["dry_run"] = dry_run
            return "PLAN_OK"

    import arsenal.core.runtime as runtime_mod

    monkeypatch.setattr(runtime_mod, "Runtime", FakeRuntime)
    agent = AttackAgent()
    out = agent.act({"observation": {"objective": "test objective", "dry_run": True}})
    assert calls == {"objective": "test objective", "paths": "auto", "dry_run": True}
    assert out["objective"] == "test objective"
    assert out["dry_run"] is True
    assert "PLAN_OK" in out["run"]
    assert agent.result == out


def test_agent_state_machine() -> None:
    """四态状态机：idle → running（observe 驱动）."""
    from arsenal.bus.delegate import TaskRequest

    agent = AttackAgent()
    assert agent.state == "idle"
    task = TaskRequest.create(
        from_agent="orchestrator",
        to_agent="attack-agent",
        task_type="attack.execute",
        payload_ref="ref://attack",
        budget_ref="ref://b2",
        scope_ref="ref://s2",
    )
    agent.observe(task)
    assert agent.state == "running"
