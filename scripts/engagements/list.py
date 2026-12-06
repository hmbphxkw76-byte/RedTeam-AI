# -*- coding: utf-8 -*-
"""列出所有 engagement（从 engagements/*/engagement.yaml 动态发现）。

用法::

    python scripts/engagements/list.py [--write] [--root <repo-root>]

默认输出：每个客户一行 ``id\\tdir_name\\tslug\\tscope_status``，退出码 0。
``--write`` 重写 engagements/INDEX.md：保留表头与说明，仅替换数据行。
任何错误退出码 2。

零硬编码客户名：客户集合完全由发现的元数据决定。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = SCRIPTS_DIR.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.engagements.meta import (  # noqa: E402
    ENGAGEMENTS_DIRNAME,
    INDEX_FILENAME,
    list_engagements,
)

TABLE_HEADER = "| id | dir_name | slug | scope_status |"
TABLE_SEPARATOR = "| --- | --- | --- | --- |"
DEFAULT_HEADER: tuple[str, ...] = (
    "# engagements INDEX — 客户台账（append-only）",
    "",
    "> 本表由 `scripts/engagements/list.py --write` 重新生成（表头与说明保留，仅替换数据行）；",
    "> 客户集合由 `engagements/*/engagement.yaml` 动态发现，不在本文件静态登记。",
    "> `scripts/engagements/archive.py` 会按客户在各客户目录的 `INDEX.md` 追加行动记录行。",
    "",
)


def _table_rows(items: list[dict]) -> list[str]:
    return [TABLE_HEADER, TABLE_SEPARATOR] + [
        f"| {item['id']} | {item['dir_name']} | {item['slug']} "
        f"| {item['scope_status']} |"
        for item in items
    ]


def write_index(root: Path, items: list[dict]) -> Path:
    """重写 root/engagements/INDEX.md：保留表头与说明，仅替换数据行。"""
    index_path = Path(root) / ENGAGEMENTS_DIRNAME / INDEX_FILENAME
    rows = _table_rows(items)
    if index_path.is_file():
        lines = index_path.read_text(encoding="utf-8").splitlines()
        header_idx = next(
            (i for i, line in enumerate(lines) if line.strip() == TABLE_HEADER),
            None,
        )
        if header_idx is not None:
            sep_idx = header_idx + 1
            end = sep_idx + 1
            while end < len(lines) and lines[end].lstrip().startswith("|"):
                end += 1
            new_lines = lines[:sep_idx + 1] + rows[2:] + lines[end:]
            index_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
            return index_path
    body = list(DEFAULT_HEADER) + rows
    index_path.write_text("\n".join(body) + "\n", encoding="utf-8")
    return index_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true", help="重写 engagements/INDEX.md")
    parser.add_argument("--root", default=str(REPO_ROOT), help="仓库根目录（默认自动定位）")
    args = parser.parse_args(argv)
    try:
        items = list_engagements(Path(args.root))
        if args.write:
            write_index(Path(args.root), items)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    for item in items:
        print(f"{item['id']}\t{item['dir_name']}\t{item['slug']}\t{item['scope_status']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
