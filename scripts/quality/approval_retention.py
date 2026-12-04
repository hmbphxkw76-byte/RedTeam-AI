#!/usr/bin/env python
"""审批工件留档：压缩历史事件中的全量载荷，并归档过期请求快照。

背景（ADR-006）：`approval.jsonl` 的 `changes` 字段会内联整份文件快照，单条事件可达 2.4 MB；
`requests/` 存放同内容的全量请求上下文。二者都不是校验依据——`design_guard enforce`
只比对 `receipts/<id>.json` 的 `after_hashes`，因此历史载荷可按留档策略压缩为摘要。

两级处理：
1. 压缩：把超阈值的 `changes` 载荷替换为 `changes_digest`（sha256）、`changes_count`、
   `changes_paths`，保留事件本身（ts/event/request_id/approver/decision/reasons）不动，行数不变。
2. 归档：把超过保留期的 `requests/<id>.json` 打包为 `archive/<yyyyqQ>.tar.gz` 后删除原文件。

默认 dry-run，仅打印计划；加 `--apply` 才落盘。退出码：0=完成；1=执行失败；2=用法错误。
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import tarfile
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APPROVAL = ROOT / "docs" / "design" / "approval"
LOG = APPROVAL / "approval.jsonl"
REQUESTS = APPROVAL / "requests"
ARCHIVE = APPROVAL / "archive"

PAYLOAD_KEYS = ("changes",)
PAYLOAD_THRESHOLD = 4096
DEFAULT_RETENTION_DAYS = 90


def canonical(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def payload_digest(value: object) -> str:
    return "sha256:" + hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def payload_paths(value: object) -> list[str]:
    paths: list[str] = []
    if isinstance(value, list):
        for item in value:
            if isinstance(item, dict) and isinstance(item.get("path"), str):
                paths.append(item["path"])
    return sorted(set(paths))


def redact_event(event: dict[str, object]) -> tuple[dict[str, object], int] | None:
    """返回（压缩后事件, 释放字节数）；无需压缩时返回 None。"""
    released = 0
    compacted = dict(event)
    for key in PAYLOAD_KEYS:
        value = compacted.get(key)
        if value is None:
            continue
        size = len(canonical(value).encode("utf-8"))
        if size <= PAYLOAD_THRESHOLD:
            continue
        compacted.pop(key)
        compacted[f"{key}_digest"] = payload_digest(value)
        compacted[f"{key}_count"] = len(value) if isinstance(value, list) else 1
        compacted[f"{key}_paths"] = payload_paths(value)
        compacted[f"{key}_redacted"] = True
        released += size
    return (compacted, released) if released else None


def compact_log(dry_run: bool) -> tuple[int, int]:
    if not LOG.exists():
        return 0, 0
    raw = io.open(LOG, encoding="utf-8", newline="").read()
    lines = raw.split("\n")
    out: list[str] = []
    touched = 0
    released = 0
    for line in lines:
        if not line.strip():
            out.append(line)
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            out.append(line)
            continue
        result = redact_event(event) if isinstance(event, dict) else None
        if result is None:
            out.append(line)
            continue
        compacted, freed = result
        out.append(json.dumps(compacted, ensure_ascii=False))
        touched += 1
        released += freed
    if touched and not dry_run:
        io.open(LOG, "w", encoding="utf-8", newline="").write("\n".join(out))
    return touched, released


def archive_requests(dry_run: bool, days: int) -> tuple[int, int]:
    if not REQUESTS.exists():
        return 0, 0
    cutoff = datetime.now(timezone.utc).timestamp() - days * 86400
    due = [p for p in sorted(REQUESTS.glob("*.json")) if p.stat().st_mtime < cutoff]
    if not due:
        return 0, 0
    released = sum(p.stat().st_size for p in due)
    if dry_run:
        return len(due), released
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    bundle = ARCHIVE / f"requests-{now:%Y%m%d-%H%M%S}.tar.gz"
    with tarfile.open(bundle, "w:gz") as tar:
        for path in due:
            tar.add(path, arcname=path.name)
    for path in due:
        path.unlink()
    return len(due), released


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="审批工件留档：压缩历史载荷 + 归档过期请求")
    parser.add_argument("--apply", action="store_true", help="落盘执行；缺省为 dry-run")
    parser.add_argument("--days", type=int, default=DEFAULT_RETENTION_DAYS, help="requests 保留天数，默认 90")
    args = parser.parse_args(argv)
    if args.days < 0:
        parser.error("--days 不能为负")
    dry_run = not args.apply

    events, freed = compact_log(dry_run)
    count, archived = archive_requests(dry_run, args.days)

    mode = "dry-run" if dry_run else "apply"
    print(f"[approval-retention] {mode} | 压缩事件 {events} 条 / 释放 {freed / 1024:.1f} KiB"
          f" | 归档请求 {count} 份 / 释放 {archived / 1024:.1f} KiB")
    if dry_run:
        print("[approval-retention] 加 --apply 落盘")
    return 0


if __name__ == "__main__":
    sys.exit(main())
