#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""将单次 commit-gate 报告的规则命中计数追加到 append-only 台账（子方案 B）。

输入：.reports/commit-gate-report.json（由 commit_gate.py 生成）
输出：docs/agents/reports/gate-rule-hits.jsonl 追加一行 {"ts", "rule", "hits", "branch", "event"}

只统计 status=FAIL 的规则命中（PASS 为放行不计入零命中判据的消耗），
每条规则一行记录，供 B2「连续 2 期月度审计零命中 → 退役候选」消费。
本脚本只追加，不修改历史行（遵循 ADR-005 追加式分类 + ADR-006 行数顺序不变）。
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
except AttributeError:
    pass

REPORT = ".reports/commit-gate-report.json"
LEDGER = "docs/agents/reports/gate-rule-hits.jsonl"


def now_iso() -> str:
    return datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()


def record(root: Path, ts: str, branch: str, report: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for check in report.get("checks", []):
        rule = check.get("rule", "")
        status = check.get("status", "")
        if not rule or status == "SKIP":
            continue
        rows.append({
            "ts": ts,
            "event": "gate-hit",
            "rule": rule,
            "hits": 1 if status in ("FAIL", "WARN") else 0,
            "status": status,
            "branch": branch,
        })
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description="追加门禁命中计数台账（append-only）")
    ap.add_argument("--root", default=".")
    ap.add_argument("--branch", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    root = Path(args.root).resolve()
    report_path = root / REPORT
    if not report_path.exists():
        print(f"[record-gate-hits] missing {REPORT}", file=sys.stderr)
        return 2
    report = json.loads(report_path.read_text(encoding="utf-8"))
    ts = report.get("generated_at") or now_iso()
    rows = record(root, ts, args.branch or report.get("branch", ""), report)
    ledger = root / LEDGER
    ledger.parent.mkdir(parents=True, exist_ok=True)
    if args.dry_run:
        print(f"[record-gate-hits] dry-run: {len(rows)} rows")
    else:
        with ledger.open("a", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"[record-gate-hits] appended {len(rows)} rows to {LEDGER}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
