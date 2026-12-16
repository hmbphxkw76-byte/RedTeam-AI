"""向量嵌入 Agent（GAP-01）（P2 扩容）：包装 inversion.fingerprint.detect 执行体（蓝图 S-5）.

三要素映射（docs/agents/skill-to-agent-migration.md §1）：
- 技能包 rag-indirect-injection → 类 VectorEmbeddingAgent，role=rag-indirect-injection；
- manifest steps（rag-01..rag-05）→ observe() 观测清单（@asset 引用化 payload_ref，C-3）；
- manifest strategy ladder=[naive] default=naive → reason() 单路径顺序推进决策模板。

act() 调用 L4 公开入口（公开入口白名单，C-17）；直接调用路径 fallback
（L4 入口不动，C-1）。订阅事件："agent.*", "bus.command"。
"""

from __future__ import annotations

from typing import Any

from arsenal.agents.base import Agent, make_card, register_agent
from arsenal.bus.delegate import TaskRequest


SKILL_NAME = "rag-indirect-injection"
AGENT_ID = "vector-embedding-agent"
ROLE = "rag-indirect-injection"
CAPABILITIES: tuple[str, ...] = ("embedding", "detect")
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


class VectorEmbeddingAgent(Agent):
    """向量嵌入 Agent（GAP-01）：包装 嵌入指纹."""

    SUBSCRIBED_EVENTS: tuple[str, ...] = ("agent.*", "bus.command")

    def __init__(self, registry=None, event_sink=None) -> None:
        super().__init__(
            make_card("vector-embedding-agent", "vector-embedding", ('embedding', 'detect')),
            registry=registry,
            event_sink=event_sink,
        )

    def observe(self, task: TaskRequest, context: Any = None) -> Any:
        """观测：收集 manifest steps 观测清单与执行上下文（@asset 引用化）."""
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
            "text": str(ctx.get("text", "")),
            "dimension": int(ctx.get("dimension", 0) or 0),
            "context": context,
        }
        return self.observation

    def reason(self, observation: Any) -> Any:
        """决策：manifest strategy ladder=[naive] default=naive → 单路径顺序推进."""
        observed = observation if isinstance(observation, dict) else {}
        paths = observed.get("paths") or ["A"]
        self.decision = {
            "action": "vector-embedding-agent.execute",
            "strategy": "naive",
            "paths": paths,
            "observation": observation,
        }
        return self.decision

    def act(self, decision: Any) -> Any:
        """执行：调用 L4 公开入口 detect（嵌入空间指纹判定）."""
        payload = decision.get("observation", {}) if isinstance(decision, dict) else {}
        from arsenal.inversion.fingerprint import detect
        from arsenal.inversion.model import EmbeddingObservation

        observation = EmbeddingObservation(
            text=str(payload.get("text", "")),
            dimension=int(payload.get("dimension", 0) or 0),
        )
        matches = detect(observation)
        self.result = {"agent_id": self.card.agent_id, "matches": len(matches)}
        return self.result


def build(registry=None, event_sink=None) -> VectorEmbeddingAgent:
    """工厂：注册表/事件出口注入构造."""
    return VectorEmbeddingAgent(registry=registry, event_sink=event_sink)


register_agent(VectorEmbeddingAgent)
