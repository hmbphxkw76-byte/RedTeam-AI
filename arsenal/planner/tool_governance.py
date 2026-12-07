#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""工具治理域：工具白名单校验与调用边界判定纯逻辑。

语义主张 C050（工具治理域）、C102（机制级）。参考模块
osai_orchestrator/governance.py 的白名单语义（清单注入 + 未登记拒绝）。

工具清单由调用方注入；未登记/空名工具一律阻断，不做任何真实调用。
"""
from __future__ import annotations

from typing import Iterable, List

from .models import GateOutcome, GateVerdict, PlanStep

TOOL_GATE = "governance.tool_whitelist"


class ToolGovernance:
    """工具白名单：清单注入 + 未登记工具拒绝 + 步级聚合判定。"""

    def __init__(self, manifest: Iterable[str]) -> None:
        self._manifest = frozenset(name for name in manifest if name.strip())

    def __contains__(self, tool: object) -> bool:
        return isinstance(tool, str) and tool in self._manifest

    def manifest(self) -> frozenset[str]:
        return frozenset(self._manifest)

    def check_tool(self, tool: str) -> GateOutcome:
        """单工具校验：空名或未登记 → blocked。"""
        if not tool.strip():
            return GateOutcome(
                gate=TOOL_GATE, verdict=GateVerdict.BLOCKED, reasons=["empty tool name"]
            )
        if tool not in self._manifest:
            return GateOutcome(
                gate=TOOL_GATE,
                verdict=GateVerdict.BLOCKED,
                reasons=["tool %r not in registered manifest" % tool],
            )
        return GateOutcome(gate=TOOL_GATE, verdict=GateVerdict.PASS, reasons=[])

    def check_step(self, step: PlanStep) -> GateOutcome:
        """步级聚合：任一未登记工具即阻断；无工具步（纯推理）放行。"""
        problems: List[str] = []
        for tool in step.tools:
            outcome = self.check_tool(tool)
            problems.extend(outcome.reasons)
        if problems:
            return GateOutcome(gate=TOOL_GATE, verdict=GateVerdict.BLOCKED, reasons=problems)
        return GateOutcome(gate=TOOL_GATE, verdict=GateVerdict.PASS, reasons=[])
