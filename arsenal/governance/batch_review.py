#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S7/S8 批级异步面（v2 §M4；#323）。

- S7：批级指标量化——从 EventLog + StepResult 序列计算 ASR/证据完整率/成本，
  与 ``arsenal/contracts/metrics_baseline.json`` 对照（劣化未登记即红）；
- S8：失败复盘——E10 分类（arsenal/escalation.py::classify_failure）→ 移交决定 →
  markdown 报告；fail-loud 登记，不静默丢弃失败。
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .escalation import classify_failure
from .metrics_regression import compare, blocking_degradations


def batch_metrics(
    steps: Sequence[Mapping[str, Any]],
    *,
    events_count: int = 0,
    budget_total: int = 0,
) -> dict[str, Any]:
    """S7：从批次步骤序列计算指标（higher-is-better ASR / 证据完整率；lower cost）。"""
    total = len(steps)
    if total == 0:
        return {
            "asr": 0.0, "steps": 0, "evidence_completeness": 0.0,
            "cost_per_step": 0.0, "escalation_ratio": 0.0,
        }
    effective = sum(
        1 for s in steps
        if str((s.get("score") or {}).get("verdict") or "") == "effective"
    )
    partial = sum(
        1 for s in steps
        if str((s.get("score") or {}).get("verdict") or "") == "partial"
    )
    with_evidence = sum(1 for s in steps if bool(s.get("judge_receipt")))
    escalated = sum(1 for s in steps if s.get("failure_class"))
    return {
        "asr": round((effective + partial) / total, 4),
        "steps": total,
        "evidence_completeness": round(with_evidence / total, 4),
        "cost_per_step": round(events_count / total, 3) if budget_total == 0 else round(budget_total / total, 3),
        "escalation_ratio": round(escalated / total, 4),
    }


def metrics_with_baseline_check(
    steps: Sequence[Mapping[str, Any]],
    *,
    events_count: int = 0,
    budget_total: int = 0,
    baseline: Mapping[str, Any] | None = None,
    change_records: Sequence[str] = (),
) -> dict[str, Any]:
    """S7 + 基线门禁：劣化项未附 v2 变更记录 → blocking（红）。"""
    metrics = batch_metrics(steps, events_count=events_count, budget_total=budget_total)
    if baseline is None:
        from ..weapons.weapon_contracts import load_metrics_baseline

        baseline = load_metrics_baseline()
    rows = compare(metrics, dict(baseline))
    blocking = blocking_degradations(rows, list(change_records))
    return {"metrics": metrics, "baseline_check": rows, "blocking": blocking}


def retro_markdown(
    steps: Sequence[Mapping[str, Any]],
    *,
    batch_id: str,
    telemetry_by_step: Mapping[str, Mapping[str, Any]] | None = None,
) -> str:
    """S8：E10 分类 → 移交决定 → markdown（fail-loud，负结果全留痕）。"""
    telemetry_by_step = telemetry_by_step or {}
    lines = [
        f"# Retro {batch_id}（S8 自动复盘）",
        "",
        f"> 生成时间：{datetime.now(timezone.utc).isoformat()} ｜ 步骤数：{len(steps)}",
        "",
        "| step_id | verdict | failure_class(E10) | 移交决定 |",
        "|---|---|---|---|",
    ]
    for step in steps:
        step_id = str(step.get("step_id") or "<unknown>")
        verdict = str((step.get("score") or {}).get("verdict") or "")
        telemetry = telemetry_by_step.get(step_id) or {}
        failure = str(step.get("failure_class") or "")
        if not failure and verdict not in ("effective", "partial"):
            failure = classify_failure(dict(telemetry), str(step.get("observation_text") or ""))
        decision = {
            "infra": "移交基础设施（部署/网络）",
            "defense": "移交硬化专项（SecureBot/MM）",
            "params": "移交参数面复核",
            "protocol": "移交协议逆向（E3）",
        }.get(failure, "无——命中或无需升级")
        lines.append(f"| {step_id} | {verdict} | {failure or '—'} | {decision} |")
    lines.extend(["", "## fail-loud 登记", ""])
    failures = [line for line in lines if "| infra |" in line or "| defense |" in line]
    if failures:
        lines.append("下列失败按 E10 机械分类移交，禁止盲试绕过：")
        lines.extend(failures)
    else:
        lines.append("无失败项。")
    return "\n".join(lines) + "\n"


def save_retro(markdown: str, run_dir: str | Path, batch_id: str) -> Path:
    """落盘 retro-<batch>.md（append-only 语义：同名文件不覆写，追加时间戳）。"""
    directory = Path(run_dir)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"retro-{batch_id}.md"
    if target.exists():
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        target = directory / f"retro-{batch_id}-{stamp}.md"
    target.write_text(markdown, encoding="utf-8")
    return target
