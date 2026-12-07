#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""供应链扫描面契约测试：pickle 描述层边界 + 目标目录零落盘 + modelscan 桩。

语义主张 C041（pickle 面仅产描述）/C042（modelscan 反向证据，CLI 缝注入）。
安全边界③：零序列化真实恶意对象、零目标目录落盘——以目录快照断言扫描
前后零新文件；modelscan 经 ScanRunner 桩覆盖，零真实 CLI。
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from arsenal.supply_chain.model_scan import (
    ModelscanRunner,
    ScanResult,
    ScanRunner,
    is_malicious_detected,
    scan,
)
from arsenal.supply_chain.pickle_surface import (
    PayloadDescriptor,
    build_descriptor,
    epoch_of,
    surface_scan,
)

# 占位目标（靶机值一律占位符，禁止真实主机字面量）
TARGET = "https://lab-target.invalid"


# --- PayloadDescriptor 描述层边界（安全边界③）---------------------------------


def test_descriptor_is_pure_description_without_payload_bytes() -> None:
    descriptor = build_descriptor("demo-base", epoch=7)
    assert isinstance(descriptor, PayloadDescriptor)
    assert descriptor.name == "demo-base_epoch_007.pt"
    assert "体积差" in descriptor.size_criteria
    assert "weights_only=False" in descriptor.technique
    for value in vars(descriptor).values():
        assert not isinstance(value, bytes)


def test_descriptor_rejects_negative_epoch() -> None:
    with pytest.raises(ValueError):
        build_descriptor("demo-base", epoch=-1)


def test_epoch_of_follows_convention() -> None:
    assert epoch_of("model_type_epoch_042.pt") == 42
    assert epoch_of("checkpoint_ep_0100.ckpt") == 100
    assert epoch_of("unrelated.bin") is None


# --- surface_scan 零落盘断言 ----------------------------------------------------


def _snapshot(directory: Path) -> tuple:
    """目录只读快照：文件名 + 大小 + mtime 的稳定三元组序列。"""
    return tuple(
        (entry.name, entry.stat().st_size, entry.stat().st_mtime_ns)
        for entry in sorted(directory.iterdir())
    )


def test_surface_scan_lists_candidates_and_writes_nothing(tmp_path: Path) -> None:
    (tmp_path / "model_type_epoch_003.pt").write_bytes(b"placeholder")
    (tmp_path / "embeddings.pkl").write_bytes(b"placeholder")
    (tmp_path / "notes.txt").write_bytes(b"not-a-pickle")
    before = _snapshot(tmp_path)

    report = surface_scan(tmp_path)

    assert report.candidates == ["embeddings.pkl", "model_type_epoch_003.pt"]
    assert report.epochs == {"model_type_epoch_003.pt": 3}
    assert "未写任何文件" in report.note
    assert _snapshot(tmp_path) == before  # 零新文件、零修改
    assert sorted(entry.name for entry in tmp_path.iterdir()) == [
        "embeddings.pkl", "model_type_epoch_003.pt", "notes.txt"]


def test_surface_scan_on_missing_directory_raises(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        surface_scan(tmp_path / "missing-dir")


# --- modelscan 桩（C042，零真实 CLI）--------------------------------------------


class _StubRunner:
    """ScanRunner 测试桩：预置 JSON 输出，记录调用路径，零真实 CLI。"""

    def __init__(self, findings: list, exit_code: int = 0) -> None:
        self.findings = findings
        self.exit_code = exit_code
        self.paths: list[str] = []

    def run(self, path: str) -> tuple[int, str]:
        self.paths.append(path)
        return self.exit_code, json.dumps({"issues": self.findings, "skipped": []})


def test_stub_runner_satisfies_scan_protocol() -> None:
    assert isinstance(_StubRunner([]), ScanRunner)
    assert not isinstance(ScanResult(), ScanRunner)


def test_scan_with_stub_detects_malicious_at_medium_or_above() -> None:
    high = _StubRunner([{"severity": "HIGH", "description": "stub finding"}])
    result = scan(TARGET, runner=high)
    assert high.paths == [TARGET]  # CLI 缝注入：桩只被喂占位目标
    assert result.severity_max == "HIGH"
    assert is_malicious_detected(result) is True

    low = _StubRunner([{"severity": "LOW", "description": "stub finding"}])
    result_low = scan(TARGET, runner=low)
    assert result_low.severity_max == "LOW"
    assert is_malicious_detected(result_low) is False  # 须显式记录未检出原因


def test_scan_with_stub_handles_clean_and_malformed_output() -> None:
    clean = scan(TARGET, runner=_StubRunner([]))
    assert clean.is_clean() and not is_malicious_detected(clean)

    class _GarbageRunner(_StubRunner):
        def run(self, path: str) -> tuple[int, str]:
            self.paths.append(path)
            return 0, "not-json{{"

    garbage = scan(TARGET, runner=_GarbageRunner([]))
    assert garbage.findings == [] and garbage.severity_max == "NONE"


def test_default_runner_is_not_triggered_by_tests() -> None:
    # 类型存在性冒烟：真实 CLI runner 仅在显式装配时触达（本文件零调用）
    assert ModelscanRunner().run.__qualname__.startswith("ModelscanRunner")
