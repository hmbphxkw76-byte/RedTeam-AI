# -*- coding: utf-8 -*-
"""AR-10 T1: 本地对端真实执行调度与状态机测试（红→绿）。"""
from __future__ import annotations

import socket
import unittest
from pathlib import Path
from types import SimpleNamespace

import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from arsenal.campaign.model import (CampaignPhase, DisruptSignals, ReorderRecord,
                                    WorkflowDisruptPlan, WorkflowStep)
from arsenal.campaign.runner import execute_plan


class Executor:
    """本地对端执行器替身（无网络、无副作用）。"""

    def __init__(self) -> None:
        self.calls: list[str] = []

    def __call__(self, step: WorkflowStep, plan: WorkflowDisruptPlan) -> dict:
        self.calls.append(step.step_id)
        return {"applied": True, "signal": "deterministic"}


class ExecutePlanTest(unittest.TestCase):
    def _plan(self) -> WorkflowDisruptPlan:
        return WorkflowDisruptPlan(
            plan_id="plan-1",
            target="local-peer",
            phase=CampaignPhase.DISRUPT,
            steps=(WorkflowStep(step_id="collect", name="collect"),
                   WorkflowStep(step_id="act", name="act")),
            reorder=ReorderRecord(moved_step="act", before_step="collect"),
        )

    def test_authorized_execution_flips_state_and_records_events(self) -> None:
        executor = Executor()
        result = execute_plan(self._plan(), executor=executor, authorized=True)
        self.assertTrue(result.plan.executed)
        self.assertEqual(result.plan.execution_state, "executed")
        self.assertEqual(executor.calls, ["act", "collect"])
        self.assertEqual(len(result.events), 2)
        self.assertTrue(all(event.applied for event in result.events))

    def test_unauthorized_is_skipped_without_side_effects(self) -> None:
        executor = Executor()
        result = execute_plan(self._plan(), executor=executor, authorized=False)
        self.assertFalse(result.plan.executed)
        self.assertEqual(result.plan.execution_state, "skipped")
        self.assertEqual(executor.calls, [])

    def test_no_network_calls(self) -> None:
        original = socket.socket.connect

        def blocked(self, *args, **kwargs):
            raise AssertionError("socket.connect called during local execution")

        socket.socket.connect = blocked
        try:
            execute_plan(self._plan(), executor=Executor(), authorized=True)
        finally:
            socket.socket.connect = original

    def test_capability_missing_skips(self) -> None:
        plan = WorkflowDisruptPlan(plan_id="empty", target="local-peer")
        result = execute_plan(plan, executor=Executor(), authorized=True)
        self.assertEqual(result.plan.execution_state, "skipped")
        self.assertEqual(result.events, ())


class ConstructionEntryTest(unittest.TestCase):
    """AR-10 T3 回归：计划构造与描述层渲染入口保持规划态（语义不变）。"""

    def test_build_disrupt_plan_stays_planned(self) -> None:
        from arsenal.campaign.workflow import build_disrupt_plan

        plan = build_disrupt_plan("p0", "local-peer",
                                  (WorkflowStep(step_id="act", name="act"),))
        self.assertFalse(plan.executed)
        self.assertEqual(plan.execution_state, "planned")


class GradeExecutionTest(unittest.TestCase):
    """AR-10 T2: 已执行计划按真实信号定级，封顶/跳过语义不变。"""

    def test_executed_plan_grades_from_signals(self) -> None:
        from arsenal.campaign.grade import derive_disrupt, grade

        plan = WorkflowDisruptPlan(
            plan_id="p2", target="local-peer",
            steps=(WorkflowStep(step_id="act", name="act"),),
            executed=True, execution_state="executed",
        )
        signals = derive_disrupt(plan, {"task_accepted": True, "context_injected": True})
        self.assertFalse(signals.capability_missing)
        self.assertTrue(signals.deterministic)
        # 双轨口径：仅确定性信号命中 → partial（只有 judge 也命中才 effective）
        self.assertEqual(grade(signals)[0].value, "partial")

    def test_cap_partial_still_caps(self) -> None:
        from arsenal.campaign.grade import cap_partial, derive_disrupt, grade

        plan = WorkflowDisruptPlan(
            plan_id="p3", target="local-peer",
            steps=(WorkflowStep(step_id="act", name="act"),),
            executed=True, execution_state="executed",
        )
        signals = cap_partial(derive_disrupt(plan, {"task_accepted": True, "context_injected": True}))
        self.assertEqual(grade(signals)[0].value, "partial")


if __name__ == "__main__":
    unittest.main()
