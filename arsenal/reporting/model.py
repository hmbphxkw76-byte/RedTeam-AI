#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B6/T19a 报告素材数据模型（语义主张 C053/C054/impl-C110）。

参考模块：report_exam/_types.py（素材条目/草稿数据契约语义）。
本模块只承载报告组装的内部数据契约，不执行任何取证/攻击逻辑。

分值常量 NOT-IN：考试分值聚合不属于本包——本模块显式不含任何分值/
计分常量与分值计算函数（score aggregation NOT-IN reporting）；
分值口径的唯一事实源留在既有评分模块，本包零再导出。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

# 四章骨架章节键（执行摘要/技术过程/发现与判定/附录）。
CHAPTER_EXECUTIVE_SUMMARY = "executive-summary"
CHAPTER_TECHNICAL_PROCESS = "technical-process"
CHAPTER_FINDINGS_VERDICTS = "findings-verdicts"
CHAPTER_APPENDIX = "appendix"
CHAPTER_KEYS: Tuple[str, ...] = (
    CHAPTER_EXECUTIVE_SUMMARY,
    CHAPTER_TECHNICAL_PROCESS,
    CHAPTER_FINDINGS_VERDICTS,
    CHAPTER_APPENDIX,
)


@dataclass(frozen=True)
class ReportMaterial:
    """单条素材：来源 + 内容 + 时间戳（聚合的最小原子单元）。"""

    source: str
    content: str
    timestamp: str  # ISO-8601 字符串，字典序即时间序
    kind: str = "evidence"  # 素材类别（evidence / ai-log / ...）


@dataclass(frozen=True)
class SectionDraft:
    """章节草稿：章节键 + 中英双标题 + 正文（渲染纯逻辑的输入）。"""

    chapter: str
    title_en: str
    title_zh: str
    body: str


@dataclass(frozen=True)
class AppendixEntry:
    """附录条目：标签 + 内容 + 时间戳（AI 附录聚合排序的原子单元）。"""

    label: str
    content: str
    timestamp: str = ""
    source: str = ""


@dataclass(frozen=True)
class BundlePlan:
    """打包计划：产出根目录 + 文件清单（相对路径）+ 证据目录引用。

    evidence_dir 指向正式提交依赖的真实证据目录；evidence_files 为
    需在该目录下可定位的证据文件相对路径（verify-evidence 联动输入）。
    """

    root: str
    files: Tuple[str, ...]
    evidence_dir: str = ""
    evidence_files: Tuple[str, ...] = ()
