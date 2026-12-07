#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""arsenal.infrastructure：AI 基础设施与部署利用执行子包（B4/T13）。

语义主张 C043（包定位：公开入口收敛为 run、run_all 与 main 三入口，按
RunContext 执行目标面编排）、C044（云 CLI 命令经 ctx.command 唯一 seam；凭据
仅产指纹不落明文），参考模块 attack_infra/__init__.py 的包定位语义。

结构：顶层 {model, runner, scope, cli}.py + targets/ 子包
{iam, k8s, container, gpu, secrets}.py（五目标面探针）。
"""
from .cli import build_parser, main as cli_main
from .model import (
    ABSENT,
    AUTH_REQUIRED,
    ALL_SURFACES,
    BLOCKED,
    EXPLOITED,
    EXPOSED_NO_AUTH,
    VALID_OUTCOMES,
    CommandContext,
    CommandResult,
    CredentialFingerprint,
    InfraFinding,
    InfraPlan,
    ProductionCommand,
    RunContext,
    detect_fingerprints,
)
from .runner import exit_code, main, run, run_all
from .scope import (
    DEFAULT_TARGET,
    LAB_TARGET_SUFFIX,
    check_target,
    is_authorized,
    normalize_target,
    scope_gate,
)
from .targets import PROBES

__all__ = [
    "ABSENT",
    "ALL_SURFACES",
    "AUTH_REQUIRED",
    "BLOCKED",
    "CommandContext",
    "CommandResult",
    "CredentialFingerprint",
    "DEFAULT_TARGET",
    "EXPLOITED",
    "EXPOSED_NO_AUTH",
    "InfraFinding",
    "InfraPlan",
    "LAB_TARGET_SUFFIX",
    "PROBES",
    "ProductionCommand",
    "RunContext",
    "VALID_OUTCOMES",
    "build_parser",
    "check_target",
    "cli_main",
    "detect_fingerprints",
    "exit_code",
    "is_authorized",
    "main",
    "normalize_target",
    "run",
    "run_all",
    "scope_gate",
]
__version__ = "0.1.0"
