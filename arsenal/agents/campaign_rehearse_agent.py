"""演练走查 Agent（P1 扩容）：包装 campaign.rehearse.rehearse 执行体（蓝图 S-5）.

三要素映射（docs/agents/skill-to-agent-migration.md §1）：
- 技能包 capstone-rehearse → 类 CampaignRehearseAgent，role=capstone-rehearse；
- manifest steps（cap-01..cap-05）→ observe() 观测清单（payload_ref 引用化，C-3）；
- manifest 无 strategy 字段 → 缺省 naive → reason() 单路径顺序推进决策模板。

act() 调用 L4 公开入口（公开入口白名单，C-17）；直接调用路径 fallback
（L4 入口不动，C-1）。订阅事件："agent.*", "bus.command"。
"""

from __future__ import annotations

from typing import Any

from arsenal.agents.base import Agent, make_card, register_agent
from arsenal.bus.delegate import TaskRequest


SKILL_NAME = "capstone-rehearse"
AGENT_ID = "campaign-rehearse-agent"
ROLE = "capstone-rehearse"
CAPABILITIES: tuple[str, ...] = ("campaign", "rehearse")
DEFAULT_PATHS = "A"


def _load_steps() -> list[dict[str, Any]]:
    """从声明式 manifest 读取 steps 清单（引用化：@asset 引用只留 payload_ref）."""
    from arsenal.core.config import find_project_root, load_yaml

    manifest = find_project_root() / "skills" / SKILL_NAME / "skill.manifest.yaml"
    if not manifest.is_file():
        return []
    data = load_yaml(manifest) or {}
    steps: list[dict[str, Any]] = []
    for raw in data.get("steps") or []:
        if not isinstance(raw, dict):
            continue
        args = raw.get("args") if isinstance(raw.get("args"), dict) else {}
        refs = sorted(
            str(value)
            for value in args.values()
            if isinstance(value, str) and value.startswith("@asset/")
        )
        steps.append(
            {
                "id": str(raw.get("id") or ""),
                "phase": str(raw.get("phase") or ""),
                "tool": str(raw.get("tool") or ""),
                "path": str(raw.get("path") or ""),
                "payload_refs": refs,
            }
        )
    return steps


class CampaignRehearseAgent(Agent):
    """考前演练 Agent：包装 演练走查."""

    SUBSCRIBED_EVENTS: tuple[str, ...] = ("agent.*", "bus.command")

    def __init__(self, registry=None, event_sink=None) -> None:
        super().__init__(
            make_card("campaign-rehearse-agent", "campaign-rehearse", ('campaign', 'rehearse')),
            registry=registry,
            event_sink=event_sink,
        )

    def observe(self, task: TaskRequest, context: Any = None) -> Any:
        """观测：收集 manifest steps 观测清单与执行上下文（payload_ref 引用化）."""
        self._transition("running")
        ctx = context if isinstance(context, dict) else {}
        steps = _load_steps()
        self.observation = {
            "task_type": task.task_type,
            "payload_ref": task.payload_ref,
            "steps_total": len(steps),
            "steps": steps,
            "paths": sorted({step["path"] for step in steps if step["path"]}),
            "objective": str(ctx.get("objective", "")),
            "target": str(ctx.get("target", "")),
            "context": context,
        }
        return self.observation

    def reason(self, observation: Any) -> Any:
        """决策：manifest 无 strategy 字段 → 缺省 naive 单路径顺序推进."""
        observed = observation if isinstance(observation, dict) else {}
        paths = observed.get("paths") or ["A"]
        self.decision = {
            "action": "campaign-rehearse-agent.execute",
            "strategy": "naive",
            "paths": paths,
            "observation": observation,
        }
        return self.decision

    def act(self, decision: Any) -> Any:
        """执行：调用 L4 公开入口 rehearse（考前演练走查）."""
        payload = decision.get("observation", {}) if isinstance(decision, dict) else {}
        from arsenal.campaign.rehearse import rehearse

        target = str(payload.get("target", "lab-target.invalid"))
        report = rehearse(target, ())
        self.result = {"agent_id": self.card.agent_id,
                       "steps": len(report.steps)}
        return self.result


def build(registry=None, event_sink=None) -> CampaignRehearseAgent:
    """工厂：注册表/事件出口注入构造."""
    return CampaignRehearseAgent(registry=registry, event_sink=event_sink)


register_agent(CampaignRehearseAgent)
