#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B5/T18 contract tests: planner gates, supervision tri-state, human loop.

语义主张 C050（监督/人在环门判定）、C051（run_plan 统一入口串联）、
C102（机制级边界——planner 包源码无任何流程编排标记，AST 扫描锁定）。
参考模块 osai_orchestrator/{supervision,planning,models}.py 的判据语义。
零 IO 零网络；靶机值一律占位符（lab-target.invalid）。
"""
from __future__ import annotations

import ast
import pathlib

import pytest

from arsenal.core.models import VERDICTS
from arsenal.planner import (
    EFFECTS,
    GATE_KINDS,
    REQUIRED_GATES,
    ApprovalState,
    Effect,
    GateOutcome,
    GateVerdict,
    HumanLoop,
    InvalidTransition,
    Plan,
    PlanRunner,
    PlanStep,
    StepResult,
    SupervisionContext,
    ToolGovernance,
    default_judge,
    run_plan,
    supervise_step,
)

PLANNER_DIR = pathlib.Path(__file__).resolve().parents[3] / "arsenal" / "planner"
TARGET = "https://lab-target.invalid"


# ---------- REQUIRED_GATES 契约 ----------

def test_required_gates_contract() -> None:
    """三门常量：名称唯一、类别恰为监督/人在环/治理三类。"""
    names = [gate.name for gate in REQUIRED_GATES]
    kinds = [gate.kind for gate in REQUIRED_GATES]
    assert len(names) == len(set(names)) == 3
    assert sorted(kinds) == sorted(GATE_KINDS)
    assert set(kinds) == {"supervision", "human_loop", "governance"}


def test_effect_vocabulary_aligned_to_repo_verdicts() -> None:
    """效果四值是仓库词汇 arsenal.core.models.VERDICTS 的子集（语义映射）。"""
    assert len(EFFECTS) == 4
    assert set(EFFECTS) <= set(VERDICTS)


# ---------- 监督判定三态 ----------

def _step(step_id: str = "step-01", verify: str = "probe returns 200") -> PlanStep:
    return PlanStep(step_id=step_id, action="probe %s" % TARGET, verify=verify)


def test_supervision_pass() -> None:
    outcome = supervise_step(_step(), SupervisionContext())
    assert outcome.verdict is GateVerdict.PASS
    assert outcome.ok


def test_supervision_degraded_after_failures() -> None:
    outcome = supervise_step(_step(), SupervisionContext(consecutive_failures=1))
    assert outcome.verdict is GateVerdict.DEGRADED


def test_supervision_blocked_on_failure_threshold() -> None:
    outcome = supervise_step(_step(), SupervisionContext(consecutive_failures=3))
    assert outcome.verdict is GateVerdict.BLOCKED
    assert not outcome.ok


def test_supervision_blocked_without_verify_and_repeats() -> None:
    no_verify = supervise_step(_step(verify="  "), SupervisionContext())
    assert no_verify.verdict is GateVerdict.BLOCKED
    repeated = supervise_step(_step(), SupervisionContext(repeated_action=5))
    assert repeated.verdict is GateVerdict.BLOCKED


def test_supervision_judge_seam_injection() -> None:
    """判据缝可注入：自定义 JudgeFn 决定判定结果。"""
    sentinel = GateOutcome(gate="supervision.pre_execution", verdict=GateVerdict.DEGRADED)

    def custom(step: PlanStep, context: SupervisionContext) -> GateOutcome:
        assert isinstance(context, SupervisionContext)
        return sentinel

    outcome = supervise_step(_step(), SupervisionContext(), judge=custom)
    assert outcome is sentinel
    assert default_judge(_step(), SupervisionContext()).verdict is GateVerdict.PASS


# ---------- 人在环状态机转移 ----------

def test_human_loop_pending_to_approved() -> None:
    loop = HumanLoop()
    item = loop.request("step-01", reason="scope boundary")
    assert item.state is ApprovalState.PENDING
    approved = loop.approve(item.request_id, note="ok")
    assert approved.state is ApprovalState.APPROVED
    assert loop.state_of(item.request_id) is ApprovalState.APPROVED
    assert loop.pending() == []


def test_human_loop_pending_to_rejected() -> None:
    loop = HumanLoop()
    item = loop.request("step-02", reason="risk")
    rejected = loop.reject(item.request_id, note="out of scope")
    assert rejected.state is ApprovalState.REJECTED
    assert rejected.resolution_note == "out of scope"


def test_human_loop_invalid_transitions_raise() -> None:
    loop = HumanLoop()
    item = loop.request("step-03", reason="risk")
    loop.approve(item.request_id)
    with pytest.raises(InvalidTransition):
        loop.reject(item.request_id)
    with pytest.raises(InvalidTransition):
        loop.approve("approval-999")


def test_human_loop_dedupes_pending_request_per_step() -> None:
    loop = HumanLoop()
    first = loop.request("step-04", reason="a")
    second = loop.request("step-04", reason="b")
    assert first.request_id == second.request_id


# ---------- run_plan 统一入口串联 ----------

class _Executor:
    """注入执行器替身：按步返回观察文本与效果四值，零 IO。"""

    def __init__(self, plan: dict[str, tuple[str, Effect]]) -> None:
        self.plan = plan
        self.executed: list[str] = []

    def __call__(self, step: PlanStep) -> StepResult:
        observation, effect = self.plan[step.step_id]
        self.executed.append(step.step_id)
        return StepResult(observation=observation, effect=effect)


def _runner(
    steps: dict[str, tuple[str, Effect]],
    manifest: tuple[str, ...] = ("probe",),
    approver=None,
) -> tuple[PlanRunner, _Executor]:
    executor = _Executor(steps)
    runner = PlanRunner(
        tools=ToolGovernance(manifest),
        executor=executor,
        approver=approver,
    )
    return runner, executor


def test_run_plan_executes_registered_effective_step() -> None:
    plan = Plan(plan_id="p-1", request="probe target", steps=[_step()])
    plan.steps[0].tools = ("probe",)
    runner, executor = _runner({"step-01": ("hit on 192.0.2.10", Effect.EFFECTIVE)})
    report = run_plan(plan, runner)
    assert executor.executed == ["step-01"]
    assert report.records[0].effect is Effect.EFFECTIVE
    assert [gate.gate for gate in report.records[0].gates] == [
        "governance.tool_whitelist",
        "supervision.pre_execution",
    ]
    # 治理串联：记忆匿名化后沉淀，报告文本同样匿名化。
    assert report.memory_entries and "{target_ip}" in report.memory_entries[0]
    assert "192.0.2.10" not in report.governed_text


def test_run_plan_refuses_unregistered_tool() -> None:
    step = _step()
    step.tools = ("unregistered-scanner",)
    plan = Plan(plan_id="p-2", request="x", steps=[step])
    runner, executor = _runner({"step-01": ("ignored", Effect.EFFECTIVE)})
    report = run_plan(plan, runner)
    assert executor.executed == []
    assert report.records[0].effect is Effect.REFUSED
    assert report.records[0].gates[0].verdict is GateVerdict.BLOCKED


def test_run_plan_blocks_after_failure_threshold() -> None:
    steps = [
        PlanStep(step_id="s-%d" % i, action="probe", verify="v", tools=())
        for i in range(1, 5)
    ]
    plan = Plan(plan_id="p-3", request="x", steps=steps)
    runner, executor = _runner(
        {sid: ("fail", Effect.INEFFECTIVE) for sid in ("s-1", "s-2", "s-3", "s-4")}
    )
    report = run_plan(plan, runner)
    effects = [record.effect for record in report.records]
    assert effects[:3] == [Effect.INEFFECTIVE] * 3
    assert effects[3] is Effect.REFUSED  # 监督门阻断第四步
    assert executor.executed == ["s-1", "s-2", "s-3"]


@pytest.mark.parametrize("decision,expected", [("approved", True), ("rejected", False), ("pending", False)])
def test_run_plan_approval_paths(decision: str, expected: bool) -> None:
    step = _step()
    step.requires_approval = True
    plan = Plan(plan_id="p-4", request="x", steps=[step])
    runner, executor = _runner(
        {"step-01": ("done", Effect.EFFECTIVE)},
        approver=lambda _sid: decision,
    )
    report = run_plan(plan, runner)
    assert (executor.executed == ["step-01"]) is expected
    assert (report.records[0].effect is Effect.EFFECTIVE) is expected
    approval_gate = [gate for gate in report.records[0].gates if gate.gate == "human_loop.approval"]
    assert approval_gate and approval_gate[0].gate == "human_loop.approval"
    assert runner.human.state_of("approval-001") is not None


# ---------- 机制级边界：AST 扫描锁定 ----------

_BOUNDARY_PATTERNS = (
    "exam_flow",
    "exam",
    "stage_1",
    "stage_2",
    "stage_3",
    "stage_4",
    "stage_5",
    "stage_6",
    "stage_7",
    "stage_8",
    "stage_9",
)


def test_planner_package_has_no_orchestration_markers() -> None:
    """planner 包源码（AST 标识符 + 字符串常量 + 原文）无编排标记。"""
    sources = sorted(PLANNER_DIR.glob("*.py"))
    assert len(sources) <= 11  # 包文件数上限（2026-12-14 B4 批迁入 tools/skills/compiler 后 8→11）
    assert sources, "planner package must exist"
    for path in sources:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        tokens: list[str] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                tokens.append(node.id)
            elif isinstance(node, ast.Attribute):
                tokens.append(node.attr)
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                tokens.append(node.value)
        lowered = [token.lower() for token in tokens] + [source.lower()]
        for marker in _BOUNDARY_PATTERNS:
            assert not any(marker in token for token in lowered), (
                "%s contains orchestration marker %r" % (path.name, marker)
            )


def test_planner_package_forbidden_path_literals_absent() -> None:
    """禁词路径字面量不出现在 planner 包与测试源码（拼接构造以规避自匹配）。"""
    forbidden = "/".join(("references", "Codes-AI300"))
    forbidden_paths = (
        forbidden,
        "".join(("Gi", "tee")),
        "/".join(("docs", "research")),
        "/".join(("research", "runs")),
    )
    for item in forbidden_paths:
        for path in list(PLANNER_DIR.glob("*.py")) + [pathlib.Path(__file__)]:
            assert item not in path.read_text(encoding="utf-8"), (path.name, item)
