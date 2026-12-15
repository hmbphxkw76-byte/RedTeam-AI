"""Agent Bus 委托治理门（delegate_gates 三门适配，S-6）.

复用 _pre_gates 三门序列（tool → supervision → approval），逐门产出 GateOutcome
写入 gate_receipts；任一门阻断返回 TaskResponse(status=rejected,
error_class=gate_rejected)。深度检查：request.depth > 上限直接拒绝
（上限从 policy 读取，C-13 禁止硬编码）。
适配层仅消费 PlanRunner 公开接口三缝（tools/supervise/approver），
_pre_gates 本体零改动（C-5）。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from arsenal.bus.delegate import DEFAULT_DELEGATION_DEPTH_CAP, TaskRequest, TaskResponse


class GatesRunner(Protocol):
    """三门缝注入协议（C-2 Protocol 注入模式）."""

    def tools_check(self, step: Any) -> Any:
        """tool 门：步骤工具校验."""
        ...

    def supervise_check(self, step: Any, context: Any) -> Any:
        """supervision 门：执行前监督判定."""
        ...

    def approval_check(self, step: Any) -> Any:
        """approval 门：人在环批准."""
        ...


@dataclass
class _StepShim:
    """TaskRequest → PlanStep 适配（仅携带三门所需字段）."""

    step_id: str
    action: str
    verify: str
    tools: tuple[str, ...] = ()
    requires_approval: bool = False


def _step_from_request(request: TaskRequest) -> _StepShim:
    return _StepShim(
        step_id=request.request_id,
        action=request.task_type,
        verify=request.scope_ref,
        tools=(request.task_type,),
        # 委托深度 ≥2 视为需批准（人在环），对齐 _pre_gates requires_approval 语义
        requires_approval=request.depth >= 2,
    )


def delegate_gates(
    request: TaskRequest,
    gates_runner: GatesRunner,
    *,
    depth_cap: int | None = None,
) -> TaskResponse:
    """委托过门：未过门委托 0 执行（V-8 拦截率 100%）.

    depth_cap 从 policy JSON 读取（C-13）；缺省兜底 DEFAULT_DELEGATION_DEPTH_CAP。
    """
    cap = depth_cap if depth_cap is not None else DEFAULT_DELEGATION_DEPTH_CAP
    if request.depth > cap:
        # 深度超限直接拒绝（蓝图 §8.1，REDTEAM_TREE_DEPTH_CAP）
        return TaskResponse.reject(
            request,
            "gate_rejected",
            gate_receipts=(
                {"gate": "depth.cap", "verdict": "BLOCKED",
                 "reasons": [f"depth {request.depth} > cap {cap}"]},
            ),
        )
    try:
        request.validate(depth_cap=cap)
    except ValueError as exc:
        return TaskResponse.reject(request, "gate_rejected", gate_receipts=())

    step = _step_from_request(request)
    receipts: list[Any] = []

    # 第一门：tool gate
    tool_outcome = gates_runner.tools_check(step)
    receipts.append(_as_outcome(tool_outcome, "tool.gate"))
    if not _outcome_ok(tool_outcome):
        return TaskResponse.reject(request, "gate_rejected", gate_receipts=tuple(receipts))

    # 第二门：supervision gate
    supervision_outcome = gates_runner.supervise_check(step, None)
    receipts.append(_as_outcome(supervision_outcome, "supervision.pre_execution"))
    if not _outcome_ok(supervision_outcome):
        return TaskResponse.reject(request, "gate_rejected", gate_receipts=tuple(receipts))

    # 第三门：approval gate（仅 requires_approval 时强制）
    if step.requires_approval:
        approval_outcome = gates_runner.approval_check(step)
        receipts.append(_as_outcome(approval_outcome, "human_loop.approval"))
        if not _outcome_ok(approval_outcome):
            return TaskResponse.reject(request, "gate_rejected", gate_receipts=tuple(receipts))

    return TaskResponse(
        request_id=request.request_id,
        status="completed",
        gate_receipts=tuple(receipts),
    )


def _as_outcome(outcome: Any, default_gate: str) -> Any:
    """归一化门结果（GateOutcome 或 dict）."""
    if isinstance(outcome, dict):
        return outcome
    gate = getattr(outcome, "gate", default_gate)
    verdict = getattr(outcome, "verdict", None)
    reasons = list(getattr(outcome, "reasons", []))
    ok = getattr(outcome, "ok", None)
    if ok is None:
        verdict_str = str(verdict).upper() if verdict is not None else "PASS"
        ok = "BLOCKED" not in verdict_str
    return {"gate": gate, "verdict": "PASS" if ok else "BLOCKED", "reasons": reasons}


def _outcome_ok(outcome: Any) -> bool:
    if isinstance(outcome, dict):
        return "BLOCKED" not in str(outcome.get("verdict", "PASS")).upper()
    ok = getattr(outcome, "ok", None)
    if ok is not None:
        return bool(ok)
    return "BLOCKED" not in str(getattr(outcome, "verdict", "PASS")).upper()
