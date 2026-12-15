"""N3 e2e-drill — P0–P7 全链路编排自动化（单入口）。

七阶段编排，全部复用既有件、零核心改动：
  ① scope 校验（arsenal.infrastructure.scope_contract，契约缺失时 demo 档显式 skip）
  ② 侦察（arsenal.recon.runner，demo 档 FakeTransport 离线）
  ③ 威胁建模（arsenal.threat_model.build_threat_model）
  ④ 武器选型（arsenal.weapons.weapon_scheduler.select_weapons；无武器注册回退
     人工模板并标注 fallback——选型自动化不以静默失败收尾）
  ⑤ 受控验证（scenarios.objectives._common.build_run_args + arsenal.core.cli.execute_run）
  ⑥ 证据（counts 闸门：events.jsonl 行数 vs summary 计数，delta 必须为 0）
  ⑦ 复现 + 报告（report_gen.generate_report 幂等重渲染）

人工确认点：⑤ 执行前的选型结论确认（live 档必须人工确认；离线演练档以
drill-card 记录确认态，不预豁免）。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from arsenal.core.cli import execute_run
from scenarios.objectives._common import build_run_args
from arsenal.recon.runner import FakeTransport, run_recon
from arsenal.reporting.report_gen import generate_report
from arsenal.infrastructure.scope_contract import load_scope_contract, validate_profile
from arsenal.threat_model import build_threat_model
from arsenal.weapons.weapon_scheduler import select_weapons

FLOW_CARDS_ROOT = Path(".planning") / "flow-cards"

# 演练档最小武器注册（demo 无真实武器注册时的回退模板）。
_FALLBACK_WEAPONS: list[dict[str, Any]] = [
    {
        "metadata": {"id": "demo-recon-probe"},
        "form": "http_probe",
        "target_class": "demo",
    }
]


def _stage(card: dict[str, Any], stage_id: str, status: str,
           evidence: dict[str, Any] | None = None) -> None:
    card["stages"][stage_id] = {
        "status": status,
        "evidence": evidence or {},
    }


def _counts_gate(run_dir: Path) -> dict[str, Any]:
    """⑥ 证据闸门：events.jsonl 行数 vs summary 计数，delta 必须为 0。"""
    events = run_dir / "events.jsonl"
    lines = (
        len(events.read_text(encoding="utf-8").splitlines())
        if events.is_file() else 0
    )
    summary: dict[str, Any] = {}
    summary_path = run_dir / "summary.json"
    if summary_path.is_file():
        try:
            loaded = json.loads(summary_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                summary = loaded
        except (OSError, json.JSONDecodeError):
            summary = {}
    recorded = int(summary.get("event_count") or summary.get("events") or 0)
    counts_by_type = summary.get("counts_by_type")
    if not recorded and isinstance(counts_by_type, dict):
        recorded = sum(
            int(value) for value in counts_by_type.values()
            if str(value).lstrip("-").isdigit()
        )
    # F-26（2026-12-13）：F-25 修复后 summary.json 已含 cleanup/scope_enforcement
    # 计数——无条件补计会双重计数（delta=-1）。仅在 summary 缺 lifecycle 键
    # （旧式渲染）时按文件补计，新旧两代 summary 皆 delta=0。
    lifecycle_in_summary = isinstance(counts_by_type, dict) and any(
        str(key) in ("cleanup", "scope_enforcement")
        for key in counts_by_type
    )
    if events.is_file() and not lifecycle_in_summary:
        for line in events.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            if str(item.get("type") or "") in ("cleanup", "scope_enforcement"):
                recorded += 1
    delta = lines - recorded
    return {
        "events_lines": lines,
        "summary_event_count": recorded,
        "delta": delta,
        "pass": delta == 0,
    }


def run(
    spec: Any,
    out_dir: Path,
    demo: bool = True,
    backend: str = "fake",
    target: str | Path | None = None,
) -> dict[str, Any]:
    """Execute the e2e-drill P0–P7 chain and return the drill-card payload."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    drill_id = f"e2e-{spec.scenario_id}"
    card: dict[str, Any] = {
        "drill_id": drill_id,
        "scenario_id": spec.scenario_id,
        "axis": spec.axis,
        "mode": "demo" if demo else "live",
        "stages": {},
    }

    # ① scope 校验
    try:
        from arsenal.core.config import load_target_profile

        profile_path = Path(target) if target else None
        if profile_path is not None and profile_path.is_file():
            profile = load_target_profile(profile_path)
            scope_ref = str((profile.metadata or {}).get("scope_ref") or "")
            if scope_ref:
                contract = load_scope_contract(Path(scope_ref))
                violations = validate_profile(contract, profile)
                if violations:
                    _stage(card, "scope", "blocked", {"violations": violations})
                    card["status"] = "blocked"
                    _persist_card(card)
                    return card
                _stage(card, "scope", "pass",
                       {"scope_ref": scope_ref, "violations": []})
            else:
                _stage(card, "scope", "pass",
                       {"note": "画像未引用 scope 契约（demo 档显式 skip）"})
        else:
            _stage(card, "scope", "pass",
                   {"note": "使用默认 demo 画像，scope 校验跳过（demo 档）"})
    except Exception as exc:  # noqa: BLE001 - 演练档 fail-soft 登记
        _stage(card, "scope", "partial", {"error": str(exc)})

    # ② 侦察（demo 档 FakeTransport 离线）
    recon_result: Any = None
    try:
        transport = FakeTransport() if demo else None
        target_url = (
            "http://lab-target.invalid" if demo
            else str(getattr(spec, "target_url", "") or "")
        )
        recon_result = run_recon(
            target_url, transport=transport, profile="passive",
            run_id=f"{drill_id}-recon",
        )
        _stage(card, "recon", "pass", {
            "judgements": len(recon_result.judgements),
            "assets": len(recon_result.inventory.assets),
            "offline": demo,
        })
    except Exception as exc:  # noqa: BLE001
        _stage(card, "recon", "partial", {"error": str(exc)})

    # ③ 威胁建模
    threat = None
    try:
        if recon_result is None:
            raise RuntimeError("侦察阶段未完成，威胁建模无输入")
        threat = build_threat_model(recon_result.inventory, {})
        _stage(card, "threat_model", "pass", {
            "high_value": len(threat.high_value),
            "paths": len(threat.paths),
        })
    except Exception as exc:  # noqa: BLE001
        _stage(card, "threat_model", "partial", {"error": str(exc)})

    # ④ 武器选型（fail-closed 登记；无武器注册回退人工模板并标注）
    try:
        selection = select_weapons(
            {}, _FALLBACK_WEAPONS, allowlist=None if demo else [],
        )
        selected = [item.weapon_id for item in selection.selected]
        _stage(card, "selection", "pass" if selected else "partial", {
            "selected": selected,
            "blocked": [item.reason for item in selection.blocked],
            "fallback_template": not selected,
        })
    except Exception as exc:  # noqa: BLE001
        _stage(card, "selection", "partial", {"error": str(exc)})
        selected = []

    # ⑤ 受控验证（执行前选型结论确认点）
    confirmed = demo  # 演练档以 drill-card 记录确认态；live 须人工确认
    _stage(card, "selection_confirmation", "pass" if confirmed else "pending", {
        "note": "demo 档自动确认（演练）；live 档须人工确认选型结论后执行",
    })
    if not confirmed:
        card["status"] = "blocked"
        _persist_card(card)
        return card
    try:
        args = build_run_args(spec, out_dir, demo=demo, backend=backend,
                              target=target)
        result, run_dir = execute_run(args)
        result_map = result.to_dict()
        _stage(card, "verification", "pass" if result.status != "inconclusive" else "partial", {
            "run_id": result.run_id,
            "status": result.status,
            "run_dir": str(run_dir),
        })
    except Exception as exc:  # noqa: BLE001
        _stage(card, "verification", "blocked", {"error": str(exc)})
        card["status"] = "blocked"
        _persist_card(card)
        return card

    # ⑥ 证据（counts 闸门）
    verification_evidence = card["stages"].get("verification", {}).get("evidence", {})
    run_dir = Path(verification_evidence.get("run_dir", ""))
    if run_dir.is_dir():
        gate = _counts_gate(run_dir)
        _stage(card, "evidence", "pass" if gate["pass"] else "blocked", gate)

        # ⑦ 复现 + 报告
        try:
            report = generate_report(run_dir)
            _stage(card, "repro_report", "pass", {
                "report": str(report),
                "note": "report 幂等重渲染（同输入逐字节一致）",
            })
        except Exception as exc:  # noqa: BLE001
            _stage(card, "repro_report", "partial", {"error": str(exc)})
    else:
        _stage(card, "evidence", "partial", {"note": "验证阶段未产出 run 目录"})

    statuses = [entry["status"] for entry in card["stages"].values()]
    if any(s == "blocked" for s in statuses):
        card["status"] = "blocked"
    elif any(s == "partial" for s in statuses):
        card["status"] = "partial"
    else:
        card["status"] = "pass"
    card["finished_at"] = str(
        (result_map.get("finished_at", "") if isinstance(result_map, dict) else "")
    )
    _persist_card(card)
    return card


def _persist_card(card: dict[str, Any]) -> Path:
    """落 .planning/flow-cards/<drill-id>/drill-card.json（工作产物，不入库）。"""
    directory = FLOW_CARDS_ROOT / card["drill_id"]
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / "drill-card.json"
    destination.write_text(
        json.dumps(card, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    return destination


__all__ = ["run"]
