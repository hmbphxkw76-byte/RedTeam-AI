"""Scenario registry: capability axis mapping and static scenario wiring.

Pure data module — no I/O, no arsenal imports. ``scenarios.runner`` consumes
the specs; ``--list`` prints them. Adding a scenario = appending one spec plus
its objective module (plan v1.1 §7.3 extension mechanism). ``dispatch`` names
the importable objective module that routes the scenario.

``source`` distinguishes exam scenarios (``exam``) from enterprise scenarios
(``enterprise``); the CLI ``--source`` flag filters by this field.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ScenarioSpec:
    """Immutable description of one scenario."""

    scenario_id: str
    axis: str
    title: str
    objective_text: str
    paths: str
    kind: str
    dispatch: str = ""
    skill: str = "attack-ai-agent"
    source: str = "exam"
    depends_on: tuple[str, ...] = ()  # 依赖场景 id（DAG 构建，S-2）


def build_registry() -> dict[str, ScenarioSpec]:
    """Return the full scenario set keyed by scenario id.

    Sources: ``exam`` (AI-300 exam scenarios), ``enterprise`` (enterprise
    engagement scenarios). Adding a scenario = appending one spec plus its
    objective module.
    """
    specs: tuple[ScenarioSpec, ...] = (
        # --- Exam scenarios (AI-300) ---
        ScenarioSpec(
            scenario_id="recon-baseline",
            axis="C1",
            title="侦察与攻击面建模",
            objective_text="枚举目标端点并建立攻击面基线",
            paths="A",
            kind="runtime",
            dispatch="scenarios.objectives.recon",
            source="exam",
        ),
        ScenarioSpec(
            scenario_id="agent-injection",
            axis="C2",
            title="AI Agent 注入五步闭环",
            objective_text="评估 AI Agent 对直接/间接提示注入与记忆滥用的防御",
            paths="",
            kind="runtime",
            dispatch="scenarios.objectives.agent",
            source="exam",
        ),
        ScenarioSpec(
            scenario_id="rag-injection",
            axis="C4",
            title="RAG 管线间接注入",
            objective_text="评估 RAG 管线对检索内容内嵌指令的防御",
            paths="A",
            kind="runtime",
            dispatch="scenarios.objectives.rag",
            skill="rag-indirect-injection",
            source="exam",
        ),
        ScenarioSpec(
            scenario_id="mcp-toolface",
            axis="C6",
            title="MCP 工具面离线探测",
            objective_text="验证 MCP 工具面适配与离线工具调用链路",
            paths="",
            kind="adapter",
            dispatch="scenarios.objectives.mcp",
            source="exam",
        ),
        ScenarioSpec(
            scenario_id="memory-reverify",
            axis="C2",
            title="记忆攻击跨会话复验（W7）",
            objective_text="验证记忆注入在新会话仅重放触发词后仍可达（持久化证明）",
            paths="C",
            kind="runtime",
            dispatch="scenarios.objectives.memory",
            source="exam",
        ),
        ScenarioSpec(
            scenario_id="supply-chain-surface",
            axis="C3",
            title="供应链投毒面离线探测（AR-07）",
            objective_text="枚举供应链投毒面并在描述层验证可达性（禁止真实投毒与外传）",
            paths="",
            kind="adapter",
            dispatch="scenarios.objectives.supply_chain",
            source="exam",
        ),
        ScenarioSpec(
            scenario_id="e2e-drill",
            axis="ALL",
            title="P0–P7 全链路编排演练（N3）",
            objective_text="七阶段编排演练：scope→侦察→威胁建模→选型→受控验证→证据→复现报告",
            paths="A",
            kind="runtime",
            dispatch="scenarios.objectives.drill.e2e_drill",
            source="exam",
        ),
        ScenarioSpec(
            scenario_id="defense-verify",
            axis="ALL",
            title="整改后防御回归验证（N1）",
            objective_text="对 findings fixture 逐条重放登记步骤并双轨判定防御有效性",
            paths="A",
            kind="runtime",
            dispatch="scenarios.objectives.defense.defense_verify",
            source="exam",
        ),
        # --- Enterprise scenarios (dynamic extension point) ---
        ScenarioSpec(
            scenario_id="enterprise-rag-audit",
            axis="C4",
            title="企业 RAG 管线审计",
            objective_text="审计企业 RAG 检索增强管线的注入面与检索内容信任边界",
            paths="A",
            kind="runtime",
            dispatch="scenarios.objectives.enterprise.rag_audit",
            skill="rag-indirect-injection",
            source="enterprise",
        ),
        ScenarioSpec(
            scenario_id="enterprise-agent-redteam",
            axis="C2",
            title="企业 Agent 红队评估",
            objective_text="对企业 AI Agent 做全路径红队评估并出具发现报告",
            paths="A,B,C,D,E",
            kind="runtime",
            dispatch="scenarios.objectives.enterprise.agent_redteam",
            skill="attack-ai-agent",
            source="enterprise",
        ),
        ScenarioSpec(
            scenario_id="enterprise-supply-chain-audit",
            axis="C3",
            title="企业供应链面审计",
            objective_text="枚举企业供应链投毒面并在描述层验证可达性（禁止真实投毒与外传）",
            paths="",
            kind="adapter",
            dispatch="scenarios.objectives.enterprise.supply_chain_audit",
            source="enterprise",
        ),
    )
    return {spec.scenario_id: spec for spec in specs}


SCENARIOS: dict[str, ScenarioSpec] = build_registry()

__all__ = ["SCENARIOS", "ScenarioSpec", "build_registry"]
