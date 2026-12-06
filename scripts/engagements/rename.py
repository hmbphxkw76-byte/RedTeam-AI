# -*- coding: utf-8 -*-
"""重命名客户目录（dir_name 可变；id 与 slug 保持稳定）。

用法::

    python scripts/engagements/rename.py --id <engagement-id> --to <new-dir-name>

行为：
  - 校验 --to（SLUG_RE，且不在保留名集合中，且目标目录不存在）；
  - 按 id 动态定位客户目录（未知 id 退出码 2）；
  - 重命名客户目录，并把该客户 engagement.yaml 的 metadata.dir_name 更新为新目录名；
  - metadata.id 与 metadata.slug 保持不变（身份稳定语义）；
  - 打印 old→new，退出码 0；任何错误退出码 2。

零硬编码客户名：路径由发现的元数据计算。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = SCRIPTS_DIR.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import yaml  # noqa: E402

from scripts.engagements.meta import (  # noqa: E402
    META_FILENAME,
    find_by_id,
    validate_slug,
)


def rename_engagement(root: Path, engagement_id: str, new_name: str) -> tuple[str, str]:
    """按 id 重命名客户目录并更新 metadata.dir_name；返回 (old_name, new_name)。

    id 与 slug 保持不变；失败抛 ValueError / OSError（目录已重命名时回滚）。
    """
    root = Path(root)
    validate_slug(new_name)
    client = find_by_id(root, engagement_id)
    if client is None:
        raise ValueError(f"unknown engagement id: {engagement_id!r}")
    target = client.parent / new_name
    if target.exists():
        raise ValueError(f"target directory already exists: {target}")

    old_name = client.name
    client.rename(target)
    try:
        meta_path = target / META_FILENAME
        meta = yaml.safe_load(meta_path.read_text(encoding="utf-8"))
        if not isinstance(meta, dict) or not isinstance(meta.get("metadata"), dict):
            raise ValueError(f"invalid engagement meta after rename: {meta_path}")
        meta["metadata"]["dir_name"] = new_name
        meta_path.write_text(
            yaml.safe_dump(meta, allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )
        # 写后自检：dir_name 必须与新目录名一致（id/slug 未动的断言交给测试）。
        from scripts.engagements.meta import load_meta

        load_meta(target)
    except (ValueError, OSError):
        target.rename(client.parent / old_name)
        raise
    return old_name, new_name


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--id", required=True, help="engagement id（稳定标识，不改变）")
    parser.add_argument("--to", required=True, help="新目录名（kebab-case，仅改 dir_name）")
    parser.add_argument("--root", default=str(REPO_ROOT), help="仓库根目录（默认自动定位）")
    args = parser.parse_args(argv)
    try:
        old_name, new_name = rename_engagement(Path(args.root), args.id, args.to)
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"{old_name} -> {new_name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
