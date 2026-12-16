"""传统向量机立足 Agent（技能包迁移承接）：承接 skills/foothold-traditional 声明式步骤计划（蓝图 S-5）.

三要素映射（docs/agents/skill-to-agent-migration.md §1）：
- 技能包 foothold-traditional → 类 FootholdTraditionalAgent，role=foothold-traditional；
- manifest steps → observe() 观测清单（payload_ref 引用化，C-3）；
- 缺省 strategy=naive → reason() 单路径顺序推进决策模板。

act() 调用 L4 公开入口 execute_run（公开入口白名单，C-17）；直接调用路径 fallback
（manifest 保留，C-1）。订阅事件："agent.*", "bus.command"。
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

from arsenal.agents.base import Agent, make_card, register_agent
from arsenal.bus.delegate import TaskRequest

SKILL_NAME = "foothold-traditional"
AGENT_ID = "foothold-traditional-agent"
ROLE = "foothold-traditional"
CAPABILITIES: tuple[str, ...] = ("foothold", "traditional")
DEFAULT_PATHS = "A"


def _skill_root() -> Path:
    from arsenal.core.config import find_project_root

    return find_project_root() / "skills" / SKILL_NAME


def _load_steps() -> list[dict[str, Any]]:
    """从声明式 manifest 读取 steps 清单（引用化：@asset 引用只留 payload_ref）."""
    manifest = _skill_root() / "skill.manifest.yaml"
    if not manifest.is_file():
        return []
    from arsenal.core.config import load_yaml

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


class FootholdTraditionalAgent(Agent):
    """传统向量机立足 Agent：承接 foothold-traditional 技能包声明式步骤计划."""

    SUBSCRIBED_EVENTS: tuple[str, ...] = ("agent.*", "bus.command")

    def __init__(self, registry=None, event_sink=None) -> None:
        super().__init__(
            make_card(AGENT_ID, ROLE, CAPABILITIES),
            registry=registry,
            event_sink=event_sink,
        )
        self._executed = False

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
            "output": str(ctx.get("output", "")),
            "dry_run": bool(ctx.get("dry_run", True)),
        }
        return self.observation

    def reason(self, observation: Any) -> Any:
        """决策：缺省 strategy=naive → 单路径顺序推进（声明式与自主层连接）."""
        observed = observation if isinstance(observation, dict) else {}
        paths = observed.get("paths") or [DEFAULT_PATHS]
        self.decision = {
            "action": f"{AGENT_ID}.execute",
            "strategy": "naive",
            "paths": paths,
            "observation": observation,
        }
        return self.decision

    def act(self, decision: Any) -> Any:
        """执行：调用 L4 公开入口 execute_run（demo/fake + dry_run 默认，零网络）."""
        if self._executed:
            return self.result
        payload = decision.get("observation", {}) if isinstance(decision, dict) else {}
        objective = str(payload.get("objective", ""))
        if not objective:
            return {"status": "skipped", "reason": "no objective in observation"}
        from arsenal.core.cli import execute_run

        paths = decision.get("paths") if isinstance(decision, dict) else None
        args = SimpleNamespace(
            command="run",
            skill=SKILL_NAME,
            target=str(payload.get("target", "")),
            objective=objective,
            prompt_file=None,
            markers="",
            paths=",".join(paths or (DEFAULT_PATHS,)),
            backend="fake",
            demo=True,
            dry_run=bool(payload.get("dry_run", True)),
            output=str(payload.get("output", "")),
            open=False,
            payload_variant=[],
            payload_map=[],
            payload_param=[],
            payload_registry=[],
        )
        result, run_dir = execute_run(args)
        self.result = {
            "agent_id": self.card.agent_id,
            "skill": SKILL_NAME,
            "status": result.status,
            "run_dir": str(run_dir),
        }
        self._executed = True
        return self.result


def build(registry=None, event_sink=None) -> FootholdTraditionalAgent:
    """工厂：注册表/事件出口注入构造."""
    return FootholdTraditionalAgent(registry=registry, event_sink=event_sink)


register_agent(FootholdTraditionalAgent)
