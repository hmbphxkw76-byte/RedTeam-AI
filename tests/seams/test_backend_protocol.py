#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""后端协议接缝测试（v2 §M3.5 验收断言；v2-5 关联）。

覆盖三条机械断言：
1. 未注册引擎被拒（``make_backend`` fail-loud，不静默降级）；
2. stub 引擎（fake）满足 ``Backend`` 协议并可离线执行（零网络）；
3. 架构扫描零新增违规——基线恰为 R-05 两项真阳性
   （pyrit_backend.py 死代码 shim / supply_chain/runner.py 域默认注入），
   扫描结果超出基线即红（fail-loud，不允许静默放过新增违规）。

全部零网络、确定性；不依赖 PyRIT 安装（pyrit 缺失走 skip 分支不适用本文件）。
"""
from __future__ import annotations

from pathlib import Path

import pytest

from arsenal.governance.architecture_scanner import scan_architecture
from arsenal.backends import MODES, Backend, FakeBackend, build_attack_spec, make_backend

ROOT = Path(__file__).resolve().parents[2]

# R-05 基线（2026-12-10 阶段 3 登记，2026-12-11 E1/E2 批次复核未变；
# 2026-12-14 根目录拆分迁移：pyrit_backend.py 迁入 backends/，路径同步行号不变）：
# 两项真阳性，待裁决；新增任何一条即视为架构扫描回归。
BASELINE_VIOLATIONS = {
    ("arsenal/backends/pyrit_backend.py", 1022),
    ("arsenal/supply_chain/runner.py", 49),
}


class TestBackendRegistration:
    """断言 1：未注册引擎必须被拒（fail-loud）。"""

    def test_未注册引擎被拒(self) -> None:
        with pytest.raises(ValueError) as excinfo:
            make_backend("definitely-not-a-backend")
        message = str(excinfo.value)
        assert "unknown backend mode" in message
        # 拒绝信息须枚举合法模式，便于操作者纠正
        for mode in MODES:
            assert mode in message

    def test_合法模式集合稳定(self) -> None:
        # v2-9：执行形态限定为 http_probe / live_run；后端模式四态固定
        assert MODES == ("auto", "pyrit", "fake", "live")

    def test_未注册模式不产生后端实例(self) -> None:
        with pytest.raises(ValueError):
            make_backend("")
        with pytest.raises(ValueError):
            make_backend("FAKE ")  # 尾随空格不做宽容归一


class TestStubEngine:
    """断言 2：stub 引擎（fake）满足协议且离线可执行。"""

    def test_fake_满足_backend_协议(self) -> None:
        backend = make_backend("fake")
        assert isinstance(backend, Backend)
        assert backend.name == "fake"
        assert isinstance(backend.degraded, bool)
        assert isinstance(backend.reason, str)

    def test_fake_离线执行返回可追溯结果(self) -> None:
        backend = make_backend("fake")
        spec = build_attack_spec(prompt="offline probe", markers=["CANARY_2026"])
        outcome = backend.execute(spec)
        assert outcome is not None
        summary = backend.summary()
        assert isinstance(summary, dict)
        assert summary.get("backend") == "fake"
        # 失败/成功都必须留 backend 标识（consistency 检查 3 前置）
        raw = dict(getattr(outcome, "raw", {}) or {})
        assert raw.get("backend") == "fake"


class TestArchitectureScanBaseline:
    """断言 3：架构扫描零新增违规（report-only，基线外即红）。"""

    def test_扫描结果与_r05_基线一致(self) -> None:
        report = scan_architecture(ROOT)
        actual = {
            (str(item.get("file")), int(item.get("line")))
            for item in report.get("violations", [])
        }
        assert actual == BASELINE_VIOLATIONS, (
            "架构扫描偏离 R-05 基线（新增违规须先裁决并更新基线，禁止静默放过）: "
            f"actual={sorted(actual)}"
        )

    def test_违规计数与种类稳定(self) -> None:
        report = scan_architecture(ROOT)
        assert report.get("violation_count") == 2
        kinds = report.get("violations_by_kind") or {}
        assert kinds.get("instantiation") == 2
