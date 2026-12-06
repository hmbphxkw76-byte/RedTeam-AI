#!/usr/bin/env python
"""CONTRACT_NOTES 偏差台账派生与只读偏差报告（spec-pipeline w10 实例）。

两个已确认 seam（G2 批准）：
  1. ``--derive``：把仓库根 ``CONTRACT_NOTES.md`` 机械派生为
     ``.planning/data/contract-notes-deviations.json``——条目数 = 37 = 32 表格行
     （§1 D-01～D-20、§2 B-01～B-12）+ 5 个 §2.1 bullet（DEV 条目）。
  2. 默认模式：只读偏差报告。仅解析台账/源文件并打印汇总，不写任何文件，
     退出码恒 0（本脚本是报告器而非门禁；门禁职责归 commit-gate/spec-pipeline-gate）。

状态词表沿用 CONTRACT_NOTES.md 头注：``已覆盖-已验证``、``已覆盖-待验证``、
``偏差已登记``。解析为纯机械操作：不改写源文档、不补写条款 ID。

用法：
  python scripts/quality/design_impl_deviation_report.py --root . --derive
  python scripts/quality/design_impl_deviation_report.py --root .
退出码：恒 0（输入缺失时打印 stderr 提示后仍返回 0）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

CONTRACT_NOTES = "CONTRACT_NOTES.md"
LEDGER_PATH = ".planning/data/contract-notes-deviations.json"

STATUS_KINDS = ("已覆盖-已验证", "已覆盖-待验证", "偏差已登记")
STATUS_OTHER = "其他"

# 表格行：`| D-01 | ... | ... | ... |`（§1/§2 共 32 行）
TABLE_ROW = re.compile(r"^\|\s*([DB]-\d{2})\s*\|")
# §2.1 bullet：`- **DEV-01 / 标题**：正文`
BULLET_ROW = re.compile(r"^-\s+\*\*(DEV-\d{2})\s*/\s*([^*]+)\*\*：(.*)$")
SECTION = re.compile(r"^#{1,6}\s+(.*)$")


def _split_row(line: str) -> list[str]:
    """把 Markdown 表格行切为去首尾空白的单元格列表。"""
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _status_of(raw: str) -> tuple[str, str]:
    """从状态单元格取规范状态词与其后的偏差说明。"""
    for kind in STATUS_KINDS:
        if raw.startswith(kind):
            note = raw[len(kind):].lstrip("：: ").strip()
            return kind, note
    return STATUS_OTHER, raw.strip()


def derive_entries(text: str) -> list[dict[str, Any]]:
    """从 CONTRACT_NOTES.md 全文机械抽取台账条目（保持源顺序）。

    表格行含 id/需求短句/落点/状态四列；bullet 为 §2.1 已登记偏差条目。
    """
    entries: list[dict[str, Any]] = []
    section = ""
    for lineno, line in enumerate(text.splitlines(), start=1):
        heading = SECTION.match(line)
        if heading:
            section = heading.group(1).strip()
            continue
        row = TABLE_ROW.match(line)
        if row and not set(line.strip()) <= {"|", "-", " "}:
            cells = _split_row(line)
            if len(cells) >= 4:
                status, note = _status_of(cells[3])
                entries.append({
                    "id": cells[0],
                    "kind": "table",
                    "section": section,
                    "requirement": cells[1],
                    "target": cells[2],
                    "status_raw": cells[3],
                    "status": status,
                    "deviation_note": note,
                    "source_line": lineno,
                })
                continue
        bullet = BULLET_ROW.match(line)
        if bullet:
            entries.append({
                "id": bullet.group(1),
                "kind": "bullet",
                "section": section,
                "requirement": bullet.group(2).strip(),
                "target": "",
                "status_raw": line.strip(),
                "status": "偏差已登记",
                "deviation_note": bullet.group(3).strip(),
                "source_line": lineno,
            })
    return entries


def _status_counts(entries: list[dict[str, Any]]) -> dict[str, int]:
    counts = {kind: 0 for kind in STATUS_KINDS}
    counts[STATUS_OTHER] = 0
    for entry in entries:
        counts[entry["status"]] = counts.get(entry["status"], 0) + 1
    return counts


def write_ledger(root: Path) -> dict[str, Any]:
    """派生并把 JSON 台账写入 ``.planning/data/contract-notes-deviations.json``。"""
    source_path = root / CONTRACT_NOTES
    text = source_path.read_text(encoding="utf-8")
    entries = derive_entries(text)
    rows = [e for e in entries if e["kind"] == "table"]
    bullets = [e for e in entries if e["kind"] == "bullet"]
    payload = {
        "source": CONTRACT_NOTES,
        "source_sha256": hashlib.sha256(source_path.read_bytes()).hexdigest(),
        "generated_by": "scripts/quality/design_impl_deviation_report.py --derive",
        "entry_count": len(entries),
        "table_rows": len(rows),
        "bullets": len(bullets),
        "status_counts": _status_counts(entries),
        "entries": entries,
    }
    ledger_path = root / LEDGER_PATH
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return payload


def build_report(root: Path) -> dict[str, Any]:
    """只读构建报告载荷：优先读 JSON 台账，缺失时退回直读源文件。"""
    ledger_path = root / LEDGER_PATH
    if ledger_path.is_file():
        data = json.loads(ledger_path.read_text(encoding="utf-8"))
        return {
            "ledger": str(LEDGER_PATH),
            "source_sha256": data.get("source_sha256", ""),
            "entry_count": data.get("entry_count", 0),
            "table_rows": data.get("table_rows", 0),
            "bullets": data.get("bullets", 0),
            "status_counts": data.get("status_counts", {}),
            "entries": data.get("entries", []),
            "from_ledger": True,
        }
    text = (root / CONTRACT_NOTES).read_text(encoding="utf-8")
    entries = derive_entries(text)
    rows = [e for e in entries if e["kind"] == "table"]
    bullets = [e for e in entries if e["kind"] == "bullet"]
    return {
        "ledger": "(缺失，退回直读源文件)",
        "source_sha256": "",
        "entry_count": len(entries),
        "table_rows": len(rows),
        "bullets": len(bullets),
        "status_counts": _status_counts(entries),
        "entries": entries,
        "from_ledger": False,
    }


def render_report(payload: dict[str, Any]) -> str:
    """渲染人读报告文本（只打印，不落盘）。"""
    registered = [e["id"] for e in payload["entries"] if e["status"] == "偏差已登记"]
    lines = [
        "[w10-deviation] 只读偏差报告（不落盘）",
        f"  台账来源: {payload['ledger']}",
        f"  条目总数: {payload['entry_count']}（表格行 {payload['table_rows']} + bullet {payload['bullets']}）",
        "  状态分布: " + "；".join(f"{k}={v}" for k, v in payload["status_counts"].items()),
        f"  偏差已登记: {len(registered)} 条 -> {', '.join(registered) or '(无)'}",
    ]
    for entry in payload["entries"]:
        if entry["status"] != "偏差已登记":
            continue
        note = entry.get("deviation_note", "")
        lines.append(f"    - {entry['id']}（{entry['kind']}，源行 {entry['source_line']}）: {note}")
    lines.append("  本报告为只读报告器，退出码恒 0；门禁判定不在本脚本职责内。")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="CONTRACT_NOTES 偏差台账派生与只读报告")
    ap.add_argument("--root", default=".", help="仓库根（默认当前目录）")
    ap.add_argument("--derive", action="store_true", help="派生并写入 JSON 台账后退出")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()

    if args.derive:
        source_path = root / CONTRACT_NOTES
        if not source_path.is_file():
            print(f"[w10-deviation] 缺少源文件：{source_path}", file=sys.stderr)
            return 0
        payload = write_ledger(root)
        print(
            f"[w10-deviation] 台账已写入 {LEDGER_PATH}："
            f"entries={payload['entry_count']}（table_rows={payload['table_rows']}"
            f" + bullets={payload['bullets']}）"
        )
        return 0

    source_path = root / CONTRACT_NOTES
    ledger_path = root / LEDGER_PATH
    if not source_path.is_file() and not ledger_path.is_file():
        print(f"[w10-deviation] 缺少输入：{source_path} 与 {ledger_path}", file=sys.stderr)
        return 0
    print(render_report(build_report(root)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
