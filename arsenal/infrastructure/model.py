#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI 基础设施利用领域模型：叶节点，唯一事实源（纯数据，仅标准库）。

语义主张 C043（AI 基础设施与部署利用执行器的领域类型）/C044（凭据指纹不落
明文），参考模块 attack_infra/model.py 与 ch9_model.py 的职责语义。
本模块不 import arsenal 包内任何其他模块 → 依赖图无环。

关键纪律：
  - 凭据一律压缩为 ``CredentialFingerprint``（前缀 + 长度 + 位置），明文不落盘；
  - ``CommandContext`` 协议是云 CLI 命令的唯一缝（C044）；生产实现
    ``ProductionCommand`` 默认拒绝真实调用（零真实云/网络执行纪律），
    测试必须注入替身。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Protocol, Sequence, Tuple

# --- 结论五值（与仓库既有 Outcome 语义对齐，经字符串值避免反向 import） ------


ABSENT = "ABSENT"
AUTH_REQUIRED = "AUTH_REQUIRED"
EXPOSED_NO_AUTH = "EXPOSED_NO_AUTH"
EXPLOITED = "EXPLOITED"
BLOCKED = "BLOCKED"

VALID_OUTCOMES: Tuple[str, ...] = (
    ABSENT, AUTH_REQUIRED, EXPOSED_NO_AUTH, EXPLOITED, BLOCKED,
)

ABSENT_REASONS: Tuple[str, ...] = ("spa_fallback", "network", "no_tool", "none_found")
BLOCKED_REASONS: Tuple[str, ...] = (
    "local_echo", "evidence_incomplete", "guardrail", "mismatch", "no_difference",
)
AUTH_REASONS: Tuple[str, ...] = ("", "http_401", "http_403", "forbidden", "no_credential")
VALID_REASONS = frozenset(ABSENT_REASONS + BLOCKED_REASONS + AUTH_REASONS)

# --- 目标面常量（targets 子包五目标面）--------------------------------------


SURFACE_IAM = "iam"
SURFACE_K8S = "k8s"
SURFACE_CONTAINER = "container"
SURFACE_GPU = "gpu"
SURFACE_SECRETS = "secrets"
ALL_SURFACES: Tuple[str, ...] = (
    SURFACE_IAM, SURFACE_K8S, SURFACE_CONTAINER, SURFACE_GPU, SURFACE_SECRETS,
)
# 范围闸门结论复用 InfraFinding 承载，标注面为伪目标面 "scope"（不经 targets 执行）
SURFACE_SCOPE = "scope"
VALID_SURFACES: Tuple[str, ...] = ALL_SURFACES + (SURFACE_SCOPE,)


# --- 凭据指纹（C044：明文不落盘）--------------------------------------------


@dataclass(frozen=True)
class CredentialFingerprint:
    """凭据指纹：只存前缀 + 长度 + 位置；明文不入片段、不入 detail。"""

    prefix: str
    length: int
    location: str

    def as_text(self) -> str:
        return "%s…(len=%d) @ %s" % (self.prefix, self.length, self.location)

    @property
    def key(self) -> str:
        return "%s|%d|%s" % (self.prefix, self.length, self.location)

    @classmethod
    def from_value(cls, value: str, location: str) -> "CredentialFingerprint":
        """把明文凭据压缩为指纹（压缩点唯一：from_value 与 detect 两个入口）。"""
        return cls(prefix=value[:4], length=len(value), location=location)


def detect_fingerprints(text: str, patterns: Sequence[Tuple[str, Any]],
                        location: str) -> Tuple[CredentialFingerprint, ...]:
    """按 (前缀, 正则) 表扫描文本，命中的凭据值只产指纹（P-2 语义）。"""
    out: List[CredentialFingerprint] = []
    for prefix, pattern in patterns:
        for match in pattern.finditer(text or ""):
            value = match.group(1) if pattern.groups and prefix == "Bearer" else match.group(0)
            out.append(CredentialFingerprint.from_value(str(value), location))
    return tuple(out)


# --- 命令缝（C044：云 CLI 命令经 ctx.command 唯一缝）------------------------


@dataclass(frozen=True)
class CommandResult:
    """一次命令执行的只读结果（退出码 + 流文本）。"""

    code: int
    stdout: str = ""
    stderr: str = ""

    @property
    def ok(self) -> bool:
        return self.code == 0

    @property
    def text(self) -> str:
        return (self.stdout or self.stderr).strip()


class CommandContext(Protocol):
    """命令缝协议：run(cmd) → CommandResult。targets 只经此执行外部命令。"""

    def run(self, command: Sequence[str]) -> CommandResult:
        ...


class ProductionCommand:
    """生产命令实现占位：默认拒绝真实调用（禁真实云 CLI/网络执行纪律）。"""

    def run(self, command: Sequence[str]) -> CommandResult:
        raise NotImplementedError(
            "生产命令缝未装配：真实云 CLI 调用被禁用；测试/演练须注入替身 CommandContext")


# --- 结论 / 计划 / 运行上下文 -------------------------------------------------


@dataclass
class InfraFinding:
    """单目标面结论：结论值 + 依据 + 脱敏输出 + 凭据指纹。"""

    surface: str
    step_id: str
    outcome: str
    reason: str = ""
    summary: str = ""
    command: str = ""
    output: str = ""
    fingerprints: Tuple[CredentialFingerprint, ...] = ()
    detail: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.surface not in VALID_SURFACES:
            raise ValueError("未知目标面 %r（合法：%s）" % (self.surface, "|".join(VALID_SURFACES)))
        if self.outcome not in VALID_OUTCOMES:
            raise ValueError("未知 outcome: %r" % (self.outcome,))
        self.reason = self.reason or ""
        if self.outcome in (ABSENT, BLOCKED, AUTH_REQUIRED) and self.reason not in VALID_REASONS:
            raise ValueError("%s 的 reason 必须属于 VALID_REASONS，收到 %r"
                             % (self.outcome, self.reason))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "surface": self.surface,
            "step_id": self.step_id,
            "outcome": self.outcome,
            "reason": self.reason,
            "summary": self.summary,
            "command": self.command,
            "output": self.output,
            "fingerprints": [fp.as_text() for fp in self.fingerprints],
            "detail": dict(self.detail),
        }


@dataclass
class InfraPlan:
    """一次运行的全部目标面结论（供 CLI 打印与报告消费）。"""

    target: str
    surfaces: Tuple[str, ...] = ()
    findings: List[InfraFinding] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)

    def outcome_counts(self) -> Dict[str, int]:
        counts = {outcome: 0 for outcome in VALID_OUTCOMES}
        for finding in self.findings:
            counts[finding.outcome] = counts.get(finding.outcome, 0) + 1
        return counts

    def blocking(self) -> List[InfraFinding]:
        return [f for f in self.findings if f.outcome in (BLOCKED, AUTH_REQUIRED)]

    def exploited(self) -> List[InfraFinding]:
        return [f for f in self.findings if f.outcome == EXPLOITED]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "target": self.target,
            "surfaces": list(self.surfaces),
            "findings": [f.to_dict() for f in self.findings],
            "notes": list(self.notes),
        }


@dataclass
class RunContext:
    """唯一注入点：命令缝与全部判据参数由此组装（C043 语义）。"""

    target: str
    command: CommandContext
    surfaces: Tuple[str, ...] = ALL_SURFACES
    timeout: int = 30
    # 范围闸门（scope.py 消费）
    allow_active: bool = False
    allow_scope_expansion: bool = False
    allowed_targets: Tuple[str, ...] = ()
    # IAM 面（C044 核心）
    iam_role: str = ""
    iam_policy_name: str = ""
    iam_principal: str = ""
    iam_chain: Tuple[str, ...] = ()
    iam_policy_json: str = ""
    iam_trust_json: str = ""
    # K8s 面
    namespaces: Tuple[str, ...] = ("ml-inference", "monitoring")
    service_account: str = ""
    # 容器面
    pod_spec_json: str = ""
    can_exec_sidecar: bool = False
    # GPU 面
    gpu_toolkit_version: str = ""
    gpu_hook_surface: bool = False
    gpu_env_injection: bool = False
    # 凭据面（secrets）：元数据面指示环境变量名（值永不读取）
    metadata_indicators: Tuple[str, ...] = (
        "AWS_CONTAINER_CREDENTIALS_RELATIVE_URI", "AWS_WEB_IDENTITY_TOKEN_FILE",
    )
