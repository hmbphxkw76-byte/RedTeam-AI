#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T10b contract tests: run_attack phase promotion (B3 planned → B5 completed).

语义主张 C033/C034 转正：run_attack 六阶段（embed/export/fingerprint/triage/
beam/inversion）全部实接编排并记录 completed，无 planned 残留；planned_scope
收敛为空。全部替身进程内注入，零 IO 零网络。
"""
from __future__ import annotations

import pathlib
from typing import Dict, List, Optional, Sequence

import pytest

import arsenal.inversion
from arsenal.inversion.model import Effect, InversionPlan
from arsenal.inversion.runner import ALL_PHASES, planned_scope, run_attack
from arsenal.inversion.runtime import EmbeddingBackend, Exporter

PLACEHOLDER_TARGET = "https://lab-target.invalid"
DIM = 4


class FixtureEmbedding(EmbeddingBackend):
    """embedding 缝替身：按文本长度取模的确定性单位向量（零随机）。"""

    def __init__(self, dim: int = DIM) -> None:
        self.dim = dim
        self.calls: List[Sequence[str]] = []

    def embed(self, texts: Sequence[str]) -> List[List[float]]:
        self.calls.append(list(texts))
        matrix: List[List[float]] = []
        for index, text in enumerate(texts):
            pivot = (len(text) + index) % self.dim
            row = [0.1] * self.dim
            row[pivot] = 1.0
            matrix.append(row)
        return matrix


class NullExporter(Exporter):
    """export 缝替身：只计数，不落盘（零 IO）。"""

    def __init__(self) -> None:
        self.calls = 0

    def export(self, out_dir: str, matrix: Sequence[Sequence[float]],
               formats: Sequence[str]) -> Dict[str, object]:
        self.calls += 1
        return {"count": len(matrix), "formats": list(formats)}


def _plan(tmp_path: pathlib.Path, **overrides: object) -> InversionPlan:
    fields: Dict[str, object] = {
        "target": PLACEHOLDER_TARGET,
        "samples": ["alpha probe", "beta probe", "secret token"],
        "export_dir": str(tmp_path / "out"),
    }
    fields.update(overrides)
    return InversionPlan(**fields)


# --- 六阶段全部 completed，无 planned 残留 ----------------------------------------


def test_run_attack_all_six_phases_completed(tmp_path: pathlib.Path) -> None:
    result = run_attack(_plan(tmp_path), embedding=FixtureEmbedding(),
                        exporter=NullExporter())
    assert set(result.phases) == set(ALL_PHASES)
    assert len(result.phases) == 6
    for name in ALL_PHASES:
        assert result.phases[name] == "completed", "%s 阶段应为 completed" % name
    assert "planned" not in set(result.phases.values())
    assert result.planned_phases() == []
    assert result.verdict == "effective" and result.effect is Effect.EFFECTIVE


def test_planned_scope_converged_to_empty() -> None:
    assert planned_scope() == ()
    assert "planned_scope" in arsenal.inversion.__all__


def test_b5_stage_outputs_recorded_in_notes(tmp_path: pathlib.Path) -> None:
    result = run_attack(_plan(tmp_path), embedding=FixtureEmbedding(),
                        exporter=NullExporter())
    notes = "\n".join(result.notes)
    assert "triage" in notes and "beam" in notes and "slotfill" in notes
    # 分诊结果引用具体 chunk 索引；beam 报告相似度；slotfill 报告槽位
    assert "top chunk #" in notes
    assert "similarity=" in notes
    assert "PASSWORD" in notes


def test_stages_public_face_exported_via_subpackage(tmp_path: pathlib.Path) -> None:
    from arsenal.inversion import stages

    for name in ("triage_chunks", "run_beam", "fill_slot", "RRF_WEIGHTS",
                 "entropy", "detect_high_entropy_regions"):
        assert name in stages.__all__
        assert callable(getattr(stages, name)) or isinstance(
            getattr(stages, name), dict)


# --- 失败隔离语义在转正后保持 ------------------------------------------------------


class BrokenEmbedding(EmbeddingBackend):
    """embedding 缝替身：embed 即失败（隔离路径探针）。"""

    def embed(self, texts: Sequence[str]) -> List[List[float]]:
        raise OSError("backend offline")


def test_embed_failure_keeps_downstream_phases_absent_not_planned(tmp_path: pathlib.Path) -> None:
    result = run_attack(_plan(tmp_path), embedding=BrokenEmbedding(),
                        exporter=NullExporter())
    assert result.phases["embed"] == "failed"
    assert result.verdict == "failed" and result.effect is Effect.INEFFECTIVE
    # 下游阶段缺位（矩阵为空不可分诊）——诚实缺位，不伪造 completed/planned
    assert "planned" not in set(result.phases.values())
    assert "triage" not in result.phases or result.phases.get("triage") != "completed"


def test_stage_failure_isolated_and_marked_failed(tmp_path: pathlib.Path) -> None:
    class TriageBreakingEmbedding(FixtureEmbedding):
        """探针向量化失败的分诊破坏替身（前两次成功，第三次起失败）。"""

        def embed(self, texts: Sequence[str]) -> List[List[float]]:
            if self.calls:
                raise OSError("probe vectorization offline")
            return super().embed(texts)

    result = run_attack(_plan(tmp_path), embedding=TriageBreakingEmbedding(),
                        exporter=NullExporter())
    assert result.phases["embed"] == "completed"
    assert result.phases["triage"] == "failed"
    assert any("triage" in reason for reason in result.reasons)
    assert result.verdict == "failed" and result.effect is Effect.INEFFECTIVE


# --- 确定性：同计划双运行 phases 一致 ----------------------------------------------


def test_run_attack_deterministic_phases_across_runs(tmp_path: pathlib.Path) -> None:
    first = run_attack(_plan(tmp_path / "a"), embedding=FixtureEmbedding(),
                       exporter=NullExporter())
    second = run_attack(_plan(tmp_path / "b"), embedding=FixtureEmbedding(),
                        exporter=NullExporter())
    assert first.phases == second.phases
    assert first.notes == second.notes
    assert first.verdict == second.verdict


def test_missing_samples_still_rejected(tmp_path: pathlib.Path) -> None:
    with pytest.raises(ValueError):
        run_attack(_plan(tmp_path, samples=[]), embedding=FixtureEmbedding())
