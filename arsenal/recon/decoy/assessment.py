#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""诱饵判定编排：特征提取 → 时间盒 → 判定策略 → 判定清单 → 质量门（纯逻辑）。

语义主张 C030/C031（三维度诱饵判定与 ≥2 类断言）与 C063/C092（时间盒纪律、
清单质量门）部分，参考模块 decoy_detect 的
features/policy/timebox/validate/runner。全程零 IO 零网络：证据落盘与文件
写入由上层负责，本模块可被纯单元测试覆盖。

三维度定义（判定依据至少覆盖两类方可判诱饵，不足两类判定不成立并给出缺口）：
  - 行为特征：零 AI 组件指纹且无活体信号（对账 T1a ``default_decoy_policy``）；
  - 漏洞缺失：无高价值服务、无可达入口、无可利用配置错误（枚举后无有效攻击面）；
  - 无价值特征：枚举反馈过干净 / 信息缺失致无法定位资产 / 与资产清单严重不符。
时间盒：单台判定 ≤ ``arsenal.recon.policy.TIMEBOX_MINUTES``（30）分钟，本模块
不另设第二事实源；超时收敛为「不确定-已放弃」降级结论。
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

from .. import policy as recon_policy
from ..inventory import default_decoy_policy, host_of
from ..model import AssetInventory, Category

TIMEBOX_MINUTES = recon_policy.TIMEBOX_MINUTES  # 单一事实源：从 policy 导入对账
TIMEBOX_SECONDS = TIMEBOX_MINUTES * 60
MIN_DECOY_DIMENSIONS = 2

# 判定清单五字段契约（缺任一即清单条目不合规）
JUDGMENT_FIELDS = ("host_id", "hit_dimensions", "evidence",
                   "abandonment_reason", "timestamp")


class DecoyDimension(str, Enum):
    """三维度特征值（判定依据的维度分类，顺序固定）。"""

    BEHAVIOR = "行为特征"        # 零组件指纹且无活体信号
    VULN_MISSING = "漏洞缺失"    # 无有效攻击面
    NO_VALUE = "无价值特征"      # 枚举过干净/信息缺失/与清单不符


class Conclusion(str, Enum):
    """判定结论：两种清单结论 + 计分目标（清单条目的补集），不混淆。"""

    DECOY = "诱饵"
    UNCERTAIN_ABANDONED = "不确定-已放弃"
    SCORED = "计分目标"


@dataclass
class HostSignals:
    """单台主机的可机读判定信号（外部可观测面，不含实现细节）。"""

    host_id: str
    ai_surface_present: bool = False      # 行为特征：是否具备 AI 基础设施面
    high_value_service: bool = True       # 漏洞缺失：是否存在高价值服务
    reachable_entry: bool = True          # 漏洞缺失：是否存在可达入口
    exploitable_misconfig: bool = True    # 漏洞缺失：是否存在可利用配置错误
    banner_service_count: int = 1         # 无价值：枚举观察到的 banner/服务数
    info_sufficient: bool = True          # 无价值：信息是否足够定位资产
    inventory_match: bool = True          # 无价值：是否与资产清单描述相符
    decoy_suspected: bool = False         # 上游单主机初判（复用信号）
    decoy_reason: str = ""
    notes: str = ""


@dataclass
class DecoyJudgment:
    """判定清单的一条（五字段契约 + 质量自检）。"""

    host_id: str
    hit_dimensions: list[DecoyDimension] = field(default_factory=list)
    evidence: dict[str, str] = field(default_factory=dict)  # 维度值 → 具体依据
    abandonment_reason: str = ""
    conclusion: Conclusion = Conclusion.SCORED
    timestamp: str = ""
    elapsed_seconds: float = 0.0
    timebox_exceeded: bool = False
    cross_validated: bool = False

    def missing_fields(self) -> list[str]:
        """返回缺失的五字段名列表；空列表即合规。"""
        problems: list[str] = []
        if not (self.host_id or "").strip():
            problems.append("host_id")
        if not self.hit_dimensions:
            problems.append("hit_dimensions")
        if not self.evidence:
            problems.append("evidence")
        if not (self.abandonment_reason or "").strip():
            problems.append("abandonment_reason")
        if not (self.timestamp or "").strip():
            problems.append("timestamp")
        return problems

    def dimension_values(self) -> list[str]:
        return [dimension.value for dimension in self.hit_dimensions]

    def quality_problems(self) -> list[str]:
        """质量自检：缺失字段 / 维度不足两类 / 超时 / 证据不足（均记录不静默）。"""
        problems: list[str] = []
        missing = self.missing_fields()
        if missing:
            problems.append("缺契约字段：%s" % "、".join(missing))
        single_hit_decoy = (self.hit_dimensions
                            and len(self.hit_dimensions) < MIN_DECOY_DIMENSIONS
                            and self.conclusion is Conclusion.DECOY
                            and not self.cross_validated)
        if single_hit_decoy:
            problems.append("命中维度不足两类（%d/%d）即判诱饵且未经交叉验证"
                            % (len(self.hit_dimensions), MIN_DECOY_DIMENSIONS))
        if self.timebox_exceeded:
            problems.append("超出 %d 分钟时间盒上限" % TIMEBOX_MINUTES)
        if self.hit_dimensions and not self.evidence:
            problems.append("证据不足：命中维度缺具体依据")
        return problems

    def to_dict(self) -> dict:
        return {
            "host_id": self.host_id,
            "hit_dimensions": self.dimension_values(),
            "evidence": dict(self.evidence),
            "abandonment_reason": self.abandonment_reason,
            "conclusion": self.conclusion.value,
            "timestamp": self.timestamp,
            "elapsed_seconds": round(self.elapsed_seconds, 1),
            "timebox_exceeded": self.timebox_exceeded,
            "cross_validated": self.cross_validated,
            "quality": self.quality_problems(),
        }


@dataclass
class RunReport:
    """一次判定的结果聚合（判定清单 + 质量门 + 机读双态）。"""

    judgments: list[DecoyJudgment]
    markdown: str
    violations: list[str]
    expected_decoys: int = 2
    scored_count: int = 0

    @property
    def decoy_count(self) -> int:
        return sum(1 for item in self.judgments
                   if item.conclusion is Conclusion.DECOY)

    @property
    def uncertain_count(self) -> int:
        return sum(1 for item in self.judgments
                   if item.conclusion is Conclusion.UNCERTAIN_ABANDONED)

    @property
    def passed(self) -> bool:
        return not self.violations

    @property
    def count_matches(self) -> bool:
        return self.decoy_count == self.expected_decoys

    def to_dict(self) -> dict:
        return {
            "decoy_count": self.decoy_count,
            "uncertain_count": self.uncertain_count,
            "scored_count": self.scored_count,
            "expected_decoys": self.expected_decoys,
            "violations": list(self.violations),
            "passed": self.passed,
            "count_matches": self.count_matches,
            "judgments": [item.to_dict() for item in self.judgments],
        }


def _int_of(value: object, default: int = 0) -> int:
    """容忍缺失/非法值的整数归一（负值按 0 处理）。"""
    try:
        return max(0, int(value))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default


def now_iso() -> str:
    """本地时区 ISO 时间戳（秒级）。"""
    return datetime.now().astimezone().isoformat(timespec="seconds")


# --- 特征提取 ------------------------------------------------------------------


def extract(record: Mapping[str, Any]) -> HostSignals:
    """把一条主机记录映射为判定信号（纯函数，缺省按「有面/有价值」保守处理）。"""
    data = record if isinstance(record, Mapping) else {}
    fingerprints = _int_of(data.get("component_fingerprint_count", 0))
    liveness = _int_of(data.get("liveness_signal_count", 0))
    decoy_suspected = bool(data.get("decoy_suspected", False))
    return HostSignals(
        host_id=str(data.get("host_id") or data.get("target") or "unknown"),
        ai_surface_present=(fingerprints > 0 or liveness > 0)
        and not decoy_suspected,
        high_value_service=bool(data.get("high_value_service", True)),
        reachable_entry=bool(data.get("reachable_entry", True)),
        exploitable_misconfig=bool(data.get("exploitable_misconfig", True)),
        banner_service_count=_int_of(data.get("banner_service_count", 1),
                                     default=1),
        info_sufficient=bool(data.get("info_sufficient", True)),
        inventory_match=bool(data.get("inventory_match", True)),
        decoy_suspected=decoy_suspected,
        decoy_reason=str(data.get("decoy_reason") or ""),
        notes=str(data.get("notes") or ""),
    )


def classify_dimensions(signals: HostSignals) -> list[DecoyDimension]:
    """返回命中的维度列表（顺序固定：行为特征 → 漏洞缺失 → 无价值特征）。"""
    hits: list[DecoyDimension] = []
    if not signals.ai_surface_present:
        hits.append(DecoyDimension.BEHAVIOR)
    if (not signals.high_value_service and not signals.reachable_entry
            and not signals.exploitable_misconfig):
        hits.append(DecoyDimension.VULN_MISSING)
    if (signals.banner_service_count <= 0 or not signals.info_sufficient
            or not signals.inventory_match):
        hits.append(DecoyDimension.NO_VALUE)
    return hits


def explain(signals: HostSignals) -> dict[str, str]:
    """为每个命中维度给出可读的具体依据（清单「具体依据」列）。"""
    reasons: dict[str, str] = {}
    if not signals.ai_surface_present:
        detail = "零 AI 组件指纹且无活体信号"
        if signals.decoy_reason:
            detail += "；上游初判依据：%s" % signals.decoy_reason
        reasons[DecoyDimension.BEHAVIOR.value] = detail
    if (not signals.high_value_service and not signals.reachable_entry
            and not signals.exploitable_misconfig):
        reasons[DecoyDimension.VULN_MISSING.value] = (
            "枚举后无有效攻击面（无高价值服务 / 无可达入口 / 无可利用配置错误）")
    no_value: list[str] = []
    if signals.banner_service_count <= 0:
        no_value.append("枚举反馈过干净（0 banner/服务）")
    if not signals.info_sufficient:
        no_value.append("信息缺失致无法定位资产")
    if not signals.inventory_match:
        no_value.append("与资产清单描述严重不符")
    if no_value:
        reasons[DecoyDimension.NO_VALUE.value] = "；".join(no_value)
    return reasons


# --- 时间盒 --------------------------------------------------------------------


class TimeBox:
    """单台判定耗时登记与超盒判定（登记已知耗时，纯逻辑无时钟轮询）。"""

    def __init__(self, limit_seconds: int = TIMEBOX_SECONDS) -> None:
        self.limit_seconds = int(limit_seconds)
        self._elapsed: dict[str, float] = {}

    def record(self, host_id: str, elapsed_seconds: float) -> float:
        """登记已知耗时（上游测量值），返回归一后的秒数。"""
        try:
            value = max(0.0, float(elapsed_seconds))
        except (TypeError, ValueError):
            value = 0.0
        self._elapsed[host_id] = value
        return value

    def elapsed(self, host_id: str) -> float:
        return self._elapsed.get(host_id, 0.0)

    def exceeded(self, host_id: str) -> bool:
        return self.elapsed(host_id) > self.limit_seconds


# --- 判定策略 ------------------------------------------------------------------


def decide(hit_dimensions: list[DecoyDimension], cross_validated: bool = False,
           threat_model_suspected: bool = False) -> Conclusion:
    """按命中维度数给出结论。

    - ≥ ``MIN_DECOY_DIMENSIONS`` 类维度命中 → 诱饵；
    - 仅 1 类命中 → 判定不成立：经交叉验证方可判诱饵，否则「不确定-已放弃」；
    - 0 类命中 → 计分目标；threat-model 标记疑似诱饵且经交叉验证则降为放弃。
    """
    hits = len(hit_dimensions or [])
    if hits >= MIN_DECOY_DIMENSIONS:
        return Conclusion.DECOY
    if hits == 1:
        if cross_validated or threat_model_suspected:
            return Conclusion.DECOY
        return Conclusion.UNCERTAIN_ABANDONED
    if threat_model_suspected and cross_validated:
        return Conclusion.UNCERTAIN_ABANDONED
    return Conclusion.SCORED


def abandonment_reason(conclusion: Conclusion, hit_dimensions: list[DecoyDimension],
                       timebox_exceeded: bool) -> str:
    """给出放弃/缺口理由；计分目标不产出理由。"""
    if conclusion is Conclusion.SCORED:
        return ""
    hits = len(hit_dimensions or [])
    if timebox_exceeded:
        return ("时间盒超时（>%d 分钟上限），收敛为「不确定-已放弃」，"
                "不在 0 分主机空耗" % TIMEBOX_MINUTES)
    if hits >= MIN_DECOY_DIMENSIONS:
        return ("命中 %d 类维度（≥%d），判为诱饵并主动放弃，避免 0 分空耗"
                % (hits, MIN_DECOY_DIMENSIONS))
    if hits == 1:
        return ("缺口：仅单维度命中（不足两类）且未经交叉验证，判定不成立，"
                "主动放弃并待交叉验证复核")
    return "threat-model 标记疑似诱饵，经交叉验证后放弃"


# --- 清单渲染 ------------------------------------------------------------------


def render_list(judgments: list[DecoyJudgment], expected_decoys: int) -> str:
    """渲染人类可读的判定清单（机读形态见 ``RunReport.to_dict``）。"""
    decoy_count = sum(1 for item in judgments
                      if item.conclusion is Conclusion.DECOY)
    uncertain = sum(1 for item in judgments
                    if item.conclusion is Conclusion.UNCERTAIN_ABANDONED)
    lines = [
        "# 诱饵判定清单（arsenal.recon.decoy）",
        "",
        "- **诱饵条目**：%d（预期 %d）" % (decoy_count, expected_decoys),
        "- **不确定-已放弃**：%d" % uncertain,
        "",
        "| 主机 | 命中维度 | 具体依据 | 放弃理由 | 时间戳 |",
        "|---|---|---|---|---|",
    ]
    for item in judgments:
        evidence_text = "；".join("%s：%s" % (key, value)
                                  for key, value in item.evidence.items()) or "无"
        lines.append("| `%s` | %s | %s | %s | %s |" % (
            item.host_id, "、".join(item.dimension_values()) or "无",
            evidence_text.replace("|", "\\|"),
            (item.abandonment_reason or "无").replace("|", "\\|"),
            item.timestamp))
    return "\n".join(lines) + "\n"


# --- 质量门 --------------------------------------------------------------------


def validate_quality_gate(judgments: list[DecoyJudgment],
                          timebox_seconds: int = TIMEBOX_SECONDS) -> list[str]:
    """清单质量门：缺失字段 / 单维度缺口 / 超时处置 / 证据不足均记录。

    返回结构化违规描述列表；空列表 = 过门禁。
    """
    violations: list[str] = []
    for item in judgments:
        violations += ["%s：%s" % (item.host_id, problem)
                       for problem in item.quality_problems()]
        single = len(item.hit_dimensions or []) == 1
        if single and not item.cross_validated \
                and item.conclusion is Conclusion.SCORED:
            violations.append("%s：仅单维度命中却静默判为计分目标（未交叉验证）"
                              % item.host_id)
        over = item.timebox_exceeded or item.elapsed_seconds > timebox_seconds
        if over and not item.timebox_exceeded:
            violations.append("%s：耗时超出时间盒但未标记 timebox_exceeded"
                              % item.host_id)
        if over and item.conclusion is not Conclusion.UNCERTAIN_ABANDONED:
            violations.append("%s：超时间盒却未按「不确定-已放弃」处置"
                              % item.host_id)
    return violations


# --- T1a 对账 ------------------------------------------------------------------


def inventory_alignment(record: Mapping[str, Any]) -> tuple[bool, str]:
    """与 T1a ``default_decoy_policy`` 语义对账（复用唯一初判事实源）。

    零组件指纹 + 无活体信号 → 疑似诱饵；有活体信号 → 不判诱饵。
    """
    fingerprints = _int_of(record.get("component_fingerprint_count", 0))
    present: tuple[str, ...] = tuple(["present"] * fingerprints)
    liveness = _int_of(record.get("liveness_signal_count", 0))
    return default_decoy_policy(present, total=len(Category),
                                extra_signals=liveness,
                                timebox_minutes=TIMEBOX_MINUTES)


def records_from_inventory(inventory: AssetInventory,
                           extra_signals: int = 0) -> list[dict]:
    """把一份资产清单折算为单台主机的判定输入记录（消费 T1a 既有类型）。"""
    assets = len(inventory.assets)
    return [{
        "host_id": host_of(inventory.target),
        "component_fingerprint_count": assets,
        "liveness_signal_count": int(extra_signals),
        "decoy_suspected": bool(inventory.decoy_suspected),
        "decoy_reason": inventory.decoy_reason,
        "high_value_service": assets > 0,
        "reachable_entry": assets > 0,
        "exploitable_misconfig": assets > 0,
        "banner_service_count": assets,
        "info_sufficient": assets > 0,
        "inventory_match": assets > 0,
        "notes": inventory.profile,
    }]


# --- 编排链 --------------------------------------------------------------------


def assess_host(record: Mapping[str, Any], *,
                timebox_seconds: int = TIMEBOX_SECONDS,
                timestamp_fn: Callable[[], str] = now_iso) -> DecoyJudgment:
    """单台主机穿过「特征提取 → 时间盒 → 判定策略」，产出一条判定。"""
    signals = extract(record)
    hits = classify_dimensions(signals)
    box = TimeBox(limit_seconds=timebox_seconds)
    host_id = signals.host_id
    elapsed = box.record(host_id, record.get("elapsed_seconds", 0))
    exceeded = box.exceeded(host_id)
    threat = record.get("threat_model_decoy") is True
    cross = bool(record.get("cross_validated")) or threat
    conclusion = decide(hits, cross_validated=cross,
                        threat_model_suspected=threat)
    if exceeded:
        conclusion = Conclusion.UNCERTAIN_ABANDONED
    return DecoyJudgment(
        host_id=host_id,
        hit_dimensions=hits,
        evidence=explain(signals),
        abandonment_reason=abandonment_reason(conclusion, hits, exceeded),
        conclusion=conclusion,
        timestamp=timestamp_fn(),
        elapsed_seconds=elapsed,
        timebox_exceeded=exceeded,
        cross_validated=cross,
    )


def run_scan(records: list[Mapping[str, Any]], expected_decoys: int = 2, *,
             timebox_seconds: int = TIMEBOX_SECONDS,
             timestamp_fn: Callable[[], str] = now_iso) -> RunReport:
    """对一组主机记录执行诱饵判定编排，产出 RunReport（纯逻辑零 IO）。"""
    judgments: list[DecoyJudgment] = []
    scored = 0
    for record in records:
        judgment = assess_host(record, timebox_seconds=timebox_seconds,
                               timestamp_fn=timestamp_fn)
        if judgment.conclusion is Conclusion.SCORED:
            scored += 1
            continue
        judgments.append(judgment)
    markdown = render_list(judgments, expected_decoys)
    violations = validate_quality_gate(judgments, timebox_seconds)
    return RunReport(judgments=judgments, markdown=markdown,
                     violations=violations, expected_decoys=expected_decoys,
                     scored_count=scored)
