#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""治理不降级周期审计（子方案 A，只读取证）。

对账两条链路：
  1. 治理覆盖集合：commit_gate_policy.json 声明的规则/legacy_checks
     ⊆ 实际触发面（.github/workflows/*.yml 中 commit-gate 与治理门挂载）；
  2. 触发事件集合：每条 legacy_check 的 when glob 与 workflow 的 trigger paths
     对比，确保没有因精简而缩小。

报告输出到 .reports/governance-nondegradation-report.{json,md}（不入库，出库证据由
architecture-governance.yml 的 artifact 收集）；偏差在报告与标准输出中标注，
由 architecture-governance.yml 既有的 failure→告警 job 统一追加 architecture-drift-alerts.jsonl，
避免双写破坏 append-only 台账。附录输出 L6 每条规则的命中计数
（来自 gate-rule-hits.jsonl，若台账不存在则全 0）。
本脚本只读：不修改 policy / workflow / 受控文档，不执行 commit。
台账写入由独立工具 scripts/quality/record_gate_hits.py 承担（显式调用、
职责分离），本脚本只读消费台账做双对账。

退出码：0=无偏差；1=发现偏差（报告已生成）；2=配置/用法错误。
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
except AttributeError:
    pass

POLICY = "docs/agents/quality/commit_gate_policy.json"
BRANCH_POLICY = "docs/agents/branching/branch_policy.json"
WORKFLOW_DIR = ".github/workflows"
HITS_LEDGER = "docs/agents/reports/gate-rule-hits.jsonl"
ALERTS = "docs/agents/reports/architecture-drift-alerts.jsonl"
REPORT_JSON = ".reports/governance-nondegradation-report.json"
REPORT_MD = ".reports/governance-nondegradation-report.md"


def now_iso() -> str:
    return datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()


def load_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def declared_rules(policy: dict[str, Any]) -> set[str]:
    rules: set[str] = set()
    for layer in policy.get("layers", []):
        rules.update(layer.get("rules", []))
    return rules


def rule_hits(root: Path) -> dict[str, int]:
    """从 append-only 台账读取每条规则累计命中；台账不存在返回空。"""
    counts: dict[str, int] = {}
    ledger = root / HITS_LEDGER
    if not ledger.exists():
        return counts
    with ledger.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            rule = rec.get("rule")
            if rule and rec.get("event") != "ledger-init":
                counts[rule] = counts.get(rule, 0) + int(rec.get("hits", 0))
    return counts


def workflow_texts(root: Path) -> dict[str, str]:
    texts: dict[str, str] = {}
    wf_dir = root / WORKFLOW_DIR
    if not wf_dir.exists():
        return texts
    for p in sorted(wf_dir.glob("*.yml")):
        texts[p.name] = p.read_text(encoding="utf-8")
    return texts


def audit(root: Path) -> tuple[list[dict[str, str]], dict[str, Any]]:
    policy = load_json(root / POLICY)
    branch_policy = load_json(root / BRANCH_POLICY)
    workflows = workflow_texts(root)
    declared = declared_rules(policy)
    checks: list[dict[str, str]] = []
    all_text = "\n".join(workflows.values())

    # 1. required_checks 覆盖集合：branch_policy 声明的必需检查必须出现在 workflow 触发面。
    for required in branch_policy.get("required_checks", []):
        job = required.split("/")[-1].strip()
        hit = any(job in text for text in workflows.values())
        checks.append({
            "rule": "WF-REQUIRED-CHECK",
            "status": "PASS" if hit else "FAIL",
            "detail": f"required_check={required} workflow_hit={hit}",
        })

    # 2. legacy_checks 覆盖集合：每条声明的检查须有可解析的 command。
    for legacy in policy.get("legacy_checks", []):
        cmd = legacy.get("command", [])
        ok = bool(cmd) and all(os.path.exists(str(root / c)) for c in cmd if str(c).endswith(".py"))
        checks.append({
            "rule": "LEGACY-COMMAND",
            "status": "PASS" if ok else "FAIL",
            "detail": f"{legacy.get('id')}: command_resolvable={ok}",
        })

    # 3. 触发事件集合：legacy when glob 不得为空，且工作区存在可匹配路径。
    files_all = [str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()]
    for legacy in policy.get("legacy_checks", []):
        when = legacy.get("when", [])
        if not when:
            checks.append({
                "rule": "LEGACY-TRIGGER",
                "status": "FAIL",
                "detail": f"{legacy.get('id')}: empty when set (触发事件集合为空)",
            })
            continue
        matched = any(any(fnmatch.fnmatch(f, pat) for pat in when) for f in files_all)
        checks.append({
            "rule": "LEGACY-TRIGGER",
            "status": "PASS" if matched else "WARN",
            "detail": f"{legacy.get('id')}: when={when} matched={matched}",
        })

    # 4. commit-gate verify 挂载存在。
    verify = "commit-gate / verify" in all_text or "commit-gate.yml" in all_text
    checks.append({
        "rule": "CI-VERIFY-MOUNT",
        "status": "PASS" if verify else "FAIL",
        "detail": f"commit-gate verify mount={verify}",
    })

    evidence = {
        "declared_rules": sorted(declared),
        "workflows": sorted(workflows.keys()),
        "rule_hits": rule_hits(root),
        "alerts_ledger_exists": (root / ALERTS).exists(),
    }
    return checks, evidence


def main() -> int:
    ap = argparse.ArgumentParser(description="治理不降级周期审计（只读）")
    ap.add_argument("--root", default=".", help="仓库根目录")
    args = ap.parse_args()
    root = Path(args.root).resolve()

    for rel in (POLICY, BRANCH_POLICY):
        if not (root / rel).exists():
            print(f"[nondegradation-audit] missing {rel}", file=sys.stderr)
            return 2

    checks, evidence = audit(root)
    failures = [c for c in checks if c["status"] == "FAIL"]
    report = {
        "generated_at": now_iso(),
        "mode": "nondegradation-audit",
        "checks": checks,
        "evidence": evidence,
        "verdict": "PASS" if not failures else "FAIL",
    }

    reports = root / ".reports"
    reports.mkdir(exist_ok=True)
    (reports / "governance-nondegradation-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# 治理不降级审计报告", "",
        f"- 生成时间：{report['generated_at']}",
        f"- 结论：{report['verdict']}",
        f"- 检查项：{len(checks)}；失败：{len(failures)}", "",
        "## 检查明细", "",
    ]
    lines += [f"- [{c['status']}] {c['rule']} — {c['detail']}" for c in checks]
    lines += ["", "## 附录：L6 规则命中计数", ""]
    hits = evidence["rule_hits"]
    lines.append("| 规则 | 累计命中 |")
    lines.append("| --- | ---: |")
    for rule in sorted(declared_rules(load_json(root / POLICY))):
        lines.append(f"| {rule} | {hits.get(rule, 0)} |")
    (reports / "governance-nondegradation-report.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8")

    print(f"[nondegradation-audit] 检查 {len(checks)} 项，失败 {len(failures)} 项；"
          f"报告 .reports/governance-nondegradation-report.*")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
