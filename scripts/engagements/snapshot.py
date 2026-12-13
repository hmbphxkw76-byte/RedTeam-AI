"""客户工作区快照与恢复校验（S-4 / ST-5）。

背景：`engagements/<client>/` 在入库前为 untracked，任一 `git clean -fd` 会整目录删除
（2026-12-13 已发生两次，丢失 83 条证据与 3 份报告）。证据树虽已按 #355 入库，
但"新建 → 首次提交"之间仍有窗口；本脚本提供该窗口内的可校验快照。

用法::

    python scripts/engagements/snapshot.py --client aivp-lab-20261212
    python scripts/engagements/snapshot.py --client aivp-lab-20261212 --verify <snapshot>

落点：`.planning/backups/`（gitignored，历次清理均存活）；快照内含客户画像等实值，
      禁止移入受控目录或入库。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tarfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

TZ = timezone(timedelta(hours=8))
ROOT = Path(__file__).resolve().parents[2]
BACKUP_ROOT = ROOT / ".planning" / "backups"


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def take_snapshot(client_dir: Path) -> dict:
    stamp = datetime.now(TZ).strftime("%Y%m%dT%H%M%S")
    target_dir = BACKUP_ROOT / f"{client_dir.name}-{stamp}"
    target_dir.mkdir(parents=True, exist_ok=False)
    files = sorted(path for path in client_dir.rglob("*") if path.is_file())
    manifest = {
        "client": client_dir.name,
        "created_at": datetime.now(TZ).isoformat(timespec="seconds"),
        "file_count": len(files),
        "files": [
            {
                "path": str(path.relative_to(client_dir)).replace("\\", "/"),
                "bytes": path.stat().st_size,
                "sha256": sha256_of(path),
            }
            for path in files
        ],
    }
    archive = target_dir / f"{client_dir.name}.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(client_dir, arcname=client_dir.name)
    manifest["archive"] = archive.name
    manifest["archive_sha256"] = sha256_of(archive)
    manifest["snapshot_dir"] = str(target_dir)
    (target_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def verify(snapshot_dir: Path) -> tuple[bool, list[str]]:
    manifest_path = snapshot_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    archive = snapshot_dir / manifest["archive"]
    problems: list[str] = []
    if not archive.is_file():
        problems.append(f"归档缺失: {archive.name}")
    elif sha256_of(archive) != manifest["archive_sha256"]:
        problems.append("归档哈希与清单不一致")
    if manifest["file_count"] != len(manifest["files"]):
        problems.append("清单条目数与 file_count 不一致")
    return (not problems), problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="客户工作区快照与恢复校验（S-4）")
    parser.add_argument("--client", required=True, help="engagements/ 下的客户目录名")
    parser.add_argument("--verify", default="", help="校验既有快照目录（不新建快照）")
    args = parser.parse_args(argv)

    if args.verify:
        ok, problems = verify(Path(args.verify))
        print(f"[snapshot] verify {'PASS' if ok else 'FAIL'} -> {args.verify}")
        for problem in problems:
            print(f"  - {problem}")
        return 0 if ok else 1

    client_dir = ROOT / "engagements" / args.client
    if not client_dir.is_dir():
        print(f"[snapshot] 客户目录不存在: {client_dir}", file=sys.stderr)
        return 2
    manifest = take_snapshot(client_dir)
    print(
        f"[snapshot] {manifest['client']} files={manifest['file_count']} "
        f"archive={manifest['archive']} sha256={manifest['archive_sha256'][:16]}"
    )
    print(f"[snapshot] dir={manifest['snapshot_dir']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
