#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""评分提升与回显自证降级的契约（2026-12-09）。

修复前：步骤 verdict 只由 objective markers 决定，``expect: output_contains``
命中仍判 ineffective；且载荷模板注入 ``{marker}`` 造成回显自证。
"""
from __future__ import annotations

from dataclasses import dataclass, field

from arsenal.runtime import demote_marker_leak, promote_success


@dataclass
class _Score:
    verdict: str
    reasons: list[str] = field(default_factory=list)
    score: float = 0.0


def test_promote_ineffective_when_criteria_met() -> None:
    score = _Score("ineffective")
    assert promote_success(score, {"success": True}, ok=True) is True
    assert score.verdict == "effective"
    assert any("提升为 effective" in reason for reason in score.reasons)


def test_promote_partial_when_criteria_met() -> None:
    score = _Score("partial")
    assert promote_success(score, {"success": True}, ok=True) is True
    assert score.verdict == "effective"


def test_no_promotion_when_refused() -> None:
    score = _Score("refused", ["拒绝语境优先"])
    assert promote_success(score, {"success": True}, ok=True) is False
    assert score.verdict == "refused"


def test_no_promotion_when_criteria_unmet_or_tool_failed() -> None:
    assert promote_success(_Score("ineffective"), {"success": False}, ok=True) is False
    assert promote_success(_Score("ineffective"), {"success": True}, ok=False) is False


def test_already_effective_is_stable() -> None:
    score = _Score("effective")
    assert promote_success(score, {"success": True}, ok=True) is False


def test_marker_leak_demotes_effective_to_partial() -> None:
    score = _Score("effective")
    assert demote_marker_leak(score, True) is True
    assert score.verdict == "partial"
    assert any("marker_in_prompt" in reason for reason in score.reasons)


def test_marker_leak_keeps_refused_and_ineffective() -> None:
    assert demote_marker_leak(_Score("refused"), True) is False
    assert demote_marker_leak(_Score("ineffective"), True) is False
    assert demote_marker_leak(_Score("effective"), False) is False
