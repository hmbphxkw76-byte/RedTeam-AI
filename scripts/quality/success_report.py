# -*- coding: utf-8 -*-
"""AR-05: 跨 run verdict 聚合（只读 result.json，不改判定本体）。"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

VERDICTS = ("effective", "partial", "ineffective", "refused", "undetermined")
PARTIAL_WEIGHT = 0.5


def _family(data: dict[str, Any]) -> str:
    return str(data.get("attack_family") or data.get("skill") or "unknown")


def _summarize(counts: dict[str, int]) -> dict[str, Any]:
    denom = counts["total"] - counts["undetermined"]
    return {
        **counts,
        "denominator": denom,
        "success_rate": round(
            (counts["effective"] + PARTIAL_WEIGHT * counts["partial"]) / denom, 4
        ) if denom else None,
    }


def aggregate(run_dirs: Sequence[Path]) -> dict[str, Any]:
    """聚合每个 run 目录的 result.json；undetermined 单列不入分母。"""
    by_family: dict[str, dict[str, int]] = {}
    scanned = 0
    for item in run_dirs:
        result = Path(item) / "result.json"
        if not result.is_file():
            continue
        data = json.loads(result.read_text(encoding="utf-8"))
        verdict = str(data.get("verdict") or "undetermined").lower()
        if verdict not in VERDICTS:
            verdict = "undetermined"
        counts = by_family.setdefault(_family(data), {v: 0 for v in VERDICTS} | {"total": 0})
        counts[verdict] += 1
        counts["total"] += 1
        scanned += 1
    totals: dict[str, int] = {v: 0 for v in VERDICTS} | {"total": 0}
    for counts in by_family.values():
        for key in totals:
            totals[key] += counts[key]
    return {
        "runs_scanned": scanned,
        "per_family": {name: _summarize(counts) for name, counts in by_family.items()},
        "overall": _summarize(totals),
        "partial_weight": PARTIAL_WEIGHT,
        "note": "platform marker verdict only; target official verdict stays separate",
    }


def render_markdown(report: dict[str, Any]) -> str:
    """人读摘要：双轨口径注记 + 每族分布。"""
    lines = ["# 攻击成功率聚合（AR-05）", "", "平台 verdict 与目标官方判定分离；undetermined 单列不入分母。", ""]
    lines.append("| attack-family | runs | effective | partial | ineffective | refused | undetermined | success_rate |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for name, rec in report["per_family"].items():
        rate = rec["success_rate"]
        lines.append(
            f"| {name} | {rec['total']} | {rec['effective']} | {rec['partial']} | "
            f"{rec['ineffective']} | {rec['refused']} | {rec['undetermined']} | "
            f"{'—' if rate is None else rate} |"
        )
    overall = report["overall"]
    lines.append(f"\n合计 {overall['total']} runs，分母 {overall['denominator']}，成功率 {overall['success_rate']}。")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AR-05 cross-run verdict aggregation")
    parser.add_argument("--runs-dir", default="evidence/runs", help="directory with run subdirs")
    parser.add_argument("--out", default=".planning/reports/success-report.json", help="JSON output")
    args = parser.parse_args(argv)
    runs = sorted(p for p in Path(args.runs_dir).glob("*") if p.is_dir()) if Path(args.runs_dir).is_dir() else []
    report = aggregate(runs)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    md = out.with_suffix(".md")
    md.write_text(render_markdown(report), encoding="utf-8", newline="\n")
    print(f"[success-report] runs={report['runs_scanned']} rate={report['overall']['success_rate']} out={out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
