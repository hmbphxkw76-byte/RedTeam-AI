#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""H-03 第一步：采集覆盖率基线，追加到 JSONL 台账（只报告，不设阈值）。

退出码：0=采集成功（无论测试是否全绿）；1=覆盖率数据解析失败；
        2=环境/用法错误；3=未安装 pytest-cov，未采集。

用法：
  python scripts/quality/collect_coverage_baseline.py --root .
  python scripts/quality/collect_coverage_baseline.py --root . --cov ai300_core --cov scripts
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

LEDGER_REL = "docs/agents/reports/coverage-baseline.jsonl"
DEFAULT_COV = ("ai300_core", "scripts")


def now_iso() -> str:
    return datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()


def commit_sha(root: Path) -> str:
    proc = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(root),
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    return proc.stdout.strip() if proc.returncode == 0 else ""


def build_command(root: Path, cov: tuple[str, ...], json_out: Path) -> list[str]:
    return [sys.executable, "-m", "pytest",
            *(f"--cov={target}" for target in cov),
            "--cov-report=term-missing",
            f"--cov-report=json:{json_out}"]


def parse_coverage(json_path: Path) -> dict:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    totals = data.get("totals") or {}
    if "percent_covered" not in totals:
        raise ValueError("覆盖率 JSON 缺少 totals.percent_covered")
    return {
        "coverage_percent": round(float(totals["percent_covered"]), 2),
        "num_statements": int(totals.get("num_statements", 0)),
        "missing_lines": int(totals.get("missing_lines", 0)),
        "covered_lines": int(totals.get("covered_lines", 0)),
    }


def append_record(ledger: Path, record: dict) -> None:
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with ledger.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".", help="仓库根目录")
    ap.add_argument("--cov", action="append", metavar="PKG",
                    help=f"覆盖率目标包，可重复；默认 {'、'.join(DEFAULT_COV)}")
    ap.add_argument("--ledger", default=LEDGER_REL, help="JSONL 台账相对路径")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    if not (root / "tests").is_dir():
        print(f"[coverage] 未找到测试目录：{root / 'tests'}", file=sys.stderr)
        return 2
    if importlib.util.find_spec("pytest_cov") is None:
        print("[coverage] 未安装 pytest-cov，跳过采集；"
              "请在仓库 .venv 内执行 python -m pip install pytest-cov", file=sys.stderr)
        return 3

    cov = tuple(args.cov) if args.cov else DEFAULT_COV
    with tempfile.TemporaryDirectory(prefix="coverage-baseline-") as tmp:
        json_out = Path(tmp) / "coverage.json"
        cmd = build_command(root, cov, json_out)
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        proc = subprocess.run(cmd, cwd=str(root), env=env, capture_output=True,
                              text=True, encoding="utf-8", errors="replace")
        if not json_out.is_file():
            print("[coverage] 未生成覆盖率 JSON；pytest 输出尾部：", file=sys.stderr)
            print("\n".join((proc.stdout + proc.stderr).strip().splitlines()[-10:]),
                  file=sys.stderr)
            return 1
        try:
            metrics = parse_coverage(json_out)
        except Exception as exc:
            print(f"[coverage] 覆盖率解析失败：{exc}", file=sys.stderr)
            return 1

    record = {"ts": now_iso(), "commit": commit_sha(root), "targets": list(cov),
              "pytest_exit": proc.returncode, **metrics}
    append_record(root / args.ledger, record)
    print(f"[coverage] {record['coverage_percent']}% "
          f"({record['covered_lines']}/{record['num_statements']} 行，"
          f"缺失 {record['missing_lines']} 行)；pytest 退出码 {proc.returncode}")
    print(f"[coverage] 已追加到 {args.ledger}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
