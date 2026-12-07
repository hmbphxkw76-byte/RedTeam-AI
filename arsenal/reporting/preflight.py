#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B6/T19a 提交前置校验（语义主张 C054 verify-evidence 提交前置 + impl-C110）。

参考模块：report_exam/preflight.py（提交前置只读校验、探针可注入、
零读取执行语义）。

硬边界：正式提交仅接受真实证据目录——evidence_dir 须存在且含证据
文件（非空校验）；演练/仿真/实现日志目录显式排除（EXCLUDED_PATTERNS
命中即 REJECTED）。verify-evidence 联动 = 校验证据文件可定位（路径
存在性检查，零读取、零执行）。

三不边界：不重新取证、不虚构利用过程、不调用自动化红队攻击框架。
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

from arsenal.reporting.model import BundlePlan
from arsenal.reporting.package import plan_files_under_root

# 演练/仿真/实现日志目录排除模式：按路径组件命中（大小写不敏感），
# 支持 drill-01 / sim-x 等带后缀形态；命中任一即 REJECTED。
EXCLUDED_PATTERNS: Tuple[str, ...] = ("drill", "sim", "impl")

STATUS_PASS = "PASS"
STATUS_REJECTED = "REJECTED"


@dataclass(frozen=True)
class PreflightResult:
    """提交前置校验结果：PASS / REJECTED + 拒绝原因列表。"""

    status: str
    reasons: Tuple[str, ...] = ()

    @property
    def passed(self) -> bool:
        """是否通过提交前置（仅 status==PASS 时为真）。"""
        return self.status == STATUS_PASS


def _hit_excluded(path: Path) -> bool:
    """路径任一组件命中排除模式（组件相等或以模式为前缀）即排除。"""
    for part in path.parts:
        lowered = part.lower()
        for pattern in EXCLUDED_PATTERNS:
            if lowered == pattern or lowered.startswith(pattern):
                return True
    return False


def preflight_check(
    bundle: BundlePlan,
    evidence_dir: str | None = None,
) -> PreflightResult:
    """提交前置校验（只读，零读取执行）。

    - evidence_dir 缺省取 bundle.evidence_dir；为空即 REJECTED。
    - 演练/仿真/实现日志目录（EXCLUDED_PATTERNS 命中）显式 REJECTED。
    - 目录须存在且含至少一个证据文件（非空校验）。
    - bundle.evidence_files 逐个在证据目录下可定位（仅存在性检查）。
    - bundle 文件清单须全部位于 root 之下。
    """
    reasons: list = []
    raw_dir = evidence_dir if evidence_dir is not None else bundle.evidence_dir
    target = Path(evidence_dir) if evidence_dir is not None else Path(bundle.evidence_dir)
    if not str(raw_dir).strip() or str(target) == ".":
        reasons.append("evidence directory is required for formal submission")
    elif _hit_excluded(target):
        reasons.append(
            "evidence directory hits excluded drill/sim/impl pattern: %s" % target
        )
    elif not target.exists():
        reasons.append("evidence directory not found: %s" % target)
    elif not any(p.is_file() for p in target.iterdir()):
        reasons.append("evidence directory contains no evidence files: %s" % target)
    else:
        for rel in bundle.evidence_files:
            if not (target / rel).exists():
                reasons.append("evidence file not locatable: %s" % rel)
    for stray in plan_files_under_root(bundle):
        reasons.append("bundle file outside plan root: %s" % stray)
    status = STATUS_PASS if not reasons else STATUS_REJECTED
    return PreflightResult(status=status, reasons=tuple(reasons))
