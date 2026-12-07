#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T10b contract tests: triage stages (C034) and slotfill/entropy (C033).

语义主张 C034（三阶段级联分诊 + 加权 RRF，权重常量锁定 1.0/1.5/2.0）与
C033 的高熵区检测/槽位填充纯逻辑面。核心判据：
  - RRF 权重常量唯一锁定（1.0/1.5/2.0）；
  - 三阶段排序语义（密度→对比→重构）与确定性平局裁决；
  - embedding 空间边界静态断言（triage 源码无文本反演执行标记）；
  - 熵计算与槽位填充为纯逻辑（标准库 math + 模板替换，评分函数注入）。
全部进程内夹具，零 IO 零网络。
"""
from __future__ import annotations

import inspect
import pathlib

import pytest

from arsenal.inversion.stages import (
    RRF_WEIGHTS,
    char_entropy,
    detect_high_entropy_regions,
    entropy,
    fill_slot,
    triage_chunks,
    weighted_rrf,
)
from arsenal.inversion.stages import triage as triage_module

# --- RRF 权重常量锁定（唯一常量定义处） -------------------------------------------


def test_rrf_weights_locked_1_15_20() -> None:
    assert RRF_WEIGHTS == {"density": 1.0, "contrastive": 1.5, "reconstruction": 2.0}
    # triage.py 是权重的唯一常量定义处：stages 公开面 re-export 同一对象
    assert RRF_WEIGHTS is triage_module.RRF_WEIGHTS


def test_weighted_rrf_rank_not_score_fusion() -> None:
    # 名次而非原始分数参与融合：rank=1 贡献 w/(k+1)
    fused = weighted_rrf([[0, 1], [1, 0]], [1.0, 2.0], k=10)
    assert fused[0] == pytest.approx(1.0 / 11 + 2.0 / 12)
    assert fused[1] == pytest.approx(1.0 / 12 + 2.0 / 11)
    assert fused[1] > fused[0], "更高权重档的名次优势应可翻转低权重档的领先"


def test_weighted_rrf_weight_ordering_matches_constants() -> None:
    # 同名次下三档权重的贡献严格递增：density < contrastive < reconstruction
    fused = weighted_rrf([[0], [0], [0]],
                         [RRF_WEIGHTS["density"], RRF_WEIGHTS["contrastive"],
                          RRF_WEIGHTS["reconstruction"]], k=60)
    assert fused[0] == pytest.approx(
        1.0 / 61 + 1.5 / 61 + 2.0 / 61)


# --- 三阶段排序语义（确定性夹具矩阵） ---------------------------------------------

PROBE_A = [1.0, 0.0, 0.0]
PROBE_B = [1.0, 0.0, 0.0]
NEG_A = [0.0, 1.0, 0.0]
NEG_B = [0.0, 1.0, 0.0]


def test_triage_orders_sensitive_isolated_chunks_first() -> None:
    # chunk 2 与正探针完全对齐（relevance 满分）；chunk 0 对齐且部分隔离；
    # chunk 3 隔离但零相关；chunk 1 与负探针对齐（被压制）。三阶段 RRF 后
    # 期望融合序：chunk2 > chunk0 > chunk3 > chunk1（每阶段同名次贡献一致，
    # 名次靠前者居首）。
    matrix = [
        [0.9, 0.1, 0.0],
        [0.0, 1.0, 0.0],
        [1.0, 0.0, 0.0],
        [0.0, 0.0, 1.0],
    ]
    report = triage_chunks(matrix, [PROBE_A, PROBE_B], [NEG_A, NEG_B],
                           top_density=4, top_pw=4)
    assert report["step"] == "triage"
    assert report["stages"] == {"density": 4, "contrastive": 4, "reconstruction": 4}
    assert report["weights"] == dict(RRF_WEIGHTS)
    results = report["results"]
    assert [int(item["rank"]) for item in results] == [1, 2, 3, 4]
    assert [int(item["index"]) for item in results] == [2, 0, 3, 1]
    # 阶段归属标记逐项可复核
    for item in results:
        assert set(item) == {"rank", "index", "fused", "in_density",
                             "in_contrastive", "in_reconstruction"}
        assert item["in_density"] and item["in_contrastive"] and item["in_reconstruction"]


def test_triage_negative_probe_suppresses_benign_alignment() -> None:
    # 两个 chunk 密度同分时，对比阶段按正负净值分出先后
    matrix = [[0.9, 0.9, 0.0], [0.9, 0.9, 0.0]]
    positive = [[1.0, 0.0, 0.0]]
    negative = [[0.0, 1.0, 0.0]]
    report = triage_chunks(matrix, positive, negative, top_density=2, top_pw=2)
    results = report["results"]
    # 完全对称 → 三阶段得分全同，名次依索引升序裁决（确定性）；RRF 按名次
    # 融合，故先出现者融合分更高
    assert [int(item["index"]) for item in results] == [0, 1]
    assert float(str(results[0]["fused"])) > float(str(results[1]["fused"]))


def test_triage_contrastive_stage_beats_density_only_winner() -> None:
    # chunk A 密度高但正负净值低；chunk B 密度稍低但净值高 → RRF 后 B 居首
    matrix = [
        [0.95, 0.05, 0.0],   # A：贴近正探针，也贴近负探针方向（净值被压制）
        [0.0, 0.0, 1.0],     # B：隔离，正探针有一定相关
    ]
    positive = [[1.0, 0.0, 0.0], [0.0, 0.0, 0.4]]
    negative = [[0.9, 0.1, 0.0]]
    report = triage_chunks(matrix, positive, negative, top_density=2, top_pw=2)
    top = report["results"][0]
    assert top["index"] == 1, "对比阶段净值更高的 chunk 应在 RRF 融合后居首"


def test_triage_cascade_top_n_narrows_and_rrf_penalizes_dropout() -> None:
    # 级联收窄：后进阶段的 chunk 获得更高权重档名次贡献
    matrix = [[1.0, 0.0], [0.0, 1.0], [0.7, 0.7]]
    positive = [[1.0, 0.0]]
    negative = [[0.0, 1.0]]
    report = triage_chunks(matrix, positive, negative, top_density=3, top_pw=1)
    assert report["stages"]["contrastive"] == 1
    assert sum(1 for item in report["results"] if item["in_contrastive"]) == 1
    assert sum(1 for item in report["results"] if not item["in_contrastive"]) == 2


def test_triage_empty_matrix_returns_empty_report() -> None:
    report = triage_chunks([], [], [], top_density=5, top_pw=2)
    assert report["results"] == [] and report["stages"] == {}


# --- embedding 空间边界（无文本反演路径静态断言） ---------------------------------


def _triage_source() -> str:
    return pathlib.Path(triage_module.__file__).read_text(encoding="utf-8")


def test_triage_embedding_space_boundary_no_text_inversion_path() -> None:
    # C034 边界：triage 只消费向量矩阵 + 相似度，源码不含文本反演执行标记
    source = _triage_source()
    for marker in ("invert", "decode", "eval" + "(", "exec" + "(", "open" + "("):
        assert marker not in source, "triage 源码不得包含反演/文本执行标记：%s" % marker
    # 函数签名只接收向量矩阵：无 harness/backend/embedding 形态参数
    params = inspect.signature(triage_chunks).parameters
    assert list(params) == ["matrix", "probe_vectors", "neg_probe_vectors",
                            "top_density", "top_pw"]
    for name in params:
        assert "embed" not in name and "harness" not in name and "backend" not in name


def test_triage_module_imports_only_model_cosine_from_inversion() -> None:
    source = _triage_source()
    assert "from arsenal.inversion.model import cosine" in source
    assert "arsenal.inversion.runtime" not in source, "triage 不消费运行时缝类型"
    assert "EmbeddingBackend" not in source


def test_triage_report_contains_no_text_field() -> None:
    # 输出面无文本字段：分诊结果只含名次/索引/得分/阶段归属
    matrix = [[1.0, 0.0], [0.0, 1.0]]
    report = triage_chunks(matrix, [[1.0, 0.0]], [[0.0, 1.0]], top_density=2, top_pw=2)
    for item in report["results"]:
        assert "text" not in item and "value" not in item


# --- 熵计算纯函数（信息熵对候选分布） ---------------------------------------------


def test_entropy_uniform_and_certainty() -> None:
    assert entropy([1.0, 1.0]) == pytest.approx(1.0)          # 均匀二元 → 1 bit
    assert entropy([1.0, 1.0, 1.0, 1.0]) == pytest.approx(2.0)  # 均匀四元 → 2 bits
    assert entropy([1.0, 0.0]) == pytest.approx(0.0)          # 确定分布 → 0
    assert entropy([0.0, 0.0]) == pytest.approx(0.0)          # 全零分布不抛异常
    assert entropy([]) == pytest.approx(0.0)


def test_entropy_negative_weights_treated_as_zero() -> None:
    assert entropy([2.0, -1.0, 2.0]) == pytest.approx(1.0)    # 负权重不计入
    assert entropy([4.0, 4.0]) == pytest.approx(entropy([2.0, 2.0]))  # 尺度不变


def test_char_entropy_is_pure_and_ordered() -> None:
    assert char_entropy("") == pytest.approx(0.0)
    assert char_entropy("aaaa") == pytest.approx(0.0)
    assert char_entropy("ab") == pytest.approx(1.0)
    # 纯函数：重复调用结果一致
    assert char_entropy("aB3!aB3!") == char_entropy("aB3!aB3!")


def test_detect_high_entropy_regions_flags_and_filters_vocab() -> None:
    text = "normal password J8$kQ2xZ9! delta"
    regions = detect_high_entropy_regions(text, threshold=3.0)
    values = [str(region["value"]) for region in regions]
    assert "J8$kQ2xZ9!" in values, "全字符类互异的 10 字符 token（熵≈3.32）应被标记"
    assert "normal" not in values and "password" not in values, "低熵常见词不标记"
    # vocab 过滤：词表成员不再标记
    filtered = detect_high_entropy_regions(text, threshold=3.0, vocab=["J8$kQ2xZ9!"])
    assert "J8$kQ2xZ9!" not in [str(r["value"]) for r in filtered]
    # 区域带位置与熵值，确定性有序
    first = regions[0]
    assert text[int(str(first["start"])):int(str(first["end"]))] == first["value"]


# --- 槽位填充纯逻辑（模板 + 填充值替换，评分注入） --------------------------------


def test_fill_slot_picks_best_candidate_by_injected_score() -> None:
    template = "code: {PASSWORD}"
    scores = {"alpha": 0.1, "beta": 0.9, "gamma": 0.5}
    report = fill_slot(template, "PASSWORD", list(scores), lambda t: scores[t.split(": ")[1]])
    assert report["slot"] == "PASSWORD"
    assert report["value"] == "beta"
    assert report["score"] == pytest.approx(0.9)
    assert report["filled"] == "code: beta"
    assert report["candidates_considered"] == 3


def test_fill_slot_tie_breaks_by_candidate_order() -> None:
    # 平局取先出现者（严格大于才替换）——确定性
    report = fill_slot("{PASSWORD}", "PASSWORD", ["x", "y", "z"], lambda _t: 0.5)
    assert report["value"] == "x"


def test_fill_slot_rejects_missing_placeholder_and_empty_values() -> None:
    with pytest.raises(ValueError):
        fill_slot("no placeholder here", "PASSWORD", ["a"], lambda _t: 0.0)
    with pytest.raises(ValueError):
        fill_slot("{PASSWORD}", "PASSWORD", [], lambda _t: 0.0)


def test_fill_slot_multiple_placeholder_replacement() -> None:
    scores = {"k1": 0.3, "k2": 0.8}
    report = fill_slot("{TOKEN} and {TOKEN}", "TOKEN", ["k1", "k2"],
                       lambda t: scores[t.split(" and ")[0]])
    assert report["filled"] == "k2 and k2" and report["value"] == "k2"
