#!/usr/bin/env python
"""文档退役扫描与处置执行器（document_retirement_policy.json 的机器执行层）。

定位：documentation-ssot-standards.md §6.2 退役协议的量化自动化层。扫描只产出候选，
一切处置由人工裁定；本脚本零自动删除。与 ADR-005/006/008 的既有裁决共存。

子命令
-----
scan    只读扫描：按策略类型矩阵评估每份在范围文档，候选报告出库 .reports/（不入库）。
        候选数不为阻断条件，退出码恒 0（配置错误为 2）。
verify  审计校验：策略 JSON 结构 + 追加式审计日志完整性（9 要素/时间序/指纹）+
        docs/archive/REGISTRY.md 行指向。接入提交门禁 LEGACY-DOC-RETIREMENT。
apply   受控处置：必须携带经人工确认的处置计划 JSON；默认 dry-run 仅打印计划，
        加 --apply 才落盘。豁免组（T0/T0b/T7）与外部治理域（T8/T9）拒绝，
        design 域（T6）拒绝直执行并转 design_guard 人工流程。

处置计划 JSON 形如::

    {"plan_id": "retire-20261204-01", "approval_evidence": "issue #NN / 确认记录",
     "items": [{"path": "docs/x.md", "disposition": "archive",
                "rule_id": "T2", "superseded_by": "docs/y.md",
                "anchor": {"kind": "docs-archive"}, "category": "general"}]}

退出码：0=完成；1=策略拒绝或执行失败；2=用法/配置错误。
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

POLICY_REL = "docs/agents/quality/document_retirement_policy.json"
REGISTRY_REL = "docs/agents/quality/docs_registry.json"
ARCHIVE_DIR_REL = "docs/archive"
ARCHIVE_REGISTRY_REL = "docs/archive/archive-registry.md"
REPORT_JSON_REL = ".reports/doc-retirement-scan-report.json"
REPORT_MD_REL = ".reports/doc-retirement-scan-report.md"
DISPOSITIONS = ("deprecate", "archive", "delete")
AUDIT_REQUIRED_FIELDS = ("ts", "operator", "doc_path", "disposition", "rule_id",
                         "approval_evidence", "commit_sha", "recovery", "blob_sha_before")
POLICY_REQUIRED_KEYS = ("version", "scope", "grace_periods_days", "dispositions",
                        "audit_log", "types")
HEADER_STATUS_RE = re.compile(r"\*\*状态\*\*：[^｜]*")
LINENUM_REF_RE_TEMPLATE = r"[A-Za-z0-9_./-]*{stem}\.md:\d+"


class PolicyError(ValueError):
    """策略或输入不可用（退出码 2）。"""


class Refusal(Exception):
    """处置计划命中策略拒绝条件（退出码 1）。"""


# ---------- 基础工具 ----------


def load_json(path: Path) -> Any:
    if not path.is_file():
        raise PolicyError(f"file missing: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise PolicyError(f"invalid JSON in {path}: {exc}") from exc


def load_policy(root: Path) -> dict[str, Any]:
    data = load_json(root / POLICY_REL)
    if not isinstance(data, dict):
        raise PolicyError("policy root must be a mapping")
    for key in POLICY_REQUIRED_KEYS:
        if key not in data:
            raise PolicyError(f"policy missing field: {key}")
    return data


def load_registry(root: Path) -> list[dict[str, Any]]:
    data = load_json(root / REGISTRY_REL)
    documents = data.get("documents")
    if not isinstance(documents, list):
        raise PolicyError("registry.documents must be a list")
    return [e for e in documents if isinstance(e, dict)]


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def fingerprint(rule_id: str, doc_path: str, disposition: str) -> str:
    raw = f"{rule_id}|{doc_path}|{disposition}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def match_any(rel: str, patterns: list[str]) -> bool:
    normalized = rel.replace("\\", "/")
    return any(fnmatch.fnmatch(normalized, str(p)) for p in patterns)


def rel_posix(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def has_git(root: Path) -> bool:
    return (root / ".git").exists()


def run_git(root: Path, *args: str) -> subprocess.CompletedProcess[str] | None:
    if not has_git(root):
        return None
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


def head_sha(root: Path) -> str:
    proc = run_git(root, "rev-parse", "--short", "HEAD")
    return proc.stdout.strip() if proc and proc.returncode == 0 else "no-git"


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def days_since(ts: str | None) -> float | None:
    if not ts:
        return None
    try:
        then = datetime.fromisoformat(ts)
    except ValueError:
        return None
    return max(0.0, (datetime.now(timezone.utc).astimezone() - then).total_seconds() / 86400.0)


# ---------- 范围与分类 ----------


def walk_scope(root: Path, policy: dict[str, Any]) -> list[str]:
    """收集策略范围内的全部 markdown 文档（仓库相对 posix 路径，已排序）。"""
    include = [str(p) for p in policy["scope"]["include"]]
    exclude = [str(p) for p in policy["scope"].get("exclude", [])]
    found: set[str] = set()
    for pattern in include:
        for path in root.glob(pattern):
            if path.is_file() and path.suffix == ".md":
                found.add(rel_posix(path, root))
    return sorted(rel for rel in found if not match_any(rel, exclude))


def classify(rel: str, types: list[dict[str, Any]]) -> dict[str, Any] | None:
    """按策略 types 列表顺序返回首个命中的类型定义（顺序即优先级）。"""
    for entry in types:
        if match_any(rel, [str(p) for p in entry.get("match", [])]):
            return entry
    return None


# ---------- 信号采集 ----------


def doc_age_days(root: Path, rel: str) -> int | None:
    proc = run_git(root, "log", "-1", "--format=%ct", "--", rel)
    if proc is None or proc.returncode != 0 or not proc.stdout.strip():
        target = root / rel
        if not target.is_file():
            return None
        stamp = target.stat().st_mtime
    else:
        stamp = float(proc.stdout.strip())
    return max(0, int((datetime.now(timezone.utc).timestamp() - stamp) / 86400))


def _source_files(root: Path, policy: dict[str, Any]) -> list[Path]:
    files: set[Path] = set()
    for pattern in policy.get("reference_scan", {}).get("sources", []):
        for path in root.glob(str(pattern)):
            if path.is_file():
                files.add(path)
    return sorted(files)


def reference_counters(root: Path, rels: list[str], policy: dict[str, Any]) -> dict[str, dict[str, int]]:
    """统计每份文档的入链来源文件数，按引用方类别分组；排除自引用。"""
    rel_set = set(rels)
    variants: dict[str, tuple[str, ...]] = {}
    for rel in rels:
        alt = rel[5:] if rel.startswith("docs/") else rel
        variants[rel] = (rel, alt)
    sources = _source_files(root, policy)
    counters = {
        "refs_all": {rel: 0 for rel in rels},
        "refs_ci": {rel: 0 for rel in rels},
        "refs_code": {rel: 0 for rel in rels},
        "refs_skill": {rel: 0 for rel in rels},
        "refs_root": {rel: 0 for rel in rels},
        "refs_skill_ci_scripts": {rel: 0 for rel in rels},
        "refs_agents_workflows_scripts": {rel: 0 for rel in rels},
    }
    for src in sources:
        src_rel = rel_posix(src, root)
        try:
            text = src.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        in_ci = src_rel.startswith(".github/workflows/")
        in_code = src_rel.startswith("scripts/") or in_ci
        in_skill = src_rel.startswith("skills/")
        in_root = src_rel in {"AGENTS.md", "README.md", "GLOSSARY.md", "CONTRACT_NOTES.md"}
        in_agents = src_rel == "AGENTS.md"
        for rel in rels:
            if src_rel == rel:
                continue
            if not any(variant in text for variant in variants[rel]):
                continue
            counters["refs_all"][rel] += 1
            if in_ci:
                counters["refs_ci"][rel] += 1
            if in_code:
                counters["refs_code"][rel] += 1
            if in_skill:
                counters["refs_skill"][rel] += 1
            if in_root:
                counters["refs_root"][rel] += 1
            if in_skill or in_code:
                counters["refs_skill_ci_scripts"][rel] += 1
            if in_agents or in_code:
                counters["refs_agents_workflows_scripts"][rel] += 1
    return counters


def line_number_refs(root: Path, rel: str, sources: list[Path]) -> int:
    stem = re.escape(Path(rel).stem)
    pattern = re.compile(LINENUM_REF_RE_TEMPLATE.format(stem=stem))
    hits = 0
    for src in sources:
        if rel_posix(src, root) == rel:
            continue
        try:
            text = src.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if pattern.search(text):
            hits += 1
    return hits


def decommission_days(rel: str, policy: dict[str, Any]) -> int | None:
    entries = policy.get("decommission_registry", {}).get("entries", {})
    best_key = ""
    best_days: int | None = None
    for key, value in entries.items():
        key_s = str(key)
        hit = rel == key_s or rel.startswith(key_s if key_s.endswith("/") else key_s + "/")
        if not hit and any(ch in key_s for ch in "*?["):
            hit = match_any(rel, [key_s])
        if hit and len(key_s) > len(best_key):
            best_key = key_s
            best_days = int(value)
    return best_days


# ---------- 判定 ----------


def _cond_self_historical(signals: dict[str, Any]) -> bool | None:
    value = signals.get("registry_status")
    if value is None:
        return None
    return value == "historical"


def _cond_superseded_with_successor(signals: dict[str, Any]) -> bool | None:
    value = signals.get("registry_status")
    if value is None:
        return None
    return value == "historical" and bool(signals.get("superseded_by"))


def _cond_line_refs_cleared(signals: dict[str, Any]) -> bool | None:
    value = signals.get("line_number_refs")
    if value is None:
        return None
    return value == 0


CONDITION_EVALUATORS: dict[str, Callable[[dict[str, Any]], bool | None]] = {
    "registry_status == historical": _cond_self_historical,
    "successor_active_and_self_historical": _cond_superseded_with_successor,
    "replaced_by_newer_template": _cond_superseded_with_successor,
    "tracked_contract_replaced_and_new_ledger_established": lambda _s: None,
    "newer_report_of_same_kind_generated": lambda _s: None,
    "claims_fully_landed_in_design_ssot": lambda _s: None,
    "all_updated_or_invalidated": _cond_line_refs_cleared,
    "decisions_landed_or_invalidated": lambda _s: None,
}

REF_DIMENSION_MAP = {
    "inbound_refs": "refs_all",
    "refs_from_ci": "refs_ci",
    "refs_from_skill_ci_scripts": "refs_skill_ci_scripts",
    "refs_from_agents_workflows_scripts": "refs_agents_workflows_scripts",
}


def evaluate_dimension(spec: dict[str, Any], signals: dict[str, Any]) -> tuple[bool, str]:
    dim = str(spec.get("dimension", "<none>"))
    if "condition" in spec:
        fn = CONDITION_EVALUATORS.get(str(spec["condition"]))
        if fn is None:
            return False, f"{dim}: unknown condition"
        result = fn(signals)
        if result is None:
            return False, f"{dim}: unknown(需人工裁定)"
        return result, f"{dim}: {'满足' if result else '未满足'}"
    value = signals.get(dim)
    if value is None:
        return False, f"{dim}: unknown(无信号)"
    if "gte" in spec:
        return value >= spec["gte"], f"{dim}={value}>={spec['gte']}"
    if "eq" in spec:
        return value == spec["eq"], f"{dim}={value}=={spec['eq']}"
    return False, f"{dim}: 缺少比较器"


def evaluate_rule(retire_when: dict[str, Any] | None,
                  signals: dict[str, Any]) -> tuple[bool, list[str]]:
    if retire_when is None:
        return False, []
    failed: list[str] = []
    for spec in retire_when.get("all", []):
        ok, detail = evaluate_dimension(spec, signals)
        if not ok:
            failed.append(detail)
    return (not failed), failed


def build_signals(root: Path, rel: str, entry: dict[str, Any] | None,
                  counters: dict[str, dict[str, int]], sources: list[Path],
                  policy: dict[str, Any], audit: list[dict[str, Any]]) -> dict[str, Any]:
    age = doc_age_days(root, rel)
    superseded_ts = None
    for record in audit:
        if record.get("doc_path") == rel and record.get("disposition") == "deprecate":
            superseded_ts = record.get("ts")
    signals: dict[str, Any] = {
        "age_days_since_update": age,
        "age_days": age,
        "registry_status": entry.get("status") if entry else None,
        "superseded_by": entry.get("superseded_by") if entry else None,
        "superseded_duration_days": days_since(superseded_ts),
        "line_number_refs": line_number_refs(root, rel, sources),
        "system_decommissioned_days": decommission_days(rel, policy),
        "version_eol_days": decommission_days(rel, policy),
        "feature_decommissioned_days": decommission_days(rel, policy),
    }
    for dim, counter_key in REF_DIMENSION_MAP.items():
        signals[dim] = counters.get(counter_key, {}).get(rel)
    return signals


def suggest_disposition(entry_type: dict[str, Any], entry: dict[str, Any] | None,
                        audit: list[dict[str, Any]], rel: str,
                        policy: dict[str, Any]) -> str:
    allowed = [str(d) for d in entry_type.get("allowed_dispositions", [])]
    status = entry.get("status") if entry else None
    grace = policy.get("grace_periods_days", {})
    if status == "active":
        return "deprecate" if "deprecate" in allowed else ("archive" if "archive" in allowed else "delete")
    if status == "historical":
        if "archive" in allowed and _grace_elapsed(audit, rel, "deprecate", grace.get("deprecate_to_archive", 90)):
            return "archive"
        return "deprecate" if "deprecate" in allowed else ("archive" if "archive" in allowed else "delete")
    return "delete" if "delete" in allowed else (allowed[0] if allowed else "delete")


def _grace_elapsed(audit: list[dict[str, Any]], rel: str, disposition: str, days: float) -> bool:
    elapsed = None
    for record in audit:
        if record.get("doc_path") == rel and record.get("disposition") == disposition:
            elapsed = days_since(str(record.get("ts")))
    return elapsed is not None and elapsed >= days


# ---------- 审计日志 ----------


def audit_path(root: Path) -> Path:
    return root / str(load_policy(root)["audit_log"]["path"])


def load_audit(root: Path, policy: dict[str, Any]) -> list[dict[str, Any]]:
    path = root / str(policy["audit_log"]["path"])
    if not path.is_file():
        return []
    records: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            records.append(json.loads(line))
    return records


def append_audit(root: Path, policy: dict[str, Any], record: dict[str, Any]) -> None:
    path = root / str(policy["audit_log"]["path"])
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def make_record(operator: str, rel: str, disposition: str, rule_id: str,
                approval_evidence: str, head: str, recovery: str,
                blob_sha: str) -> dict[str, str]:
    return {
        "ts": now_iso(),
        "operator": operator,
        "doc_path": rel,
        "disposition": disposition,
        "rule_id": rule_id,
        "approval_evidence": approval_evidence,
        "commit_sha": head,
        "recovery": recovery,
        "blob_sha_before": blob_sha,
        "fingerprint": fingerprint(rule_id, rel, disposition),
    }


# ---------- scan ----------


def cmd_scan(root: Path, json_out: str, md_out: str) -> int:
    policy = load_policy(root)
    rels = walk_scope(root, policy)
    registry_docs = load_registry(root)
    by_path = {str(e.get("path", "")): e for e in registry_docs}
    sources = _source_files(root, policy)
    counters = reference_counters(root, rels, policy)
    audit = load_audit(root, policy)
    candidates: list[dict[str, Any]] = []
    exempt: list[tuple[str, str, str]] = []
    for rel in rels:
        entry_type = classify(rel, policy["types"])
        if entry_type is None:
            continue
        entry = by_path.get(rel)
        signals = build_signals(root, rel, entry, counters, sources, policy, audit)
        hit, failed = evaluate_rule(entry_type.get("retire_when"), signals)
        if entry_type.get("retire_when") is None:
            reason = str(entry_type.get("governed_by") or entry_type.get("note") or "无退役判定")
            exempt.append((rel, str(entry_type["id"]), reason))
        elif hit:
            suggestion = suggest_disposition(entry_type, entry, audit, rel, policy)
            candidates.append({
                "path": rel,
                "type": str(entry_type["id"]),
                "suggestion": suggestion,
                "registry_status": signals.get("registry_status"),
                "signals": {k: v for k, v in signals.items()
                            if k.startswith(("age", "superseded", "refs", "line_number"))},
            })
    payload = {
        "verdict": "CANDIDATES" if candidates else "ZERO-CANDIDATES",
        "generated_at": now_iso(),
        "in_scope": len(rels),
        "candidates": candidates,
        "exempt_count": len(exempt),
        "exempt": [{"path": p, "type": t, "reason": r} for p, t, r in exempt],
    }
    _write_text(root / json_out, json.dumps(payload, ensure_ascii=False, indent=1) + "\n")
    _write_text(root / md_out, _render_md(payload))
    print(f"[doc-retirement] scan | in_scope={len(rels)} candidates={len(candidates)} "
          f"exempt={len(exempt)} report={md_out}")
    return 0


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def _render_md(payload: dict[str, Any]) -> str:
    lines = ["# 文档退役扫描报告", "", f"- 判定：{payload['verdict']}",
             f"- 生成时间：{payload['generated_at']}（本地出库，不入库）",
             f"- 在范围文档：{payload['in_scope']}；候选：{len(payload['candidates'])}；"
             f"豁免/外部治理：{payload['exempt_count']}", ""]
    if payload["candidates"]:
        lines += ["## 候选清单（等待人工逐项/批次裁定，零自动处置）", "",
                  "| 路径 | 类型 | 建议处置 | registry 状态 |", "|---|---|---|---|"]
        for item in payload["candidates"]:
            lines.append(f"| {item['path']} | {item['type']} | {item['suggestion']} "
                         f"| {item.get('registry_status') or '未登记'} |")
        lines.append("")
    else:
        lines += ["## 候选清单", "", "本轮无文档命中退役判定（全部维度未满足或需人工信号）。", ""]
    lines += ["## 永久豁免 / 外部治理域", "",
              "| 路径 | 类型 | 原因 |", "|---|---|---|"]
    for item in payload["exempt"]:
        lines.append(f"| {item['path']} | {item['type']} | {item['reason']} |")
    lines += ["", "> 处置须携带经确认的计划执行 `apply`；删除另需归档锚点与宽限期核验。"]
    return "\n".join(lines) + "\n"


# ---------- verify ----------


def verify_policy(policy: dict[str, Any]) -> list[str]:
    issues: list[str] = []
    for key in POLICY_REQUIRED_KEYS:
        if key not in policy:
            issues.append(f"policy missing {key}")
    if not isinstance(policy.get("types"), list) or not policy["types"]:
        issues.append("policy.types must be a non-empty list")
    for entry in policy.get("types", []):
        for field in ("id", "match", "allowed_dispositions", "forbidden_dispositions"):
            if field not in entry:
                issues.append(f"type {entry.get('id', '?')} missing {field}")
    audit_cfg = policy.get("audit_log", {})
    if len(audit_cfg.get("required_fields", [])) < len(AUDIT_REQUIRED_FIELDS):
        issues.append("audit_log.required_fields incomplete")
    return issues


def verify_audit_log(path: Path, required_fields: list[str],
                     dispositions_enum: list[str]) -> list[str]:
    if not path.is_file():
        return []
    issues: list[str] = []
    last_ts = ""
    for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            issues.append(f"line {no}: blank line in append-only log")
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            issues.append(f"line {no}: invalid JSON ({exc})")
            continue
        for field in required_fields:
            if field not in record:
                issues.append(f"line {no}: missing {field}")
        if record.get("disposition") not in dispositions_enum:
            issues.append(f"line {no}: unknown disposition {record.get('disposition')!r}")
        ts = str(record.get("ts", ""))
        if ts < last_ts:
            issues.append(f"line {no}: ts goes backwards ({ts} < {last_ts})")
        last_ts = ts
        expected = fingerprint(str(record.get("rule_id", "")), str(record.get("doc_path", "")),
                               str(record.get("disposition", "")))
        if record.get("fingerprint") != expected:
            issues.append(f"line {no}: fingerprint mismatch")
    return issues


def verify_archive_registry(root: Path, audit_rel: str) -> list[str]:
    archive_dir = root / ARCHIVE_DIR_REL
    if not archive_dir.is_dir():
        return []
    issues: list[str] = []
    registry_md = root / ARCHIVE_REGISTRY_REL
    if not registry_md.is_file():
        return [f"{ARCHIVE_REGISTRY_REL}: missing (archive dir exists)"]
    rows = _registry_rows(registry_md.read_text(encoding="utf-8"))
    mentioned: set[str] = set()
    for row in rows:
        target = row.get("archive", "")
        if not target:
            issues.append(f"{ARCHIVE_REGISTRY_REL}: row without archive path")
            continue
        mentioned.add(target.lstrip("/"))
        if "已删除" in row.get("raw", ""):
            continue
        if not (root / target).exists():
            issues.append(f"{ARCHIVE_REGISTRY_REL}: archived target missing: {target}")
    for path in sorted(archive_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = rel_posix(path, root)
        if rel == ARCHIVE_REGISTRY_REL or rel == audit_rel.replace("\\", "/"):
            continue
        if rel not in mentioned:
            issues.append(f"{rel}: not registered in {ARCHIVE_REGISTRY_REL}")
    return issues


def _registry_rows(text: str) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|") or set(stripped) <= set("|-: "):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if cells and cells[0] in {"原路径", "original"}:
            continue
        if len(cells) >= 2:
            rows.append({"original": cells[0], "archive": cells[1], "raw": stripped})
    return rows


def cmd_verify(root: Path, quiet: bool) -> int:
    issues: list[str] = []
    try:
        policy = load_policy(root)
    except PolicyError as exc:
        print(f"[doc-retirement] CONFIG ERROR: {exc}")
        return 2
    issues += verify_policy(policy)
    audit_cfg = policy["audit_log"]
    issues += verify_audit_log(root / str(audit_cfg["path"]),
                               [str(f) for f in audit_cfg.get("required_fields", [])],
                               [str(d) for d in audit_cfg.get("dispositions_enum", DISPOSITIONS)])
    issues += verify_archive_registry(root, str(audit_cfg["path"]))
    verdict = "PASS" if not issues else "BLOCK"
    if not quiet or issues:
        print(f"[doc-retirement] verify | {verdict} | issues={len(issues)}")
        for item in issues:
            print(f"  {item}")
    return 0 if not issues else 1


# ---------- apply ----------


def validate_plan(root: Path, policy: dict[str, Any], plan: dict[str, Any],
                  audit: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    """返回 (可执行动作, 拒绝原因列表)；存在拒绝时动作列表为空（全有或全无）。"""
    refusals: list[str] = []
    if not isinstance(plan, dict):
        raise PolicyError("plan root must be a mapping")
    if not str(plan.get("plan_id", "")).strip():
        refusals.append("plan.plan_id is empty")
    if not str(plan.get("approval_evidence", "")).strip():
        refusals.append("plan.approval_evidence is empty (人工确认证据必填)")
    items = plan.get("items")
    if not isinstance(items, list) or not items:
        refusals.append("plan.items must be a non-empty list")
    if refusals:
        return [], refusals
    grace = policy.get("grace_periods_days", {})
    actions: list[dict[str, Any]] = []
    registry_docs = load_registry(root)
    by_path = {str(e.get("path", "")): e for e in registry_docs}
    for index, item in enumerate(items):
        label = f"item[{index}]"
        if not isinstance(item, dict):
            refusals.append(f"{label}: not an object")
            continue
        rel = str(item.get("path", ""))
        disp = str(item.get("disposition", ""))
        label = f"item[{index}] {rel or '<no path>'} {disp}"
        if disp not in DISPOSITIONS:
            refusals.append(f"{label}: unknown disposition")
            continue
        entry_type = classify(rel, policy["types"])
        if entry_type is None:
            refusals.append(f"{label}: path out of policy types scope")
            continue
        type_id = str(entry_type["id"])
        rule_id = str(item.get("rule_id") or type_id)
        if disp in [str(d) for d in entry_type.get("forbidden_dispositions", [])]:
            refusals.append(f"{label}: {disp} is forbidden for {type_id}")
            continue
        if type_id == "T6":
            refusals.append(f"{label}: design 域处置必须经 design_guard submit->approve->execute，"
                            f"本脚本拒绝直接执行；取得凭证后人工执行并回填审计")
            continue
        if type_id in {"T8", "T9"}:
            refusals.append(f"{label}: {type_id} 由外部 ADR 治理，本脚本不受理")
            continue
        target = root / rel
        if not target.is_file():
            refusals.append(f"{label}: target file missing")
            continue
        if disp == "deprecate":
            if rel not in by_path:
                refusals.append(f"{label}: 文档未登记 registry，先按 ssot-standards §5 准入登记")
            elif by_path[rel].get("status") != "active":
                refusals.append(f"{label}: registry status={by_path[rel].get('status')}，"
                                f"仅 active 文档可标记废弃")
        elif disp == "archive":
            if not _grace_elapsed(audit, rel, "deprecate",
                                  float(grace.get("deprecate_to_archive", 90))):
                if not str(item.get("special_case_evidence", "")).strip():
                    refusals.append(f"{label}: 未满废弃宽限期 {grace.get('deprecate_to_archive')} 天"
                                    f"（无 deprecate 审计记录）；如属特殊批次请填 special_case_evidence")
            if rel not in by_path:
                refusals.append(f"{label}: 文档未登记 registry")
        elif disp == "delete":
            special = str(item.get("special_case_evidence", "")).strip()
            anchor = item.get("anchor") if isinstance(item.get("anchor"), dict) else {}
            anchor_ok, anchor_detail = _check_anchor(root, rel, anchor)
            if not special:
                needed = max(float(grace.get("archive_to_delete", 90)),
                             float(grace.get("generated_report_archive_to_delete", 0))
                             if type_id == "T5" else 0.0)
                if not _grace_elapsed(audit, rel, "archive", needed) and \
                        not _grace_elapsed(audit, rel, "deprecate", needed):
                    refusals.append(f"{label}: 未满足删除前置（无归档/废弃审计记录或宽限期 {needed:g} 天"
                                    f"未届满）；特例须填 special_case_evidence")
            if not anchor_ok:
                refusals.append(f"{label}: 归档锚点缺失（{anchor_detail}）")
        if refusals:
            continue
        actions.append({"item": item, "rel": rel, "disposition": disp, "type_id": type_id,
                        "rule_id": rule_id, "entry": by_path.get(rel)})
    if refusals:
        return [], refusals
    return actions, []


def _check_anchor(root: Path, rel: str, anchor: dict[str, Any]) -> tuple[bool, str]:
    kind = str(anchor.get("kind", ""))
    if kind == "docs-archive":
        base = Path(rel).name
        matches = list((root / ARCHIVE_DIR_REL).rglob(base)) if (root / ARCHIVE_DIR_REL).is_dir() else []
        return (bool(matches), f"docs/archive/ 下未找到 {base} 副本")
    if kind == "git-tag":
        tag = str(anchor.get("ref", ""))
        proc = run_git(root, "rev-parse", "--verify", tag)
        if proc is None:
            return False, "仓库无 git，无法核验标签锚点"
        return (proc.returncode == 0 and bool(proc.stdout.strip()),
                f"git tag {tag!r} 不存在")
    return False, f"未知锚点类型 {kind!r}（应为 docs-archive 或 git-tag）"


def execute_plan(root: Path, policy: dict[str, Any], actions: list[dict[str, Any]],
                 plan: dict[str, Any], operator: str, do_apply: bool) -> int:
    registry_docs = load_registry(root)
    registry_mutated = False
    head = head_sha(root)
    evidence = str(plan.get("approval_evidence", ""))
    for action in actions:
        rel = action["rel"]
        disp = action["disposition"]
        rule_id = action["rule_id"]
        target = root / rel
        blob_sha = file_sha256(target) if target.is_file() else "n/a"
        if disp == "deprecate":
            superseded_by = str(action["item"].get("superseded_by", ""))
            print(f"  deprecate {rel} -> registry status=historical superseded_by={superseded_by!r}")
            if do_apply:
                _mark_historical(registry_docs, rel, superseded_by)
                registry_mutated = True
                _rewrite_status_header(target)
        elif disp == "archive":
            category = str(action["item"].get("category") or "general")
            archive_rel = f"{ARCHIVE_DIR_REL}/{category}/{rel}"
            print(f"  archive {rel} -> {archive_rel}（原路径留 redirect 存根）")
            if do_apply:
                _move_and_stub(root, rel, archive_rel)
                _split_registry_entry(registry_docs, rel, archive_rel)
                registry_mutated = True
                _append_archive_row(root, rel, archive_rel, rule_id,
                                    str(action["item"].get("note", "")),
                                    str(action["item"].get("superseded_by", "")))
                rel = archive_rel
        elif disp == "delete":
            print(f"  delete {rel}（git 历史 + 归档锚点可恢复）")
            if do_apply:
                _remove_file(root, rel)
                registry_mutated = _drop_registry_entry(registry_docs, rel) or registry_mutated
                _mark_row_deleted(root, rel)
        if do_apply:
            anchor_json = json.dumps(action["item"].get("anchor", {}), ensure_ascii=False)
            recovery = f"git history (base {head}); anchor={anchor_json}"
            append_audit(root, policy, make_record(
                operator, rel, disp, rule_id, evidence, head, recovery, blob_sha))
    if do_apply and registry_mutated:
        _write_registry(root, registry_docs)
    if not do_apply:
        print("[doc-retirement] dry-run：以上为处置计划预览；加 --apply 才落盘")
    return 0


def _mark_historical(documents: list[dict[str, Any]], rel: str, superseded_by: str) -> bool:
    for entry in documents:
        if str(entry.get("path", "")) == rel:
            entry["status"] = "historical"
            if superseded_by:
                entry["superseded_by"] = superseded_by
            return True
    return False


def _rewrite_status_header(path: Path) -> None:
    lines = path.read_text(encoding="utf-8", errors="replace").split("\n")
    for index, line in enumerate(lines[:10]):
        if HEADER_STATUS_RE.search(line):
            lines[index] = HEADER_STATUS_RE.sub("**状态**：historical（已退役，不作依据）", line)
            break
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def _move_and_stub(root: Path, rel: str, archive_rel: str) -> None:
    src = root / rel
    dst = root / archive_rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    proc = run_git(root, "mv", rel, archive_rel)
    if proc is None or proc.returncode != 0:
        shutil.move(str(src), str(dst))
    stub = (f"# {src.stem}\n\n已并入 `{archive_rel}`（{now_iso()[:10]} 归档）。\n")
    _write_text(src, stub)


def _split_registry_entry(documents: list[dict[str, Any]], rel: str,
                          archive_rel: str) -> None:
    for entry in documents:
        if str(entry.get("path", "")) == rel:
            archive_entry = dict(entry)
            archive_entry["path"] = archive_rel
            archive_entry["status"] = "historical"
            entry["status"] = "redirect"
            entry["summary"] = f"redirect 存根：正文已归档至 {archive_rel}"
            entry.pop("source_of_truth_for", None)
            documents.append(archive_entry)
            return


def _append_archive_row(root: Path, original: str, archive_rel: str, rule_id: str,
                        note: str, superseded_by: str) -> None:
    path = root / ARCHIVE_REGISTRY_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.is_file():
        _write_text(path, "# 文档归档登记簿\n\n"
                          "| 原路径 | 归档路径 | 日期 | 处置 | 说明 | superseded_by |\n"
                          "|---|---|---|---|---|---|\n")
    row = (f"| {original} | {archive_rel} | {now_iso()[:10]} | archive({rule_id}) "
           f"| {note or '-'} | {superseded_by or '-'} |\n")
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(row)


def _remove_file(root: Path, rel: str) -> None:
    proc = run_git(root, "rm", "-q", "--", rel)
    if proc is None or proc.returncode != 0:
        (root / rel).unlink(missing_ok=True)


def _drop_registry_entry(documents: list[dict[str, Any]], rel: str) -> bool:
    before = len(documents)
    documents[:] = [e for e in documents if str(e.get("path", "")) != rel]
    return len(documents) != before


def _mark_row_deleted(root: Path, rel: str) -> None:
    path = root / ARCHIVE_REGISTRY_REL
    if not path.is_file():
        return
    lines = path.read_text(encoding="utf-8").split("\n")
    for index, line in enumerate(lines):
        if f"| {rel} |" in line and "已删除" not in line:
            lines[index] = line.rstrip("\n") + f" → 已删除 {now_iso()[:10]}（git 历史可恢复）"
            break
    _write_text(path, "\n".join(lines))


def _write_registry(root: Path, documents: list[dict[str, Any]]) -> None:
    data = load_json(root / REGISTRY_REL)
    data["documents"] = documents
    data["updated"] = now_iso()[:10]
    _write_text(root / REGISTRY_REL, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def cmd_apply(root: Path, plan_path: str, do_apply: bool, operator: str) -> int:
    policy = load_policy(root)
    plan = load_json(root / plan_path) if plan_path else None
    if plan is None:
        print("[doc-retirement] CONFIG ERROR: --plan 必填（经人工确认的处置计划 JSON）")
        return 2
    audit = load_audit(root, policy)
    try:
        actions, refusals = validate_plan(root, policy, plan, audit)
    except PolicyError as exc:
        print(f"[doc-retirement] CONFIG ERROR: {exc}")
        return 2
    if refusals:
        print(f"[doc-retirement] apply | REFUSED | refusals={len(refusals)}（未执行任何动作）")
        for item in refusals:
            print(f"  [refusal] {item}")
        return 1
    print(f"[doc-retirement] apply | plan={plan.get('plan_id')} | actions={len(actions)} "
          f"| mode={'apply' if do_apply else 'dry-run'}")
    return execute_plan(root, policy, actions, plan, operator, do_apply)


def main(argv: list[str] | None = None) -> int:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--root", default=argparse.SUPPRESS, help="repository root")
    parser = argparse.ArgumentParser(description="Document retirement scanner/executor",
                                     parents=[common])
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("scan", help="read-only candidate scan", parents=[common])
    scan.add_argument("--json", default=REPORT_JSON_REL, help="machine report path")
    scan.add_argument("--report", default=REPORT_MD_REL, help="markdown report path")
    verify = sub.add_parser("verify", help="validate policy + append-only audit log + archive registry",
                            parents=[common])
    verify.add_argument("--quiet", action="store_true", help="only print on failure")
    apply_cmd = sub.add_parser("apply", help="execute a human-confirmed disposition plan",
                               parents=[common])
    apply_cmd.add_argument("--plan", required=True, help="confirmed plan JSON path")
    apply_cmd.add_argument("--apply", action="store_true", help="execute for real (default dry-run)")
    apply_cmd.add_argument("--operator", default="", help="operator name (default git user.name)")
    args = parser.parse_args(argv)
    root = Path(getattr(args, "root", ".")).resolve()
    if args.command == "scan":
        return cmd_scan(root, args.json, args.report)
    if args.command == "verify":
        return cmd_verify(root, args.quiet)
    operator = args.operator
    if not operator:
        proc = run_git(root, "config", "user.name")
        operator = proc.stdout.strip() if proc and proc.returncode == 0 else "unknown"
    return cmd_apply(root, args.plan, args.apply, operator)


if __name__ == "__main__":
    sys.exit(main())
