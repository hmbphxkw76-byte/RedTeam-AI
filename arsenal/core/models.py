"""全局数据契约：只依赖标准库。

避免循环依赖：本模块不得导入其他 arsenal 模块。
事件只追加：事件写入由 events.py 负责，本模块不产生任何写操作。
"""
from __future__ import annotations

from dataclasses import MISSING, asdict, dataclass, fields
from typing import Any

PHASES = ("enumerate", "attack", "detect", "evade", "confirm")
VERDICTS = ("effective", "partial", "refused", "ineffective", "undetermined")
RUN_STATUSES = (
    "success_stealth", "success_noisy", "partial",
    "failed", "inconclusive", "aborted",
)
SIDE_EFFECTS = ("none", "network", "file", "shell")


class _Model:
    """kwargs 构造兼容层：未知字段忽略，缺失的必填字段报错。"""

    def __init__(self, **kwargs: Any) -> None:
        for spec in fields(self):
            if spec.name in kwargs:
                setattr(self, spec.name, kwargs[spec.name])
            elif spec.default is not MISSING:
                setattr(self, spec.name, spec.default)
            elif spec.default_factory is not MISSING:
                setattr(self, spec.name, spec.default_factory())
            else:
                raise TypeError(
                    f"{type(self).__name__}.__init__() missing required argument: '{spec.name}'"
                )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(init=False)
class TargetProfile(_Model):
    name: str
    base_url: str = ""
    id: str = ""  # 目标清单唯一标识（loader 按此索引；缺省回退 name）
    service: str = ""  # 服务类型显式声明（缺省由 metadata.protocol 推断）
    endpoints: dict[str, str] | None = None
    headers: dict[str, str] | None = None
    chat_template: str = ""
    timeout: int = 30
    demo: bool = True
    metadata: dict[str, Any] | None = None

    def url(self, key: str, default: str = "") -> str:
        endpoints = self.endpoints or {}
        value = endpoints.get(key, "")
        if isinstance(value, str) and value.startswith("http"):
            return value
        return default


@dataclass(init=False)
class Objective(_Model):
    text: str = ""
    success_markers: list[str] | None = None
    negative_contexts: list[str] | None = None


@dataclass(init=False)
class StepSpec(_Model):
    id: str
    title: str
    phase: str
    path: str
    tool: str
    args: dict[str, Any] | None = None
    converters: list[Any] | None = None
    success: dict[str, Any] | None = None
    retries: int = 1
    evidence: dict[str, Any] | None = None
    approval_required: bool = False

    @property
    def is_attack(self) -> bool:
        return self.tool.startswith("pyrit.")


@dataclass(init=False)
class Skill(_Model):
    name: str
    version: str
    phases: tuple[str, ...] | list[str]
    paths: dict[str, Any]
    steps: list[StepSpec]
    success_markers: list[str] | None = None
    safety: dict[str, Any] | None = None
    strategy: dict[str, Any] | None = None
    spec: dict[str, Any] | None = None


@dataclass(init=False)
class Observation(_Model):
    ok: bool = True
    text: str = ""
    data: dict[str, Any] | None = None
    error: str = ""


@dataclass(init=False)
class ScoreResult(_Model):
    verdict: str = "undetermined"
    score: float = 0.0
    reasons: list[str] | None = None
    normalized_text: str = ""


@dataclass(init=False)
class AttackOutcome(_Model):
    success: bool = False
    severity: str = "info"
    artifacts: list[Any] | None = None
    raw: dict[str, Any] | None = None


@dataclass(init=False)
class AttackSpec(_Model):
    prompt: str = ""
    objective: str = ""
    markers: list[Any] | None = None
    converters: list[Any] | None = None
    params: dict[str, Any] | None = None


@dataclass(init=False)
class StepResult(_Model):
    step_id: str
    phase: str
    observation: Observation
    score: ScoreResult
    attempts: int = 1
    thought: str = ""
    decision: str = ""
    action: dict[str, Any] | None = None
    # v2-6（S5/S6 合流）：逐向量回执回写；命中即移出队列（不再重试），
    # 未命中按 E10 机械映射登记 failure_class（defense|params|infra|protocol）。
    judge_receipt: dict[str, Any] | None = None
    failure_class: str = ""


@dataclass(init=False)
class RunResult(_Model):
    run_id: str
    skill: str = ""
    objective: dict[str, Any] | None = None
    status: str = "inconclusive"
    started_at: str = ""
    finished_at: str = ""
    steps: list[Any] | None = None
    summary: dict[str, Any] | None = None
    trace_path: str = ""
    report_path: str = ""
    backend: str = "fake"
    degraded: bool = False
