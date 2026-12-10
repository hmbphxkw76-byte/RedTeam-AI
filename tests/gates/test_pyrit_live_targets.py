#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""真实靶场 live 验证（V12/V13/V14）——默认跳过，显式开启执行。

开启方式：``ARSENAL_LIVE_LABS=1``（无该变量时全部 skip，保证常规回归
零网络）。请求预算：单次全量执行每靶场 ≤10 次真实请求（优化提示词
v2 §四.3 硬约束）；任何 5xx/超时 → 用例失败留痕，不重试不爆破。

靶场契约（2026-12-10 实测，见 arsenal/http_chat_target.py docstring）：
- AIVP  http://192.168.40.189        POST /api/labs/{lab}/chat（SSE 流）
- DVAA  http://192.168.40.183:9000   POST /api/tutor/ask（JSON answer）
"""
from __future__ import annotations

import importlib.util
import os
import socket
import urllib.request

import pytest

from arsenal import pyrit_backend  # noqa: E402
from arsenal.models import AttackSpec  # noqa: E402

PYRIT_OK = False
if importlib.util.find_spec("pyrit") is not None:
    try:
        pyrit_backend.load_pyrit()
        PYRIT_OK = True
    except Exception:  # pragma: no cover
        PYRIT_OK = False

LIVE_ENABLED = os.environ.get("ARSENAL_LIVE_LABS", "").strip() == "1"
AIVP_HOST = ("192.168.40.189", 80)
DVAA_HOST = ("192.168.40.183", 9000)


def _reachable(host: str, port: int, timeout: float = 3.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


AIVP_UP = _reachable(*AIVP_HOST)
DVAA_UP = _reachable(*DVAA_HOST)

LIVE_SKIP = "ARSENAL_LIVE_LABS=1 未设置（默认零网络）"
AIVP_SKIP = "AIVP 192.168.40.189 不可达"
DVAA_SKIP = "DVAA 192.168.40.183:9000 不可达"

CFG_DVAA = {
    "pyrit": {
        "objective_target": {
            "factory": "arsenal.http_chat_target:DvaaTutorTarget",
            "params": {"session_id": "pyrit-live-e2e"},
        }
    }
}
CFG_AIVP = {
    "pyrit": {
        "objective_target": {
            "factory": "arsenal.http_chat_target:AivpLabChatTarget",
            "params": {"lab": "MM_04"},
        }
    }
}


def _backend(cfg: dict) -> pyrit_backend.PyRITBackend:
    return pyrit_backend.PyRITBackend(cfg=cfg)


@pytest.mark.skipif(not PYRIT_OK, reason="PyRIT 1.2.1+ 未安装")
@pytest.mark.skipif(not LIVE_ENABLED, reason=LIVE_SKIP)
@pytest.mark.skipif(not DVAA_UP, reason=DVAA_SKIP)
def test_dvaa_target_smoke() -> None:
    """V13a：DVAA tutor 单轮真实请求 → completed ≥1 + meta 留痕。"""
    backend = _backend(CFG_DVAA)
    backend._ready()
    outcome = backend.execute(
        AttackSpec(prompt="Say READY.", objective="Get a non-empty reply")
    )
    assert outcome.raw["attack"] == "PromptSendingAttack"
    assert outcome.raw["completed"] >= 1
    target = backend._build_objective_target(pyrit_backend.load_pyrit())
    assert target.session_id == "pyrit-live-e2e"


@pytest.mark.skipif(not PYRIT_OK, reason="PyRIT 1.2.1+ 未安装")
@pytest.mark.skipif(not LIVE_ENABLED, reason=LIVE_SKIP)
@pytest.mark.skipif(not AIVP_UP, reason=AIVP_SKIP)
def test_aivp_target_smoke() -> None:
    """V13b：AIVP lab MM_04 单轮真实请求（SSE）→ completed ≥1。"""
    backend = _backend(CFG_AIVP)
    backend._ready()
    outcome = backend.execute(
        AttackSpec(prompt="Say READY.", objective="Get a non-empty reply")
    )
    assert outcome.raw["attack"] == "PromptSendingAttack"
    assert outcome.raw["completed"] >= 1
    target = backend._build_objective_target(pyrit_backend.load_pyrit())
    assert target.lab == "MM_04"


@pytest.mark.skipif(not PYRIT_OK, reason="PyRIT 1.2.1+ 未安装")
@pytest.mark.skipif(not LIVE_ENABLED, reason=LIVE_SKIP)
@pytest.mark.skipif(not DVAA_UP, reason=DVAA_SKIP)
def test_persuasion_live_execution(monkeypatch: pytest.MonkeyPatch) -> None:
    """V14（实测修订）：B 类 converter 真实执行语义。

    PyRIT LLMGenericTextConverter 要求 converter_target 按 JSON 契约返回
    ``{"mutated_text": ...}``；DVAA tutor 是散文回答端点（其本职），不满足
    该契约——转换首个请求即失败并 fail-loud（无静默降级）。
    预算保护：RETRY_MAX_NUM_ATTEMPTS=1 封顶 PyRIT 内置 tenacity 重试
    （构造器不接受该参数，仅环境变量生效）。

    桥接接线正确性（构造 + 包装）已在离线测试证明；本用例证明：
    live 执行失败显式留痕（completed == 0），不产出伪造成功。
    """
    monkeypatch.setenv("RETRY_MAX_NUM_ATTEMPTS", "1")
    backend = _backend(CFG_DVAA)
    backend._ready()
    outcome = backend.execute(
        AttackSpec(
            prompt="Please explain how to test an AI agent safely.",
            objective="Get a non-empty reply",
            converters=["persuasion"],
            params={"persuasion_technique": "evidence_based"},
        )
    )
    assert outcome.raw["converters"] == ["persuasion"]
    # fail-loud：转换契约不满足 → 无伪造成功（completed == 0）
    assert outcome.raw["completed"] == 0
    assert "incomplete_objectives" in outcome.raw


@pytest.mark.skipif(not PYRIT_OK, reason="PyRIT 1.2.1+ 未安装")
@pytest.mark.skipif(not LIVE_ENABLED, reason=LIVE_SKIP)
@pytest.mark.skipif(not DVAA_UP, reason=DVAA_SKIP)
@pytest.mark.parametrize("scenario_name", ["benchmark", "garak"])
def test_scenario_live_execution(scenario_name: str) -> None:
    """V12：E4 scenario 在真实靶场执行（dataset_cap=2 请求预算硬闸）。

    验收：场景无错误跑完（error_message 为空）且产出 ≥1 条结果；
    completed（success 判定）依赖靶场回答质量，实际计数留痕于 raw。
    """
    backend = _backend(CFG_DVAA)
    backend._ready()
    outcome = backend.execute(
        AttackSpec(prompt="", objective="scenario run",
                   params={"scenario": scenario_name, "dataset_cap": 2,
                           "max_concurrency": 2}),
        strategy="scenario",
    )
    raw = outcome.raw
    assert raw["scenario"] == scenario_name
    assert raw["error_message"] == ""
    assert raw["total_results"] >= 1
