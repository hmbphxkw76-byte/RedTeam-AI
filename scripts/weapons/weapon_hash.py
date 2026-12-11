#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""武器工件 content_hash 计算与校验（v2 起唯一约定）。

约定（本脚本为权威实现）：
    content_hash = "sha256:" + sha256( canonical_json(weapon) )
    其中 canonical_json = json.dumps(obj, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":"))
    且计算前**剔除** ``metadata.content_hash`` 自身（避免自引用）。

仅改写 content_hash 一行，保留工件其余排版与注释，便于 diff 审阅。

用法::

    python scripts/weapons/weapon_hash.py --write <weapon.yaml> [...]
    python scripts/weapons/weapon_hash.py --check <weapon.yaml> [...]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

HASH_LINE_RE = re.compile(r"^(\s*)content_hash:\s*\S+\s*$", re.MULTILINE)


def canonical_hash(weapon: dict[str, Any]) -> str:
    payload = json.loads(json.dumps(weapon, ensure_ascii=False))
    metadata = payload.get("metadata")
    if isinstance(metadata, dict):
        metadata.pop("content_hash", None)
    body = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(body.encode("utf-8")).hexdigest()


def file_sha256(path: Path) -> str:
    """文件级哈希，**换行归一（CRLF→LF）**后再算。

    直接对原始字节哈希会让同一文件在 Windows(CRLF) 与 CI(LF) 下得到不同值，
    破坏索引可移植性（本次 CI 实证：file_sha256 不一致导致用例失败）。
    故以「文本内容归一后」的字节为准，与 `content_hash` 一样保持跨平台稳定。
    """
    raw = path.read_bytes()
    normalized = raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return "sha256:" + hashlib.sha256(normalized).hexdigest()


def load(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise SystemExit(f"武器文件顶层非映射: {path}")
    return data


def write_hash(path: Path, digest: str) -> None:
    text = path.read_text(encoding="utf-8")
    new_text, count = HASH_LINE_RE.subn(rf"\g<1>content_hash: {digest}", text, count=1)
    if count != 1:
        raise SystemExit(f"未找到 content_hash 行（拒改）: {path}")
    path.write_text(new_text, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="武器 content_hash 计算/校验")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true", help="计算并写回 content_hash")
    group.add_argument("--check", action="store_true", help="仅校验一致性，不一致则非零退出")
    parser.add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args(argv)

    failures = 0
    for path in args.paths:
        weapon = load(path)
        digest = canonical_hash(weapon)
        recorded = str(((weapon.get("metadata") or {}).get("content_hash") or "")).strip()
        if args.write:
            write_hash(path, digest)
            print(f"[write] {path}: {digest}")
            continue
        if recorded != digest:
            failures += 1
            print(f"[FAIL]  {path}\n  recorded={recorded or '<missing>'}\n  computed={digest}")
        else:
            print(f"[ok]    {path}")
    if failures:
        print(f"共 {failures} 个工件 content_hash 不一致", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
