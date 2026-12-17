"""集成链路 3/5：weapon → report（InMemoryTransport 替身，只读验证）.

链路语义：武器执行结果 → ReportAgent 汇聚产出报告工件引用。
"""

from __future__ import annotations

import pytest

pytestmark = [pytest.mark.integration, pytest.mark.slow]

from arsenal.agents.report_agent import ReportAgent
from arsenal.agents.weapon_agent import WeaponAgent
from arsenal.bus.delegate import TaskRequest


def _task(to_agent: str, task_type: str) -> TaskRequest:
    return TaskRequest.create(
        from_agent="orchestrator",
        to_agent=to_agent,
        task_type=task_type,
        payload_ref=f"ref://{task_type}",
        budget_ref="ref://b1",
        scope_ref="ref://s1",
    )


def test_chain_weapon_to_report() -> None:
    """weapon 执行结果流入 report 汇聚上下文."""
    weapon = WeaponAgent()
    report = ReportAgent()

    w_task = _task("weapon-agent", "weapon.assign")
    w_obs = weapon.observe(w_task)
    w_decision = weapon.reason(w_obs)
    weapon.act(w_decision)

    r_task = _task("report-agent", "report.generate")
    r_obs = report.observe(r_task)
    # report 汇聚 weapon 结果引用（payload_ref 链，不传活对象）
    r_decision = report.reason({"weapon_result": weapon.result, **r_obs})
    assert r_decision["action"] == "report.execute"
    out = report.act(r_decision)
    assert "report" in out or out.get("status") == "skipped"
