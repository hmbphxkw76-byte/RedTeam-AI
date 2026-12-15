#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""封存并校验本地明文场景报告，防止被意外覆盖。

封存文件只含文件名、大小、SHA256 与时间，不含凭据值本身；且被 .gitignore 排除。
默认拒绝覆盖已有封存，必须显式 --rotate 才可重新封存。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except AttributeError:
    pass

ROOT = Path(__file__).resolve().parents[2]
SCENARIOS_DIR = ROOT / "scenarios" / "evidence"
SEAL = SCENARIOS_DIR / ".seal.local.json"
PATTERNS = ("*.local.md", "*.local.txt", "*.local.json")


def now_iso() -> str:
    return datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()


def report_files() -> list[Path]:
    files: list[Path] = []
    for pattern in PATTERNS:
        files.extend(p for p in SCENARIOS_DIR.glob(pattern) if p.name != SEAL.name)
    return sorted({p.resolve() for p in files})


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def seal(root: Path, rotate: bool) -> int:
    scenarios = root / "scenarios" / "evidence"
    target = scenarios / ".seal.local.json"
    if target.exists() and not rotate:
        print(f"[seal] 已有封存文件，拒绝覆盖：{target.relative_to(root).as_posix()}")
        print("[seal] 确认变更内容后使用 --rotate 重新封存")
        return 1
    files: list[Path] = []
    for pattern in PATTERNS:
        files.extend(p for p in scenarios.glob(pattern) if p.name != target.name)
    records = []
    for path in sorted(set(files)):
        if not path.is_file():
            continue
        records.append({"file": path.name, "size": path.stat().st_size,
                        "sha256": sha256(path)})
    payload = {"sealed_at": now_iso(), "files": records,
               "note": "仅记录位置与哈希，不含凭据值；禁止入库"}
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8", newline="\n")
    print(f"[seal] 已封存 {len(records)} 个明文报告：{target.relative_to(root).as_posix()}")
    return 0


def verify(root: Path) -> int:
    scenarios = root / "scenarios" / "evidence"
    target = scenarios / ".seal.local.json"
    if not target.exists():
        print("[seal] 未找到封存文件，请先执行 seal")
        return 1
    payload = json.loads(target.read_text(encoding="utf-8"))
    problems: list[str] = []
    for record in payload.get("files", []):
        path = scenarios / record["file"]
        if not path.is_file():
            problems.append(f"缺失：{record['file']}")
        elif path.stat().st_size != record["size"] or sha256(path) != record["sha256"]:
            problems.append(f"已被修改：{record['file']}")
    known = {r["file"] for r in payload.get("files", [])}
    for pattern in PATTERNS:
        for path in scenarios.glob(pattern):
            if path.name != target.name and path.name not in known:
                problems.append(f"新增未封存：{path.name}")
    if problems:
        for item in problems:
            print(f"[seal] BLOCK {item}")
        print("[seal] 如变更属实，确认后执行 seal --rotate")
        return 1
    print(f"[seal] PASS｜{len(known)} 个明文报告与封存一致")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["seal", "verify"])
    parser.add_argument("--root", default=".", help="仓库根目录")
    parser.add_argument("--rotate", action="store_true", help="允许覆盖已有封存")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    if args.action == "seal":
        return seal(root, args.rotate)
    return verify(root)


if __name__ == "__main__":
    raise SystemExit(main())
