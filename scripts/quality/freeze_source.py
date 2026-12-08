#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G1 输入冻结一键封装（GE-04，治理框架 v3 阶段 1 工作单 T2）。

把 spec-implementation-pipeline.md §2 G1 的三步（逐字副本 + SHA-256 清单 +
条款机械抽取）封装为一条命令；cmp/哈希/计数判定标准逐字不变，终判可在
流水线内复用 spec_pipeline_gate 复核。本脚本不加门禁本体、不进 policy JSON。
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify_copy(source: Path, copy: Path) -> tuple[str, dict[str, Any]]:
    """cmp + 双哈希核验：字节不等即 BLOCK。"""
    src_bytes = source.read_bytes()
    copy_bytes = copy.read_bytes() if copy.is_file() else b""
    byte_equal = src_bytes == copy_bytes
    report: dict[str, Any] = {
        "source": str(source),
        "copy": str(copy),
        "source_sha256": _sha256(src_bytes),
        "copy_sha256": _sha256(copy_bytes),
        "byte_equal": byte_equal,
        "bytes": len(src_bytes),
        "lines": src_bytes.count(b"\n"),
    }
    return ("PASS" if byte_equal else "BLOCK"), report


def extract_clauses(text: str, patterns: dict[str, str]) -> dict[str, dict[str, Any]]:
    """机械抽取条款 ID：按声明正则取去重保序清单。"""
    clauses: dict[str, dict[str, Any]] = {}
    for name, pattern in patterns.items():
        ids = list(dict.fromkeys(re.findall(pattern, text)))
        clauses[name] = {"pattern": pattern, "count": len(ids), "ids": ids}
    return clauses


def freeze(
    source: Path,
    output_dir: Path,
    patterns: dict[str, str] | None = None,
    expect_counts: dict[str, int] | None = None,
) -> tuple[str, dict[str, Any]]:
    """冻结主流程：复制 → 核验 → 条款抽取 → 计数核对 → 报告落盘。"""
    if not source.is_file():
        return "BLOCK", {"block_reason": f"source not found: {source}"}
    output_dir.mkdir(parents=True, exist_ok=True)
    copy = output_dir / source.name
    shutil.copyfile(source, copy)
    verdict, report = verify_copy(source, copy)
    text = source.read_text(encoding="utf-8", errors="replace")
    report["clauses"] = extract_clauses(text, patterns or {})
    report["generated_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    for name, expected in (expect_counts or {}).items():
        actual = report["clauses"].get(name, {}).get("count")
        if actual != expected:
            verdict = "BLOCK"
            report["block_reason"] = f"clause count mismatch: {name} expected={expected} actual={actual}"
            break
    report["verdict"] = verdict
    out = output_dir / f"{source.stem}.freeze-report.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return verdict, report


def main(argv: list[str] | None = None) -> int:
    """入口：--source 必填；--pattern NAME=REGEX 可重复；--expect NAME=N 计数核对。"""
    parser = argparse.ArgumentParser(description="G1 one-shot freeze wrapper (GE-04)")
    parser.add_argument("--source", required=True, help="source document path")
    parser.add_argument("--output-dir", default=".planning/frozen", help="freeze output directory")
    parser.add_argument("--pattern", action="append", default=[], metavar="NAME=REGEX", help="clause id pattern")
    parser.add_argument("--expect", action="append", default=[], metavar="NAME=N", help="expected clause count")
    args = parser.parse_args(argv)
    root = Path(args.root) if hasattr(args, "root") else Path(".")
    source = Path(args.source)
    if not source.is_absolute():
        source = (root / source).resolve()
    patterns = dict(item.split("=", 1) for item in args.pattern)
    expect_counts = {name: int(n) for name, n in (item.split("=", 1) for item in args.expect)}
    verdict, report = freeze(source, Path(args.output_dir), patterns, expect_counts)
    print(f"[freeze-source] {verdict} | source={report.get('source')} bytes={report.get('bytes')}")
    for name, clause in report.get("clauses", {}).items():
        print(f"  {name}: count={clause['count']}")
    if "block_reason" in report:
        print(f"  BLOCK reason: {report['block_reason']}")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
