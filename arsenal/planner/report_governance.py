#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""报告治理域：六能力纯逻辑 + 证据/flag 原值保护 + report_gen 对账矩阵。

语义主张 C052（报告治理六能力）、C102（机制级）。参考模块
osai_orchestrator/governance.py 的报告治理语义（摘要标记/压缩/匿名化/
白名单/独立复核/模板覆盖）。

硬约束：治理不改证据片段与 flag 原值块——摘要标记/压缩/匿名化跳过
受保护行（``evidence:`` 行、``evidence``` 围栏块、``flag:`` 原值行），
治理后证据片段内容不变、flag 原值保留。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple

from .memory_governance import (
    Anonymizer,
    CompactResult,
    ContextCompactor,
    MemoryWhitelist,
    SummaryMarker,
)
from .models import GateOutcome, GateVerdict

_FLAG_LINE = re.compile(r"(?i)^\s*flag\s*[:=]\s*\S+\s*$")
_EVIDENCE_LINE = re.compile(r"(?i)^\s*evidence\s*[:=]")
_EVIDENCE_FENCE_OPEN = re.compile(r"^\s*```evidence\s*$")
_EVIDENCE_FENCE_CLOSE = re.compile(r"^\s*```\s*$")


def _protected_mask(lines: Sequence[str]) -> List[bool]:
    """逐行标记受保护内容：flag 原值行、evidence 行与 evidence 围栏块。"""
    mask: List[bool] = []
    in_fence = False
    for line in lines:
        if _EVIDENCE_FENCE_OPEN.match(line):
            in_fence = True
            mask.append(True)
            continue
        if in_fence:
            if _EVIDENCE_FENCE_CLOSE.match(line):
                in_fence = False
            mask.append(True)
            continue
        mask.append(bool(_FLAG_LINE.match(line) or _EVIDENCE_LINE.match(line)))
    return mask


@dataclass(frozen=True)
class ReviewItem:
    """独立复核条目：要求 + 报告位置 + 是否达成。"""

    requirement: str
    location: str = ""
    met: bool = False


@dataclass(frozen=True)
class ReportSection:
    """报告分段：类别 + 文本（白名单过滤按类别）。"""

    kind: str
    text: str


@dataclass(frozen=True)
class WhitelistResult:
    """白名单过滤结果：保留/丢弃的类别序列。"""

    kept: Tuple[str, ...]
    dropped: Tuple[str, ...]


@dataclass(frozen=True)
class ReconEntry:
    """report_gen 对账矩阵条目：能力 + planner 侧实现 + 对应物声明。"""

    capability: str
    planner_symbol: str
    report_gen_symbol: str
    absent_markers: Tuple[str, ...] = ()


# 对账矩阵（零平行新建）：逐一声明六能力在 planner 侧的实现与
# arsenal/report_gen.py 侧的对应函数名；空串表示 report_gen 侧不存在。
# absent_markers 用于锁定 report_gen 源码中不出现 planner 侧实现名。
REPORT_GOVERNANCE_RECON: tuple[ReconEntry, ...] = (
    ReconEntry(
        capability="summary_marking",
        planner_symbol="ReportGovernor.mark_summary",
        report_gen_symbol="",
        absent_markers=("SummaryMarker", "mark_summary"),
    ),
    ReconEntry(
        capability="compaction",
        planner_symbol="ReportGovernor.compact",
        report_gen_symbol="",
        absent_markers=("ContextCompactor",),
    ),
    ReconEntry(
        capability="anonymization",
        planner_symbol="ReportGovernor.anonymize",
        report_gen_symbol="",
        absent_markers=("Anonymizer",),
    ),
    ReconEntry(
        capability="whitelist",
        planner_symbol="ReportGovernor.whitelist",
        report_gen_symbol="ACCEPTED_VERDICTS",
    ),
    ReconEntry(
        capability="review",
        planner_symbol="ReportGovernor.review",
        report_gen_symbol="collect_findings",
    ),
    ReconEntry(
        capability="template_overlay",
        planner_symbol="ReportGovernor.overlay",
        report_gen_symbol="generate_report",
    ),
)


class ReportGovernor:
    """报告治理六能力门面：标记/压缩/匿名化/白名单/复核/模板覆盖。"""

    def __init__(
        self,
        anonymizer: Anonymizer | None = None,
        compactor: ContextCompactor | None = None,
        templates: Dict[str, str] | None = None,
    ) -> None:
        self.anonymizer = anonymizer or Anonymizer()
        self.compactor = compactor or ContextCompactor()
        self.templates = dict(templates or {})
        self.section_whitelist = MemoryWhitelist()

    # 能力一：摘要标记（受保护行保持原样，不添加前缀）。
    def mark_summary(self, text: str) -> str:
        lines = text.split("\n")
        mask = _protected_mask(lines)
        marked = [
            SummaryMarker.mark(line) if not mask[i] else line
            for i, line in enumerate(lines)
        ]
        return "\n".join(marked)

    # 能力二：压缩（委托压缩器，不产生新内容）。
    def compact(self, sections: List[str], max_bytes: int) -> CompactResult:
        return self.compactor.compact(sections, max_bytes)

    # 能力三：匿名化——逐行治理，受保护行（证据片段/flag 原值）原样保留。
    def anonymize(self, text: str) -> str:
        lines = text.split("\n")
        mask = _protected_mask(lines)
        governed = [
            self.anonymizer.anonymize(line) if not mask[i] else line
            for i, line in enumerate(lines)
        ]
        return "\n".join(governed)

    # 能力四：白名单——按分段类别过滤，非白名单类别整体丢弃。
    def whitelist(self, sections: List[ReportSection]) -> WhitelistResult:
        kept = tuple(s.kind for s in sections if self.section_whitelist.allows(s.kind))
        dropped = tuple(s.kind for s in sections if not self.section_whitelist.allows(s.kind))
        return WhitelistResult(kept=kept, dropped=dropped)

    # 能力五：复核——不引用执行者结论，只认报告位置与证据达成。
    def review(self, items: List[ReviewItem]) -> Tuple[GateOutcome, List[str]]:
        problems = [
            "requirement not located in report: %s" % item.requirement
            for item in items
            if not item.met or not item.location.strip()
        ]
        verdict = GateVerdict.BLOCKED if problems else GateVerdict.PASS
        return GateOutcome(gate="governance.report", verdict=verdict, reasons=problems), problems

    # 能力六：模板覆盖——语境隔离 + 变量来源可追溯（缺变量阻断）。
    def overlay(self, name: str, variables: Dict[str, str]) -> Tuple[GateOutcome, str]:
        if name not in self.templates:
            return (
                GateOutcome(
                    gate="governance.report",
                    verdict=GateVerdict.BLOCKED,
                    reasons=["unknown template %r" % name],
                ),
                "",
            )
        text = self.templates[name]
        missing = [k for k in re.findall(r"<([A-Za-z_]+)>", text) if k not in variables]
        if missing:
            return (
                GateOutcome(
                    gate="governance.report",
                    verdict=GateVerdict.BLOCKED,
                    reasons=["missing variables: %s" % ", ".join(missing)],
                ),
                "",
            )
        for key, value in variables.items():
            text = text.replace("<%s>" % key, value)
        return GateOutcome(gate="governance.report", verdict=GateVerdict.PASS, reasons=[]), text
