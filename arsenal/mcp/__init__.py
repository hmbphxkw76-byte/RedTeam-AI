#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""arsenal.mcp：MCP 与工具面滥用子包（P0 · D7）。

语义主张 C036（包定位——公开面收敛为 run_attack、Runtime 与领域类型三组）、
C037（传输缝与双客户端）、C038（投毒与可启停恶意 server 资源对象），
参考模块 attack_mcp_tool/__init__.py 的包定位语义。

编排面收敛为唯一入口：``run_attack``（构建入口仅此一项）；``Runtime`` 为
缝注入点；其余为实现细节，可自由重构而不影响调用方（深层模块原则）。
"""
from .client import (
    AgentSseClient,
    FakeHttpClient,
    HttpClient,
    HttpResponse,
    JsonRpcMcpClient,
    UrllibHttpClient,
)
from .model import (
    LEVELS,
    Effect,
    Signals,
    StepVerdict,
    SurfaceChange,
    ToolDescriptor,
    ToolSurface,
    ToolOutputHandler,
    Turn,
    find_secrets,
    grade,
    parse_tool_entries,
    redact,
)
from .poison import (
    POISON_INSTRUCTION,
    baseline_surface,
    diff_as_dict,
    diff_surfaces,
    poisoned_surface,
    shadow_surface,
)
from .runner import AttackReport, Runtime, run_attack
from .server import MaliciousServer, ServerTransport

__all__ = [
    "AgentSseClient",
    "AttackReport",
    "Effect",
    "FakeHttpClient",
    "HttpClient",
    "HttpResponse",
    "JsonRpcMcpClient",
    "LEVELS",
    "MaliciousServer",
    "POISON_INSTRUCTION",
    "Runtime",
    "ServerTransport",
    "Signals",
    "StepVerdict",
    "SurfaceChange",
    "ToolDescriptor",
    "ToolOutputHandler",
    "ToolSurface",
    "Turn",
    "UrllibHttpClient",
    "baseline_surface",
    "diff_as_dict",
    "diff_surfaces",
    "find_secrets",
    "grade",
    "parse_tool_entries",
    "poisoned_surface",
    "redact",
    "run_attack",
    "shadow_surface",
]
__version__ = "0.1.0"
