# -*- coding: utf-8 -*-
"""Engagement 元数据加载、校验与动态发现（零硬编码客户名）。

冻结 schema（schema_version: 1）::

    schema_version: 1
    kind: Engagement
    metadata: {id, dir_name, display_name, slug}
    spec: {scope_status, authorization_ref, owner, created_at, tags}

身份模型：`metadata.id` 是稳定标识（eng-<YYYYmmdd>-<hex4>，一经生成不变）；
`metadata.dir_name` 是可变目录名（rename.py 只改 dir_name，id/slug 不变）。

路径一律由发现的 dir_name 计算；本模块禁止出现任何具体客户目录字面量（R4）。
仅依赖标准库与 PyYAML。
"""
from __future__ import annotations

import re
import secrets
from datetime import datetime, timezone
from pathlib import Path

import yaml

SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
RESERVED = frozenset({"template"})

ENGAGEMENTS_DIRNAME = "engagements"
META_FILENAME = "engagement.yaml"
INDEX_FILENAME = "INDEX.md"
REQUIRED_METADATA_KEYS = ("id", "dir_name", "display_name", "slug")
REQUIRED_SPEC_KEYS = ("scope_status",)
SCOPE_FILENAME = "scope.md"


def load_meta(client_dir: Path) -> dict:
    """读取并校验单个客户目录的 engagement.yaml。

    缺失、YAML 非法、结构不完整或 dir_name 与目录名不一致一律抛 ValueError
    （fail-closed：绝不返回半可信的元数据）。
    """
    client_dir = Path(client_dir)
    meta_path = client_dir / META_FILENAME
    if not meta_path.is_file():
        raise ValueError(f"missing engagement meta: {meta_path}")
    try:
        data = yaml.safe_load(meta_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"invalid engagement meta YAML: {meta_path}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"engagement meta must be a mapping: {meta_path}")
    metadata = data.get("metadata")
    spec = data.get("spec")
    if not isinstance(metadata, dict) or not isinstance(spec, dict):
        raise ValueError(f"engagement meta missing metadata/spec mapping: {meta_path}")
    for key in REQUIRED_METADATA_KEYS:
        value = metadata.get(key)
        if not isinstance(value, str) or not value:
            raise ValueError(f"metadata.{key} must be a non-empty string: {meta_path}")
    for key in REQUIRED_SPEC_KEYS:
        value = spec.get(key)
        if not isinstance(value, str) or not value:
            raise ValueError(f"spec.{key} must be a non-empty string: {meta_path}")
    if metadata["dir_name"] != client_dir.name:
        raise ValueError(
            f"metadata.dir_name {metadata['dir_name']!r} does not match "
            f"directory name {client_dir.name!r}: {meta_path}"
        )
    return data


def list_engagements(root: Path) -> list[dict]:
    """动态发现 root/engagements/*/engagement.yaml。

    跳过隐藏目录；template/ 无 engagement.yaml 故自然排除。每个客户返回合并字典
    {id, dir_name, display_name, slug, scope_status, path}。无有效元数据的目录被忽略。
    """
    root = Path(root)
    engagements_dir = root / ENGAGEMENTS_DIRNAME
    found: list[dict] = []
    if not engagements_dir.is_dir():
        return found
    for child in sorted(engagements_dir.iterdir()):
        if not child.is_dir() or child.name.startswith("."):
            continue
        if not (child / META_FILENAME).is_file():
            continue
        try:
            meta = load_meta(child)
        except ValueError:
            continue
        metadata = meta["metadata"]
        spec = meta["spec"]
        found.append(
            {
                "id": metadata["id"],
                "dir_name": metadata["dir_name"],
                "display_name": metadata["display_name"],
                "slug": metadata["slug"],
                "scope_status": spec["scope_status"],
                "path": child,
            }
        )
    return found


def new_id(now: datetime | None = None) -> str:
    """生成 engagement id：eng-<YYYYmmdd>-<4 位小写 hex>。"""
    now = now or datetime.now(timezone.utc)
    return f"eng-{now.strftime('%Y%m%d')}-{secrets.token_hex(2)}"


def find_by_id(root: Path, engagement_id: str) -> Path | None:
    """按 id 查找客户目录；未找到返回 None（fail-closed，由调用方决定退出码）。"""
    for item in list_engagements(root):
        if item["id"] == engagement_id:
            return item["path"]
    return None


def validate_slug(slug: str) -> str:
    """校验 slug：必须匹配 SLUG_RE 且不是保留名；非法抛 ValueError。"""
    if not isinstance(slug, str) or not SLUG_RE.match(slug):
        raise ValueError(f"invalid slug (must match {SLUG_RE.pattern}): {slug!r}")
    if slug in RESERVED:
        raise ValueError(f"reserved slug: {slug!r}")
    return slug


def read_scope_status(client_dir: Path) -> str | None:
    """读取客户 scope.md 中首个 ``> status:`` 行的状态值；无 scope.md/无状态行返回 None。"""
    scope_path = Path(client_dir) / SCOPE_FILENAME
    if not scope_path.is_file():
        return None
    for line in scope_path.read_text(encoding="utf-8", errors="replace").splitlines():
        stripped = line.strip()
        if stripped.startswith(">") and "status:" in stripped:
            return stripped.split("status:", 1)[1].strip()
    return None
