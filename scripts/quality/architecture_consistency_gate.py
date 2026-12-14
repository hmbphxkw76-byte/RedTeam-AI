#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""架构设计文档一致性与最佳实践门禁。

校验对象：
  1. contracts：设计条款到仓库落地工件的可机读映射；
  2. invariants：跨文件不变量（SSOT、CI、台账、通知）；
  3. best_practices：每条落地契约必须归因到已登记原则。

退出码：0=通过；1=存在阻断偏差；2=配置或用法错误。
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

DEFAULT_POLICY = "docs/agents/quality/architecture_contracts.json"
REPORT_DIR = ".reports"
KNOWN_KINDS = {
    "json_equals", "json_nonempty", "file_pair_markers", "workflow_jobs",
    "workflow_contains", "workflow_excludes", "policy_has_item", "jsonl_schema",
}
try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
except AttributeError:
    pass


def now_iso() -> str:
    """返回带时区的当前时间。"""
    return datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()


def result(rule: str, status: str, detail: str) -> dict[str, str]:
    """构造一条统一格式的检查结果。"""
    return {"rule": rule, "status": status, "detail": detail}


def read_json(root: Path, rel: str) -> Any:
    """读取并解析仓库内 JSON 文件。"""
    path = root / rel
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"无法读取 JSON {rel}: {exc}") from exc


def dot_get(obj: Any, dotted: str) -> Any:
    """按点号路径取值；任一层缺失返回 None。"""
    current: Any = obj
    for part in dotted.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def load_policy(root: Path, rel: str) -> dict[str, Any]:
    """加载并校验契约注册表结构。"""
    data = read_json(root, rel)
    if not isinstance(data, dict):
        raise ValueError("契约注册表顶层必须是对象")
    for key in ("version", "scope", "best_practices", "contracts", "invariants"):
        if key not in data:
            raise ValueError(f"契约注册表缺少字段 {key}")
    for key in ("contracts", "invariants", "best_practices"):
        if not isinstance(data[key], list):
            raise ValueError(f"契约注册表字段 {key} 必须是数组")
    for contract in data["contracts"]:
        for key in ("id", "phase", "best_practice"):
            if key not in contract:
                raise ValueError(f"契约缺少字段 {key}")
        if contract["phase"] == "landed" and "artifact" not in contract:
            raise ValueError(f"落地契约 {contract['id']} 缺少 artifact")
        if contract["phase"] != "landed" and not contract.get("rationale"):
            raise ValueError(f"非落地契约 {contract['id']} 必须给出 rationale")
    for inv in data["invariants"]:
        for key in ("id", "kind", "severity"):
            if key not in inv:
                raise ValueError(f"不变量缺少字段 {key}")
        if str(inv["kind"]) not in KNOWN_KINDS:
            raise ValueError(f"不变量 {inv['id']} 使用未知检查类型 {inv['kind']}")
    return data


def check_contracts(root: Path, policy: dict[str, Any]) -> list[dict[str, str]]:
    """校验设计契约对应的工件与标记是否存在。"""
    results: list[dict[str, str]] = []
    for contract in policy["contracts"]:
        cid = str(contract["id"])
        if contract["phase"] != "landed":
            results.append(result(cid, "DEFERRED",
                                  f"phase={contract['phase']}；{contract.get('rationale', '')}"))
            continue
        rel = str(contract["artifact"])
        path = root / rel
        if not path.is_file():
            results.append(result(cid, "FAIL", f"工件不存在：{rel}"))
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        missing = [m for m in contract.get("markers", []) if m not in text]
        if missing:
            results.append(result(cid, "FAIL", f"工件 {rel} 缺少标记：{', '.join(missing)}"))
        else:
            results.append(result(cid, "PASS", f"工件 {rel} 与 {len(contract.get('markers', []))} 项标记齐备"))
    return results


def inv_json_equals(root: Path, params: dict[str, Any]) -> tuple[bool, str]:
    """校验 JSON 字段等于期望值。"""
    actual = dot_get(read_json(root, str(params["artifact"])), str(params["path"]))
    expected = params["value"]
    if actual == expected:
        return True, f"{params['path']} = {expected!r}"
    return False, f"{params['path']} 实际为 {actual!r}，期望 {expected!r}"


def inv_json_nonempty(root: Path, params: dict[str, Any]) -> tuple[bool, str]:
    """校验 JSON 字段非空。"""
    value = dot_get(read_json(root, str(params["artifact"])), str(params["path"]))
    if value is None or value == "" or value == [] or value == {}:
        return False, f"{params['path']} 为空"
    return True, f"{params['path']} 非空"


def inv_file_pair_markers(root: Path, params: dict[str, Any]) -> tuple[bool, str]:
    """校验文件内成对标记存在且顺序正确。"""
    text = (root / str(params["artifact"])).read_text(encoding="utf-8", errors="replace")
    start = text.find(str(params["start"]))
    end = text.find(str(params["end"]))
    if start < 0 or end < 0:
        return False, f"缺少托管标记：start={start >= 0}, end={end >= 0}"
    if start >= end:
        return False, "托管标记顺序错误"
    return True, "托管标记成对且顺序正确"


def inv_workflow_jobs(root: Path, params: dict[str, Any]) -> tuple[bool, str]:
    """校验分支保护要求的检查都有对应工作流作业。"""
    required = dot_get(read_json(root, str(params["artifact"])), str(params["path"]))
    if not isinstance(required, list) or not required:
        return False, "required_checks 缺失或为空"
    workflows = list((root / ".github/workflows").glob("*.yml"))
    texts = [p.read_text(encoding="utf-8", errors="replace") for p in workflows]
    missing: list[str] = []
    for check in required:
        job = str(check).split("/")[-1].strip()
        if not any(re.search(rf"^\s{{2}}{re.escape(job)}:\s*$", text, re.M) for text in texts):
            missing.append(str(check))
    if missing:
        return False, f"缺少作业：{', '.join(missing)}"
    return True, f"{len(required)} 项必需检查均有对应作业"


def inv_workflow_contains(root: Path, params: dict[str, Any]) -> tuple[bool, str]:
    """校验工作流包含必需触发器与权限声明。"""
    text = (root / str(params["artifact"])).read_text(encoding="utf-8", errors="replace")
    missing = [m for m in params["markers"] if m not in text]
    if missing:
        return False, f"缺少声明：{', '.join(missing)}"
    return True, "触发器与权限声明齐备"


def inv_workflow_excludes(root: Path, params: dict[str, Any]) -> tuple[bool, str]:
    """校验工作流包含必需命令且不含已废弃命令。"""
    text = (root / str(params["artifact"])).read_text(encoding="utf-8", errors="replace")
    missing = [m for m in params.get("required_markers", []) if m not in text]
    forbidden = [m for m in params.get("forbidden_markers", []) if m in text]
    if missing or forbidden:
        parts = []
        if missing:
            parts.append("缺少声明：" + ", ".join(missing))
        if forbidden:
            parts.append("存在废弃声明：" + ", ".join(forbidden))
        return False, "；".join(parts)
    return True, "必需命令齐备且废弃命令已移除"


def inv_policy_has_item(root: Path, params: dict[str, Any]) -> tuple[bool, str]:
    """校验策略数组中存在指定 ID。"""
    items = dot_get(read_json(root, str(params["artifact"])), str(params["array_path"]))
    target = str(params["item_id"])
    if not isinstance(items, list):
        return False, f"{params['array_path']} 不是数组"
    if any(isinstance(item, dict) and item.get("id") == target for item in items):
        return True, f"已登记 {target}"
    return False, f"未登记 {target}"


def inv_jsonl_schema(root: Path, params: dict[str, Any]) -> tuple[bool, str]:
    """校验 JSONL 台账每行可解析且字段完整。"""
    path = root / str(params["artifact"])
    if not path.is_file():
        return False, f"台账不存在：{params['artifact']}"
    required = set(params["required_keys"])
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not lines:
        return False, "台账为空"
    for index, line in enumerate(lines, 1):
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            return False, f"第 {index} 行解析失败：{exc}"
        missing = required - set(row) if isinstance(row, dict) else required
        if missing:
            return False, f"第 {index} 行缺字段：{', '.join(sorted(missing))}"
    return True, f"{len(lines)} 行字段完整"


INVARIANT_HANDLERS = {
    "json_equals": inv_json_equals,
    "json_nonempty": inv_json_nonempty,
    "file_pair_markers": inv_file_pair_markers,
    "workflow_jobs": inv_workflow_jobs,
    "workflow_contains": inv_workflow_contains,
    "workflow_excludes": inv_workflow_excludes,
    "policy_has_item": inv_policy_has_item,
    "jsonl_schema": inv_jsonl_schema,
}


def check_invariants(root: Path, policy: dict[str, Any]) -> list[dict[str, str]]:
    """执行全部跨文件不变量检查。"""
    results: list[dict[str, str]] = []
    for inv in policy["invariants"]:
        handler = INVARIANT_HANDLERS.get(str(inv["kind"]))
        if handler is None:
            results.append(result(str(inv["id"]), "FAIL", f"未知检查类型：{inv['kind']}"))
            continue
        try:
            ok, detail = handler(root, inv)
            results.append(result(str(inv["id"]), "PASS" if ok else "FAIL", detail))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            results.append(result(str(inv["id"]), "FAIL", f"执行异常：{exc}"))
    return results


def check_best_practices(policy: dict[str, Any]) -> list[dict[str, str]]:
    """校验落地契约的实践归因与覆盖率。"""
    known = {str(bp["id"]) for bp in policy["best_practices"]}
    landed = [c for c in policy["contracts"] if c["phase"] == "landed"]
    unknown = sorted({str(c["best_practice"]) for c in landed if c["best_practice"] not in known})
    covered = {str(c["best_practice"]) for c in landed}
    uncovered = sorted(known - covered)
    results = [result("BP-REF", "FAIL" if unknown else "PASS",
                      f"未登记实践引用：{', '.join(unknown)}" if unknown else "全部归因有效")]
    results.append(result("BP-COVERAGE", "FAIL" if uncovered else "PASS",
                          f"未被落地契约覆盖：{', '.join(uncovered)}" if uncovered
                          else f"{len(known)} 项原则均有落地契约"))
    return results


def _file_domain(rel: str) -> str | None:
    """arsenal/<domain>/... 文件的所属域；非 arsenal 域文件返回 None。"""
    parts = rel.replace("\\", "/").strip("/").split("/")
    if len(parts) >= 3 and parts[0] == "arsenal":
        return parts[1]
    return None


def _imported_domains(rel: str, tree: ast.AST) -> set[tuple[str, str]]:
    """AST 级提取文件导入的 (arsenal 域, 模块名) 集合（绝对/相对导入归一化）。"""
    own = _file_domain(rel)
    if own is None:
        return set()
    pairs: set[tuple[str, str]] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                parts = alias.name.split(".")
                if len(parts) >= 2 and parts[0] == "arsenal":
                    pairs.add((parts[1], alias.name))
        elif isinstance(node, ast.ImportFrom):
            level = node.level or 0
            module = node.module or ""
            if level == 0:
                parts = module.split(".")
                if len(parts) >= 2 and parts[0] == "arsenal":
                    for alias in node.names:
                        pairs.add((parts[1], f"{module}.{alias.name}"))
            else:
                # 相对导入：level 1 = 本包（本域）；level 2 = arsenal 根
                if level == 1:
                    for alias in node.names:
                        pairs.add((own, f"{own}.{alias.name}"))
                elif level >= 2 and module:
                    parts = module.split(".")
                    head = parts[0] if parts[0] != "arsenal" else (parts[1] if len(parts) > 1 else "")
                    if head and head != own:
                        for alias in node.names:
                            pairs.add((head, f"{module}.{alias.name}"))
    pairs = {(d, m) for d, m in pairs if d != own}
    return pairs


# 跨域共享层豁免：不参与 MISPLACED 检测（它们的存在意义就是被多域导入）
_MISPLACED_EXEMPT_DOMAINS = {"core", "infrastructure", "adapters"}
# 组合根豁免：core/cli.py 是应用组装点、core/runtime.py 是五阶段编排组合根
# （docstring 自证 "composes the already-owned seams"），按设计导入全部域
# （composition root 模式）
_COMPOSITION_ROOTS = {"arsenal/core/cli.py", "arsenal/core/runtime.py"}


def check_domain_dependencies(root: Path) -> list[dict[str, str]]:
    """建议 2：依赖方向（core → 域）与错位共享检测（跨域导入件 WARN）。

    落地口径：DEP-DIRECTION 于 2026-12-14 债务清零（21→0）后由 WARN 升级为
    BLOCK——core → 域方向违规一律阻断；core/cli.py 与 core/runtime.py
    组合根豁免。DEP-MISPLACED 恒为 WARN。
    """
    results: list[dict[str, str]] = []
    imported_by: dict[str, set[str]] = {}  # arsenal 模块 → 导入方域集合
    for path in sorted(root.rglob("arsenal/**/*.py")):
        rel = path.relative_to(root).as_posix()
        domain = _file_domain(rel)
        if domain is None or path.name == "__init__.py":
            continue
        if rel in _COMPOSITION_ROOTS:
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            continue
        for imported_domain, imported_module in _imported_domains(rel, tree):
            if domain == "core":
                # core → 域方向违规：2026-12-14 债务清零后升级为 BLOCK（一律阻断）
                results.append(result(
                    "RULE-DEP-DIRECTION", "FAIL",
                    f"{rel} 依赖 {imported_module}：core 禁止依赖任何域，方向应为 域 → core",
                ))
            if imported_domain != domain:
                imported_by.setdefault(imported_module, set()).add(domain)

    for module, importer_domains in sorted(imported_by.items()):
        parts = module.split(".")
        # key 为 imported_module 原值：绝对导入带 arsenal. 前缀（域在 parts[1]），
        # 相对导入无前缀（域在 parts[0]）；统一归一化为域名
        domain = parts[1] if parts[0] == "arsenal" else parts[0]
        if domain in _MISPLACED_EXEMPT_DOMAINS or len(importer_domains) < 2:
            continue
        importers = ", ".join(sorted(importer_domains))
        results.append(result(
            "RULE-DEP-MISPLACED", "WARN",
            f"{module} 被 {len(importer_domains)} 个域导入（{importers}）："
            f"疑似跨域共享件，应迁入 arsenal/core/ 或 infrastructure/",
        ))
    return results


def md_cell(text: str) -> str:
    """把文本安全地放入 Markdown 表格单元格。"""
    return text.replace("|", "\\|").replace("\n", " ")


def write_reports(root: Path, report: dict[str, Any]) -> None:
    """输出机读与文本两类报告。"""
    out = root / REPORT_DIR
    out.mkdir(parents=True, exist_ok=True)
    (out / "architecture-consistency-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    lines = [
        "# 架构文档一致性校验报告",
        "",
        f"- 生成时间：{report['generated_at']}",
        f"- 终判：{report['verdict']}",
        f"- 统计：共 {report['counts']['total']} 项，通过 {report['counts']['pass']}，"
        f"阻断 {report['counts']['fail']}，提示 {report['counts']['warn']}，"
        f"登记未落地 {report['counts']['deferred']}",
        "",
        "| 规则 | 状态 | 说明 |",
        "|---|---|---|",
    ]
    for check in report["checks"]:
        lines.append(f"| {md_cell(check['rule'])} | {check['status']} | {md_cell(check['detail'])} |")
    lines.append("")
    (out / "architecture-consistency-report.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


def append_alerts(root: Path, rel: str, failures: list[dict[str, str]],
                  policy: dict[str, Any]) -> int:
    """把新增阻断项写入追加式告警台账，按指纹去重。"""
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = [] if not path.is_file() else [
        line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    open_fingerprints = set()
    for line in existing:
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict) and row.get("status") != "closed":
            open_fingerprints.add(str(row.get("fingerprint", "")))
    owner = str(policy["scope"].get("alert_owner", "architecture"))
    sla_days = policy["scope"].get("alert_sla_days", 3)
    added = 0
    with path.open("a", encoding="utf-8") as handle:
        for check in failures:
            fingerprint = hashlib.sha256(
                f"{check['rule']}|{check['detail']}".encode("utf-8")).hexdigest()[:12]
            if fingerprint in open_fingerprints:
                continue
            row = {
                "id": f"ALERT-{fingerprint}",
                "ts": now_iso(),
                "severity": "BLOCK",
                "status": "open",
                "rule": check["rule"],
                "detail": check["detail"],
                "owner": owner,
                "sla_days": sla_days,
                "fingerprint": fingerprint,
            }
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            open_fingerprints.add(fingerprint)
            added += 1
    return added


def build_report(policy_path: str, checks: list[dict[str, str]]) -> dict[str, Any]:
    """汇总检查结果并生成终判。"""
    failed = [c for c in checks if c["status"] == "FAIL"]
    return {
        "generated_at": now_iso(),
        "policy": policy_path,
        "verdict": "BLOCK" if failed else "PASS",
        "counts": {
            "total": len(checks),
            "pass": sum(1 for c in checks if c["status"] == "PASS"),
            "fail": len(failed),
            "warn": sum(1 for c in checks if c["status"] == "WARN"),
            "deferred": sum(1 for c in checks if c["status"] == "DEFERRED"),
        },
        "checks": checks,
    }


def run(root: Path, policy_path: str, alerts_path: str | None, quiet: bool) -> int:
    """执行门禁主流程，返回退出码。"""
    try:
        policy = load_policy(root, policy_path)
        checks = check_contracts(root, policy)
        checks += check_invariants(root, policy)
        checks += check_best_practices(policy)
        checks += check_domain_dependencies(root)
    except (OSError, ValueError) as exc:
        print(f"[arch-gate] 配置错误：{exc}", file=sys.stderr)
        return 2
    report = build_report(policy_path, checks)
    write_reports(root, report)
    failures = [c for c in checks if c["status"] == "FAIL"]
    added = 0
    if alerts_path and failures:
        added = append_alerts(root, alerts_path, failures, policy)
    if not quiet:
        print(f"[arch-gate] {report['verdict']}：{report['counts']['pass']}/{report['counts']['total']} "
              f"通过，{report['counts']['fail']} 阻断，{report['counts']['warn']} 提示，"
              f"{report['counts']['deferred']} 登记未落地；"
              f"新增告警 {added}")
        for check in failures:
            print(f"[arch-gate] FAIL {check['rule']}: {check['detail']}")
        print(f"[arch-gate] 报告：{REPORT_DIR}/architecture-consistency-report.md")
    return 1 if failures else 0


def main() -> int:
    """命令行入口。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="仓库根目录")
    parser.add_argument("--policy", default=DEFAULT_POLICY, help="契约注册表路径")
    parser.add_argument("--alerts", help="可选：把阻断项追加到 JSONL 告警台账")
    parser.add_argument("--quiet", action="store_true", help="仅写报告，不输出逐条明细")
    args = parser.parse_args()
    return run(Path(args.root), args.policy, args.alerts, args.quiet)


if __name__ == "__main__":
    raise SystemExit(main())
