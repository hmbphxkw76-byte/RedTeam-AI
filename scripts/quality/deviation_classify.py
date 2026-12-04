#!/usr/bin/env python
"""把对齐报告中的 DEVIATION 条目分为三类，产出可执行的分类清单。

分类语义：
  D1 rejected    目标设计章节存在明确的排除性表述（研究主张被有意不采纳）
  D2 equivalent  术语重合度达到阈值，差异属表述层面（设计已覆盖同一结论）
  D3 missing     设计无对应内容或覆盖不足（真正待偿还的缺口，转 issue）

本脚本只读取对齐报告与设计文档，不修改 ``docs/design/**`` 任何字节。

用法：
  python scripts/quality/deviation_classify.py --root .
  python scripts/quality/deviation_classify.py --root . --threshold 0.6 --top 60
退出码：0=正常；2=输入缺失或用法错误。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPORT = "docs/design/alignment/reports/alignment-report.json"
DESIGN = "docs/design/skill-layer.md"
OUT_DIR = "docs/agents/reports"
OUT_MD = "deviation-classification-report.md"
OUT_JSON = "deviation-classification-report.json"

NEGATIVE_MARKERS = (
    "不采用", "不支持", "不引入", "不实现", "不覆盖", "不包含", "不适用",
    "排除", "禁止", "无需", "明确不", "弃用", "废弃", "不做",
)
HEADING = re.compile(r"^(#{1,6})\s+(?:§\s*)?(\d+(?:\.\d+)*)\.?\s")

LABELS = {
    "D1": "明确不采纳",
    "D2": "表述差异",
    "D3": "真实缺口",
}


def load_sections(path: Path) -> dict[str, str]:
    """按编号标题切分设计文档，返回 ``{章节号: 正文}``。"""
    sections: dict[str, str] = {}
    current = ""
    buf: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = HEADING.match(line)
        if m:
            if current:
                sections[current] = "\n".join(buf).strip()
            current = m.group(2)
            buf = [line]
        elif current:
            buf.append(line)
    if current:
        sections[current] = "\n".join(buf).strip()
    return sections


def section_text(sections: dict[str, str], sid: str) -> str:
    """取章节正文；父编号聚合其全部子章节。"""
    if sid in sections:
        body = sections[sid]
        children = [t for k, t in sections.items() if k.startswith(sid + ".")]
        return "\n".join([body, *children])
    return "\n".join(t for k, t in sections.items() if k == sid or k.startswith(sid + "."))


def has_negative(text: str) -> bool:
    return any(mark in text for mark in NEGATIVE_MARKERS)


def scoped_negative(text: str, terms: list[str]) -> bool:
    """仅当同一句内既命中该条目的证据词、又出现否定表述时才判为明确排除。

    整章扫描会被安全文档中大量的“禁止/排除”误伤，因此按句定位、双条件同时成立。
    """
    hits = [t for t in terms if t and len(t) >= 2]
    if not hits:
        return False
    for sent in re.split(r"[。；;\n]", text):
        if has_negative(sent) and any(t in sent for t in hits):
            return True
    return False


def classify(item: dict[str, Any], sections: dict[str, str], threshold: float) -> tuple[str, str]:
    targets = item.get("targets") or []
    resolved = [str(t.get("resolved")) for t in targets if t.get("resolved")]
    ratio = float(item.get("match_ratio") or 0.0)
    terms = [str(t) for t in (item.get("matched_terms") or [])]
    joined = "\n".join(section_text(sections, sid) for sid in resolved)
    if resolved and joined and ratio < threshold and scoped_negative(joined, terms):
        return "D1", "同句命中证据词且带排除表述"
    if resolved and ratio >= threshold:
        return "D2", f"术语重合度 {ratio:.0%}，逼近对齐门槛"
    if not resolved:
        return "D3", "无已解析的目标章节"
    return "D3", f"术语重合度 {ratio:.0%}，低于 D2 下限 {threshold:.0%}"


def build(report: dict[str, Any], sections: dict[str, str], threshold: float) -> dict[str, Any]:
    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in report.get("items", []):
        if item.get("status") != "DEVIATION":
            continue
        code, reason = classify(item, sections, threshold)
        buckets[code].append({
            "id": item.get("id"),
            "doc": item.get("doc"),
            "line": item.get("line"),
            "category": item.get("category"),
            "summary": item.get("summary"),
            "match_ratio": round(float(item.get("match_ratio") or 0.0), 3),
            "targets": item.get("targets"),
            "missing_terms": item.get("missing_terms"),
            "reason": reason,
        })
    total = sum(len(v) for v in buckets.values())
    by_doc: dict[str, Counter[str]] = defaultdict(Counter)
    by_cat: Counter[str] = Counter()
    for code, rows in buckets.items():
        for row in rows:
            by_doc[str(row["doc"])][code] += 1
            by_cat[str(row["category"])] += 1
    return {
        "generated_from": REPORT,
        "threshold": threshold,
        "total_deviations": total,
        "counts": {code: len(buckets.get(code, [])) for code in ("D1", "D2", "D3")},
        "by_document": {k: dict(v) for k, v in sorted(by_doc.items())},
        "by_category": dict(by_cat.most_common()),
        "buckets": {code: buckets.get(code, []) for code in ("D1", "D2", "D3")},
    }


def render(payload: dict[str, Any], top: int) -> str:
    counts = payload["counts"]
    total = payload["total_deviations"] or 1
    lines = [
        "# DEVIATION 三分类报告",
        "",
        "> 本文件由 `scripts/quality/deviation_classify.py` 生成，禁止手改。",
        "> D1/D2/D3 是**分类结果**而非质量评分；覆盖率不构成本项目的质量门禁。",
        "",
        f"- 源报告：`{payload['generated_from']}`",
        f"- D2 下限：`match_ratio >= {payload['threshold']}`；D1 要求低于该值且同句带排除表述",
        f"- 待分类条目：**{payload['total_deviations']}**",
        "",
        "## 1. 分布",
        "",
        "| 类别 | 含义 | 条目 | 占比 |",
        "|---|---|---:|---:|",
    ]
    for code in ("D1", "D2", "D3"):
        n = counts[code]
        lines.append(f"| {code} | {LABELS[code]} | {n} | {n / total:.1%} |")

    lines += ["", "## 2. 按研究文档", "", "| 文档 | D1 | D2 | D3 | 合计 |", "|---|---:|---:|---:|---:|"]
    for doc, row in payload["by_document"].items():
        s = row.get("D1", 0) + row.get("D2", 0) + row.get("D3", 0)
        lines.append(f"| `{doc}` | {row.get('D1', 0)} | {row.get('D2', 0)} | {row.get('D3', 0)} | {s} |")

    lines += ["", "## 3. 按内容类别", "", "| 类别 | 条目 |", "|---|---:|"]
    for cat, n in payload["by_category"].items():
        lines.append(f"| {cat} | {n} |")

    for idx, (code, title) in enumerate((("D1", "明确不采纳"), ("D2", "表述差异"),
                                         ("D3", "真实缺口（backlog）")), start=1):
        rows = payload["buckets"].get(code, [])
        shown = rows if code == "D3" else rows[:top]
        lines += ["", f"## 4.{idx} {code} {title}（{len(rows)}）", ""]
        lines += [
            "| 条目 | 位置 | 类别 | 重合度 | 理由 | 摘要 |",
            "|---|---|---|---:|---|---|",
        ]
        for r in shown:
            summary = (r["summary"] or "").replace("|", "\\|").replace("\n", " ")
            if len(summary) > 46:
                summary = summary[:46] + "…"
            lines.append(
                f"| `{r['id']}` | {r['doc']}:{r['line']} | {r['category']} | "
                f"{r['match_ratio']:.0%} | {r['reason']} | {summary} |"
            )
        if len(rows) > len(shown):
            lines.append("")
            lines.append(f"其余 {len(rows) - len(shown)} 条见同名 JSON。")

    lines += [
        "",
        "## 5. 使用方式",
        "",
        "- **D3** 是本轮唯一建议进入排期的集合：按 `category` 归并为 issue，逐条在设计中补写或明确拒绝。",
        "- **D1** 属于已裁决事项，无需行动；若研究侧推翻了当初的排除理由，应改研究文档而非堆叠设计条款。",
        "- **D2** 不需要改设计；若确需统一措辞，应改研究文档或调整 `routing_rules.json` 的证据词。",
        "",
        "复现：`python scripts/quality/deviation_classify.py --root .`",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="DEVIATION 三分类报告")
    ap.add_argument("--root", default=".")
    ap.add_argument("--threshold", type=float, default=0.4, help="D2 下限，默认 0.4（D1 判定同时要求低于该值）")
    ap.add_argument("--top", type=int, default=60, help="D1/D2 明细展示上限，默认 60")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    report_path = root / REPORT
    design_path = root / DESIGN
    if not report_path.is_file() or not design_path.is_file():
        print(f"[deviation] 缺少输入：{report_path} 或 {design_path}", file=sys.stderr)
        return 2

    report = json.loads(report_path.read_text(encoding="utf-8"))
    sections = load_sections(design_path)
    payload = build(report, sections, args.threshold)

    out_dir = root / OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / OUT_JSON).write_text(
        json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    (out_dir / OUT_MD).write_text(render(payload, args.top) + "\n", encoding="utf-8", newline="\n")

    c = payload["counts"]
    print(
        f"[deviation] items={payload['total_deviations']} "
        f"D1={c['D1']} D2={c['D2']} D3={c['D3']} | report={OUT_DIR}/{OUT_MD}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
