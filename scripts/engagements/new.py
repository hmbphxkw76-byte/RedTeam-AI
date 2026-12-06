# -*- coding: utf-8 -*-
"""从 engagements/template 脚手架创建新客户目录（推荐路径）。

用法::

    python scripts/engagements/new.py --slug <kebab-case-slug> [--root <repo-root>]

行为：
  - 校验 slug（SLUG_RE，且不在保留名集合中）；
  - 拒绝已存在的 engagements/<slug> 目录；
  - copytree engagements/template，并从副本中删除 engagement.yaml.example；
  - 写出 engagement.yaml（自动生成 id，dir_name/display_name/slug 均为 slug，
    scope_status UNSIGNED，created_at 为当前时间）；
  - 打印生成的 engagement id，退出码 0；任何错误退出码 2。

零硬编码客户名：模板与目标路径均由根目录下的 engagements/ 动态定位。
"""
from __future__ import annotations

import argparse
import shutil
import sys
from datetime import datetime
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = SCRIPTS_DIR.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import yaml  # noqa: E402

from scripts.engagements.meta import (  # noqa: E402
    ENGAGEMENTS_DIRNAME,
    META_FILENAME,
    load_meta,
    new_id,
    validate_slug,
)


def build_meta(engagement_id: str, slug: str, created_at: str) -> dict:
    """按冻结 schema（schema_version: 1）装配新客户元数据。"""
    return {
        "schema_version": 1,
        "kind": "Engagement",
        "metadata": {
            "id": engagement_id,
            "dir_name": slug,
            "display_name": slug,
            "slug": slug,
        },
        "spec": {
            "scope_status": "UNSIGNED",
            "authorization_ref": "",
            "owner": "",
            "created_at": created_at,
            "tags": [],
        },
    }


def create_engagement(root: Path, slug: str) -> tuple[str, Path]:
    """创建客户目录并写出元数据；返回 (engagement_id, 客户目录路径)。

    失败时对已复制目录做回滚清理，并抛 ValueError / OSError。
    """
    root = Path(root)
    slug = validate_slug(slug)
    engagements_dir = root / ENGAGEMENTS_DIRNAME
    template_dir = engagements_dir / "template"
    if not template_dir.is_dir():
        raise ValueError(f"template scaffold missing: {template_dir}")
    target = engagements_dir / slug
    if target.exists():
        raise ValueError(f"engagement directory already exists: {target}")

    engagement_id = new_id()
    created_at = datetime.now().astimezone().isoformat(timespec="seconds")
    target.mkdir(parents=True)
    try:
        for item in template_dir.iterdir():
            if item.name == "__pycache__":
                continue
            if item.is_dir():
                shutil.copytree(item, target / item.name)
            else:
                shutil.copy2(item, target / item.name)
        example = target / f"{META_FILENAME}.example"
        if example.is_file():
            example.unlink()
        meta_path = target / META_FILENAME
        meta_path.write_text(
            yaml.safe_dump(build_meta(engagement_id, slug, created_at),
                           allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )
        load_meta(target)  # 写后自检：元数据必须能通过冻结 schema 校验
    except (ValueError, OSError):
        shutil.rmtree(target, ignore_errors=True)
        raise
    return engagement_id, target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--slug", required=True, help="新客户目录名（kebab-case）")
    parser.add_argument("--root", default=str(REPO_ROOT), help="仓库根目录（默认自动定位）")
    args = parser.parse_args(argv)
    try:
        engagement_id, _target = create_engagement(Path(args.root), args.slug)
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(engagement_id)
    return 0


if __name__ == "__main__":
    sys.exit(main())
