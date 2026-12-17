"""集成链路 2/5：attack → weapon（InMemoryTransport 替身，只读验证）.

链路语义：AttackAgent 决策 → WeaponScheduler Agent 消费 decision 分配武器。
"""

from __future__ import annotations

import pytest

pytestmark = [pytest.mark.integration, pytest.mark.slow]

from arsenal.agents.attack_agent import AttackAgent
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


def test_chain_attack_to_weapon() -> None:
    """attack 决策流入 weapon 分配上下文."""
    attack = AttackAgent()
    weapon = WeaponAgent()

    task = _task("attack-agent", "attack.execute")
    observation = attack.observe(task)
    decision = attack.reason(observation)

    weapon_task = _task("weapon-agent", "weapon.assign")
    weapon_obs = weapon.observe(weapon_task)
    # weapon reason 消费 attack 决策上下文（跨 Agent 引用传递）
    w_decision = weapon.reason({"attack_decision": decision, **weapon_obs})
    assert w_decision["action"] == "weapon.execute"
