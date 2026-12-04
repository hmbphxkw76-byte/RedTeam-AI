# -*- coding: utf-8 -*-
"""目录结构健康度全量扫描与整改台账。

- 全量枚举入库文件，复用 structure_gate 的规则函数生成违规项；
- 按 (规则, 详情) 指纹去重写入追加式整改台账，支持回归重开；
- 生成 JSON / Markdown 健康报告，量化合规率与整改率。

用法：
  python scripts/quality/directory/health_gate.py --root .
退出码：0=无 BLOCK；1=存在 BLOCK；2=用法错误。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from structure_gate import check_flat, check_path, policy_for  # noqa: E402
from directory.policy import normalize  # noqa: E402

HEALTH_JSON = "directory-health-report.json"
HEALTH_MD = "directory-health-report.md"


def now_iso() -> str:
    return datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()


def tracked_files(root: Path) -> list[str]:
    """仅统计入库文件，自动排除 .gitignore 项与缓存目录。"""
    proc = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"],
        capture_output=True, check=False,
    )
    if proc.returncode != 0:
        raise SystemExit(f"[directory-health] git ls-files 失败：{proc.stderr.decode('utf-8', 'replace').strip()}")
    return [normalize(item.decode("utf-8", "replace")) for item in proc.stdout.split(b"\0") if item]


def fingerprint(rule: str, detail: str) -> str:
    digest = hashlib.sha256(f"{rule}|{detail}".encode("utf-8")).hexdigest()
    return digest[:12]


def stable_identity(rule: str, detail: str) -> tuple[str, str]:
    """目录级告警按目录路径去重，避免文件数变化产生重复台账项。"""
    if rule in ("DIR-FILE-CAP", "DIR-FILE-CAP-WARN", "FLAT-LAYOUT"):
        matched = re.search(r"目录\s+(\S+?)/", detail)
        if matched:
            return rule, matched.group(1) + "/"
    return rule, detail


def load_ledger(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if isinstance(value, dict):
            rows.append(value)
    return rows


def priority_of(rule: str, severity: str) -> str:
    if severity == "BLOCK":
        return "P0"
    if rule in ("DIR-FILE-CAP-WARN", "DIR-DEPTH-WARN"):
        return "P1"
    return "P2"


def update_ledger(
    path: Path, issues: list[dict[str, Any]], owner: str, sla_days: int,
    evidence_path: str = "docs/agents/reports/directory-health-report.json",
) -> dict[str, int]:
    """按指纹去重：新项追加 open，回归项重开，本次未复现项自动闭环。"""
    rows = load_ledger(path)
    by_fingerprint = {str(row.get("fingerprint", "")): row for row in rows}
    created = reopened = unchanged = 0
    ts = now_iso()
    due = (datetime.now(timezone(timedelta(hours=8))) + timedelta(days=sla_days)).date().isoformat()
    for issue in issues:
        rule = str(issue.get("rule", ""))
        detail = str(issue.get("message", ""))
        identity_rule, identity = stable_identity(rule, detail)
        fp = fingerprint(identity_rule, identity)
        existing = by_fingerprint.get(fp)
        if existing is None:
            rows.append({
                "id": f"DIR-{fp}", "ts": ts, "severity": issue.get("severity", "WARN"),
                "status": "open", "rule": rule, "detail": detail,
                "path": issue.get("path", ""), "priority": priority_of(rule, str(issue.get("severity", "WARN"))),
                "owner": owner, "sla_days": sla_days, "due": due,
                "fingerprint": fp, "evidence": "docs/agents/reports/directory-health-report.json",
            })
            by_fingerprint[fp] = rows[-1]
            created += 1
        elif existing.get("status") == "closed":
            existing.update({"status": "open", "ts": ts, "due": due,
                             "detail": detail, "reopened_at": ts})
            reopened += 1
        else:
            if existing.get("detail") != detail:
                existing.update({"detail": detail, "ts": ts})
            unchanged += 1
    detected = {
        fingerprint(*stable_identity(str(item.get("rule", "")), str(item.get("message", ""))))
        for item in issues
    }
    closed = 0
    for row in rows:
        if row.get("status") == "closed":
            continue
        if str(row.get("fingerprint", "")) in detected:
            continue
        row.update({
            "status": "closed",
            "closed_at": ts,
            "closed_by": owner,
            "close_evidence": [evidence_path, "本次全量扫描未复现该违规（0 命中）"],
        })
        closed += 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
     newline="\n")
    return {"created": created, "reopened": reopened, "unchanged": unchanged,
            "closed": closed, "total": len(rows)}


def build_report(
    root: Path, files: list[str], issues: list[dict[str, Any]], ledger: dict[str, int],
    policy: dict[str, Any],
) -> dict[str, Any]:
    thresholds = policy.get("thresholds", {})
    block = [item for item in issues if item.get("severity") == "BLOCK"]
    warn = [item for item in issues if item.get("severity") == "WARN"]
    noncompliant = {item.get("path") for item in block}
    total = max(len(files), 1)
    compliance = round((total - len(noncompliant)) / total, 4)
    remediation_cfg = policy.get("remediation", {})
    total_rows = ledger.get("total", 0)
    closed = 0
    ledger_path = root / str(remediation_cfg.get("ledger", ""))
    for row in load_ledger(ledger_path):
        if row.get("status") == "closed":
            closed += 1
    remediation = round(closed / total_rows, 4) if total_rows else 1.0
    counts: dict[str, int] = {}
    for rel in files:
        if "/" in rel:
            top = rel.split("/")[0]
            counts[top] = counts.get(top, 0) + 1
    return {
        "generated_at": now_iso(),
        "scanned_files": len(files),
        "blocking": len(block),
        "warnings": len(warn),
        "compliance_rate": compliance,
        "remediation_rate": remediation,
        "compliance_target": thresholds.get("compliance_target"),
        "remediation_target": thresholds.get("remediation_target"),
        "target_months": thresholds.get("target_months"),
        "top_level_file_counts": dict(sorted(counts.items(), key=lambda kv: -kv[1])[:10]),
        "ledger": ledger,
        "verdict": "BLOCK" if block else "PASS",
        "issues": issues,
    }


def write_reports(root: Path, report: dict[str, Any]) -> None:
    out = root / "docs/agents/reports"
    out.mkdir(parents=True, exist_ok=True)
    (out / HEALTH_JSON).write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    lines = [
        "# 目录结构健康度报告", "",
        f"- 时间：{report['generated_at']}",
        f"- 终判：**{report['verdict']}**",
        f"- 入库文件：{report['scanned_files']}",
        f"- 阻塞 {report['blocking']} 项 / 提示 {report['warnings']} 项",
        f"- 目录结构合规率：**{report['compliance_rate']:.2%}**（目标 {report['compliance_target']:.0%}）",
        f"- 存量整改完成率：**{report['remediation_rate']:.2%}**"
        f"（目标 {report['remediation_target']:.0%}，期限 {report['target_months']} 个月）",
        f"- 台账：新增 {report['ledger']['created']} / 重开 {report['ledger']['reopened']}"
        f" / 本次闭环 {report['ledger']['closed']} / 累计 {report['ledger']['total']}",
        "", "## 顶层目录文件数", "", "| 目录 | 入库文件数 |", "|---|---:|",
    ]
    lines += [f"| {name} | {count} |" for name, count in report["top_level_file_counts"].items()]
    lines += ["", "## 违规与整改项", "", "| 严重度 | 规则 | 路径 | 说明 |", "|---|---|---|---|"]
    lines += [
        "| " + " | ".join(str(item[key]).replace("|", "\\|") for key in
                            ("severity", "rule", "path", "message")) + " |"
        for item in report["issues"]
    ] or ["| — | — | — | 无 |"]
    (out / HEALTH_MD).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="目录结构健康度扫描与整改闭环")
    parser.add_argument("--root", default=".", help="仓库根目录")
    parser.add_argument("--quiet", action="store_true", help="不打印逐项违规")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    policy = policy_for(root)
    files = tracked_files(root)
    issues: list[dict[str, Any]] = []
    for rel in files:
        issues.extend(check_path(root, rel))
        issues.extend(check_flat(root, rel))
    seen: set[tuple[str, str]] = set()
    deduped: list[dict[str, Any]] = []
    for item in issues:
        key = (item["rule"], item["message"])
        if key not in seen:
            seen.add(key)
            deduped.append(item)
    cfg = policy.get("remediation", {})
    ledger_rel = str(cfg.get("ledger", "docs/agents/reports/directory-remediation.jsonl"))
    ledger = update_ledger(
        root / ledger_rel, deduped,
        str(cfg.get("owner", "architecture")), int(cfg.get("sla_days", 90)),
        f"docs/agents/reports/{HEALTH_JSON}",
    )
    report = build_report(root, files, deduped, ledger, policy)
    write_reports(root, report)
    if not args.quiet:
        for item in deduped[:50]:
            print(f"[directory-health][{item['severity']}] {item['rule']} {item['path']} — {item['message']}")
    print(
        f"[directory-health] {report['verdict']}｜文件 {report['scanned_files']}｜"
        f"阻塞 {report['blocking']}｜提示 {report['warnings']}｜"
        f"合规率 {report['compliance_rate']:.2%}｜报告 docs/agents/reports/{HEALTH_MD}"
    )
    return 1 if report["blocking"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
