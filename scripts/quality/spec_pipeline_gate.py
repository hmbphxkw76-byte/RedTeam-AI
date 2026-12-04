#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""spec-implementation-pipeline 对齐门：自动验证规范文档落地是否对齐。

校验维度：源文档哈希、冻结副本逐字一致、条款清单计数、五联台账覆盖、
阶段状态单调性、流水线结构性，以及可选的仓库既有门禁。

用法：
  python scripts/quality/spec_pipeline_gate.py --root .
  python scripts/quality/spec_pipeline_gate.py --root . --with-repo-gates
  python scripts/quality/spec_pipeline_gate.py --root . --instance mvp-generation-prompt --quiet

退出码：0=通过；1=发现对齐违规；2=用法/配置错误。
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

POLICY_REL = "docs/agents/quality/spec_pipeline_policy.json"


def now_iso() -> str:
    return datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()


def load_policy(root: Path) -> dict[str, Any]:
    path = root / POLICY_REL
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"[spec-pipeline] 配置读取失败：{path} ({exc})", file=sys.stderr)
        raise SystemExit(2)
    if not isinstance(data.get("instances"), list) or not data["instances"]:
        print("[spec-pipeline] 配置缺少 instances", file=sys.stderr)
        raise SystemExit(2)
    return data


def validate_instance(cfg: dict[str, Any], index: int) -> list[str]:
    required = ("id", "pipeline", "source", "frozen", "ledger", "expected_sha256")
    problems: list[str] = []
    for key in required:
        value = cfg.get(key)
        if not isinstance(value, str) or not value.strip():
            problems.append(f"instances[{index}].{key} 缺失或不是非空字符串")
    for key in ("id_patterns", "metrics", "ledger_families"):
        if not isinstance(cfg.get(key, []), list):
            problems.append(f"instances[{index}].{key} 必须是数组")
    sha = cfg.get("expected_sha256")
    if isinstance(sha, str) and not re.fullmatch(r"[0-9a-fA-F]{64}", sha):
        problems.append(f"instances[{index}].expected_sha256 不是 64 位十六进制值")
    return problems


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def extract_ids(text: str, pattern: str) -> list[str]:
    return sorted(set(re.findall(pattern, text)))


def is_sequential(ids: list[str], prefix: str) -> bool:
    numbers = sorted(int(item.split("-")[-1]) for item in ids if item.startswith(prefix))
    return numbers == list(range(1, len(numbers) + 1))


def count_fences(text: str) -> int:
    return len(re.findall(r"^\s*```", text, re.M))


def count_headings(text: str) -> int:
    return len([line for line in text.splitlines() if line.startswith("#")])


def count_variables(text: str) -> int:
    return len(re.findall(r"^\|\s*`\{\{[A-Z_]+\}\}`\s*\|", text, re.M))


def count_tree_entries(text: str) -> int:
    return len([line for line in text.splitlines()
                if "├──" in line or "└──" in line])


def extract_fenced_blocks(text: str, language: str) -> list[str]:
    pattern = r"^```" + re.escape(language) + r"\n(.*?)^```"
    return re.findall(pattern, text, re.M | re.S)


def count_cli_lines(text: str) -> int:
    blocks = extract_fenced_blocks(text, "text")
    for block in blocks:
        lines = [line for line in block.splitlines() if line.strip()]
        if lines and any("{{CLI_NAME}}" in line for line in lines):
            return len(lines)
    return 0


def count_command_lines(text: str) -> int:
    blocks = extract_fenced_blocks(text, "bash")
    total = 0
    for block in blocks:
        total += len([line for line in block.splitlines()
                      if line.strip() and not line.lstrip().startswith("#")])
    return total


def metric_value(kind: str, text: str) -> int:
    values: dict[str, int] = {
        "fence_count": count_fences(text),
        "heading_count": count_headings(text),
        "variable_count": count_variables(text),
        "tree_entries": count_tree_entries(text),
        "cli_lines": count_cli_lines(text),
        "command_lines": count_command_lines(text),
        "json_blocks": len(extract_fenced_blocks(text, "json")),
    }
    return values.get(kind, -1)


def json_blocks_parse(text: str) -> bool:
    for block in extract_fenced_blocks(text, "json"):
        try:
            json.loads(block)
        except Exception:
            return False
    return True


def parse_ledger_stages(text: str) -> dict[str, str]:
    pattern = r"^\|\s*(G\d)\s+[^|]+\|\s*([^|]+?)\s*\|"
    return dict(re.findall(pattern, text, re.M))


def parse_table_column(text: str, start: str, end: str, *extra_ends: str) -> set[str]:
    section = text.split(start, 1)[-1].split(end, 1)[0]
    for marker in extra_ends:
        section = section.split(marker, 1)[0]

    rows: set[str] = set()
    for line in section.splitlines():
        if not line.startswith("|") or re.match(r"^\|[\s\-:|]+\|$", line):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells and cells[0] and not cells[0].startswith(("条款族", "条款 ID")):
            rows.add(cells[0])
    return rows


def ledger_coverage_violations(text: str) -> list[str]:
    violations: list[str] = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        for cell in cells:
            if "未覆盖" in cell:
                violations.append(f"line {number}: {cell}")
    return violations


def stage_order_violations(stages: dict[str, str]) -> list[str]:
    violations: list[str] = []
    seen_pending = False
    for key in sorted(stages, key=lambda item: int(item[1:])):
        status = stages[key]
        if status == "待执行":
            seen_pending = True
        elif status == "已完成" and seen_pending:
            violations.append(f"{key} 在待执行阶段之后标记为已完成，阶段顺序不单调")
    return violations


def make_check(rule: str, ok: bool, detail: str, fix: str) -> dict[str, str]:
    return {"rule": rule, "status": "PASS" if ok else "BLOCK",
            "detail": detail, "fix": fix}


def check_instance(root: Path, cfg: dict[str, Any], with_repo_gates: bool) -> list[dict[str, str]]:
    checks: list[dict[str, str]] = []
    required = ["pipeline", "source", "frozen", "ledger"]
    missing = [key for key in required if not (root / cfg[key]).is_file()]
    if missing:
        return [make_check("ARTIFACTS", False, f"缺少工件：{', '.join(missing)}",
                           "按流水线 G1 生成冻结副本与台账后再校验")]

    source_path = root / cfg["source"]
    frozen_path = root / cfg["frozen"]
    ledger_path = root / cfg["ledger"]
    pipeline_path = root / cfg["pipeline"]
    source_bytes = source_path.read_bytes()
    frozen_bytes = frozen_path.read_bytes()
    source_text = source_bytes.decode("utf-8", errors="replace")
    ledger_text = ledger_path.read_text(encoding="utf-8")
    pipeline_text = pipeline_path.read_text(encoding="utf-8")
    expected = cfg["expected_sha256"]

    source_hash = sha256(source_path)
    checks.append(make_check(
        "SRC-HASH", source_hash == expected,
        f"source sha256={source_hash}",
        "源文档被修改：恢复原内容，变更必须走独立 spec-change 并更新配置"))
    frozen_hash = sha256(frozen_path)
    checks.append(make_check(
        "FROZEN-HASH", frozen_hash == expected,
        f"frozen sha256={frozen_hash}",
        "冻结副本被修改：从源文档重新逐字复制，禁止就地修正"))
    checks.append(make_check(
        "BYTE-EQUAL", source_bytes == frozen_bytes,
        "冻结副本与源文档逐字节比对",
        "重新生成冻结副本，使 cmp 与 sha256 同时一致"))

    for spec in cfg.get("id_patterns", []):
        ids = extract_ids(source_text, spec["pattern"])
        prefix = spec["rule"].removeprefix("ID-") + "-"
        ok = len(ids) == spec["count"]
        if spec.get("sequential"):
            ok = ok and is_sequential(ids, prefix)
        checks.append(make_check(
            spec["rule"], ok,
            f"count={len(ids)} expected={spec['count']} sequential={is_sequential(ids, prefix)}",
            "条款 ID 计数或连续性不符：核对源文档，禁止在台账中人工补写 ID"))

    for spec in cfg.get("metrics", []):
        actual = metric_value(spec["kind"], source_text)
        checks.append(make_check(
            spec["rule"], actual == spec["expected"],
            f"{spec['kind']}={actual} expected={spec['expected']}",
            "源文档结构计数漂移：确认是否为未授权的模板修订"))

    checks.append(make_check(
        "METRIC-JSON-PARSE", json_blocks_parse(source_text),
        "JSON 示例块解析",
        "修复示例 JSON 语法；模板不得因示例错误被改写"))

    families = cfg.get("ledger_families", [])
    section3 = parse_table_column(ledger_text, "## 3. 条款清单", "## 4. 五联映射")
    # §4.1 is a per-rule detail table, not an additional clause family; exclude
    # it from the family count while keeping the §4 family rows authoritative.
    section4 = parse_table_column(
        ledger_text, "## 4. 五联映射", "## 5. 执行状态", "### 4.1"
    )
    absent = [item["section3"] for item in families if item["section3"] not in section3]
    absent += [item["section4"] for item in families if item["section4"] not in section4]
    checks.append(make_check(
        "LEDGER-FAMILY", not absent and len(section3) == len(families) == len(section4),
        f"families={len(families)} section3={len(section3)} section4={len(section4)} "
        f"missing={absent}",
        "台账第 3 节条款清单与第 4 节五联映射必须逐族一致，补齐缺失行"))

    uncovered = ledger_coverage_violations(ledger_text)
    checks.append(make_check(
        "LEDGER-COVERAGE", not uncovered,
        f"uncovered_cells={len(uncovered)} examples={uncovered[:3]}",
        "存在未覆盖条款：回到产生缺项的 Gate 补齐 spec/ticket/测试"))

    stages = parse_ledger_stages(ledger_text)
    violations = [f"G{number} 缺少状态记录" for number in range(10)
                  if f"G{number}" not in stages]
    violations.extend(stage_order_violations(stages))
    for key in cfg.get("required_done_stages", []):
        if stages.get(key) != "已完成":
            violations.append(f"{key} 必须为已完成，实际：{stages.get(key, '缺失')}")
    checks.append(make_check(
        "LEDGER-STAGE", not violations,
        "; ".join(violations) if violations else f"stages={len(stages)}",
        "阶段状态必须单调且前置阶段已完成，修正台账执行状态"))

    if cfg.get("evidence_contract"):
        missing_ev = [f"E-{n}" for n in range(1, 8) if f"E-{n}" not in ledger_text]
        checks.append(make_check(
            "EVID-CONTRACT", not missing_ev,
            ("missing=" + ",".join(missing_ev)) if missing_ev else "E-1~E-7 全部落账",
            "实例启用证据契约：台账必须含 E-1~E-7 七类过程证据映射"
            "（docs/agents/quality/spec-pipeline-evidence-contract.md）"))

    if cfg.get("require_real_tickets"):
        placeholders = sorted(set(re.findall(r"T\d{2}", ledger_text)))
        checks.append(make_check(
            "LEDGER-TICKET", not placeholders,
            f"placeholders={placeholders}",
            "G3 已发布工单：用真实 issue 编号替换 Tnn 占位符"))

    stages_in_doc = {f"G{number}" for number in range(10)
                     if re.search(rf"^\|\s*G{number}\s*\|", pipeline_text, re.M)}
    checks.append(make_check(
        "PIPELINE-STAGES", len(stages_in_doc) == 10,
        f"stages_found={len(stages_in_doc)}",
        "流水线文档缺少 G0-G9 阶段定义"))
    rules_in_doc = {f"H-{number:02d}" for number in range(1, 11)
                    if f"H-{number:02d}" in pipeline_text}
    checks.append(make_check(
        "PIPELINE-RULES", len(rules_in_doc) == 10,
        f"rules_found={len(rules_in_doc)}",
        "流水线文档缺少 H-01-H-10 硬失败规则"))

    if with_repo_gates:
        checks.extend(run_repo_gates(root))
    return checks


def run_repo_gates(root: Path) -> list[dict[str, str]]:
    commands = [
        ("REPO-PATHS", [sys.executable,
                        ".workbuddy/skills/research/scripts/quality/check_paths.py",
                        "--root", ".", "--quiet"],
         "移除仓库外路径引用或按规定声明可审计豁免"),
        ("REPO-STRUCTURE", [sys.executable, "scripts/quality/structure_gate.py",
                            "--all", "--root", "."],
         "按目录/命名规范调整路径"),
    ]
    results: list[dict[str, str]] = []
    for rule, command, fix in commands:
        try:
            proc = subprocess.run(command, cwd=str(root), text=True, timeout=120,
                                  encoding="utf-8", errors="replace", capture_output=True)
        except subprocess.TimeoutExpired:
            results.append(make_check(rule, False, "子门禁执行超过 120 秒", "检查子门禁耗时或提升超时上限"))
            continue
        tail = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else proc.stderr.strip()[-200:]
        results.append(make_check(rule, proc.returncode == 0, tail, fix))
    return results


def render_markdown(report: dict[str, Any]) -> str:
    lines = ["# spec-implementation-pipeline 对齐门报告", "",
             f"- 时间：{report['generated_at']}",
             f"- 终判：{report['verdict']}",
             f"- 校验数：{report['checks_total']}，阻断数：{report['checks_blocking']}", ""]
    lines += ["| 规则 | 状态 | 说明 | 修正指引 |", "|---|---|---|---|"]
    for check in report["checks"]:
        detail = check["detail"].replace("|", "\\|")
        fix = check["fix"].replace("|", "\\|")
        lines.append(f"| {check['rule']} | {check['status']} | {detail} | {fix} |")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="spec pipeline alignment gate")
    parser.add_argument("--root", default=".", help="repository root")
    parser.add_argument("--instance", default="", help="run a single configured instance")
    parser.add_argument("--with-repo-gates", action="store_true",
                        help="also run path and structure gates")
    parser.add_argument("--json", default="", help="override JSON report path")
    parser.add_argument("--md", default="", help="override Markdown report path")
    parser.add_argument("--quiet", action="store_true", help="suppress check listing")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"[spec-pipeline] 仓库根目录不存在：{root}", file=sys.stderr)
        return 2
    policy = load_policy(root)
    instances = [item for item in policy["instances"]
                 if not args.instance or item.get("id") == args.instance]
    if not instances:
        print(f"[spec-pipeline] 未找到实例：{args.instance}", file=sys.stderr)
        return 2

    config_problems: list[str] = []
    for index, cfg in enumerate(instances):
        config_problems.extend(validate_instance(cfg, index))
    if config_problems:
        for problem in config_problems:
            print(f"[spec-pipeline] 配置错误：{problem}", file=sys.stderr)
        return 2

    checks: list[dict[str, str]] = []
    for cfg in instances:
        for check in check_instance(root, cfg, args.with_repo_gates):
            check["rule"] = f"{cfg['id']}/{check['rule']}"
            checks.append(check)

    blocking = [check for check in checks if check["status"] == "BLOCK"]
    report: dict[str, Any] = {
        "generated_at": now_iso(),
        "verdict": "BLOCK" if blocking else "PASS",
        "checks_total": len(checks),
        "checks_blocking": len(blocking),
        "checks": checks,
    }
    report_dir = root / policy.get("report_dir", "docs/agents/reports")

    def report_path(value: str, filename: str) -> Path:
        candidate = Path(value) if value else report_dir / filename
        return candidate if candidate.is_absolute() else root / candidate

    json_path = report_path(args.json, "spec-pipeline-report.json")
    md_path = report_path(args.md, "spec-pipeline-report.md")
    for flag, path in (("--json", json_path), ("--md", md_path)):
        try:
            path.resolve().relative_to(root)
        except ValueError:
            print(f"[spec-pipeline] {flag} 路径必须位于仓库根目录内：{path}", file=sys.stderr)
            return 2

    report_dir.mkdir(parents=True, exist_ok=True)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    md_path.write_text(render_markdown(report), encoding="utf-8", newline="\n")

    audit_path = root / "docs/agents/reports" / "spec-pipeline-audit.jsonl"  # append-only 台账原位（E5），不随 report_dir 出库
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "ts": now_iso(),
        "verdict": report["verdict"],
        "checks_total": len(checks),
        "checks_blocking": len(blocking),
        "instances": [cfg.get("id", "") for cfg in instances],
        "with_repo_gates": args.with_repo_gates,
        "report": md_path.relative_to(root).as_posix(),
    }
    with audit_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")

    if not args.quiet:
        for check in checks:
            print(f"[{check['status']}] {check['rule']}: {check['detail']}")
    print(f"[spec-pipeline] {report['verdict']} | checks={len(checks)} "
          f"blocking={len(blocking)} | report={md_path.relative_to(root)}")
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
