#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""证据 seam（S2）：对接 arsenal.core.events emit 契约的唯一 recon 适配层。

语义主张 C024（证据格式对接本仓 events emit 契约），参考模块
recon_ai/evidence.py 的「共享证据适配层」职责语义——本仓格式唯一事实源
为 ``arsenal.core.events.EventLog``（append-only JSONL + content_hash 完整性链），
本模块只做 recon 观测到事件契约的映射，不重实现格式。

事件映射（COT_EVENT_TYPES 契约）：
  - 请求发起 → ``action`` 事件（step_id + method/url 字段）；
  - 判定产出 → ``observation`` 事件（step_id + 存在性/产品/依据字段）。
敏感字段由 ``EventLog.emit`` 的 redact 规则统一处理，本模块不做二次脱敏。
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from arsenal.core.events import COT_EVENT_TYPES, EventLog

from .model import Existence, Judgement, ProbeResult


class EvidenceRecorder:
    """recon 证据记录器：把探测动作与判定写入 events 契约事件链。"""

    def __init__(self, run_id: str, path: "str | Path",
                 log: Optional[EventLog] = None) -> None:
        self.run_id = run_id
        self.log = log if log is not None else EventLog(run_id, path)

    def describe(self) -> str:
        return "arsenal.core.events.EventLog (%s)" % self.log.path

    def emit_request(self, result: ProbeResult) -> dict:
        """一次探测请求 → action 事件（观测面字段进事件体）。"""
        return self.log.emit(
            "action",
            actor="recon",
            step_id=result.step_id,
            phase="probe",
            method=result.method,
            url=result.url,
            status=result.status,
            error=result.error,
        )

    def emit_judgement(self, step_id: str, judgement: Judgement) -> dict:
        """一次判据产出 → observation 事件（存在性三值 + 可复核依据）。"""
        existence = judgement.existence
        value = existence.value if isinstance(existence, Existence) else str(existence)
        return self.log.emit(
            "observation",
            actor="recon",
            step_id=step_id,
            phase="judge",
            existence=value,
            product=judgement.product,
            version=judgement.version,
            signature=judgement.signature,
            basis=judgement.basis,
            note=judgement.note,
        )

    def emit_summary(self, summary: dict) -> dict:
        """运行收束摘要 → decision 事件（清单规模 + 失败步骤）。"""
        return self.log.emit(
            "decision",
            actor="recon",
            phase="summary",
            **summary,
        )


def event_types_contract() -> tuple:
    """透出 events 契约事件类型（供测试锁定 recon 只使用契约内类型）。"""
    return COT_EVENT_TYPES
