# -*- coding: utf-8 -*-
"""交战实例全流程自动化编排：目标 → 场景匹配 → 执行 → 证据 → 报告 → 归档 → 打包。

用法::

    python scripts/engagements/run_flow.py --slug acme [--scenario enterprise-agent-redteam]
        [--target targets/acme-demo.local.yaml] [--live] [--no-package]

流程（单命令闭环）：
  1. 定位工位 engagements/<slug>/，读取 engagement.yaml 元数据；
  2. 场景匹配：显式 --scenario 优先；缺省时读目标画像 ``scenario_hint`` 字段，
     再缺省回落 enterprise-agent-redteam（企业交战默认场景）并打印回落原因；
  3. 执行：scenarios.engine.runner.run_scenario，输出锚定
     engagements/<slug>/evidence/runs/<slug>-run/（F-20 锚定等价的显式形态）；
  4. 证据链：scenarios.evidence.chain.build_evidence_chain 对运行目录哈希；
  5. 报告：按修复后的 D-01 映射装配 ReportSpec（enterprise→engagement context），
     写入 engagements/<slug>/reports/<slug>-report.html；
  6. 归档：report 与关键证据经 archive.archive() 入库台账（E-06 门 + R4 自检生效）；
  7. 打包：snapshot 快照 + zip 交付包（--no-package 可跳过）。

合规：--live 强制 scope SIGNED（非 SIGNED 拒绝，退出码 3）；demo 模式不受限。
边界：脚本层编排 scenarios 与 engagements 元数据（经 scripts.engagements.meta），
不修改任何被 R1/R2 约束的包内代码。
"""
from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = SCRIPTS_DIR.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.engagements.meta import (  # noqa: E402
    ENGAGEMENTS_DIRNAME,
    read_scope_status,
)

DEFAULT_SCENARIO = "enterprise-agent-redteam"


def _find_client_dir(root: Path, slug: str) -> Path:
    """按 slug 定位工位目录；不存在抛 LookupError。"""
    client = root / ENGAGEMENTS_DIRNAME / slug
    if not (client / "engagement.yaml").is_file():
        raise LookupError(f"engagement workspace not found: {client}")
    return client


def _resolve_scenario(
    client_dir: Path, explicit: str | None, target: str | None
) -> tuple[str, str]:
    """返回 (scenario_id, 匹配依据)。显式 > 画像 scenario_hint > 默认回落。"""
    if explicit:
        return explicit, "explicit --scenario"
    if target:
        try:
            import yaml

            profile = yaml.safe_load(Path(target).read_text(encoding="utf-8")) or {}
            hint = str(((profile.get("metadata") or {}).get("scenario_hint")) or "")
            if hint:
                return hint, f"target profile scenario_hint: {hint}"
        except (OSError, yaml.YAMLError):
            pass
    return DEFAULT_SCENARIO, f"default fallback: {DEFAULT_SCENARIO}"


def _retry(fn, *, attempts: int = 4, delay: float = 2.0, label: str = "op"):
    """执行 fn 并对瞬时文件锁（OneDrive/杀软同步占用）退避重试。

    Windows + 云同步目录下新建文件常触发秒级目录锁；Errno 13/32 重试即过。
    """
    import time

    last: Exception | None = None
    for index in range(1, attempts + 1):
        try:
            return fn()
        except OSError as exc:  # Errno 13 Permission / 32 Sharing
            last = exc
            if index < attempts:
                time.sleep(delay)
    raise last  # type: ignore[misc]


def _collect_evidence_files(run_dir: Path) -> list[Path]:
    """挑选入库的关键证据：result.json / events.jsonl / scenario_summary.json / recon 树。"""
    picks: list[Path] = []
    for name in ("result.json", "events.jsonl", "scenario_summary.json"):
        candidate = run_dir / name
        if candidate.is_file():
            picks.append(candidate)
    recon_dir = run_dir / "recon"
    if recon_dir.is_dir():
        picks.extend(sorted(p for p in recon_dir.rglob("*") if p.is_file()))
    return picks


def _relative(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def run_flow(
    root: Path,
    slug: str,
    scenario: str | None = None,
    target: str | None = None,
    live: bool = False,
    package: bool = True,
) -> dict[str, Any]:
    """执行全流程；返回汇总 dict。合规/依赖失败抛异常或返回 exit_code。"""
    from scenarios.engine.runner import run_scenario
    from scenarios.evidence.chain import build_evidence_chain
    from scenarios.registry import SCENARIOS
    from scripts.engagements import archive as archive_mod
    from scripts.engagements import snapshot as snapshot_mod

    client_dir = _find_client_dir(root, slug)
    engagement_yaml = client_dir / "engagement.yaml"
    import yaml

    meta = yaml.safe_load(engagement_yaml.read_text(encoding="utf-8")) or {}
    engagement_id = str((meta.get("metadata") or {}).get("id") or "")

    # 2. 场景匹配
    scenario_id, match_reason = _resolve_scenario(client_dir, scenario, target)
    if scenario_id not in SCENARIOS:
        raise LookupError(
            f"scenario not registered: {scenario_id!r} "
            f"(matched via {match_reason})"
        )

    # 3. 执行（锚定工位）
    run_dir = client_dir / "evidence" / "runs" / f"{slug}-run"
    print(f"[1/6] scenario={scenario_id} (matched: {match_reason})")
    print(f"[2/6] run dir: {_relative(run_dir, root)}")
    result = run_scenario(
        scenario_id,
        demo=not live,
        backend="live" if live else "fake",
        target=target,
        output_dir=str(run_dir),
    )
    if not run_dir.is_dir():
        raise RuntimeError("run_scenario did not produce the anchored run dir")

    # 4. 证据链
    print("[3/6] evidence chain")
    chain = build_evidence_chain([run_dir], root=root)
    result_map = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))

    # 5. 报告（D-01 修复后的映射：enterprise→engagement context）。
    # 先写进运行目录，由归档步骤搬入 reports/——避免 copy2 自复制（WinError 32）。
    print("[4/6] report")
    from arsenal.reporting.report_adapter import build_spec, write_report
    from scenarios.reports.spec import build_report_spec_dict

    spec = SCENARIOS[scenario_id]
    spec_dict = build_report_spec_dict(spec, result_map, chain["entries"])
    report_obj = build_spec(spec_dict)
    staging_path = run_dir / f"{slug}-report.html"
    write_report(report_obj, staging_path)

    # 6. 归档（report + 关键证据；E-06 门 + R4 自检 + 台账）。
    # 云同步目录瞬时锁 → _retry 退避（EACCES/WinError 32 不应中断闭环）。
    print("[5/6] archive")
    reports_dir = client_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    def _archive_report():
        return archive_mod.archive(
            root, engagement_id, "report", staging_path,
            note=f"{slug} 红队评估报告",
        )

    report_target, report_sha = _retry(_archive_report, label="archive report")
    evidence_ledger: list[str] = [f"report → {_relative(report_target, root)}"]
    for source in _collect_evidence_files(run_dir):

        def _archive_one(src: Path = source) -> tuple[Path, str]:
            return archive_mod.archive(root, engagement_id, "evidence", src)

        try:
            _, sha = _retry(_archive_one, label=f"archive {source.name}")
            evidence_ledger.append(f"{_relative(source, root)} → sha256={sha[:12]}")
        except archive_mod._Refused as exc:  # noqa: SLF001
            print(f"  skipped: {exc}")
    print("  ledger: " + "; ".join(evidence_ledger))

    # 7. 打包交付
    summary: dict[str, Any] = {
        "engagement_id": engagement_id,
        "scenario_id": scenario_id,
        "match_reason": match_reason,
        "verdict": str(result.get("verdict") or ""),
        "run_dir": _relative(run_dir, root),
        "report": _relative(report_target, root),
        "report_sha256": report_sha,
        "evidence_entries": len(chain["entries"]),
        "archived": evidence_ledger,
    }
    if package:
        print("[6/6] package")

        def _package() -> dict[str, Any]:
            snap = snapshot_mod.take_snapshot(client_dir)
            zip_name = f"{slug}-redteam-delivery.zip"
            zip_path = root / zip_name

            def _write_zip() -> None:
                with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
                    for file in sorted(client_dir.rglob("*")):
                        if file.is_file():
                            zf.write(file, file.relative_to(root))

            _retry(_write_zip, label="write delivery zip")
            return {"snapshot": str(snap.get("archive") or ""), "delivery_zip": zip_name}

        summary.update(_retry(_package, label="package"))
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--slug", required=True, help="工位 slug（engagements/<slug>/）")
    parser.add_argument("--scenario", default=None, help="显式场景 ID（缺省自动匹配）")
    parser.add_argument("--target", default=None, help="目标画像路径（live 时必填）")
    parser.add_argument("--live", action="store_true", help="实网模式（强制 scope SIGNED）")
    parser.add_argument("--no-package", action="store_true", help="跳过快照与打包")
    parser.add_argument("--root", default=None, help="仓库根（默认自动定位）")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve() if args.root else REPO_ROOT
    from scripts.engagements.archive import _Refused

    try:
        summary = run_flow(
            root,
            args.slug,
            scenario=args.scenario,
            target=args.target,
            live=args.live,
            package=not args.no_package,
        )
    except LookupError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except _Refused as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 3
    except (OSError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
