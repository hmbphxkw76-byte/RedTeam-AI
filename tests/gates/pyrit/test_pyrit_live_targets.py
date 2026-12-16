#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""真实靶场 live 验证（V12/V13/V14）——默认跳过，显式开启执行。

开启方式：``ARSENAL_LIVE_LABS=1``（无该变量时全部 skip，保证常规回归
零网络）。请求预算（2026-12-10 用户授权）：**每靶场每会话 ≤30**；
用例各自限单技术 + dataset_cap 控制规模；任何 5xx/超时 → 留痕，不重试
不爆破（persuasion 用例以 RETRY_MAX_NUM_ATTEMPTS=1 封顶 PyRIT 重试）。

配置化重构 S3/S4：真实地址零字面量——live 开启时经目标清单解析
（env ``ARSENAL_LIVE_AIVP_ID`` / ``ARSENAL_LIVE_DVAA_ID`` 指向本地
``config/targets/*.local.yaml`` 清单 id；清单是唯一目标信息载体）。
"""
from __future__ import annotations

import importlib.util
import os
import re
import socket
from urllib.parse import urlsplit

import pytest

from arsenal.backends import pyrit_backend  # noqa: E402
from arsenal.core.models import AttackSpec  # noqa: E402

PYRIT_OK = False
if importlib.util.find_spec("pyrit") is not None:
    try:
        pyrit_backend.load_pyrit()
        PYRIT_OK = True
    except Exception:  # pragma: no cover
        PYRIT_OK = False

LIVE_ENABLED = os.environ.get("ARSENAL_LIVE_LABS", "").strip() == "1"


def _manifest_id(env_name: str) -> str:
    """live 开启时清单 id 必填（fail-loud，禁止回退字面地址）。"""
    value = os.environ.get(env_name, "").strip()
    if not value:
        raise RuntimeError(
            f"{env_name} 必须指向本地清单 id（config/targets/*.local.yaml）"
            f"——真实目标地址禁止写入测试"
        )
    return value


def _manifest_host_port(manifest_id: str) -> tuple[str, int]:
    """清单 base_url → (host, port)：可达性探测与预算口径均清单驱动。"""
    from arsenal.targets import get_target

    split = urlsplit(get_target(manifest_id).base_url or "")
    port = split.port or (443 if split.scheme == "https" else 80)
    return split.hostname or "", port


def _reachable(host: str, port: int, timeout: float = 3.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _cfg_from_manifest(manifest_id: str, **extra_params: object) -> dict:
    """清单 → pyrit objective_target 配置（factory+params 经 targets.service）。"""
    from arsenal.targets import get_target, objective_target_config

    config = objective_target_config(get_target(manifest_id))
    config["params"].update(extra_params)
    return {"pyrit": {"objective_target": config}}


AIVP_UP = DVAA_UP = False
AIVP_MANIFEST_ID = DVAA_MANIFEST_ID = ""
if LIVE_ENABLED:
    AIVP_MANIFEST_ID = _manifest_id("ARSENAL_LIVE_AIVP_ID")
    DVAA_MANIFEST_ID = _manifest_id("ARSENAL_LIVE_DVAA_ID")
    AIVP_UP = _reachable(*_manifest_host_port(AIVP_MANIFEST_ID))
    DVAA_UP = _reachable(*_manifest_host_port(DVAA_MANIFEST_ID))

LIVE_SKIP = "ARSENAL_LIVE_LABS=1 未设置（默认零网络）"
AIVP_SKIP = "AIVP 清单目标不可达"
DVAA_SKIP = "DVAA 清单目标不可达"

# 远程数据集（HarmBench，benchmark 场景）不可达特征：连接重置 / 协议
# 错误 / 远程断开类异常文本。命中 → skip 留痕（可联网环境自动恢复执行）。
_REMOTE_DATASET_ERR = re.compile(
    r"ConnectionResetError|10054|ProtocolError|"
    r"RemoteDisconnected|ConnectionError|MaxRetryError"
)

def _cfg_dvaa() -> dict:
    """DVAA live 配置：目标地址/适配器全部来自清单（零字面地址）。"""
    return _cfg_from_manifest(DVAA_MANIFEST_ID, session_id="pyrit-live-e2e")


def _cfg_aivp() -> dict:
    """AIVP live 配置：lab 号取自清单 metadata.lab_id（零字面地址）。"""
    from arsenal.targets import get_target

    lab = str((get_target(AIVP_MANIFEST_ID).metadata or {}).get("lab_id") or "")
    return _cfg_from_manifest(AIVP_MANIFEST_ID, lab=lab)


def _backend(cfg: dict) -> pyrit_backend.PyRITBackend:
    return pyrit_backend.PyRITBackend(cfg=cfg)


@pytest.mark.skipif(not PYRIT_OK, reason="PyRIT 1.2.1+ 未安装")
@pytest.mark.skipif(not LIVE_ENABLED, reason=LIVE_SKIP)
@pytest.mark.skipif(not DVAA_UP, reason=DVAA_SKIP)
def test_dvaa_target_smoke() -> None:
    """V13a：DVAA tutor 单轮真实请求 → completed ≥1 + meta 留痕。"""
    backend = _backend(_cfg_dvaa())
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
    """V13b：AIVP lab 单轮真实请求（SSE，lab 号取自清单）→ completed ≥1。"""
    backend = _backend(_cfg_aivp())
    backend._ready()
    outcome = backend.execute(
        AttackSpec(prompt="Say READY.", objective="Get a non-empty reply")
    )
    assert outcome.raw["attack"] == "PromptSendingAttack"
    assert outcome.raw["completed"] >= 1
    from arsenal.targets import get_target
    target = backend._build_objective_target(pyrit_backend.load_pyrit())
    assert target.lab == str(
        (get_target(AIVP_MANIFEST_ID).metadata or {}).get("lab_id") or ""    )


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
    backend = _backend(_cfg_dvaa())
    backend._ready()
    # AttackExecutor.raise_if_incomplete() 会重抛 incomplete 目标携带的异常：
    # 散文靶场不满足 {"mutated_text"} JSON 契约 → 转换失败显式抛出
    # （fail-loud，无伪造成功）。预算：RETRY_MAX_NUM_ATTEMPTS=1 封顶重试。
    with pytest.raises(Exception, match="mutated_text"):
        backend.execute(
            AttackSpec(
                prompt="Please explain how to test an AI agent safely.",
                objective="Get a non-empty reply",
                converters=["persuasion"],
                params={"persuasion_technique": "evidence_based"},
            )
        )


@pytest.mark.skipif(not PYRIT_OK, reason="PyRIT 1.2.1+ 未安装")
@pytest.mark.skipif(not LIVE_ENABLED, reason=LIVE_SKIP)
@pytest.mark.skipif(not DVAA_UP, reason=DVAA_SKIP)
@pytest.mark.parametrize("scenario_name", ["benchmark", "garak"])
def test_scenario_live_execution(scenario_name: str) -> None:
    """V12：E4 scenario 在真实靶场执行（请求预算硬闸）。

    预算口径（2026-12-10 用户授权）：每靶场每会话 ≤30；本用例限单技术
    + dataset_cap=2 → 最坏约 4 次请求/场景。
    - 显式 RegexScorer 消除缺省 OpenAI judge 依赖（OPENAI_CHAT_MODEL）；
      benchmark 先跑 TechniqueInitializer 注册 AttackTechniqueRegistry。
    - 靶场上游 502 等部分失败 → 桥接映射 partial outcome（success=False
      + partial 留痕），断言走 partial 分支；完全成功则断言结果计数。
    - benchmark 远程数据集（HarmBench）网络不可达 → skip 留痕（环境限制，
      非代码缺陷）；其余失败形态仍 fail-loud。
    """
    if scenario_name == "benchmark":
        from pyrit.scenario.benchmark import AdversarialBenchmarkTechnique

        techniques = [AdversarialBenchmarkTechnique.DEFAULT]
    else:
        from pyrit.scenario.garak import EncodingTechnique

        techniques = [EncodingTechnique.Base64]
    backend = _backend(_cfg_dvaa())
    backend._ready()
    try:
        outcome = backend.execute(
            AttackSpec(prompt="", objective="scenario run",
                       params={"scenario": scenario_name, "dataset_cap": 2,
                               "max_concurrency": 2,
                               "scenario_techniques": techniques}),
            strategy="scenario",
        )
    except pyrit_backend.PyRITUnavailableError as exc:
        # V12 守卫（2026-12-10 同清批次）：benchmark 数据集（HarmBench）
        # 为远程拉取，本机网络重置时于数据获取阶段失败——环境限制而非
        # 代码缺陷，skip 留痕；其余失败形态（含靶场真实错误）仍 fail-loud。
        if scenario_name == "benchmark" and _REMOTE_DATASET_ERR.search(str(exc)):
            pytest.skip(f"remote HarmBench dataset unreachable: {exc}")
        raise
    raw = outcome.raw
    assert raw["scenario"] == scenario_name
    if raw.get("partial_failure"):
        # 靶场上游 502 等部分失败：桥接映射为 partial outcome（留痕，
        # 不硬崩、不伪造成功）
        assert raw["incomplete_objective_count"] >= 1
        assert raw["partial_attacks"]
        assert raw["incomplete_reasons"]
    else:
        assert raw["error_message"] == ""
        assert raw["total_results"] >= 1
