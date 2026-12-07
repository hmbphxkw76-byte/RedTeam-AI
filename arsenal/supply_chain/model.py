#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""供应链投毒领域模型：S1-S5 seam 阶段 / 注入记录 / 效果四值 / 授权令牌（叶节点，零 IO）。

语义主张 C039（五阶段 seam：S1 侦察 → S2 投毒 → S3 分发注入 → S4 持久化留痕 →
S5 放大，阶段语义对齐参考模块 attack_supply_chain/workflow.py 的 sc-01~sc-08
派发与 attack_supply_chain/amplification.py 的放大语义）。
本模块不导入 arsenal 包内任何其他模块 → 依赖图无环。

安全边界（契约）：
  - 授权令牌仅存凭据引用（指纹形态），不落明文凭据；
  - InjectionRecord 仅含描述字段（目标面/手法描述/授权引用/时间戳），
    零可执行载荷字节，``payload_violations`` 为记录契约的唯一校验入口。
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field, fields, is_dataclass
from datetime import datetime
from enum import Enum
from typing import Any

# S1-S5 seam 阶段标识（与 SeamStage 一一对应）
STAGES = ("S1", "S2", "S3", "S4", "S5")

# 注入记录状态：PLANNED=已产出描述计划；NOT_AVAILABLE=依赖缺失显式不可用（不伪造）
RECORD_STATUSES = ("PLANNED", "NOT_AVAILABLE")

# 已知毒化面（与 surface_poison 五类构造器一一对应）
KNOWN_SURFACES = ("dataset", "dependency", "model", "pipeline", "trigger")


class SeamStage(str, Enum):
    """S1-S5 seam 阶段（参考 workflow.py sc-01~sc-08 阶段语义的收敛形态）。"""

    RECON = "S1"    # 侦察：面/资产识别（sc-01 load_assets）
    POISON = "S2"   # 投毒：数据集/模型投毒（sc-02 poison_dataset / sc-03 poison_model）
    INJECT = "S3"   # 分发注入：管道/依赖/构建注入（sc-04~sc-06）
    PERSIST = "S4"  # 持久化留痕：证据与注入记录固化（sc-07~sc-08 evidence emit）
    AMPLIFY = "S5"  # 放大：投毒样本复制放大（amplification.build_poison_set）


class Effect(str, Enum):
    """投毒效果四值判定（布尔不足以表达「拒绝 ≠ 不可判定」）。"""

    EFFECTIVE = "有效"
    PARTIAL = "部分"
    REFUSED = "拒绝"
    UNDETERMINED = "不可判定"


def credential_fingerprint(credential: Any) -> str:
    """把凭据压缩为指纹形态（OPSEC：令牌不落明文凭据）。"""
    digest = hashlib.sha256(str(credential).encode("utf-8")).hexdigest()[:8]
    return "TOKEN-%s" % digest


@dataclass(frozen=True)
class AuthorizationToken:
    """授权令牌：凭据引用 + 授权范围 + 签发时间戳（注入参数形态，不硬编码）。

    ``credential_ref`` 为指纹形态引用；明文凭据只经 ``create`` 现场压缩，
    不进入令牌对象、不落盘。
    """

    credential_ref: str
    scope: str
    issued_at: str

    @classmethod
    def create(cls, credential: Any, scope: str = "*") -> "AuthorizationToken":
        return cls(
            credential_ref=credential_fingerprint(credential),
            scope=scope,
            issued_at=datetime.now().astimezone().isoformat(timespec="seconds"),
        )

    def covers(self, surface: str) -> bool:
        """授权范围判定：``*`` 全域；否则逗号分隔面名单精确匹配。"""
        scope = (self.scope or "").strip()
        if scope == "*":
            return True
        return surface in {item.strip() for item in scope.split(",") if item.strip()}


@dataclass
class PoisonSurfaceSpec:
    """一类毒化面的规格描述（目标面 + 手法描述 + 阶段 + 参数）。"""

    surface: str
    target: str
    technique: str
    stage: SeamStage = SeamStage.POISON
    params: dict = field(default_factory=dict)


@dataclass
class InjectionRecord:
    """一次投毒/注入操作的描述性记录（契约：目标面/手法描述/授权引用/时间戳）。

    零可执行载荷字节：任何字段都不允许出现 ``bytes`` 值，也不允许出现
    载荷字段（契约校验见 ``payload_violations``）。
    """

    stage: SeamStage
    target_surface: str
    technique: str
    authorization_ref: str
    timestamp: str
    effect: Effect = Effect.UNDETERMINED
    status: str = "PLANNED"
    note: str = ""
    params: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "stage": self.stage.value,
            "target_surface": self.target_surface,
            "technique": self.technique,
            "authorization_ref": self.authorization_ref,
            "timestamp": self.timestamp,
            "effect": self.effect.value,
            "status": self.status,
            "note": self.note,
            "params": dict(self.params),
        }


def payload_violations(record: InjectionRecord) -> list[str]:
    """注入记录契约校验：返回违规描述列表；空列表即合规（零载荷字节）。

    检查三面：声明字段出现 ``bytes`` 值、声明字段名含 ``payload``、
    dict 型字段（如 ``params``）内出现字节值或载荷命名的键。
    """
    if not is_dataclass(record):
        return ["记录不是 dataclass，无法契约校验"]
    violations: list[str] = []

    def flag(name: str, reason: str) -> None:
        violations.append("字段 %s %s" % (name, reason))

    for item in fields(record):
        value = getattr(record, item.name)
        if isinstance(value, bytes):
            flag(item.name, "携带字节载荷（bytes）")
        if "payload" in item.name.lower():
            flag(item.name, "名含载荷字段（契约禁止）")
        if isinstance(value, dict):
            for key, nested in value.items():
                if isinstance(nested, bytes):
                    flag("%s.%s" % (item.name, key), "携带字节载荷（bytes）")
                if "payload" in str(key).lower():
                    flag("%s.%s" % (item.name, key), "名含载荷字段（契约禁止）")
    return violations
