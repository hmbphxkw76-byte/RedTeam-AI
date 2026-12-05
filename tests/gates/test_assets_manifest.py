"""Asset manifest integrity gate: sha256 anchoring and version fields (P2)."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
DATASETS = ROOT / "assets" / "datasets"


def _manifests() -> list[Path]:
    return sorted(DATASETS.glob("*/manifest.yaml"))


def _load(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_at_least_one_manifest_registered() -> None:
    assert len(_manifests()) >= 1, "assets/datasets 登记区为空（P2 应含 oasi-scenarios）"


def test_manifest_fields_and_sha256_anchored() -> None:
    for manifest in _manifests():
        data = _load(manifest)
        assert data.get("id") == manifest.parent.name, f"id 与目录名不一致: {manifest}"
        assert data.get("version"), f"version 缺失: {manifest}"
        assert data.get("source"), f"source 缺失: {manifest}"
        entries = data.get("entries") or []
        assert entries, f"entries 为空: {manifest}"
        for entry in entries:
            target = ROOT / str(entry["path"])
            assert target.is_file(), f"登记文件不存在: {entry['path']}"
            digest = hashlib.sha256(target.read_bytes()).hexdigest()
            assert digest == entry["sha256"], (
                f"SHA-256 漂移: {entry['path']}（实体已变更，请重算并递增 version）"
            )
            assert entry.get("origin"), f"origin 缺失: {entry['path']}"
