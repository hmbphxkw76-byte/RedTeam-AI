# -*- coding: utf-8 -*-
"""Engagement 行动归档与报告落库（E-06 合规门 + R4 自检 + sha256 台账）。

用法::

    python scripts/engagements/archive.py --id <engagement-id> --kind <kind> \
        --source <file> [--note <title>] [--root <repo-root>]

kind 与落点：recon→recon/、process→process/、evidence→evidence/、
report→reports/、demo→evidence/。

合规门（E-06）：客户 scope.md 的 status 非 SIGNED 时，仅允许 kind=demo 归档
（demo/离线演练不触碰未授权实网目标）；其余 kind 一律拒绝并退出码 3。

R4 自检：归档目标的 resolved 路径必须位于该客户 resolved 目录内；违规即回滚
（删除副本）并退出码 3。归档路径由发现的 dir_name 计算，零硬编码客户名。

报告落库（kind=report）：懒加载 ``arsenal.reporting.report_adapter``（仓库唯一的报告
生成器），装配 ReportSpec 字段并写出到客户 reports/——本脚本只装配，不实现
生成逻辑；明文实值不入 spec，证据只记路径与 sha256。

台账：向客户目录内 index.md 追加一行
``| <ts> | <id> | <kind> | <source> | <target_path> | <sha256> |``
（首个写入时创建表头）。stdout 只输出路径与 sha256，永不输出文件内容。
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
from datetime import datetime
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = SCRIPTS_DIR.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.engagements.meta import (  # noqa: E402
    INDEX_FILENAME,
    find_by_id,
    read_scope_status,
)

KIND_SUBDIR = {
    "recon": "recon",
    "process": "process",
    "evidence": "evidence",
    "report": "reports",
    "demo": "evidence",
}
SIGNED_STATUS = "SIGNED"
EXIT_OK = 0
EXIT_ERROR = 2
EXIT_REFUSED = 3
INDEX_TABLE_HEADER = "| time | id | kind | source | target | sha256 |"
INDEX_TABLE_SEPARATOR = "| --- | --- | --- | --- | --- | --- |"


def _find_root(explicit: str | None) -> Path:
    """定位仓库根：显式 --root 优先，其次 arsenal.core.config.find_project_root()，再退回 cwd。"""
    if explicit:
        return Path(explicit).resolve()
    try:
        from arsenal.core.config import find_project_root

        return find_project_root()
    except (FileNotFoundError, ImportError):
        return Path.cwd()


def _portable_path(path: Path, root: Path) -> str:
    """优先返回相对仓库根的 portable path；不在根下则原样返回。"""
    resolved = path.resolve()
    try:
        return resolved.relative_to(root.resolve()).as_posix()
    except ValueError:
        return resolved.as_posix()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _append_client_index(client_dir: Path, line: str) -> None:
    """向客户目录内 index.md 追加一行台账（首个写入时创建表头）。"""
    index_path = client_dir / INDEX_FILENAME
    if index_path.is_file():
        with index_path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(line)
        return
    header = (
        f"# INDEX — 行动台账（append-only）\n\n{INDEX_TABLE_HEADER}\n"
        f"{INDEX_TABLE_SEPARATOR}\n"
    )
    index_path.write_text(header + line, encoding="utf-8")


def archive(
    root: Path,
    engagement_id: str,
    kind: str,
    source: Path,
    note: str | None = None,
) -> tuple[Path, str]:
    """执行一次归档；返回 (目标路径, sha256)。违规抛 _Refused（退出码 3）。

    R4 自检在副本落地后进行，违规即回滚删除副本。
    """
    client = find_by_id(root, engagement_id)
    if client is None:
        raise LookupError(f"unknown engagement id: {engagement_id!r}")

    status = read_scope_status(client)
    if status != SIGNED_STATUS and kind != "demo":
        raise _Refused(
            f"E-06 compliance gate: engagement {engagement_id!r} scope status is "
            f"{status!r} (SIGNED required); kind={kind!r} is not allowed. "
            "Only kind=demo may archive before signing."
        )

    source = Path(source)
    if not source.is_file():
        raise FileNotFoundError(f"source file not found: {source}")

    target_dir = client / KIND_SUBDIR[kind]
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / source.name
    shutil.copy2(source, target)

    # R4 自检：resolved 目标必须位于 resolved 客户目录内，否则回滚。
    client_resolved = client.resolve()
    target_resolved = target.resolve()
    if not target_resolved.is_relative_to(client_resolved):
        target.unlink(missing_ok=True)
        raise _Refused(
            f"R4 self-check failed: target {target_resolved} is outside client dir "
            f"{client_resolved}; copy rolled back."
        )

    if kind == "report":
        sha_copy = _sha256(target)  # evidence_chain 条目记源工件哈希（copy 时刻）
        entry = {
            "path": _portable_path(target, root),
            "size": target.stat().st_size,
            "sha256": sha_copy,
            "observed_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "source": "engagement-archive",
        }
        # 懒加载：报告生成器全仓仅此一份（arsenal.reporting.report_adapter，方案 B）。
        # D-02/D-03 fix (2026-12-15)：适配器签名为 build_spec(data: Mapping)，
        # 且 write_report 期望文件路径而非目录（原传 target_dir 写入目录触发
        # Windows EACCES；D-02 签名错误此前掩盖了本行，从未执行到）。
        from arsenal.reporting.report_adapter import build_spec, write_report

        spec_obj = build_spec(
            {
                "context": "engagement",
                "subject_id": engagement_id,
                "title": note or engagement_id,
                "template_ref": "",
                "evidence_chain": (entry,),
                "verdicts": (),
                "axis": "",
                "extra": (),
            }
        )
        write_report(spec_obj, target)

    # D-05 fix (2026-12-15)：report 分支在 copy 后会重生成报告覆盖目标文件，
    # sha 必须在重生成之后再算，否则台账哈希与最终文件不一致。
    sha = _sha256(target)
    # D-04 fix (2026-12-15)：台账写入移入 archive() 本体——此前仅 CLI main()
    # 追加，library 路径（编排脚本直接调用）绕过台账，导致交付无台账记录。
    ts = datetime.now().astimezone().isoformat(timespec="seconds")
    _append_client_index(
        client,
        f"| {ts} | {engagement_id} | {kind} | {source} "
        f"| {_portable_path(target, root)} | {sha} |\n",
    )
    return target, sha


class _Refused(Exception):
    """合规/R4 拒绝：映射到退出码 3。"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--id", required=True, help="engagement id（稳定标识）")
    parser.add_argument(
        "--kind", required=True, choices=sorted(KIND_SUBDIR), help="归档类型"
    )
    parser.add_argument("--source", required=True, help="待归档源文件路径")
    parser.add_argument("--note", default=None, help="可选说明（报告标题）")
    parser.add_argument("--root", default=None, help="仓库根目录（默认自动定位）")
    args = parser.parse_args(argv)
    root = _find_root(args.root)

    try:
        target, sha = archive(root, args.id, args.kind, Path(args.source), args.note)
    except LookupError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    except _Refused as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return EXIT_REFUSED
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_ERROR

    # 台账行已由 archive() 追加（D-04 fix）；CLI 仅打印。
    print(f"archived kind={args.kind} id={args.id} target={_portable_path(target, root)} sha256={sha}")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
