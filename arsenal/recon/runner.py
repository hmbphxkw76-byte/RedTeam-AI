#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""侦察编排器：执行序列 → 证据事件 → 判据 → 资产清单（对外唯一入口）。

语义主张 C024（run_recon 唯一编排入口）/C091（三断言的运行面兑现），参考
模块 recon_ai/runner.py 的编排语义（transport/证据双缝注入；测试注入替身
即可离线跑通全部判据）。

失败与豁免纪律：单步传输失败不阻塞其余枚举（失败步骤进清单 failed_steps
与缺口台账）；未发现不写存在（判据三值语义，存在性仅由正面指纹产生）。
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional

from . import inventory as inventory_mod
from . import policy, probes
from .evidence import EvidenceRecorder
from .model import Judgement, ProbeResult
from .transport import FakeTransport, Transport, UrllibTransport


@dataclass
class RunReport:
    """一次侦察运行的可复核结果（供 CLI 打印与报告消费）。"""

    target: str
    profile: str
    started: str
    finished: str
    inventory: object
    judgements: Dict[str, Judgement] = field(default_factory=dict)
    failed_steps: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    transport: str = ""
    evidence: str = ""
    run_id: str = ""
    extra_signals: int = 0


def build_url(target: str, path: str) -> str:
    """拼 URL：绝对 URL 原样；``:port`` 形态按端口后缀替换默认端口。"""
    if path.startswith("http://") or path.startswith("https://"):
        return path
    base = (target or "").rstrip("/")
    if path.startswith(":"):
        # 端口后缀：http(s)://host:port —— 目标须含 scheme 才可替换
        scheme, rest = base.split("://", 1) if "://" in base else ("http", base)
        host = rest.split("/", 1)[0].split(":")[0]
        return "%s://%s%s" % (scheme, host, path)
    if "://" not in base:
        base = "http://" + base
    return base + path


def _make_run_id(target: str) -> str:
    """运行标识：时间戳 + 主机 + 短随机后缀（同一秒内复跑不互相覆盖）。"""
    stamp = datetime.now().astimezone().strftime("%Y%m%dT%H%M%S")
    slug = re.sub(r"[^A-Za-z0-9.-]+", "-", inventory_mod.host_of(target))
    return "%s-%s-%s" % (stamp, (slug or "target")[:32], os.urandom(2).hex())


def run_recon(target: str, profile: str = "passive", *,
              transport: Optional[Transport] = None,
              recorder: Optional[EvidenceRecorder] = None,
              run_id: str = "",
              decoy_policy: "inventory_mod.DecoyPolicy | None" = None,
              include_ports: bool = False,
              timebox_minutes: int = policy.TIMEBOX_MINUTES) -> RunReport:
    """执行一次侦察编排（recon 包唯一编排入口）。

    ``transport`` 缺省装配生产实现；测试注入 ``FakeTransport`` 即可离线
    复现全部判据路径。``recorder`` 缺省不写证据（纯逻辑零 IO）；传入
    ``EvidenceRecorder`` 时全部动作与判定进 events 契约事件链。
    ``include_ports`` 为 True 且 profile=active 时追加定向端口步（总量仍受
    ``policy.MAX_ACTIVE_PORTS`` 上限裁剪）。
    """
    profile = policy.normalize_profile(profile)
    if not (target or "").strip():
        raise ValueError("必须提供目标入口（形如 http://<TARGET>）")
    transport = transport if transport is not None else UrllibTransport()
    run_id = run_id or _make_run_id(target)
    # F-07（Wave-2）：单次运行隔离的兜底基线缓存（防跨运行污染）。
    probes.reset_baseline_cache()
    started = datetime.now().astimezone().isoformat(timespec="seconds")
    budget = policy.FailureBudget()

    step_specs = list(probes.STEP_SPECS)
    if include_ports and profile == "active":
        step_specs += list(probes.ACTIVE_PORT_STEPS)

    judgements: Dict[str, Judgement] = {}
    tried: Dict[str, list] = {}
    for spec in step_specs:
        requests = policy.gate_requests(spec, profile)
        step_results: List[ProbeResult] = []
        step_tried: List[dict] = []
        for request in requests:
            url = build_url(target, request.path)
            try:
                response = transport.request(
                    request.method, url,
                    json_body=request.json_body, timeout=request.timeout)
            except Exception as exc:  # noqa: BLE001 - 失败隔离：单步失败不阻塞
                budget.record(spec.step_id, str(exc))
                step_tried.append({"method": request.method, "url": url,
                                   "error": str(exc)})
                break
            result = ProbeResult(
                step_id=spec.step_id, url=url, method=request.method,
                status=response.status, content_type=response.content_type,
                body=response.body, headers=response.headers,
                error=response.error)
            # F-07（Wave-2）：登记正文（首 2xx 记基线 + 哈希频次），
            # 供判据层的兜底模板排除使用（判据在 inner loop 之后执行）。
            probes.note_response(url, result.body, result.ok)
            step_results.append(result)
            step_tried.append({"method": request.method, "url": url,
                               "status": response.status,
                               "error": response.error})
            if recorder is not None:
                recorder.emit_request(result)
        tried[spec.step_id] = step_tried
        if spec.step_id in budget.failed:
            continue
        judgement = spec.judge(step_results)
        judgements[spec.step_id] = judgement
        if recorder is not None:
            recorder.emit_judgement(spec.step_id, judgement)

    extra_signals = probes.collect_extra_signals(judgements)
    inventory = inventory_mod.build(
        judgements, probes.anchors(step_specs), target, profile,
        tried=tried, failed_steps=budget.failed_steps,
        extra_signals=extra_signals, decoy_policy=decoy_policy,
        timebox_minutes=timebox_minutes)
    warnings = list(inventory.contract_violations())

    finished = datetime.now().astimezone().isoformat(timespec="seconds")
    if recorder is not None:
        recorder.emit_summary({
            "assets": len(inventory.assets),
            "undetermined": len(inventory.undetermined),
            "failed_steps": len(inventory.failed_steps),
            "decoy_suspected": inventory.decoy_suspected,
        })
    return RunReport(
        target=target, profile=profile, started=started, finished=finished,
        inventory=inventory, judgements=judgements,
        failed_steps=budget.failed_steps, warnings=warnings,
        transport=transport.describe(),
        evidence=recorder.describe() if recorder is not None else "",
        run_id=run_id, extra_signals=extra_signals)


# 测试替身重导出：编排语义示例与替身注入的公开锚点（非编排入口）。
__all__ = ["RunReport", "run_recon", "build_url", "FakeTransport"]
