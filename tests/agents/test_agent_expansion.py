"""P3 扩容契约测试：注册表计数、三方法实现率、订阅事件（ST-15/ST-16 验收）.

口径（蓝图表 B-1）：
- V-24：AGENT_REGISTRY 条目数 = 17（P1 扩容后）；本文件终态断言 = 35（P2 31 + 技能包迁移 4）；
- V-25：条目数 ≤35 上限不突破（终态 35 恰好触顶）；
- 每新增 Agent 三方法实现率 = 100%（observe/reason/act 可调用且 act 覆写）；
- 订阅事件 ≥1/个（SUBSCRIBED_EVENTS 非空）。
"""

from __future__ import annotations

import pytest

from arsenal.agents.base import AGENT_CLASSES, AGENT_REGISTRY, Agent

# ST-15 P1 扩容 12 个（两批次各 ≤7，蓝图 S-8）
P1_NEW_AGENTS = (
    "rogue-agent",
    "poison-agent",
    "weapon-scheduler-agent",
    "param-render-agent",
    "model-scan-agent",
    "supply-inject-agent",
    "inversion-agent",
    "mcp-scan-agent",
    "mcp-poison-agent",
    "campaign-rehearse-agent",
    "evidence-agent",
    "decoy-detect-agent",
)

# ST-16 P2 扩容 14 个（GAP-01~14，两批次各 ≤7）
P2_NEW_AGENTS = (
    "vector-embedding-agent",
    "misinformation-agent",
    "code-execution-agent",
    "memory-poisoning-agent",
    "inter-agent-comm-agent",
    "cascading-failure-agent",
    "human-trust-agent",
    "rogue-guard-agent",
    "mcp-tool-poisoning-agent",
    "mcp-command-injection-agent",
    "mcp-intent-flow-agent",
    "shadow-mcp-agent",
    "self-replication-agent",
    "ai-c2-agent",
)

# 技能包→Agent 迁移承接 4 个（docs/agents/skill-to-agent-migration.md §3）
SKILL_MIGRATION_AGENTS = (
    "foothold-ad-agent",
    "foothold-traditional-agent",
    "loot-manage-agent",
    "tooling-automate-agent",
)

ALL_NEW_AGENTS = P1_NEW_AGENTS + P2_NEW_AGENTS + SKILL_MIGRATION_AGENTS


def test_registry_final_count_within_bounds() -> None:
    """V-25：终态 35 且 ≤35（P0 五 + P1 十二 + P2 十四 + 迁移四）."""
    assert len(AGENT_REGISTRY) == 35, len(AGENT_REGISTRY)
    assert len(AGENT_REGISTRY) <= 35


def test_p1_batch_one_registered() -> None:
    """ST-15 批次 1（7 个）全部注册."""
    for agent_id in P1_NEW_AGENTS[:7]:
        assert agent_id in AGENT_REGISTRY, agent_id


def test_all_new_agents_registered() -> None:
    """30 个新增 Agent 全部注册且卡片字段完整."""
    for agent_id in ALL_NEW_AGENTS:
        card = AGENT_REGISTRY.get(agent_id)
        assert card is not None, agent_id
        assert card.role, agent_id
        assert card.capabilities, agent_id


@pytest.mark.parametrize("agent_id", ALL_NEW_AGENTS)
def test_three_method_implementation_rate(agent_id: str) -> None:
    """三方法实现率 = 100%：observe/reason/act 可调用且 act 覆写基类."""
    cls = AGENT_CLASSES[agent_id]
    for method in ("observe", "reason", "act"):
        assert callable(getattr(cls, method)), f"{agent_id}.{method}"
    assert cls.act is not Agent.act, f"{agent_id}.act 未覆写"


@pytest.mark.parametrize("agent_id", ALL_NEW_AGENTS)
def test_subscribed_events_non_empty(agent_id: str) -> None:
    """订阅事件 ≥1/个."""
    cls = AGENT_CLASSES[agent_id]
    assert len(cls.SUBSCRIBED_EVENTS) >= 1, agent_id


def test_every_registered_agent_has_subscriptions() -> None:
    """全表口径：注册表每个条目（含 P0）订阅事件 ≥1."""
    for agent_id, cls in AGENT_CLASSES.items():
        assert len(cls.SUBSCRIBED_EVENTS) >= 1, agent_id


def test_run_cycle_completed_or_rejected() -> None:
    """冒烟口径：每个 Agent run() 驱动循环返回 completed/rejected."""
    from arsenal.bus.delegate import TaskRequest

    for agent_id, cls in sorted(AGENT_CLASSES.items()):
        agent = cls()
        request = TaskRequest(
            request_id="expansion-smoke",
            from_agent="orchestrator",
            to_agent=agent_id,
            task_type="smoke",
            payload_ref="",
            budget_ref="",
            scope_ref="",
            depth=1,
            deadline_ts=0,
        )
        response = agent.run(request)
        assert response.status in ("completed", "rejected"), (agent_id, response)
