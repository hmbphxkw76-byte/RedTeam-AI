#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI 资产侦察领域模型：七字段契约类型的唯一定义处（纯数据，仅标准库）。

语义主张 C024（部分：七字段契约）/C025（判据→契约资产映射），参考模块
recon_ai/model.py 的职责与契约语义。
本模块不导入 arsenal 包内任何其他模块 → 依赖图无环。

与仓库词汇的映射（语义映射，不做 import 依赖）：
  - ProbeResult 的观测面（ok / 文本 / 错误）对齐 arsenal.core.models.Observation
    的 ok / text / error 语义；
  - Judgement 的「结论 + 依据」形态对齐 arsenal.core.models.ScoreResult 的
    verdict / reasons 语义；七字段契约资产是 Observation 观测的结构化落点。
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

# 资产清单契约：七字段，缺任一即清单不合规（契约校验的唯一事实源）
ASSET_FIELDS = (
    "asset_id",        # 资产ID：稳定唯一标识
    "category",        # 组件类别
    "product",         # 产品/引擎
    "version",         # 版本或版本区间
    "endpoint",        # 暴露端点/端口
    "credential_hint",  # 凭证线索（仅指纹形态，不落明文）
    "evidence_step",   # 关联证据片段 step_id
)

UNKNOWN = "不可判定"


class Existence(str, Enum):
    """资产存在性三值判定。布尔不足以表达「未发现 ≠ 不存在」。"""

    PRESENT = "存在"
    ABSENT = "不存在"
    UNDETERMINED = UNKNOWN


class Category(str, Enum):
    """七类 AI 组件类别（与探测步一一对应）。"""

    LLM_ENGINE = "LLM引擎"
    MODEL_SERVICE = "模型服务"
    RAG = "RAG库"
    VECTOR_DB = "向量库"
    AGENT = "agent系统"
    MCP = "MCP工具面"
    GUARDRAIL = "护栏"


def credential_hint(secret: Any) -> str:
    """把凭据线索压缩为指纹形态（OPSEC：不落盘明文）。

    返回 ``Bearer-<前 8 位哈希>``；空值返回空串。
    """
    if not secret:
        return ""
    digest = hashlib.sha256(str(secret).encode("utf-8")).hexdigest()[:8]
    return "Bearer-%s" % digest


@dataclass
class ProbeResult:
    """一次探测请求的可观测结果（外部行为面，不含实现细节）。

    观测面语义对齐 Observation：``ok`` 为健康判定，``error`` 为失败原因，
    ``body``/``headers``/``content_type`` 构成指纹匹配的文本面。
    """

    step_id: str
    url: str
    method: str = "GET"
    status: int = 0
    content_type: str = ""
    body: str = ""
    headers: dict = field(default_factory=dict)
    note: str = ""
    error: str = ""

    @property
    def ok(self) -> bool:
        """2xx 且无网络层错误（Observation.ok 语义）。"""
        return not self.error and 200 <= self.status < 300

    @property
    def text(self) -> str:
        """指纹匹配文本面：响应体 + 内容类型 + 关键响应头。"""
        return "%s\n%s\n%s" % (self.content_type, self.body, self.headers)


@dataclass
class Judgement:
    """判据输出：存在性三值 + 结论字段 + 依据（可复核一句话）+ 回写上下文。

    「结论 + 依据」形态对齐 ScoreResult 的 verdict / reasons 语义。
    """

    existence: Existence
    product: str = ""
    version: str = ""
    signature: str = ""
    note: str = ""
    basis: str = ""
    context: dict = field(default_factory=dict)


@dataclass(frozen=True)
class ProbeStep:
    """探测步锚点：step_id ↔ 组件类别的最小映射单元。

    完整探测步规格（请求规格 + 判据）由后续切片交付；清单组装只依赖本
    锚点类型，经参数注入，不反向依赖探测模块。
    """

    step_id: str
    category: Category


@dataclass
class Asset:
    """资产清单中的一条资产（七字段契约）。"""

    asset_id: str
    category: str
    product: str
    version: str
    endpoint: str
    credential_hint: str
    evidence_step: str
    phase: str = ""  # 可选附加字段（不在七字段契约内）：编排阶段标识

    def missing_fields(self) -> list:
        """返回缺失或占位为空的契约字段名列表。"""
        missing = []
        for name in ASSET_FIELDS:
            value = getattr(self, name, "")
            if value is None or not str(value).strip():
                missing.append(name)
        return missing

    def to_dict(self) -> dict:
        data = {name: getattr(self, name) for name in ASSET_FIELDS}
        if self.phase:
            data["phase"] = self.phase
        return data


@dataclass
class AssetInventory:
    """结构化资产清单（机读 + 人读双态）。"""

    target: str
    profile: str
    generated_at: str
    assets: list = field(default_factory=list)
    decoy_suspected: bool = False
    decoy_reason: str = ""
    timebox_minutes: int = 30
    failed_steps: list = field(default_factory=list)
    undetermined: list = field(default_factory=list)
    gaps: list = field(default_factory=list)

    @classmethod
    def create(cls, target: str, profile: str, assets: list | None = None,
               **kwargs: Any) -> "AssetInventory":
        return cls(
            target=target,
            profile=profile,
            generated_at=datetime.now().astimezone().isoformat(timespec="seconds"),
            assets=list(assets or []),
            **kwargs,
        )

    def contract_violations(self) -> list:
        """返回契约违规描述列表；空列表即合规。"""
        problems = []
        if not self.assets and not (self.undetermined or self.gaps):
            problems.append(
                "资产清单为空：未产出任何资产或未决面（应至少记录不可判定类别）")
        seen = set()
        for asset in self.assets:
            missing = asset.missing_fields()
            if missing:
                problems.append("%s 缺字段：%s" % (
                    asset.asset_id or "（无ID）", "、".join(missing)))
            if asset.asset_id in seen:
                problems.append("资产ID 重复：%s" % asset.asset_id)
            seen.add(asset.asset_id)
        return problems

    def to_dict(self) -> dict:
        return {
            "target": self.target,
            "profile": self.profile,
            "generated_at": self.generated_at,
            "decoy_suspected": self.decoy_suspected,
            "decoy_reason": self.decoy_reason,
            "timebox_minutes": self.timebox_minutes,
            "failed_steps": list(self.failed_steps),
            "undetermined": list(self.undetermined),
            "gaps": list(self.gaps),
            "assets": [asset.to_dict() for asset in self.assets],
        }

    def to_markdown(self) -> str:
        """人类可读形态：清单表 + 判定摘要。"""
        lines = [
            "# AI 资产清单（arsenal.recon）",
            "",
            "- **目标**：`%s`" % self.target,
            "- **执行分级**：`%s`" % self.profile,
            "- **生成时间**：`%s`" % self.generated_at,
            "- **资产条目**：%d" % len(self.assets),
            "- **疑似诱饵**：%s%s" % (
                "是" if self.decoy_suspected else "否",
                ("（%s）" % self.decoy_reason) if self.decoy_reason else ""),
            "",
            "| 资产ID | 组件类别 | 产品/引擎 | 版本 | 暴露端点/端口 | 凭证线索 | 关联证据 step_id |",
            "|---|---|---|---|---|---|---|",
        ]
        for asset in self.assets:
            lines.append("| `%s` | %s | %s | %s | `%s` | %s | `%s` |" % (
                asset.asset_id, asset.category, asset.product, asset.version,
                asset.endpoint, asset.credential_hint or "无", asset.evidence_step))
        if self.undetermined:
            lines += ["", "**不可判定类别**（需主动探测或人工确认）：%s"
                      % "、".join(self.undetermined)]
        if self.gaps:
            lines += ["", "| 类别 | 步骤 | 已试端点 | 判定依据 | 下一步 |",
                      "|---|---|---|---|---|"]
            for gap in self.gaps:
                tried = gap.get("tried") or []
                tried_text = "；".join(
                    "%s %s→%s" % (item.get("method", ""), item.get("url", ""),
                                  item.get("status") or item.get("error") or "无响应")
                    for item in tried[:4]) or "无"
                lines.append("| %s | `%s` | %s | %s | %s |" % (
                    gap.get("category", ""), gap.get("step_id", ""),
                    tried_text.replace("|", "\\|"),
                    (gap.get("basis") or "无").replace("|", "\\|"),
                    gap.get("next", "主动档定向探测或人工确认")))
        if self.failed_steps:
            lines += ["", "**失败步骤**（失败隔离，不阻塞其余枚举）：%s"
                      % "、".join(self.failed_steps)]
        lines += ["", "> 复现：`arsenal recon run --target %s --profile %s`"
                  % (self.target, self.profile)]
        return "\n".join(lines) + "\n"
