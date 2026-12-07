#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B6/T19a 素材聚合（语义主张 C054）。

参考模块：report_exam/assemble.py 的 Seam-1 素材源注入语义（证据源协议 +
聚合，聚合器只做去重与时间排序，不产生新事实）。

三不边界：不重新取证、不虚构利用过程、不调用自动化红队攻击框架——素材一律由注入的
EvidenceSource 替身/实现提供，本模块零 IO 零网络。
"""
from __future__ import annotations

from typing import List, Protocol, Sequence, Set, Tuple, runtime_checkable

from arsenal.reporting.model import ReportMaterial


@runtime_checkable
class EvidenceSource(Protocol):
    """证据源协议缝：collect() 返回素材列表，替身注入以隔离真实取证。"""

    def collect(self) -> List[ReportMaterial]:
        """收集素材条目（实现方负责真实来源；本包只消费其返回值）。"""
        ...


def aggregate_sources(sources: Sequence[EvidenceSource]) -> List[ReportMaterial]:
    """聚合全部证据源素材：去重（source+content 键）+ 时间排序。

    去重保留首见条目；排序键为 (timestamp, source)，保证双版渲染稳定。
    """
    materials: List[ReportMaterial] = []
    seen: Set[Tuple[str, str]] = set()
    for src in sources:
        for material in src.collect():
            key = (material.source, material.content)
            if key in seen:
                continue
            seen.add(key)
            materials.append(material)
    return sorted(materials, key=lambda m: (m.timestamp, m.source))
