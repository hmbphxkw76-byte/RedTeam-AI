#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GE-07: G9 台账骨架与 F7 收口摘要机械预填（人工补证据与核验等式）。"""
from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path
from typing import Any, Sequence

COLUMNS = ("条款 ID", "源文档定位", "spec 条目", "ticket", "实现/测试落点", "证据产物", "Gate", "状态")
SUMMARY_MARKER = "## 收口摘要"


def skeleton(clauses: Sequence[str], tickets: Sequence[dict[str, Any]], source_hash: str = "") -> str:
    """按 spec-impl §3 列结构生成 G9 台账骨架；证据留空、状态未覆盖。"""
    by_clause: dict[str, list[str]] = {}
    for ticket in tickets:
        for clause in ticket.get("clauses", []):
            by_clause.setdefault(str(clause), []).append(str(ticket.get("id", "")))
    lines = [
        "# 覆盖对账台账（G9 预填骨架）",
        "",
        f"> 源文档哈希：{source_hash or '<待补>'} ｜ 生成时间："
        + datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "> 证据列与核验等式由人工补填；本骨架不替代源文档。",
        "",
        "| " + " | ".join(COLUMNS) + " |",
        "|" + "|".join(["---"] * len(COLUMNS)) + "|",
    ]
    for clause in clauses:
        ids = ", ".join(by_clause.get(str(clause), [])) or "<待补>"
        lines.append(
            f"| {clause} | <待补> | <待补> | {ids} | <待补> | <待补> | <待补> | 未覆盖 |"
        )
    lines.append(f"\n条款 {len(clauses)} 条；ticket {len(tickets)} 张；未覆盖 {len(clauses)}（待人工核验后收敛为 0）。")
    return "\n".join(lines) + "\n"


def append_summary(card: Path, out: Path) -> Path:
    """F7 收口摘要 append-only 追加；不改写既有行。"""
    text = card.read_text(encoding="utf-8", errors="replace")
    marker = text.find(SUMMARY_MARKER)
    body = text[marker:].strip() if marker >= 0 else text.strip()
    out.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    with out.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(f"\n<!-- {stamp} | source={card.name} | append-only -->\n{body}\n")
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="GE-07 G9 ledger skeleton prefill")
    parser.add_argument("--clauses", required=True, help="comma-separated clause ids")
    parser.add_argument("--tickets", default="", help="optional JSON path: [{'id':..,'clauses':[..]}]")
    parser.add_argument("--source-hash", default="", help="source document sha256 (or prefix)")
    parser.add_argument("--out", required=True, help="ledger skeleton output path")
    args = parser.parse_args(argv)
    tickets = json.loads(Path(args.tickets).read_text(encoding="utf-8")) if args.tickets else []
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        skeleton([c.strip() for c in args.clauses.split(",") if c.strip()], tickets, args.source_hash),
        encoding="utf-8", newline="\n",
    )
    print(f"[ledger-prefill] {out} clauses={len(args.clauses.split(','))} tickets={len(tickets)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
