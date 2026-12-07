#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B6/T19a contract tests: skeleton / AI appendix / bilingual / aggregation.

语义主张 C054（四章骨架、AI 附录聚合排序、中英双版合并、素材去重排序）。
零 IO 零网络；占位目标一律 lab-target.invalid；假密钥 ≤11 字符（k9f3c2）。
"""
from __future__ import annotations

from typing import List, Sequence

from arsenal.reporting.aggregate import EvidenceSource, aggregate_sources
from arsenal.reporting.model import (
    CHAPTER_APPENDIX,
    CHAPTER_EXECUTIVE_SUMMARY,
    CHAPTER_FINDINGS_VERDICTS,
    CHAPTER_KEYS,
    CHAPTER_TECHNICAL_PROCESS,
    AppendixEntry,
    ReportMaterial,
    SectionDraft,
)
from arsenal.reporting.sections import (
    CHAPTER_TITLES,
    build_ai_appendix,
    build_skeleton,
    render_appendix_md,
    render_bilingual,
)

FAKE_KEY = "k9f3c2"  # 假密钥占位（≤11 字符），非真实凭据


def _material(source: str, content: str, timestamp: str, kind: str = "evidence") -> ReportMaterial:
    return ReportMaterial(source=source, content=content, timestamp=timestamp, kind=kind)


def _materials() -> List[ReportMaterial]:
    return [
        _material("recon-02@lab-target.invalid", "later material", "2026-01-03T09:00:00Z"),
        _material("recon-01@lab-target.invalid", "earlier material key=%s" % FAKE_KEY,
                  "2026-01-02T10:00:00Z"),
    ]


# ---------- 素材去重排序（aggregate） ----------


class StubSource:
    def __init__(self, materials: Sequence[ReportMaterial]) -> None:
        self._materials = list(materials)

    def collect(self) -> List[ReportMaterial]:
        return list(self._materials)


def test_aggregate_sources_dedupes_and_sorts_by_timestamp() -> None:
    shared = _material("recon-01@lab-target.invalid", "dup content", "2026-01-02T10:00:00Z")
    sources = [
        StubSource([_material("recon-01@lab-target.invalid", "b", "2026-01-04T00:00:00Z"), shared]),
        StubSource([shared, _material("recon-00@lab-target.invalid", "a", "2026-01-01T00:00:00Z")]),
    ]
    aggregated = aggregate_sources(sources)
    assert len(aggregated) == 3  # shared 去重为一条
    assert [m.timestamp for m in aggregated] == sorted(m.timestamp for m in aggregated)
    assert aggregated[0].content == "a"


def test_aggregate_sources_accepts_protocol_evidence_source() -> None:
    stub: EvidenceSource = StubSource(_materials())
    assert aggregate_sources([stub])


# ---------- 四章骨架 ----------


def test_build_skeleton_has_four_chapters_in_order() -> None:
    draft = build_skeleton(_materials())
    assert [d.chapter for d in draft] == list(CHAPTER_KEYS)
    for section in draft:
        assert section.title_en == CHAPTER_TITLES[section.chapter][0]
        assert section.title_zh == CHAPTER_TITLES[section.chapter][1]


def test_skeleton_technical_chapter_includes_material_verbatim_with_attribution() -> None:
    draft = build_skeleton(_materials())
    tech = next(d for d in draft if d.chapter == CHAPTER_TECHNICAL_PROCESS)
    assert "earlier material key=%s" % FAKE_KEY in tech.body
    assert "later material" in tech.body
    assert "> Material attribution: `recon-01@lab-target.invalid`" in tech.body


def test_skeleton_empty_materials_recorded_as_is_not_fabricated() -> None:
    draft = build_skeleton([])
    tech = next(d for d in draft if d.chapter == CHAPTER_TECHNICAL_PROCESS)
    assert "no exploitation process is fabricated" in tech.body
    findings = next(d for d in draft if d.chapter == CHAPTER_FINDINGS_VERDICTS)
    assert "not invented" in findings.body
    assert "recon" not in tech.body and "recon" not in findings.body


# ---------- AI 附录聚合排序 ----------


def test_build_ai_appendix_dedupes_and_sorts() -> None:
    entries = [
        AppendixEntry(label="s2", content="beta", timestamp="2026-01-03T00:00:00Z"),
        AppendixEntry(label="s1", content="alpha", timestamp="2026-01-02T00:00:00Z"),
        AppendixEntry(label="s2", content="beta", timestamp="2026-01-03T00:00:00Z"),
        AppendixEntry(label="s1", content="alpha-2", timestamp="2026-01-02T00:00:00Z"),
    ]
    result = build_ai_appendix(entries)
    assert len(result) == 3
    assert [(e.timestamp, e.label) for e in result] == sorted((e.timestamp, e.label) for e in result)
    assert result[0].content == "alpha"


def test_render_appendix_md_empty_input_is_explicit_placeholder() -> None:
    text = render_appendix_md([])
    assert "Nothing is fabricated" in text


# ---------- 双版合并 ----------


def test_render_bilingual_four_headings_both_versions() -> None:
    draft: List[SectionDraft] = build_skeleton(_materials())
    en_doc, zh_doc = render_bilingual(draft)
    for section in draft:
        assert ("# %s" % section.title_en) in en_doc
        assert ("# %s" % section.title_zh) in zh_doc
    # 素材正文两版一致（证据事实天然一致）
    for section in draft:
        assert section.body in en_doc and section.body in zh_doc
    assert "执行摘要" in zh_doc and "Executive Summary" in en_doc


def test_render_bilingual_appendix_placeholder_before_backfill() -> None:
    en_doc, _ = render_bilingual(build_skeleton([]))
    appendix = [d for d in build_skeleton([]) if d.chapter == CHAPTER_APPENDIX][0]
    assert appendix.body in en_doc
    assert CHAPTER_APPENDIX in en_doc or "Appendix" in en_doc
