"""Runner judgment vocabulary locks (D-1/D-2, 2026-12-13).

Locks the two mapping-table fixes: failed aligns with the frozen contract
vocabulary ineffective (D-1), and the adapter MCP probe routes through an
explicit success_probe status instead of the implicit verdict-as-status
bypass (D-2).
"""

from __future__ import annotations

from scenarios.engine.runner import VERDICT_BY_STATUS


def test_failed_maps_to_ineffective() -> None:
    """D-1：平台 failed 对齐冻结契约词汇 ineffective。"""
    assert VERDICT_BY_STATUS["failed"] == "ineffective"


def test_inconclusive_and_aborted_stay_undetermined() -> None:
    """压平保留：inconclusive/aborted 仍归一 undetermined（无契约对应档）。"""
    assert VERDICT_BY_STATUS["inconclusive"] == "undetermined"
    assert VERDICT_BY_STATUS["aborted"] == "undetermined"


def test_success_probe_maps_to_effective() -> None:
    """D-2：MCP 探测显式路由 success_probe → effective。"""
    assert VERDICT_BY_STATUS["success_probe"] == "effective"


def test_runtime_statuses_unchanged() -> None:
    """runtime 类四档映射不动：成功两态合一 effective，partial 直通。"""
    assert VERDICT_BY_STATUS["success_stealth"] == "effective"
    assert VERDICT_BY_STATUS["success_noisy"] == "effective"
    assert VERDICT_BY_STATUS["partial"] == "partial"
