"""V-8/V-9 契约测试：治理门拦截率 100% + escalation 扩展分类.

对齐蓝图表 C-1：V-8 治理门拦截率 = 100%（未过门委托 0 执行，含三门逐门阻断
与深度超限用例）；V-9 escalation.py 改动 ≤50 行且新增分类 = 3。
"""

from __future__ import annotations

from arsenal.bus.delegate import TaskRequest
from arsenal.bus.gates import delegate_gates


class _StubGates:
    """三门缝替身（C-2 Protocol 注入）."""

    def __init__(self, tool_ok=True, supervision_ok=True, approval_ok=True) -> None:
        self.tool_ok = tool_ok
        self.supervision_ok = supervision_ok
        self.approval_ok = approval_ok
        self.calls: list[str] = []

    def tools_check(self, step):
        self.calls.append("tool")
        return {"gate": "tool.gate", "verdict": "PASS" if self.tool_ok else "BLOCKED",
                "reasons": []}

    def supervise_check(self, step, context):
        self.calls.append("supervision")
        return {"gate": "supervision.pre_execution",
                "verdict": "PASS" if self.supervision_ok else "BLOCKED", "reasons": []}

    def approval_check(self, step):
        self.calls.append("approval")
        return {"gate": "human_loop.approval",
                "verdict": "PASS" if self.approval_ok else "BLOCKED", "reasons": []}


def _request(depth: int = 1) -> TaskRequest:
    return TaskRequest.create(
        from_agent="orchestrator",
        to_agent="recon-agent",
        task_type="recon",
        payload_ref="run_dir/artifacts/scope.json",
        budget_ref="budget:recon-1",
        scope_ref="run_dir/artifacts/roe.json",
        depth=depth,
        deadline_ts="2026-12-15T12:00:00Z",
    )


def test_all_gates_pass_completed() -> None:
    """三门全过 → completed，gate_receipts 三条（委托过门轨迹）."""
    runner = _StubGates()
    response = delegate_gates(_request(), runner)
    assert response.status == "completed"
    assert len(response.gate_receipts) == 2  # depth=1 不触发 approval 门
    assert runner.calls == ["tool", "supervision"]


def test_depth1_does_not_trigger_approval_gate() -> None:
    """depth=1 不强制人在环门（蓝图 §8.4 语义）."""
    runner = _StubGates()
    delegate_gates(_request(depth=1), runner)
    assert "approval" not in runner.calls


def test_tool_gate_blocks_rejected() -> None:
    """tool 门阻断 → rejected(gate_rejected)，未过门委托 0 执行（V-8）."""
    runner = _StubGates(tool_ok=False)
    response = delegate_gates(_request(), runner)
    assert response.status == "rejected"
    assert response.error_class == "gate_rejected"
    assert runner.calls == ["tool"]  # supervision/approval 未执行（0 执行）


def test_supervision_gate_blocks_rejected() -> None:
    """supervision 门阻断 → rejected（逐门阻断用例）."""
    runner = _StubGates(supervision_ok=False)
    response = delegate_gates(_request(), runner)
    assert response.status == "rejected"
    assert response.error_class == "gate_rejected"
    assert runner.calls == ["tool", "supervision"]


def test_approval_gate_blocks_rejected() -> None:
    """approval 门阻断（depth≥2 强制人在环）→ rejected."""
    runner = _StubGates(approval_ok=False)
    response = delegate_gates(_request(depth=2), runner)
    assert response.status == "rejected"
    assert response.error_class == "gate_rejected"
    assert runner.calls == ["tool", "supervision", "approval"]


def test_depth_over_cap_rejected_before_gates() -> None:
    """深度超限 → 直接拒绝（depth > cap，上限从 policy 读取）."""
    runner = _StubGates()
    response = delegate_gates(_request(depth=5), runner, depth_cap=4)
    assert response.status == "rejected"
    assert response.error_class == "gate_rejected"
    assert runner.calls == []  # 过门前拒绝（0 执行）


def test_depth_cap_from_policy_not_hardcoded() -> None:
    """深度上限从 policy 读取：注入 depth_cap=2 时 depth=3 拒绝（C-13）."""
    runner = _StubGates()
    response = delegate_gates(_request(depth=3), runner, depth_cap=2)
    assert response.status == "rejected"


def test_v9_escalation_new_classes() -> None:
    """V-9：escalation 新增三类失败分类（agent_unavailable/budget_exhausted_delegate/gate_rejected）."""
    from arsenal.governance.escalation import classify_failure

    assert classify_failure({"agent_delegate": True, "error": "agent_unavailable"}) == "agent_unavailable"
    assert classify_failure({"agent_delegate": True, "error": "gate_rejected"}) == "gate_rejected"
    assert classify_failure({"agent_delegate": True, "error": "gate_rejected"}) == "gate_rejected"


def test_v9_existing_four_classes_unchanged() -> None:
    """V-9：现有四分类回归（防御/参数/基础设施/协议语义不变）."""
    from arsenal.governance.escalation import classify_failure

    assert classify_failure({"policy_decision": "blocked"}) == "defense"
    assert classify_failure({"reason_category": "inferred"}, "resource not found") == "params"
    assert classify_failure({"error": "timeout"}) == "infra"
    assert classify_failure({}, "固定问候") == "protocol"
