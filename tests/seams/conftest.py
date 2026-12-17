"""seams 目录测试隔离：per-test evidence_dir / memory_path 重定向。

背景（2026-12-16 必解闭环）：CLI run 流程对 known_state_paths（evidence_dir +
memory_path）做全仓状态快照差分（cli.py:679-685），不区分写入来源。套件内
test_wave3_location（Engagement 锚定约定验证，无 --output）写入全局
evidence/runs/**，污染其他用例的快照差分，触发 consistency FAIL → exit 3
（顺序依赖 flaky：隔离复跑 PASS、全套偶发 FAIL）。本 fixture 将其余 seams
用例的状态路径经 RT_EVIDENCE_DIR / RT_PYRIT_MEMORY_PATH（config/default.yaml
env 展开）指向 tmp_path 私有目录，使快照只覆盖本用例私有状态，切断污染链。

豁免：test_wave3_location 验证全局/锚定落盘约定（F-20），保留默认行为。
"""
from __future__ import annotations

from pathlib import Path

import pytest

_WAVE3_MODULE = "test_wave3_location"


@pytest.fixture(autouse=True)
def _redirect_evidence_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> None:
    """每用例把状态路径指向 tmp_path 私有目录；wave3 豁免。"""
    if request.module.__name__ == _WAVE3_MODULE:
        yield
        return
    evidence = tmp_path / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    pyrit_memory = tmp_path / "pyrit_memory"
    pyrit_memory.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("RT_EVIDENCE_DIR", str(evidence))
    monkeypatch.setenv("RT_PYRIT_MEMORY_PATH", str(pyrit_memory / "arsenal.db"))
    yield
