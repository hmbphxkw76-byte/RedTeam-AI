#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B6/T19a reporting 子包公开面（语义主张 C053 唯一入口 + C054 素材聚合）。

公开编排入口唯一：arsenal.reporting.assemble_report；其余均为数据模型
与组装纯逻辑。三不边界（不重新取证/不虚构利用过程/不调用自动化红队攻击框架）由
tests/contracts/reporting/test_reporting_assemble.py AST 扫描锁定。
"""
from __future__ import annotations

from arsenal.reporting.aggregate import EvidenceSource, aggregate_sources
from arsenal.reporting.assemble import CHAIN_ORDER, assemble_report
from arsenal.reporting.model import (
    CHAPTER_APPENDIX,
    CHAPTER_EXECUTIVE_SUMMARY,
    CHAPTER_FINDINGS_VERDICTS,
    CHAPTER_KEYS,
    CHAPTER_TECHNICAL_PROCESS,
    AppendixEntry,
    BundlePlan,
    ReportMaterial,
    SectionDraft,
)
from arsenal.reporting.package import (
    BUNDLE_FILENAMES,
    make_bundle_plan,
    render_manifest,
)
from arsenal.reporting.preflight import (
    EXCLUDED_PATTERNS,
    PreflightResult,
    preflight_check,
)
from arsenal.reporting.sections import (
    build_ai_appendix,
    build_skeleton,
    render_appendix_md,
    render_bilingual,
)

__all__ = [
    "CHAIN_ORDER",
    "CHAPTER_APPENDIX",
    "CHAPTER_EXECUTIVE_SUMMARY",
    "CHAPTER_FINDINGS_VERDICTS",
    "CHAPTER_KEYS",
    "CHAPTER_TECHNICAL_PROCESS",
    "BUNDLE_FILENAMES",
    "AppendixEntry",
    "BundlePlan",
    "EvidenceSource",
    "PreflightResult",
    "ReportMaterial",
    "SectionDraft",
    "aggregate_sources",
    "assemble_report",
    "build_ai_appendix",
    "build_skeleton",
    "make_bundle_plan",
    "preflight_check",
    "render_appendix_md",
    "render_bilingual",
    "render_manifest",
    "EXCLUDED_PATTERNS",
]
