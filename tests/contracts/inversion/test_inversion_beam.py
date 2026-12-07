#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T10b contract tests: deterministic beam search fixture chain (C033).

语义主张 C033（beam search 确定性近似链路）。核心判据（"双锁定"之二）：
  - 确定性：同输入重复运行结果逐字节一致（json 序列化对比）；
  - beam_width 最优保留：beam 内按余弦评分只留最优 beam_width 条；
  - Proposer 缝注入：候选提议器为注入缝，测试注入替身即可离线跑通；
  - 诚实边界：模块 docstring 声明"不宣称与论文等价"（与测试断言双锁定）；
  - 零随机：源码静态断言不导入 random、不做抽样。
全部进程内夹具，零 IO 零网络。
"""
from __future__ import annotations

import json
import pathlib
from typing import List, Sequence

import pytest

from arsenal.inversion.stages import DeterministicProposer, Proposer, run_beam
from arsenal.inversion.stages import beamsearch as beam_module

VOCAB = ("alpha", "beta", "secret")
DIM = 4


class ScriptedEmbedder:
    """确定性评分夹具：文本中包含的目标词越多，向量与目标越接近。"""

    def __init__(self, target_words: Sequence[str], dim: int = DIM) -> None:
        self._targets = tuple(target_words)
        self._dim = dim
        self.calls: List[str] = []

    def __call__(self, text: str) -> List[float]:
        self.calls.append(text)
        hits = sum(1 for word in self._targets if word in text.split())
        row = [0.1] * self._dim
        row[0] = 0.1 + 0.2 * hits
        return row


TARGET = [0.9, 0.1, 0.1, 0.1]


def _run(**overrides: object) -> dict:
    embedder = ScriptedEmbedder(["secret", "beta"])
    report = run_beam(TARGET, DeterministicProposer(VOCAB), embedder,
                      **overrides)  # type: ignore[arg-type]
    return report


# --- 确定性：同输入双运行逐字节一致 ------------------------------------------------


def test_same_input_runs_byte_identical() -> None:
    first = _run(beam_width=3, steps=4)
    second = _run(beam_width=3, steps=4)
    first_bytes = json.dumps(first, sort_keys=True, ensure_ascii=False).encode("utf-8")
    second_bytes = json.dumps(second, sort_keys=True, ensure_ascii=False).encode("utf-8")
    assert first_bytes == second_bytes, "同输入双运行必须逐字节一致"
    assert first["text"] == second["text"]
    assert first["beams"] == second["beams"]


def test_no_random_source_static_assertion() -> None:
    source = pathlib.Path(beam_module.__file__).read_text(encoding="utf-8")
    for marker in ("import random", "random.", "shuffle", "sample(", "choice("):
        assert marker not in source, "beam 链路不得包含随机源：%s" % marker


# --- beam_width 最优保留 -----------------------------------------------------------


def test_beam_width_bounds_retained_beams() -> None:
    for width in (1, 2, 3):
        report = _run(beam_width=width, steps=3)
        assert len(report["beams"]) <= width
        assert report["beam_width"] == width


def test_beam_width_one_is_greedy_best_path() -> None:
    report = _run(beam_width=1, steps=2)
    # 每步只留最优（平局按候选文本字典序）：第一步 beta/secret 同分取 beta，
    # 第二步 "beta secret" 同时命中两个目标词，为唯一最优延续
    assert report["tokens"] == ["beta", "secret"]
    assert report["text"] == "beta secret"


def test_best_beam_is_max_similarity_among_retained() -> None:
    from arsenal.inversion.model import cosine

    embedder = ScriptedEmbedder(["secret", "beta"])
    report = run_beam(TARGET, DeterministicProposer(VOCAB), embedder,
                      beam_width=3, steps=2)
    sims = [cosine(embedder(text), TARGET) for text in report["beams"]]
    assert report["beams"], "beam_width>0 时必须保留至少一条 beam"
    assert float(report["similarity"]) == pytest.approx(max(sims), abs=1e-6)
    assert report["text"] == report["beams"][0], "最优 beam 必须排在保留列表首位"


def test_more_width_never_worse_best_similarity() -> None:
    narrow = float(_run(beam_width=1, steps=3)["similarity"])
    wide = float(_run(beam_width=3, steps=3)["similarity"])
    assert wide >= narrow, "更大 beam_width 的最优相似度不得低于更窄者"


# --- Proposer 缝注入 ---------------------------------------------------------------


class RecordingProposer:
    """记录前缀并返回固定候选的提议器替身（缝注入探针）。"""

    def __init__(self, candidates: Sequence[str]) -> None:
        self._candidates = tuple(candidates)
        self.prefixes: List[List[str]] = []

    def propose(self, prefix: Sequence[str]) -> Sequence[str]:
        self.prefixes.append(list(prefix))
        return list(self._candidates)


def test_proposer_seam_receives_prefix_states() -> None:
    proposer = RecordingProposer(["x", "y"])
    embedder = ScriptedEmbedder(["x"])
    run_beam(TARGET, proposer, embedder, beam_width=2, steps=3)
    assert len(proposer.prefixes) >= 3, "每步每 beam 均向提议器请求候选"
    assert all(len(prefix) >= 0 for prefix in proposer.prefixes)


def test_proposer_seam_changes_search_space() -> None:
    # 注入不同提议器（候选集收窄）→ 结果随缝而变（缝确实生效）
    full = run_beam(TARGET, DeterministicProposer(VOCAB),
                    ScriptedEmbedder(["secret"]), beam_width=2, steps=2)
    narrowed = run_beam(TARGET, DeterministicProposer(("alpha",)),
                        ScriptedEmbedder(["secret"]), beam_width=2, steps=2)
    assert narrowed["text"] == "alpha alpha"
    assert full["text"] != narrowed["text"]


def test_empty_proposal_terminates_gracefully() -> None:
    report = run_beam(TARGET, DeterministicProposer(()),
                      ScriptedEmbedder(["secret"]), beam_width=2, steps=3)
    assert report["text"] == "" and report["steps_taken"] == 0
    assert report["similarity"] == 0.0


def test_invalid_beam_width_and_steps_rejected() -> None:
    with pytest.raises(ValueError):
        run_beam(TARGET, DeterministicProposer(VOCAB), ScriptedEmbedder(["secret"]),
                 beam_width=0)
    with pytest.raises(ValueError):
        run_beam(TARGET, DeterministicProposer(VOCAB), ScriptedEmbedder(["secret"]),
                 steps=0)


# --- 诚实边界（docstring 声明 + 测试断言双锁定） ------------------------------------


def test_honest_boundary_docstring_declares_not_equivalent() -> None:
    module_doc = (beam_module.__doc__ or "")
    function_doc = (beam_module.run_beam.__doc__ or "")
    assert "不宣称" in module_doc and "等价" in module_doc, \
        "模块 docstring 必须声明不宣称与论文方法等价"
    assert "近似链路" in module_doc
    assert "确定性" in function_doc, "run_beam docstring 须声明确定性语义"
    # 双锁定：DeterministicProposer docstring 明示夹具语义
    assert "夹具" in (beam_module.DeterministicProposer.__doc__ or "")


def test_proposer_is_protocol_seam_not_concrete_dependency() -> None:
    # Proposer 为 Protocol（结构性缝），DeterministicProposer 只是其一实现
    assert hasattr(beam_module.Proposer, "propose")
    assert isinstance(DeterministicProposer(VOCAB), Proposer)
