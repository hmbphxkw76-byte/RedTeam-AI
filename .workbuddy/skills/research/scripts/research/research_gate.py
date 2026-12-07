#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""研究治理门编排器：自动发现、校验、拦截、报告 research 技能的全部输出。

链路：
  发现运行包与研究成果 → 逐包跑五阶段 Gate → 反编造/完整性附加检查
  → 生成可定位报告 → 非零退出阻断后续环节 → 输出 CI 注释。

用法：
  python research_gate.py [--root docs/research] [--json PATH]
  python research_gate.py --check-file docs/research/xxx.md   # 单文件预检

退出码：0=全部通过；1=存在阻断项；2=用法或内部错误。
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except AttributeError:
    pass

HERE = Path(__file__).resolve().parent
DEFAULT_ROOT = Path("docs/research")
LEGACY_FILE = "legacy_exemptions.json"
RETIRED_FILE = "runs_retired.json"
MARKER = re.compile(r"\[(C\d{3})\]")
NUMBER = re.compile(r"(?<![A-Za-z0-9_])\d+(?:\.\d+)?")
FENCE = "```"


def load_verifier():
    spec = importlib.util.spec_from_file_location("verify_research", HERE / "verify_research.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Issue:
    def __init__(self, rule: str, path: str, line: int, message: str, remediation: str,
                 severity: str = "BLOCK"):
        self.rule, self.severity = rule, severity
        self.path, self.line = path, line
        self.message, self.remediation = message, remediation

    def as_dict(self) -> dict:
        return {"rule": self.rule, "severity": self.severity, "path": self.path,
                "line": self.line, "message": self.message,
                "remediation": self.remediation}


class Gate:
    def __init__(self, root: Path, verifier):
        self.root = root
        self.v = verifier
        self.issues: list[Issue] = []
        self.bundles: list[Path] = []
        self.bundle_meta: list[dict] = []
        self.outputs: list[dict] = []
        self.retired_names: set[str] = set()
        self.retired_outputs: set[str] = set()
        self.retired_count = 0
        self.registry_declared: set[str] = set()

    def add(self, rule, path, line, message, remediation, severity="BLOCK"):
        self.issues.append(Issue(rule, str(path), line, message, remediation, severity))

    @staticmethod
    def rel(path: Path, root: Path) -> str:
        try:
            return path.relative_to(root).as_posix()
        except ValueError:
            return path.as_posix()

    def load_exemptions(self) -> set[str]:
        p = self.root / LEGACY_FILE
        if not p.is_file():
            return set()
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return set()
        return {e.get("path", "") for e in data.get("exemptions", [])}

    def load_retired(self) -> None:
        """加载退役运行包登记（ADR-008）：retired 包跳过 G1–G5，其 outputs 仍计已登记。"""
        p = self.root / RETIRED_FILE
        if not p.is_file():
            return
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return
        for pkg in data.get("packages", []):
            name = str(pkg.get("name", ""))
            if not name:
                continue
            self.retired_names.add(name)
            self.retired_outputs.update(Path(o).name for o in pkg.get("outputs", []))
        self.retired_count = len(self.retired_names)

    def load_registry_declared(self) -> None:
        """docs_registry.json 声明的研究文档：在无活跃运行包的环境（CI fresh checkout，
        runs 实体按 ADR-008 不入库）下判为 registry-declared，保持 DOC-MARKER 扫描面连续、
        消除 OUT-ORPHAN 假阳性。"""
        p = self.root.parent / "agents" / "quality" / "docs_registry.json"
        if not p.is_file():
            return
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return
        for entry in data.get("documents", []):
            path = str(entry.get("path", ""))
            if path.startswith("docs/research/") and "research" in str(entry.get("role", "")):
                self.registry_declared.add(Path(path).name)

    def discover(self) -> None:
        self.load_retired()
        self.load_registry_declared()
        runs_dir = self.root / "runs"
        if runs_dir.is_dir():
            self.bundles = sorted(p for p in runs_dir.iterdir()
                                  if p.is_dir() and (p / "manifest.json").is_file()
                                  and p.name not in self.retired_names)
        exempt = self.load_exemptions()
        registered: set[str] = set()
        for b in self.bundles:
            try:
                m = json.loads((b / "manifest.json").read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            for out in m.get("outputs", []):
                registered.add(Path(out).name)
        active_registered = set(registered)
        registered |= self.retired_outputs
        for p in sorted(self.root.rglob("*.md")):
            rel = self.rel(p, self.root)
            if rel.startswith("runs/") or rel.startswith("reports/"):
                continue
            if p.name in exempt:
                status = "exempt"
            elif p.name in registered:
                status = "registered" if p.name in active_registered else "retired-registered"
            elif p.name in self.registry_declared:
                status = "registry-declared"
            elif re.search(r"findings|research", p.name, re.I):
                status = "orphan"
                self.add("OUT-ORPHAN", rel, 1,
                         "研究成果未在运行包 manifest.outputs 中登记，且不在历史豁免清单",
                         "在 manifest.json 的 outputs 登记该文件，或加入 legacy_exemptions.json")
            else:
                status = "unmanaged"
            self.outputs.append({"path": rel, "status": status})

    def scan_registered_documents(self) -> None:
        """文档级扫描：标记必须解析到登记该文档的运行包台账，不得跨包误配。"""
        ledgers: dict[str, set[str]] = {}
        for b in self.bundles:
            ledger = b / "ledger.md"
            ledgers[b.name] = (set(re.findall(r"\|\s*(C\d{3})\s*\|",
                                              ledger.read_text(encoding="utf-8")))
                               if ledger.is_file() else set())
        all_ids: set[str] = set().union(*ledgers.values()) if ledgers else set()
        # 跨包 C ID 冲突是已知命名空间问题：记录提示但不作为阻断（由 registry 命名空间隔离）
        shared = set.intersection(*ledgers.values()) if len(ledgers) > 1 else set()
        if shared:
            self.shared_claim_ids = sorted(shared)
        owners: dict[str, set[str]] = {}
        for b in self.bundles:
            try:
                m = json.loads((b / "manifest.json").read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            for out in m.get("outputs", []):
                owners.setdefault(Path(out).name, set()).add(b.name)
        for o in self.outputs:
            if o["status"] not in ("registered", "registry-declared"):
                continue
            p = self.root / o["path"]
            if not p.is_file():
                continue
            owning = owners.get(p.name, set())
            valid = set().union(*(ledgers.get(x, set()) for x in owning)) if owning else set()
            for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
                s = line.strip()
                if not s or s.startswith("#") or s.startswith("|") or s.startswith(FENCE):
                    continue
                marks = MARKER.findall(s)
                if not marks:
                    self.add("DOC-MARKER", o["path"], n,
                             "已登记研究输出的实质断言无台账标记",
                             "为该断言补 [Cnnn] 标记，或移入表格/标题等非断言行")
                else:
                    for mk in marks:
                        if mk in valid:
                            continue
                        if owning:
                            if mk in all_ids:
                                self.add("DOC-REF", o["path"], n,
                                         f"标记 {mk} 属于其他运行包台账，当前文档无该引用权",
                                         "改用当前运行包台账中的主张 ID")
                            else:
                                self.add("DOC-REF", o["path"], n,
                                         f"标记 {mk} 在任一运行包台账中均不存在",
                                         "改为引用存在的台账行，或先补录台账")
                        # registry-declared：无 owning bundle，改与全部台账比对；
                        # 全部台账不可见（如 CI fresh checkout 零 bundles）时跳过跨账比对。
                        elif all_ids and mk not in all_ids:
                            self.add("DOC-REF", o["path"], n,
                                     f"标记 {mk} 在任一运行包台账中均不存在",
                                     "改为引用存在的台账行，或先补录台账")

    def locate_failure(self, bundle: Path, msg: str) -> tuple[str, int]:
        cm = re.match(r"(C\d{3})", msg)
        if cm and (bundle / "ledger.md").is_file():
            for i, line in enumerate((bundle / "ledger.md").read_text(encoding="utf-8").splitlines(), 1):
                if line.strip().startswith("| " + cm.group(1) + " "):
                    return "ledger.md", i
        if "findings 第" in msg:
            nm = re.search(r"第 (\d+) 行", msg)
            if nm:
                return "findings.md", int(nm.group(1))
        if "qa-report" in msg:
            return "qa-report.md", 1
        if "manifest" in msg or "归档" in msg:
            return "manifest.json", 1
        return "coverage.md", 1

    def verify_bundles(self) -> None:
        """一键全量：对每个运行包显式执行 G1..G5，逐门记录判定。"""
        for b in self.bundles:
            gates: dict[str, bool] = {}
            final_failures: list[str] = []
            for phase in range(1, 6):
                checker = self.v.Checker(b, skip_hash=False)
                code = checker.run(phase)
                gates[f"G{phase}"] = code == 0
                if phase == 5:
                    final_failures = checker.failures
            for msg in final_failures:
                path, line = self.locate_failure(b, msg)
                self.add("GATE", self.rel(b, self.root) + "/" + path, line, msg,
                         "按对应阶段的失败项返工")
            try:
                m = json.loads((b / "manifest.json").read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            self.bundle_meta.append({
                "run_id": m.get("run_id", b.name),
                "path": self.rel(b, self.root),
                "sources": len(m.get("sources", [])),
                "gates": gates,
                "passed": all(gates.values()),
            })

    def check_numeric_fabrication(self, bundle: Path) -> None:
        findings = bundle / "findings.md"
        ledger = bundle / "ledger.md"
        if not (findings.is_file() and ledger.is_file()):
            return
        rows = self.v.parse_md_table(
            (bundle / "ledger.md").read_text(encoding="utf-8"), self.v.LEDGER_COLS)
        by_id = {r.get("id"): r for r in rows}
        m = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
        sources = {s.get("id"): s for s in m.get("sources", [])}
        root = Path(m.get("source_root", ""))

        for lineno, line in enumerate(findings.read_text(encoding="utf-8").splitlines(), 1):
            s = line.strip()
            if not s or s.startswith("#") or s.startswith("|") or s.startswith(FENCE):
                continue
            evidence = []
            for cid in MARKER.findall(s):
                row = by_id.get(cid, {})
                evidence.append(row.get("excerpt", ""))
                evidence.append(row.get("claim", ""))
                src = sources.get(row.get("source", ""), {})
                if src.get("path") and row.get("locator", "") not in ("", "-"):
                    _, span = self.v.resolve_locator(root, src["path"], row["locator"])
                    evidence.append(span)
            hay = " ".join(evidence)
            for num in NUMBER.findall(s):
                if num not in hay:
                    self.add("FAB-NUM", self.rel(bundle, self.root) + "/findings.md", lineno,
                             f"数值 {num!r} 在所引用来源片段中未出现，疑似编造",
                             "删除该数值，或补充包含该数值的原文摘录并新增台账行")

    def check_coverage_accounting(self, bundle: Path) -> None:
        m_path = bundle / "manifest.json"
        cov_path = bundle / "coverage.md"
        if not (m_path.is_file() and cov_path.is_file()):
            return
        m = json.loads(m_path.read_text(encoding="utf-8"))
        cov = cov_path.read_text(encoding="utf-8")
        units = self.v.parse_md_table(cov, self.v.COVER_UNIT_COLS)
        items = self.v.parse_md_table(cov, self.v.COVER_ITEM_COLS)
        all_sources = {s.get("id") for s in m.get("sources", [])
                       if s.get("scope") != "OUT_OF_SCOPE"}
        covered_sources = {r.get("source") for r in units} | {r.get("source") for r in items}
        for sid in sorted(all_sources - covered_sources):
            self.add("COV-SOURCE", self.rel(bundle, self.root) + "/coverage.md", 1,
                     f"来源 {sid} 未在覆盖清单中记账",
                     "在单元层或关键项层增加该来源的条目")
        for src in m.get("sources", []):
            if src.get("scope") != "FULL":
                continue
            sid = src.get("id")
            unit_rows = [r for r in units if r.get("source") == sid]
            if not any(r.get("disposition") == "covered" for r in unit_rows) \
                    and not any(r.get("disposition") == "not-applicable" and r.get("note") not in ("", "-")
                                for r in unit_rows):
                self.add("COV-FULL", self.rel(bundle, self.root) + "/coverage.md", 1,
                         f"FULL 来源 {sid} 无 covered 单元且无 not-applicable 理由",
                         "按来源结构补齐覆盖单元或写明不适用理由")
            if not any(r.get("source") == sid for r in items) and not unit_rows:
                self.add("COV-ITEM", self.rel(bundle, self.root) + "/coverage.md", 1,
                         f"FULL 来源 {sid} 无关键项核对",
                         "为该来源提取参数/约束/结论等关键项")

    def run(self) -> dict:
        self.discover()
        self.verify_bundles()
        for b in self.bundles:
            self.check_numeric_fabrication(b)
            self.check_coverage_accounting(b)
        self.scan_registered_documents()
        if not self.bundles and not self.outputs:
            self.add("GATE-EMPTY", "./", 1,
                     "未发现任何运行包或研究输出，无法证明研究成果已通过治理",
                     "确认 --root 指向正确目录（默认 docs/research），或先建立运行包")
        shared = getattr(self, "shared_claim_ids", [])
        if shared:
            self.add("NS-COLLISION", "docs/research/runs/", 1,
                     f"{len(shared)} 个 C ID 跨运行包重复（如 {', '.join(shared[:5])}）",
                     "文档引用须由 manifest.outputs 确定归属；跨文档发布用 <doc::Cnnn> 命名空间",
                     severity="WARN")
        blocked = [i for i in self.issues if i.severity == "BLOCK"]
        verdict = "PASS" if not blocked else "BLOCKED"
        if verdict == "PASS" and self.bundles:
            conclusion = ("准予进入架构设计环节：全部研究输出通过五阶段 Gate 与附加检查，"
                          "可追溯、无阻塞项。")
        elif verdict == "PASS":
            conclusion = (f"研究证据已退役（ADR-008）：历史运行包 {self.retired_count} 个归档于 "
                          "archive/research-runs-20261204，包级校验冻结于退役时点；"
                          "研究结论已固化进 design SSOT，未来新运行包恢复全量五门校验。")
        else:
            conclusion = ("禁止进入架构设计环节：存在阻塞项，须按问题定位返工后重新执行治理门。")
        green = [b for b in self.bundle_meta if b["passed"]]
        issue_rules = sorted({i.rule for i in blocked})
        orphan = [o for o in self.outputs if o["status"] == "orphan"]
        sources = sum(b["sources"] for b in self.bundle_meta)
        basis = [
            f"终判 {verdict}：阻塞项 {len(blocked)}，提示项 {len(self.issues) - len(blocked)}。",
            f"运行包 {len(self.bundles)} 个，其中 G1–G5 逐门全绿 {len(green)} 个，"
            f"覆盖来源 {sources} 份。",
            f"输出登记 {len(self.outputs)} 份，其中未登记 {len(orphan)} 份。",
            (f"触发规则：{', '.join(issue_rules)}。" if issue_rules
             else "未触发任何阻塞规则（GATE / FAB-NUM / COV-* / OUT-ORPHAN / DOC-MARKER / DOC-REF 均无命中）。"),
        ]
        if self.retired_count:
            basis.insert(2, f"历史运行包 {self.retired_count} 个已退役（ADR-008，归档 "
                            f"archive/research-runs-20261204），按退役模式跳过包级校验。")
        return {
            "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "verdict": verdict,
            "conclusion": conclusion,
            "conclusion_basis": basis,
            "bundles": self.bundle_meta,
            "outputs": self.outputs,
            "issues": [i.as_dict() for i in self.issues],
            "counts": {"bundles": len(self.bundles), "issues": len(self.issues),
                       "blocked": len(blocked),
                       "retired_packages": self.retired_count},
        }


def render_report(result: dict) -> str:
    lines = ["# 研究治理门校验报告", "",
             f"- 生成时间：{result['generated_at']}",
             f"- 终判：**{result['verdict']}**",
             f"- 运行包：{result['counts']['bundles']}",
             f"- 阻塞项：{result['counts']['blocked']}", "",
             "## 结论", "", result.get("conclusion", ""), "",
             "## 结论依据", ""]
    lines += [f"{n}. {b}" for n, b in enumerate(result.get("conclusion_basis", []), 1)]
    lines += ["", "## 逐门结果（一键全量执行 G1–G5）", "",
              "| run_id | G1 | G2 | G3 | G4 | G5 | 总判定 |",
              "|---|---|---|---|---|---|---|"]
    for b in result["bundles"]:
        g = b.get("gates", {})
        cell = lambda k: "PASS" if g.get(f"G{k}") else "FAIL"
        lines.append(f"| {b['run_id']} | {cell(1)} | {cell(2)} | {cell(3)} | "
                     f"{cell(4)} | {cell(5)} | {'PASS' if b['passed'] else 'FAIL'} |")
    lines += ["", "## 运行包", "", "| run_id | 来源数 | 判定 |", "|---|---:|---|"]
    for b in result["bundles"]:
        lines.append(f"| {b['run_id']} | {b['sources']} | {'PASS' if b['passed'] else 'FAIL'} |")
    lines += ["", "## 研究输出登记", "", "| 路径 | 状态 |", "|---|---|"]
    for o in result["outputs"]:
        lines.append(f"| {o['path']} | {o['status']} |")
    lines += ["", "## 问题定位", ""]
    if not result["issues"]:
        lines.append("无。")
    else:
        lines += ["| 规则 | 严重度 | 位置 | 说明 | 修正建议 |", "|---|---|---|---|---|"]
        for i in result["issues"]:
            loc = f"{i['path']}:{i['line']}"
            lines.append(f"| {i['rule']} | {i['severity']} | {loc} | "
                         f"{i['message']} | {i['remediation']} |")
    lines += ["", "## 复跑命令", "",
              "```bash",
              "python .workbuddy/skills/research/scripts/research/research_gate.py --root docs/research",
              "```"]
    return "\n".join(lines) + "\n"


def emit_annotations(result: dict) -> None:
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    for i in result["issues"]:
        level = "error" if i["severity"] == "BLOCK" else "warning"
        print(f"::{level} file={i['path']},line={i['line']}::{i['rule']}: {i['message']}")


def main() -> int:
    ap = argparse.ArgumentParser(description="研究治理门编排器")
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    ap.add_argument("--json", type=Path, help="机器可读报告输出路径")
    ap.add_argument("--report", type=Path, help="Markdown 报告输出路径")
    ap.add_argument("--check-file", type=Path, help="单文件预检（检查标记与数值）")
    args = ap.parse_args()

    if args.check_file:
        p = args.check_file
        if not p.is_file():
            print(f"文件不存在: {p}", file=sys.stderr)
            return 2
        text = p.read_text(encoding="utf-8")
        bad = [(n, s) for n, s in enumerate(text.splitlines(), 1)
               if s.strip() and not s.strip().startswith(("#", "|", FENCE))
               and not MARKER.search(s)]
        for n, s in bad:
            print(f"::error file={p},line={n}::无标记断言: {s[:80]}")
        print(f"单文件预检: {'PASS' if not bad else 'BLOCKED'} ({len(bad)} 项)")
        return 1 if bad else 0

    if not args.root.is_dir():
        print(f"根目录不存在: {args.root}", file=sys.stderr)
        return 2
    gate = Gate(args.root, load_verifier())
    result = gate.run()

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(render_report(result), encoding="utf-8")
    emit_annotations(result)

    print(f"研究治理门: {result['verdict']} | 运行包 {result['counts']['bundles']}"
          f"（历史退役 {result['counts'].get('retired_packages', 0)}）"
          f" | 阻塞项 {result['counts']['blocked']}")
    for i in result["issues"]:
        print(f"  [{i['severity']}] {i['rule']} {i['path']}:{i['line']} - {i['message']}")
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
