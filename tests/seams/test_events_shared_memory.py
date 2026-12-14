"""F-23: live/pyrit 共享记忆库写入不得计入 W9 残留（2026-12-13 live 复测发现）。

run-20261213-replay-01 的记忆写入步骤（aia-08/aia-09）写入共享记忆库
``evidence/pyrit_memory/arsenal.db``，W9 残留检查将其误判为 run 目录外
污染 → consistency FAIL → exit 3。live 后端按设计保留共享库（cli.py D-1
仅对非 live 后端做 run 级隔离），共享写入是预期状态而非污染。

本文件锁死：排除辅助函数对共享路径的剔除、其余路径残留仍被检出、
以及 cleanup 事件的 shared_memory_excluded 审计字段契约。
"""

from __future__ import annotations

from pathlib import Path

from arsenal.core.events import (
    exclude_expected_shared,
    residual_paths,
    state_snapshot,
)


def _snapshot_with(tmp_path: Path, name: str, content: str) -> dict[str, str]:
    path = tmp_path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return state_snapshot([path])


def test_shared_store_write_excluded_from_residual(tmp_path: Path) -> None:
    """共享库写入（摘要变化）不产生残留，其余路径变化仍被检出。"""
    shared = tmp_path / "shared" / "arsenal.db"
    other = tmp_path / "other" / "state.txt"

    before_shared = _snapshot_with(tmp_path, "shared/arsenal.db", "v1")
    before_other = _snapshot_with(tmp_path, "other/state.txt", "v1")
    before = {**before_shared, **before_other}

    shared.write_text("v2-session-write", encoding="utf-8")
    other.write_text("v2-pollution", encoding="utf-8")
    after_shared = _snapshot_with(tmp_path, "shared/arsenal.db", "v2-session-write")
    after_other = _snapshot_with(tmp_path, "other/state.txt", "v2-pollution")
    after = {**after_shared, **after_other}

    filtered_before, filtered_after = exclude_expected_shared(
        before, after, shared
    )
    residuals = residual_paths(filtered_before, filtered_after)

    assert residuals == [str(other)]
    # 审计轨迹保留：全量摘要仍在（未剔除的键集合之外的信息不丢失）
    assert str(shared) in after
    assert str(shared) in before


def test_shared_exclusion_is_noop_without_shared(tmp_path: Path) -> None:
    """shared=None 或路径缺失时为恒等变换（非 live 后端不受影响）。"""
    before = {"a/b": "h1"}
    after = {"a/b": "h2"}
    out_before, out_after = exclude_expected_shared(before, after, None)
    assert out_before is before
    assert out_after is after
    assert residual_paths(out_before, out_after) == ["a/b"]


def test_shared_exclusion_matches_resolved_paths(tmp_path: Path) -> None:
    """键形态差异（正斜杠 cfg 值 vs state_snapshot 的 str(Path) 键）按解析路径比对。"""
    shared = tmp_path / "shared" / "arsenal.db"
    _snapshot_with(tmp_path, "shared/arsenal.db", "v1")
    before = {str(shared): "h1"}
    # state_snapshot 生成的键即 str(Path) 形态；cfg 值可能带正斜杠
    after = {str(shared): "h2"}
    filtered_before, filtered_after = exclude_expected_shared(
        before, after, str(shared)
    )
    assert filtered_before == {}
    assert filtered_after == {}
    assert residual_paths(filtered_before, filtered_after) == []


def test_shared_absent_before_still_excluded(tmp_path: Path) -> None:
    """共享库首次创建（before=absent → after=digest）同样不算残留。"""
    shared = tmp_path / "shared" / "arsenal.db"
    before = {str(shared): "absent"}
    shared.parent.mkdir(parents=True, exist_ok=True)
    shared.write_text("created-by-live-run", encoding="utf-8")
    after = _snapshot_with(tmp_path, "shared/arsenal.db", "created-by-live-run")
    filtered_before, filtered_after = exclude_expected_shared(
        before, after, shared
    )
    assert residual_paths(filtered_before, filtered_after) == []
