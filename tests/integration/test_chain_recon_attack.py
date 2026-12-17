"""集成链路 1/5：recon → attack（InMemoryTransport 替身，只读验证）.

链路语义：ReconAgent 产出 observation → AttackAgent 消费 observation 决策。
"""

from __future__ import annotations

import pytest

pytestmark = [pytest.mark.integration, pytest.mark.slow]

from arsenal.agents.attack_agent import AttackAgent
from arsenal.agents.recon_agent import ReconAgent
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


def test_chain_recon_to_attack() -> None:
    """recon 产出 observation，attack 消费的跨 Agent 数据流成立."""
    recon = ReconAgent()
    attack = AttackAgent()

    obs_task = _task("recon-agent", "recon.hosts")
    observation = recon.observe(obs_task)

    decision = attack.reason(observation)
    assert decision["action"] == "attack.execute"

    out = attack.act(decision)
    # attack 无 objective → skipped（链路语义：数据流通，输出可判）
    assert out["status"] == "skipped"
