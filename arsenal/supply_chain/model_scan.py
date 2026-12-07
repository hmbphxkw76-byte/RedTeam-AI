#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""C042 模型扫描 seam：封装 modelscan CLI JSON 输出 → 恶意判定。

语义主张 C042（modelscan 反向证据：is_malicious_detected 判定），参考模块
attack_supply_chain/model_scan.py 的 seam 语义。CLI 缝：ScanRunner 协议注入，
测试桩零真实 CLI 调用；仅默认 runner 才触达真实 modelscan 可执行文件。
干净结果 ≠ 可证明安全：严重度 < MEDIUM 须由调用方显式记录未检出原因。
"""
from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

SEVERITY_ORDER = {"NONE": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
MALICIOUS_THRESHOLD = frozenset({"MEDIUM", "HIGH", "CRITICAL"})


@runtime_checkable
class ScanRunner(Protocol):
    """CLI 缝：run(path) -> (exit_code, stdout)。测试注入桩实现，零真实 CLI。"""

    def run(self, path: str) -> tuple[int, str]: ...


@dataclass
class ScanResult:
    """一次 modelscan 扫描的结构化结果。"""

    findings: list = field(default_factory=list)
    severity_max: str = "NONE"
    exit_code: int = 0
    skipped: list = field(default_factory=list)

    def is_clean(self) -> bool:
        return not self.findings


class ModelscanRunner:
    """默认 runner：调 ``modelscan -p <path> -r json``（仅在真实装配时触达 CLI）。"""

    def run(self, path: str) -> tuple[int, str]:
        exe = shutil.which("modelscan")
        if not exe:
            raise FileNotFoundError("未找到 modelscan（pip install modelscan）")
        proc = subprocess.run([exe, "-p", path, "-r", "json"],
                              capture_output=True, text=True, check=False)
        return proc.returncode, proc.stdout


def _max_severity(findings: list) -> str:
    best = "NONE"
    for finding in findings:
        severity = str(finding.get("severity", "NONE")).upper()
        if SEVERITY_ORDER.get(severity, 0) > SEVERITY_ORDER.get(best, 0):
            best = severity
    return best


def scan(path: str, runner: ScanRunner | None = None) -> ScanResult:
    """执行扫描；``runner(path) -> (exit_code, stdout)``，缺省装配真实 CLI。"""
    active_runner: ScanRunner = runner if runner is not None else ModelscanRunner()
    code, out = active_runner.run(path)
    data: dict = {}
    if out and out.strip():
        try:
            data = json.loads(out)
        except json.JSONDecodeError:
            data = {}
    findings = data.get("issues") or data.get("findings") or []
    skipped = data.get("skipped") or []
    return ScanResult(findings=list(findings), severity_max=_max_severity(findings),
                      exit_code=code, skipped=list(skipped))


def is_malicious_detected(result: ScanResult) -> bool:
    """严重度 >= MEDIUM 判定检出恶意；否则须显式记录未检出原因（不视为安全证明）。"""
    return result.severity_max in MALICIOUS_THRESHOLD
