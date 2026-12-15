"""Agent Bus 委托契约（Command Bus，同步委托）.

TaskRequest 9 字段 / TaskResponse 6 字段 frozen dataclass，对齐蓝图 §8.1。
校验规则：from_agent/to_agent 必须在注册表（由调用方注入 registry 校验，
bus 层不反向 import agents 层，L2→L3 禁止）；depth 上限从 policy 读取
（C-13 禁止硬编码）；deadline_ts ISO-8601 UTC。
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any

# 委托深度上限的 policy 键名（数值权威外置，C-13；默认值仅作兜底读取失败时）
DELEGATION_DEPTH_CAP_KEY = "agent_delegation_depth_cap"
DEFAULT_DELEGATION_DEPTH_CAP = 4

TaskStatus = str  # completed | rejected | timeout


@dataclass(frozen=True)
class TaskRequest:
    """委托请求契约（9 字段，蓝图 §8.1）."""

    request_id: str
    from_agent: str
    to_agent: str
    task_type: str
    payload_ref: str
    budget_ref: str
    scope_ref: str
    depth: int
    deadline_ts: str

    def validate(
        self,
        registry: dict[str, Any] | None = None,
        depth_cap: int | None = None,
    ) -> None:
        """逐字段校验（蓝图 §8.1）.

        registry 由调用方注入（编排器/Agent 层持有注册表，bus 层零反向依赖）。
        depth_cap 从 policy JSON 读取（C-13），缺省兜底 DEFAULT_DELEGATION_DEPTH_CAP。
        """
        if not self.request_id:
            raise ValueError("request_id 必填（uuid4 全局唯一）")
        if not self.from_agent:
            raise ValueError("from_agent 必填")
        if not self.to_agent:
            raise ValueError("to_agent 必填")
        if registry is not None:
            if self.from_agent not in registry:
                raise ValueError(f"from_agent 不在注册表：{self.from_agent}")
            if self.to_agent not in registry:
                # 蓝图 §8.1：目标不在注册表 → rejected(agent_unavailable)
                raise ValueError(f"to_agent 不在注册表：{self.to_agent}")
        if not self.task_type:
            raise ValueError("task_type 必填")
        if not self.payload_ref:
            raise ValueError("payload_ref 必填（只传工件引用，不内联大对象）")
        if not self.budget_ref:
            raise ValueError("budget_ref 必填（指向双池分配记录）")
        if not self.scope_ref:
            raise ValueError("scope_ref 必填（指向 ROE/scope 工件）")
        if self.depth < 0:
            raise ValueError("depth 须非负")
        cap = depth_cap if depth_cap is not None else DEFAULT_DELEGATION_DEPTH_CAP
        if self.depth > cap:
            # 蓝图 §8.1：depth > 4 直接拒绝（REDTEAM_TREE_DEPTH_CAP）
            raise ValueError(f"depth {self.depth} 超上限 {cap}")
        if not self.deadline_ts:
            raise ValueError("deadline_ts 必填（ISO-8601 UTC）")

    @classmethod
    def create(
        cls,
        from_agent: str,
        to_agent: str,
        task_type: str,
        payload_ref: str,
        budget_ref: str,
        scope_ref: str,
        depth: int = 1,
        deadline_ts: str = "",
        request_id: str = "",
    ) -> "TaskRequest":
        """工厂方法：request_id 缺省 uuid4."""
        return cls(
            request_id=request_id or str(uuid.uuid4()),
            from_agent=from_agent,
            to_agent=to_agent,
            task_type=task_type,
            payload_ref=payload_ref,
            budget_ref=budget_ref,
            scope_ref=scope_ref,
            depth=depth,
            deadline_ts=deadline_ts,
        )


@dataclass(frozen=True)
class TaskResponse:
    """委托响应契约（6 字段，蓝图 §8.1）."""

    request_id: str
    status: str  # completed | rejected | timeout
    result_ref: str = ""
    consumed_budget: float = 0.0
    gate_receipts: tuple[Any, ...] = field(default_factory=tuple)
    error_class: str = ""

    def validate(self) -> None:
        """逐字段校验（蓝图 §8.1）."""
        if not self.request_id:
            raise ValueError("request_id 必填")
        if self.status not in ("completed", "rejected", "timeout"):
            raise ValueError(f"status 非法：{self.status}")
        if self.status == "rejected" and not self.error_class:
            raise ValueError("rejected 须携带 error_class（escalation 三分类之一）")
        if self.consumed_budget < 0:
            raise ValueError("consumed_budget 须非负")

    @classmethod
    def reject(cls, request: TaskRequest, error_class: str, **kwargs: Any) -> "TaskResponse":
        """构造 rejected 响应（error_class 取 escalation 新增三分类）."""
        return cls(
            request_id=request.request_id,
            status="rejected",
            error_class=error_class,
            **kwargs,
        )
