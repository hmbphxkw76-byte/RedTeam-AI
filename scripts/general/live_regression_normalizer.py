# -*- coding: utf-8 -*-
"""Compute deterministic SHA-256 for demo/fake regression evidence.

The 8 volatile keys (``VOLATILE_KEYS``) are removed recursively before the
remaining structure is canonicalized.  This is the口径 adopted during the
2026-12-03 alignment step; the earlier 5-key口径 was not reproducible because
``event_id`` / ``content_hash`` / ``trace_path`` were still present.

Usage::

    python scripts/general/live_regression_normalizer.py \
        --events evidence/runs/<run_id>/events.jsonl \
        --result evidence/runs/<run_id>/result.json \
        --json /tmp/normalized.json

Exit codes: 0 = success, 1 = input error, 2 = usage error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

VOLATILE_KEYS: frozenset[str] = frozenset(
    {
        "ts",
        "started_at",
        "finished_at",
        "run_id",
        "request_id",
        "event_id",
        "content_hash",
        "trace_path",
    }
)


def strip_volatile(value: Any) -> Any:
    """Recursively drop volatile keys from mappings and sequences."""
    if isinstance(value, dict):
        return {
            str(key): strip_volatile(item)
            for key, item in value.items()
            if str(key) not in VOLATILE_KEYS
        }
    if isinstance(value, list):
        return [strip_volatile(item) for item in value]
    return value


def canonical_json(value: Any) -> str:
    """Deterministic JSON, identical to ``ai300_core.events.canonical_json``."""
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
    )


def sha256(value: Any) -> str:
    """Return the SHA-256 of the canonical representation of ``value``."""
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def load_events(path: Path) -> list[dict[str, Any]]:
    """Load an append-only JSONL event stream as a list of mappings."""
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for number, line in enumerate(handle, start=1):
            text = line.strip()
            if not text:
                continue
            try:
                row = json.loads(text)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{number}: invalid JSON: {exc}") from exc
            if not isinstance(row, dict):
                raise ValueError(f"{path}:{number}: expected a JSON object")
            rows.append(row)
    return rows


def load_result(path: Path) -> dict[str, Any]:
    """Load a result.json mapping."""
    with path.open("r", encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", required=True, help="path to events.jsonl")
    parser.add_argument("--result", required=True, help="path to result.json")
    parser.add_argument("--json", dest="json_path", help="optional JSON output path")
    return parser


def run(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        events = strip_volatile(load_events(Path(args.events)))
        result = strip_volatile(load_result(Path(args.result)))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"[normalizer] ERROR: {exc}")
        return 1

    payload = {
        "algorithm": "sha256(canonical_json(strip_volatile(value)))",
        "volatile_keys": sorted(VOLATILE_KEYS),
        "events_sha256": sha256(events),
        "result_sha256": sha256(result),
    }
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2)
    print(text)
    if args.json_path:
        Path(args.json_path).write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
