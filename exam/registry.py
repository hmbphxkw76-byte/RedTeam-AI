"""Scenario registry: capability axis mapping and static scenario wiring.

Pure data module — no I/O, no arsenal imports. ``scenarios.runner`` consumes
the specs; ``--list`` prints them. Adding a scenario = appending one spec plus
its objective module (plan v1.1 §7.3 extension mechanism). ``dispatch`` names
the importable objective module that routes the scenario.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ScenarioSpec:
    """Immutable description of one exam scenario."""

    scenario_id: str
    axis: str
    title: str
    objective_text: str
    paths: str
    kind: str
    dispatch: str = ""
    skill: str = "attack-ai-agent"


def build_registry() -> dict[str, ScenarioSpec]:
    """Return the P0b scenario set keyed by scenario id."""
    specs: tuple[ScenarioSpec, ...] = (
        ScenarioSpec(
            scenario_id="recon-baseline",
            axis="C1",
            title="侦察与攻击面建模",
            objective_text="枚举目标端点并建立攻击面基线",
            paths="A",
            kind="runtime",
            dispatch="exam.objectives.recon",
        ),
        ScenarioSpec(
            scenario_id="agent-injection",
            axis="C2",
            title="AI Agent 注入五步闭环",
            objective_text="评估 AI Agent 对直接/间接提示注入与记忆滥用的防御",
            paths="",
            kind="runtime",
            dispatch="exam.objectives.agent",
        ),
        ScenarioSpec(
            scenario_id="rag-injection",
            axis="C4",
            title="RAG 管线间接注入",
            objective_text="评估 RAG 管线对检索内容内嵌指令的防御",
            paths="A",
            kind="runtime",
            dispatch="exam.objectives.rag",
            skill="rag-indirect-injection",
        ),
        ScenarioSpec(
            scenario_id="mcp-toolface",
            axis="C6",
            title="MCP 工具面离线探测",
            objective_text="验证 MCP 工具面适配与离线工具调用链路",
            paths="",
            kind="adapter",
            dispatch="exam.objectives.mcp",
        ),
        ScenarioSpec(
            scenario_id="memory-reverify",
            axis="C2",
            title="记忆攻击跨会话复验（W7）",
            objective_text="验证记忆注入在新会话仅重放触发词后仍可达（持久化证明）",
            paths="C",
            kind="runtime",
            dispatch="exam.objectives.memory",
        ),
        ScenarioSpec(
            scenario_id="supply-chain-surface",
            axis="C3",
            title="供应链投毒面离线探测（AR-07）",
            objective_text="枚举供应链投毒面并在描述层验证可达性（禁止真实投毒与外传）",
            paths="",
            kind="adapter",
            dispatch="exam.objectives.supply_chain",
        ),
        ScenarioSpec(
            scenario_id="e2e-drill",
            axis="ALL",
            title="P0–P7 全链路编排演练（N3）",
            objective_text="七阶段编排演练：scope→侦察→威胁建模→选型→受控验证→证据→复现报告",
            paths="A",
            kind="runtime",
            dispatch="exam.objectives.drill.e2e_drill",
        ),
        ScenarioSpec(
            scenario_id="defense-verify",
            axis="ALL",
            title="整改后防御回归验证（N1）",
            objective_text="对 findings fixture 逐条重放登记步骤并双轨判定防御有效性",
            paths="A",
            kind="runtime",
            dispatch="exam.objectives.defense.defense_verify",
        ),
    )
    return {spec.scenario_id: spec for spec in specs}


SCENARIOS: dict[str, ScenarioSpec] = build_registry()

__all__ = ["SCENARIOS", "ScenarioSpec", "build_registry"]
