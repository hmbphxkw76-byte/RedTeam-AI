#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B6/T19a 报告组装唯一公开编排入口（语义主张 C053）。

参考模块：report_exam/assemble.py（Seam 唯一注入点 + 编排链语义）。

编排链：素材聚合 → 四章骨架 → AI 附录 → 双版合并 → 治理消费 →
提交前置 → 打包规划。

对账消费：治理步骤只调用 B5 planner 的 ReportGovernor 方法（标记/
匿名化/白名单/复核），零平行治理实现；组装不新建任何治理原语。

三不边界：不重新取证、不虚构利用过程、不调用自动化红队攻击框架——本模块只做
组装编排，素材一律来自注入的 EvidenceSource。
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence

from arsenal.planner.models import GateVerdict
from arsenal.planner.report_governance import (
    ReportGovernor,
    ReportSection,
    ReviewItem,
    WhitelistResult,
)
from arsenal.reporting.aggregate import EvidenceSource, aggregate_sources
from arsenal.reporting.model import (
    CHAPTER_APPENDIX,
    AppendixEntry,
    ReportMaterial,
    SectionDraft,
)
from arsenal.reporting.package import make_bundle_plan, render_manifest
from arsenal.reporting.preflight import preflight_check
from arsenal.reporting.sections import (
    build_ai_appendix,
    build_skeleton,
    render_appendix_md,
    render_bilingual,
)

__all__ = ["assemble_report"]

# 编排链步骤名（唯一顺序事实源，测试锁定）。
CHAIN_ORDER: tuple = ("aggregate", "skeleton", "appendix", "bilingual",
                      "governance", "preflight", "package")


def _governed_chain(
    draft: Sequence[SectionDraft],
    governor: ReportGovernor,
    en_markdown: str,
    zh_markdown: str,
) -> Dict[str, object]:
    """治理消费步骤：只调 ReportGovernor 方法，零平行治理实现。"""
    sections = [ReportSection(kind=d.chapter, text=d.body) for d in draft]
    whitelist: WhitelistResult = governor.whitelist(sections)
    governed_en = governor.anonymize(en_markdown)
    governed_zh = governor.anonymize(zh_markdown)
    marked_executive = governor.mark_summary(draft[0].body)
    items = [
        ReviewItem(
            requirement="chapter present: %s" % d.chapter,
            location=d.title_en,
            met=bool(d.body.strip()),
        )
        for d in draft
    ]
    outcome, problems = governor.review(items)
    return {
        "whitelist": whitelist,
        "governed_en": governed_en,
        "governed_zh": governed_zh,
        "marked_executive": marked_executive,
        "review_outcome": outcome,
        "review_problems": problems,
    }


def assemble_report(
    sources: Sequence[EvidenceSource],
    *,
    governor: ReportGovernor,
    evidence_dir: Optional[str] = None,
    bundle_root: str = "bundle",
) -> Dict[str, object]:
    """组装完整报告并返回结构化结果（供上层/测试机读判定）。

    - sources: 证据源协议缝注入点（替身或实现）；本函数不自行取证。
    - governor: B5 planner 的 ReportGovernor；治理步骤全部委托其方法。
    - evidence_dir: 正式提交依赖的真实证据目录（演练/仿真/实现日志
      目录经 preflight 显式拒绝）。
    """
    chain: List[str] = []
    # 1. 素材聚合（C054）
    materials: List[ReportMaterial] = aggregate_sources(sources)
    chain.append("aggregate")
    # 2. 四章骨架
    draft = build_skeleton(materials)
    chain.append("skeleton")
    # 3. AI 附录聚合排序并回填附录章
    entries = build_ai_appendix([
        AppendixEntry(label=m.source, content=m.content, timestamp=m.timestamp,
                      source=m.source)
        for m in materials
        if m.kind == "ai-log"
    ])
    appendix_markdown = render_appendix_md(entries)
    draft = [
        SectionDraft(chapter=d.chapter, title_en=d.title_en, title_zh=d.title_zh,
                     body=appendix_markdown if d.chapter == CHAPTER_APPENDIX else d.body)
        for d in draft
    ]
    chain.append("appendix")
    # 4. 双版合并（EN 强制提交候选 + ZH 内部镜像）
    en_markdown, zh_markdown = render_bilingual(draft)
    chain.append("bilingual")
    # 5. 治理消费（对账：ReportGovernor 方法，零平行实现）
    governed = _governed_chain(draft, governor, en_markdown, zh_markdown)
    chain.append("governance")
    # 6. 提交前置（verify-evidence 联动：真实证据目录边界）
    plan = make_bundle_plan(root=bundle_root, evidence_dir=evidence_dir or "")
    preflight = preflight_check(plan, evidence_dir)
    chain.append("preflight")
    # 7. 打包规划（前置通过才产出 manifest；dry-run 不可提交）
    manifest = render_manifest(plan) if preflight.passed else None
    chain.append("package")

    review_outcome = governed["review_outcome"]
    submission_ready = bool(
        preflight.passed
        and manifest is not None
        and review_outcome.verdict == GateVerdict.PASS
    )
    return {
        "materials": materials,
        "skeleton": draft,
        "appendix_entries": entries,
        "appendix_markdown": appendix_markdown,
        "en": en_markdown,
        "zh": zh_markdown,
        "governance": governed,
        "preflight": preflight,
        "manifest": manifest,
        "chain": chain,
        "submission_ready": submission_ready,
    }
