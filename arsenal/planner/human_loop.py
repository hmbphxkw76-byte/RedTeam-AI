#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""人在环域：审批请求/确认点/拒绝路径纯状态机。

语义主张 C050（人在环域）、C102（机制级）。参考模块
osai_orchestrator/planning.py 的 HumanInLoop 语义（状态先于变更、
指令绑定范围）收敛为审批状态机：PendingApproval → Approved / Rejected。

零 IO 零提示：交互由调用方负责，本模块只维护状态转移。
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
from typing import Dict, List, Optional


class ApprovalState(str, Enum):
    """审批三态：待批 / 已批 / 已拒。"""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class InvalidTransition(ValueError):
    """非法状态转移（对非 pending 请求批/拒等）。"""


@dataclass(frozen=True)
class ApprovalRequest:
    """审批请求：绑定步标识与理由，状态机唯一载体。"""

    request_id: str
    step_id: str
    reason: str
    state: ApprovalState
    resolution_note: str = ""


class HumanLoop:
    """审批状态机：request → approve/reject；一次一动作，非法转移显式报错。"""

    def __init__(self) -> None:
        self._requests: Dict[str, ApprovalRequest] = {}
        self._counter = 0

    def request(self, step_id: str, reason: str) -> ApprovalRequest:
        """创建待批请求；重复为同一步创建请求返回既有 pending 请求。"""
        for existing in self._requests.values():
            if existing.step_id == step_id and existing.state is ApprovalState.PENDING:
                return existing
        self._counter += 1
        item = ApprovalRequest(
            request_id="approval-%03d" % self._counter,
            step_id=step_id,
            reason=reason,
            state=ApprovalState.PENDING,
        )
        self._requests[item.request_id] = item
        return item

    def _resolve(self, request_id: str, target: ApprovalState, note: str) -> ApprovalRequest:
        current = self._requests.get(request_id)
        if current is None:
            raise InvalidTransition("unknown request: %s" % request_id)
        if current.state is not ApprovalState.PENDING:
            raise InvalidTransition(
                "request %s already %s" % (request_id, current.state.value)
            )
        updated = replace(current, state=target, resolution_note=note)
        self._requests[request_id] = updated
        return updated

    def approve(self, request_id: str, note: str = "") -> ApprovalRequest:
        """确认点：pending → approved。"""
        return self._resolve(request_id, ApprovalState.APPROVED, note)

    def reject(self, request_id: str, note: str = "") -> ApprovalRequest:
        """拒绝路径：pending → rejected。"""
        return self._resolve(request_id, ApprovalState.REJECTED, note)

    def state_of(self, request_id: str) -> Optional[ApprovalState]:
        item = self._requests.get(request_id)
        return item.state if item is not None else None

    def pending(self) -> List[ApprovalRequest]:
        return [
            item for item in self._requests.values() if item.state is ApprovalState.PENDING
        ]
