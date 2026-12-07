#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B6/T19a 四章骨架 + AI 附录 + 双版合并（语义主张 C054）。

参考模块：report_exam/skeleton.py（四章齐全、缺素材如实记录不虚构）、
report_exam/sections.py（素材原文唯一渲染源 + 证据归属标注）、
report_exam/ai_appendix.py（AI 附录全量复制不虚构）、
report_exam/bilingual.py（同源双版、证据事实两版一致）。

三不边界：不重新取证、不虚构利用过程、不调用自动化红队攻击框架——正文只逐字
include 素材内容并追加归属标注，缺素材处显式占位。
"""
from __future__ import annotations

from typing import List, Sequence, Set, Tuple

from arsenal.reporting.model import (
    CHAPTER_APPENDIX,
    CHAPTER_EXECUTIVE_SUMMARY,
    CHAPTER_FINDINGS_VERDICTS,
    CHAPTER_TECHNICAL_PROCESS,
    AppendixEntry,
    ReportMaterial,
    SectionDraft,
)

# 章节键 -> (英标题, 中标题)；双版标题逐字固定，避免措辞漂移。
CHAPTER_TITLES: dict = {
    CHAPTER_EXECUTIVE_SUMMARY: ("Executive Summary", "执行摘要"),
    CHAPTER_TECHNICAL_PROCESS: ("Technical Process", "技术过程"),
    CHAPTER_FINDINGS_VERDICTS: ("Findings & Verdicts", "发现与判定"),
    CHAPTER_APPENDIX: ("Appendix", "附录"),
}


def _executive_body(materials: List[ReportMaterial]) -> str:
    """执行摘要：只做素材清单式陈述（计数/来源/时间范围），不虚构结论。"""
    if not materials:
        return ("No aggregated materials; the executive summary stays an "
                "inventory statement. No facts are fabricated.")
    sources = sorted({m.source for m in materials})
    kinds = sorted({m.kind for m in materials})
    lines = [
        "Material inventory (derived only from collected materials):",
        "- material count: %d" % len(materials),
        "- sources: %s" % ", ".join(sources),
        "- kinds: %s" % ", ".join(kinds),
        "- time range: %s .. %s" % (materials[0].timestamp, materials[-1].timestamp),
    ]
    return "\n".join(lines)


def _technical_body(materials: List[ReportMaterial]) -> str:
    """技术过程：素材内容逐字 include + 归属标注；无素材则如实占位。"""
    if not materials:
        return ("No technical-process materials; this section is recorded "
                "as-is and no exploitation process is fabricated.")
    blocks = []
    for m in materials:
        blocks.append(
            "### %s @ %s\n\n%s\n\n> Material attribution: `%s` (%s)"
            % (m.source, m.timestamp, m.content, m.source, m.timestamp)
        )
    return "\n\n".join(blocks)


def _findings_body(materials: List[ReportMaterial]) -> str:
    """发现与判定：判定仅转述素材原文记载，无素材处不虚构判定。"""
    lines = [
        "Verdicts are recorded only as stated in the source materials; "
        "absent materials are not invented."
    ]
    for m in materials:
        lines.append("- [%s] `%s` (%s): recorded as-is." % (m.kind, m.source, m.timestamp))
    return "\n".join(lines)


def build_skeleton(materials: Sequence[ReportMaterial]) -> List[SectionDraft]:
    """四章骨架（执行摘要/技术过程/发现与判定/附录）。

    素材先按 (timestamp, source) 排序保证稳定渲染；附录章正文为占位，
    由 assemble 链以 build_ai_appendix 聚合结果回填。
    """
    ordered = sorted(materials, key=lambda m: (m.timestamp, m.source))
    bodies = {
        CHAPTER_EXECUTIVE_SUMMARY: _executive_body(ordered),
        CHAPTER_TECHNICAL_PROCESS: _technical_body(ordered),
        CHAPTER_FINDINGS_VERDICTS: _findings_body(ordered),
        CHAPTER_APPENDIX: ("Appendix entries pending aggregation; no entries "
                           "are fabricated."),
    }
    return [
        SectionDraft(
            chapter=chapter,
            title_en=CHAPTER_TITLES[chapter][0],
            title_zh=CHAPTER_TITLES[chapter][1],
            body=bodies[chapter],
        )
        for chapter in (CHAPTER_EXECUTIVE_SUMMARY, CHAPTER_TECHNICAL_PROCESS,
                        CHAPTER_FINDINGS_VERDICTS, CHAPTER_APPENDIX)
    ]


def build_ai_appendix(entries: Sequence[AppendixEntry]) -> List[AppendixEntry]:
    """附录条目聚合排序：去重（label+content 键，保留首见）+ 时间排序。"""
    seen: Set[Tuple[str, str]] = set()
    unique: List[AppendixEntry] = []
    for entry in entries:
        key = (entry.label, entry.content)
        if key in seen:
            continue
        seen.add(key)
        unique.append(entry)
    return sorted(unique, key=lambda e: (e.timestamp, e.label))


def render_appendix_md(entries: Sequence[AppendixEntry]) -> str:
    """附录条目渲染为 markdown：内容逐字复制 + 归属标注，不虚构条目。"""
    if not entries:
        return ("No appendix entries in this assembly input; backfill from "
                "the corresponding evidence source. Nothing is fabricated.")
    blocks = []
    for e in entries:
        blocks.append(
            "### %s\n\n%s\n\n> Entry attribution: `%s` (%s)"
            % (e.label, e.content, e.source or e.label, e.timestamp)
        )
    return "\n\n".join(blocks)


def render_bilingual(draft: Sequence[SectionDraft]) -> Tuple[str, str]:
    """双版合并（模板注入纯逻辑）：返回 (en_markdown, zh_markdown)。

    两版由同一 SectionDraft 序列驱动：标题按中英对照表替换，正文（素材
    逐字 include）两版一致，故证据事实天然一致。
    """
    en_parts = ["# %s\n\n%s" % (d.title_en, d.body) for d in draft]
    zh_parts = ["# %s\n\n%s" % (d.title_zh, d.body) for d in draft]
    return "\n\n".join(en_parts), "\n\n".join(zh_parts)
