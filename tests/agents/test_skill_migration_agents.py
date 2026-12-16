"""技能包迁移 Agent 契约测试（foothold-ad / foothold-traditional / loot-manage / tooling-automate）.

口径：迁移规范三要素（docs/agents/skill-to-agent-migration.md §1）——
技能包 name 映射 Agent 类与 role/capabilities；manifest steps 进入 observe 观测清单；
缺省 strategy=naive 决策模板；act 包装 L4 execute_run（缺 objective 时 skipped）。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from arsenal.agents.base import AGENT_REGISTRY
from arsenal.bus.delegate import TaskRequest

MIGRATED = (
    ("foothold-ad", "foothold-ad-agent", "FootholdAdAgent", 8),
    ("foothold-traditional", "foothold-traditional-agent", "FootholdTraditionalAgent", 8),
    ("loot-manage", "loot-manage-agent", "LootManageAgent", 5),
    ("tooling-automate", "tooling-automate-agent", "ToolingAutomateAgent", 5),
)


def _task(agent_id: str) -> TaskRequest:
    return TaskRequest(
        request_id="migration-smoke",
        from_agent="orchestrator",
        to_agent=agent_id,
        task_type="skill.run",
        payload_ref="ref://migration",
        budget_ref="",
        scope_ref="",
        depth=1,
        deadline_ts=0,
    )


@pytest.mark.parametrize("skill,agent_id,_cls,_steps", MIGRATED)
def test_card_role_matches_skill(skill: str, agent_id: str, _cls: str, _steps: int) -> None:
    card = AGENT_REGISTRY[agent_id]
    assert card.role == skill
    assert card.capabilities


@pytest.mark.parametrize("skill,agent_id,cls_name,steps", MIGRATED)
def test_observe_collects_manifest_steps(
    skill: str, agent_id: str, cls_name: str, steps: int
) -> None:
    import arsenal.agents as agents_pkg

    cls = getattr(agents_pkg, cls_name, None)
    if cls is None:
        from arsenal.agents.base import AGENT_CLASSES

        cls = AGENT_CLASSES[agent_id]
    agent = cls()
    obs = agent.observe(_task(agent_id), {"objective": "演练目标", "dry_run": True})
    assert obs["steps_total"] == steps
    assert obs["objective"] == "演练目标"
    assert obs["paths"] == ["A"]
    assert all(step["payload_refs"] == [] for step in obs["steps"])


@pytest.mark.parametrize("skill,agent_id,_cls,_steps", MIGRATED)
def test_reason_naive_single_path(skill: str, agent_id: str, _cls: str, _steps: int) -> None:
    from arsenal.agents.base import AGENT_CLASSES

    agent = AGENT_CLASSES[agent_id]()
    decision = agent.reason({"paths": ["A"], "objective": "演练目标"})
    assert decision["strategy"] == "naive"
    assert decision["paths"] == ["A"]
    assert decision["action"] == f"{agent_id}.execute"


@pytest.mark.parametrize("skill,agent_id,_cls,_steps", MIGRATED)
def test_act_skips_without_objective(skill: str, agent_id: str, _cls: str, _steps: int) -> None:
    from arsenal.agents.base import AGENT_CLASSES

    agent = AGENT_CLASSES[agent_id]()
    out = agent.act({"observation": {}})
    assert out["status"] == "skipped"
    assert agent.result is None


@pytest.mark.parametrize("skill,agent_id,_cls,_steps", MIGRATED)
def test_act_wraps_execute_run(
    skill: str, agent_id: str, _cls: str, _steps: int, tmp_path: Path, monkeypatch: Any
) -> None:
    from arsenal.agents.base import AGENT_CLASSES
    import arsenal.core.cli as cli_mod

    seen: dict[str, Any] = {}

    def fake_execute_run(args: Any) -> tuple[Any, Path]:
        seen["skill"] = args.skill
        seen["paths"] = args.paths
        seen["dry_run"] = args.dry_run
        seen["demo"] = args.demo

        class _Result:
            status = "inconclusive"

        return _Result(), tmp_path / "run"

    monkeypatch.setattr(cli_mod, "execute_run", fake_execute_run)
    agent = AGENT_CLASSES[agent_id]()
    obs = agent.observe(
        _task(agent_id),
        {"objective": "演练目标", "output": str(tmp_path / "run"), "dry_run": True},
    )
    agent.act(agent.reason(obs))
    assert seen["skill"] == skill
    assert seen["dry_run"] is True
    assert seen["demo"] is True
    assert agent.result["skill"] == skill
    assert agent.result["status"] == "inconclusive"


@pytest.mark.parametrize("skill,agent_id,_cls,_steps", MIGRATED)
def test_run_cycle_skips_on_empty_payload(skill: str, agent_id: str, _cls: str, _steps: int) -> None:
    from arsenal.agents.base import AGENT_CLASSES

    agent = AGENT_CLASSES[agent_id]()
    response = agent.run(_task(agent_id))
    assert response.status == "completed"
