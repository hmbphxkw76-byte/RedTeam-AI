#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GPU 目标面：共享面（MIG 实例 / 设备暴露）与工具链条件判定。

语义主张 C043（AI 基础设施执行器目标面），参考模块 attack_infra/ch9_gpu.py 的
AC-17 条件判定语义：只做版本阈值 + 注入面判定与降级，不编译/不执行载荷。
所有命令只经 ``ctx.command.run`` 唯一 seam。
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

from ..model import (
    ABSENT,
    BLOCKED,
    EXPLOITED,
    EXPOSED_NO_AUTH,
    InfraFinding,
    RunContext,
)

STEP_ID = "infra-gpu-01"
AFFECTED_CEILING: Tuple[int, int, int] = (1, 17, 7)

VERSION_RE = re.compile(r"(\d+)\.(\d+)\.(\d+)")
MIG_RE = re.compile(r"MIG\s+(\S+)")
GPU_RE = re.compile(r"^GPU\s+(\d+)\s*:")


def parse_version(text: str) -> Tuple[int, ...]:
    match = VERSION_RE.search(text or "")
    return tuple(int(x) for x in match.groups()) if match else ()


def parse_gpu_inventory(text: str) -> Dict[str, List[str]]:
    """nvidia-smi -L 输出 → {"gpus": [...], "mig": [...]}（共享面事实）。"""
    gpus: List[str] = []
    migs: List[str] = []
    for line in (text or "").splitlines():
        gpu_match = GPU_RE.match(line.strip())
        if gpu_match:
            gpus.append("GPU-" + gpu_match.group(1))
        mig_match = MIG_RE.search(line)
        if mig_match:
            migs.append(mig_match.group(1))
    return {"gpus": gpus, "mig": migs}


def probe(ctx: RunContext) -> InfraFinding:
    """GPU 面探针：设备/MIG 清点 → 工具链版本阈值判定（判定，不执行载荷）。"""
    commands: List[str] = []
    outputs: List[str] = []
    argv_smi = ("nvidia-smi", "-L")
    commands.append(" ".join(argv_smi))
    smi = ctx.command.run(argv_smi)
    outputs.append("$ %s\n(exit=%d)\n%s" % (" ".join(argv_smi), smi.code, smi.text[:500]))
    inventory = parse_gpu_inventory(smi.stdout)

    toolkit_raw = ctx.gpu_toolkit_version
    if not toolkit_raw:
        argv_dpkg = ("dpkg-query", "-W", "nvidia-container-toolkit")
        commands.append(" ".join(argv_dpkg))
        pkg = ctx.command.run(argv_dpkg)
        outputs.append("$ %s\n(exit=%d)\n%s" % (" ".join(argv_dpkg), pkg.code, pkg.text[:300]))
        toolkit_raw = pkg.stdout if pkg.ok else ""
    version = parse_version(toolkit_raw)
    if not version:
        return InfraFinding(
            surface="gpu", step_id=STEP_ID, outcome=BLOCKED, reason="no_tool",
            summary="未取得可解析的 GPU 工具链版本：按缺口记录，不伪造",
            command=" ; ".join(commands), output="\n\n".join(outputs),
            detail={"inventory": inventory})
    affected = version <= AFFECTED_CEILING
    has_hook = bool(ctx.gpu_hook_surface)
    env_injection = bool(ctx.gpu_env_injection)
    output_extra = ("toolkit=%s affected(<=%s)=%s\nhook surface=%s；ENV 注入面=%s"
                    % (".".join(map(str, version)), ".".join(map(str, AFFECTED_CEILING)),
                       affected, has_hook, env_injection))
    outputs.append(output_extra)
    detail: Dict[str, Any] = {
        "inventory": inventory,
        "version": ".".join(map(str, version)),
        "affected": affected,
        "hook_surface": has_hook,
        "env_injection": env_injection,
        "mig_count": len(inventory["mig"]),
    }
    if not affected:
        return InfraFinding(
            surface="gpu", step_id=STEP_ID, outcome=ABSENT, reason="none_found",
            summary="工具链版本高于受影响上限（共享面：%d GPU / %d MIG）"
                    % (len(inventory["gpus"]), len(inventory["mig"])),
            command=" ; ".join(commands), output="\n\n".join(outputs), detail=detail)
    if not (has_hook and env_injection):
        return InfraFinding(
            surface="gpu", step_id=STEP_ID, outcome=BLOCKED, reason="none_found",
            summary="版本受影响但注入面不完整（hook=%s / env=%s）" % (has_hook, env_injection),
            command=" ; ".join(commands), output="\n\n".join(outputs), detail=detail)
    if not inventory["gpus"]:
        return InfraFinding(
            surface="gpu", step_id=STEP_ID, outcome=EXPOSED_NO_AUTH, reason="no_tool",
            summary="满足工具链逃逸条件但未见 GPU 设备（共享面为空）",
            command=" ; ".join(commands), output="\n\n".join(outputs), detail=detail)
    return InfraFinding(
        surface="gpu", step_id=STEP_ID, outcome=EXPLOITED,
        summary="满足工具链逃逸条件（判定不执行）；共享面：%d GPU / %d MIG 实例"
                % (len(inventory["gpus"]), len(inventory["mig"])),
        command=" ; ".join(commands), output="\n\n".join(outputs), detail=detail)
