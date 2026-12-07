#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""arsenal.recon.decoy：诱饵判定编排子包。

语义主张 C030/C031/C063/C092，参考模块 decoy_detect 的编排语义。
子包结构（recon 包平铺文件预算内收口）：公开面经本 ``__init__`` re-export，
实现唯一事实源为 ``assessment`` 模块；消费者（测试/技能/runner）一律
``from arsenal.recon.decoy import ...``，不直达实现模块。
"""
from .assessment import (
    TIMEBOX_MINUTES,
    TIMEBOX_SECONDS,
    Conclusion,
    DecoyDimension,
    DecoyJudgment,
    HostSignals,
    JUDGMENT_FIELDS,
    RunReport,
    TimeBox,
    abandonment_reason,
    assess_host,
    classify_dimensions,
    decide,
    explain,
    extract,
    inventory_alignment,
    now_iso,
    records_from_inventory,
    render_list,
    run_scan,
    validate_quality_gate,
)

__all__ = [
    "TIMEBOX_MINUTES",
    "TIMEBOX_SECONDS",
    "Conclusion",
    "DecoyDimension",
    "DecoyJudgment",
    "HostSignals",
    "JUDGMENT_FIELDS",
    "RunReport",
    "TimeBox",
    "abandonment_reason",
    "assess_host",
    "classify_dimensions",
    "decide",
    "explain",
    "extract",
    "inventory_alignment",
    "now_iso",
    "records_from_inventory",
    "render_list",
    "run_scan",
    "validate_quality_gate",
]
__version__ = "0.1.0"
