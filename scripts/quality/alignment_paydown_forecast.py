#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对齐债偿还节奏预测（R-06，GA-06）。

读取 ``docs/design/alignment/policy.json`` 的 ``paydown_cadence`` 量化承诺、
``baseline.json`` 的初始债务存量与 ``registry.json`` 的当前判定状态，输出：

1. 已偿还量（初始债务 − 当前 DEVIATION）与按月度下限应偿还量的对比；
2. 距基线到期（``baseline.expires_on``）的缺口预测。

本脚本**只报告、不阻断**（退出码恒为 0，配置错误为 2）；是否按节奏推进由
迭代汇总与治理演进回路（docs/agents/requirement-intake.md §4）裁决。

用法：
  python scripts/quality/alignment_paydown_forecast.py --root .
  python scripts/quality/alignment_paydown_forecast.py --root . --json .reports/alignment-paydown-forecast.json
"""
from __future__ import annotations

import argparse
import json
import sys
from calendar import monthrange
from datetime import date
from pathlib import Path
from typing import Any

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

POLICY_REL = "docs/design/alignment/policy.json"
BASELINE_REL = "docs/design/alignment/baseline.json"
REGISTRY_REL = "docs/design/alignment/registry.json"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def count_deviation(registry: dict[str, Any]) -> int:
    items = registry.get("items", [])
    return sum(1 for item in items
               if item.get("evaluation", {}).get("status") == "DEVIATION")


def months_between(start: date, end: date) -> int:
    """返回 [start, end) 内的完整自然月数（不足一月不计）。"""
    if end <= start:
        return 0
    months = (end.year - start.year) * 12 + (end.month - start.month)
    if end.day < start.day:
        months -= 1
    return max(months, 0)


def months_left_inclusive(end: date, today: date) -> int:
    """返回 [today, end] 覆盖的自然月数（含起止月，至少 0）。"""
    if end < today:
        return 0
    months = (end.year - today.year) * 12 + (end.month - today.month) + 1
    return max(months, 0)


def build_forecast(policy: dict[str, Any], baseline: dict[str, Any],
                   registry: dict[str, Any], today: date) -> dict[str, Any]:
    cadence = policy["paydown_cadence"]
    per_min = int(cadence["per_period_min"])
    start = date.fromisoformat(str(cadence["start_on"]))
    deadline = date.fromisoformat(str(policy["baseline"]["expires_on"]))

    initial_debt = int(baseline.get("deviation_count", 0))
    current_debt = count_deviation(registry)
    paid = max(initial_debt - current_debt, 0)

    elapsed_months = months_between(start, today)
    required_to_date = per_min * elapsed_months
    remaining_months = months_left_inclusive(deadline, today)
    required_total_by_deadline = per_min * months_between(start, deadline) + per_min
    projected_gap = max(current_debt - max(required_total_by_deadline - paid, 0), 0)

    return {
        "generated_for": today.isoformat(),
        "cadence": {"period": cadence["period"], "per_period_min": per_min,
                    "start_on": cadence["start_on"]},
        "deadline": deadline.isoformat(),
        "initial_debt": initial_debt,
        "current_debt": current_debt,
        "paid": paid,
        "elapsed_months": elapsed_months,
        "required_to_date": required_to_date,
        "on_track": paid >= required_to_date,
        "remaining_months": remaining_months,
        "required_total_by_deadline": required_total_by_deadline,
        "projected_unpayable_gap_at_deadline": projected_gap,
    }


def render_markdown(forecast: dict[str, Any]) -> str:
    on_track = "是" if forecast["on_track"] else "否（落后于节奏）"
    gap = forecast["projected_unpayable_gap_at_deadline"]
    lines = [
        "# 对齐债偿还节奏预测（R-06）", "",
        f"- 统计日：{forecast['generated_for']}；基线到期：{forecast['deadline']}",
        f"- 初始债务：{forecast['initial_debt']} 条；当前 DEVIATION：{forecast['current_debt']} 条；"
        f"已偿还：{forecast['paid']} 条",
        f"- 节奏：每{forecast['cadence']['period']}≥{forecast['cadence']['per_period_min']} 条"
        f"（自 {forecast['cadence']['start_on']} 起，已过 {forecast['elapsed_months']} 个完整月，"
        f"应偿还 {forecast['required_to_date']} 条）",
        f"- 是否跟上节奏：**{on_track}**",
        f"- 到期预测：剩余 {forecast['remaining_months']} 个计费月，按当前下限累计应偿还 "
        f"{forecast['required_total_by_deadline']} 条；"
        f"预计到期时仍有 **{gap} 条**未偿还缺口（下限口径）",
        "", "> 本报告只量化承诺执行情况；处置动作由治理演进回路裁决"
        "（docs/agents/requirement-intake.md §4）。",
    ]
    return "\n".join(lines) + "\n"


def main_with_args(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="alignment debt paydown forecast")
    parser.add_argument("--root", default=".", help="repository root")
    parser.add_argument("--json", default="",
                        help="JSON 报告输出路径（默认 .reports/alignment-paydown-forecast.json）")
    parser.add_argument("--today", default="",
                        help="统计基准日（ISO，仅供测试注入）")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    paths = {"policy": root / POLICY_REL, "baseline": root / BASELINE_REL,
             "registry": root / REGISTRY_REL}
    missing = [name for name, path in paths.items() if not path.is_file()]
    if missing:
        print(f"[paydown-forecast] 缺少输入文件：{', '.join(missing)}", file=sys.stderr)
        return 2

    policy = load_json(paths["policy"])
    baseline = load_json(paths["baseline"])
    registry = load_json(paths["registry"])
    if "paydown_cadence" not in policy:
        print("[paydown-forecast] policy.json 未配置 paydown_cadence（R-06 未落地或已退役）",
              file=sys.stderr)
        return 2

    today = date.fromisoformat(args.today) if args.today else date.today()
    forecast = build_forecast(policy, baseline, registry, today)

    out_dir = root / ".reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = Path(args.json) if args.json else out_dir / "alignment-paydown-forecast.json"
    if not json_path.is_absolute():
        json_path = root / json_path
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(forecast, ensure_ascii=False, indent=2) + "\n",
                         encoding="utf-8", newline="\n")

    md_path = json_path.with_suffix(".md")
    md_path.write_text(render_markdown(forecast), encoding="utf-8", newline="\n")

    if not forecast["on_track"]:
        print(f"[paydown-forecast] WARN：已偿还 {forecast['paid']} 条，"
              f"低于节奏要求 {forecast['required_to_date']} 条——按治理演进回路升级处置",
              file=sys.stderr)
    print(f"[paydown-forecast] debt={forecast['current_debt']} paid={forecast['paid']} "
          f"required_to_date={forecast['required_to_date']} "
          f"deadline_gap={forecast['projected_unpayable_gap_at_deadline']} "
          f"report={md_path.relative_to(root)}")
    return 0


def main() -> int:
    return main_with_args(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
