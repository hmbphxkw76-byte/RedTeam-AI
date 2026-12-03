#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验 research 技能运行包是否通过五阶段 Gate。

用法：
  python verify_research.py --bundle docs/research/runs/<run-id> [--phase 1..5]
  python verify_research.py --bundle <dir> --json
  python verify_research.py --bundle <dir> --skip-hash
  python verify_research.py --init docs/research/runs/<run-id>

退出码：0=通过；1=不通过；2=用法错误。
只依赖 Python 标准库。--phase N 表示执行阶段 1..N 的累计检查。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except AttributeError:
    pass

ARTIFACTS = ("manifest.json", "ledger.md", "coverage.md", "findings.md",
             "design-notes.md", "qa-report.md")
LEDGER_COLS = ("id", "type", "source", "locator", "claim", "excerpt", "basis")
COVER_UNIT_COLS = ("unit", "source", "disposition", "claim_ids", "note")
COVER_ITEM_COLS = ("item", "source", "claim_ids", "note")
QA_GATE_COLS = ("gate", "判定", "检查项")
MARKER = re.compile(r"\[(C\d{3})\]")
BASIS_REF = re.compile(r"C\d{3}")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def norm_ws(text: str) -> str:
    return "".join(text.split())


def unescape(cell: str) -> str:
    return cell.strip().replace(r"\|", "|").replace("`", "").strip()


def parse_md_table(text: str, required: tuple[str, ...]) -> list[dict]:
    """定位第一个含 required 全部列的表头，解析其后的数据行。"""
    lines = text.splitlines()
    header_idx = None
    cols = None
    for i, line in enumerate(lines):
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(col in cells for col in required):
            header_idx, cols = i, cells
            break
    if header_idx is None:
        return []
    rows = []
    for line in lines[header_idx + 2:]:
        if not line.strip().startswith("|"):
            break
        cells = [unescape(c) for c in line.strip().strip("|").split("|")]
        if len(cells) < len(cols):
            cells += [""] * (len(cols) - len(cells))
        rows.append(dict(zip(cols, cells[:len(cols)])))
    return rows


def read_text(path: Path) -> str:
    with path.open("r", encoding="utf-8", errors="replace") as f:
        return f.read()


def resolve_locator(source_root: Path, source_path: str, locator: str) -> tuple[str, str]:
    """返回 (状态, 文本范围)。状态为 ok / no_source / bad_locator / missing_file。"""
    if locator in ("", "-"):
        return "bad_locator", ""
    file_part = locator.split("#", 1)[0].split(":", 1)[0]
    candidates = [source_root / file_part,
                  source_root / "sources" / file_part,
                  (source_root / source_path).parent / file_part,
                  Path(file_part)]
    target = next((p for p in candidates if p.is_file()), None)
    if target is None:
        return "missing_file", ""
    lines = read_text(target).splitlines()

    if "#" in locator:
        heading = locator.split("#", 1)[1].split(":", 1)[0].strip().lstrip("#").strip()
        start = None
        level = 0
        for i, line in enumerate(lines):
            m = re.match(r"^(#{1,6})\s*(.*)$", line.strip())
            if m and norm_ws(m.group(2)) == norm_ws(heading):
                start, level = i, len(m.group(1))
                break
        if start is None:
            return "bad_locator", ""
        end = len(lines)
        for j in range(start + 1, len(lines)):
            m = re.match(r"^(#{1,6})\s", lines[j].strip())
            if m and len(m.group(1)) <= level:
                end = j
                break
        return "ok", "\n".join(lines[start:min(end, start + 200)])

    rest = locator.split(":", 1)[1] if ":" in locator else ""
    m = re.fullmatch(r"(\d+)(?:-(\d+))?", rest.strip())
    if not m:
        return "bad_locator", ""
    a = int(m.group(1))
    b = int(m.group(2)) if m.group(2) else a
    if a < 1 or b < a or b > len(lines):
        return "bad_locator", ""
    return "ok", "\n".join(lines[a - 1:b])


class Checker:
    def __init__(self, bundle: Path, skip_hash: bool):
        self.bundle = bundle
        self.skip_hash = skip_hash
        self.failures: list[str] = []
        self.passes: list[str] = []
        self.manifest: dict = {}
        self.sources: dict[str, dict] = {}
        self.ledger: list[dict] = []
        self.units: list[dict] = []
        self.items: list[dict] = []
        self.qa: list[dict] = []
        self.findings = ""
        self.design = ""
        self.source_root = bundle

    def fail(self, msg: str) -> None:
        self.failures.append(msg)

    def ok(self, msg: str) -> None:
        self.passes.append(msg)

    def load(self) -> bool:
        manifest_path = self.bundle / "manifest.json"
        if not manifest_path.is_file():
            self.fail("缺少 manifest.json")
            return False
        try:
            self.manifest = json.loads(read_text(manifest_path))
        except json.JSONDecodeError as exc:
            self.fail(f"manifest.json 不是合法 JSON: {exc}")
            return False
        root = self.manifest.get("source_root")
        if root and Path(root).is_absolute():
            self.source_root = Path(root)
        elif root and str(root) not in (".", ""):
            # 相对路径统一以运行包为基准（仓库内可移植约定）
            self.source_root = (self.bundle / root).resolve()
        else:
            # "." 或缺省：以运行包为根
            self.source_root = self.bundle
        for src in self.manifest.get("sources", []):
            self.sources[src.get("id", "")] = src
        for name in ARTIFACTS:
            if not (self.bundle / name).is_file():
                self.fail(f"缺少工件 {name}")
        self.findings = read_text(self.bundle / "findings.md") if (self.bundle / "findings.md").is_file() else ""
        self.design = read_text(self.bundle / "design-notes.md") if (self.bundle / "design-notes.md").is_file() else ""
        self.ledger = parse_md_table(read_text(self.bundle / "ledger.md"), LEDGER_COLS) if (self.bundle / "ledger.md").is_file() else []
        cov = read_text(self.bundle / "coverage.md") if (self.bundle / "coverage.md").is_file() else ""
        self.units = parse_md_table(cov, COVER_UNIT_COLS)
        self.items = parse_md_table(cov, COVER_ITEM_COLS)
        self.qa = parse_md_table(read_text(self.bundle / "qa-report.md"), QA_GATE_COLS) if (self.bundle / "qa-report.md").is_file() else []
        return True

    def phase1(self) -> None:
        for key in ("run_id", "question", "sources", "gates"):
            if key not in self.manifest:
                self.fail(f"manifest 缺字段 {key}")
        ids = [s.get("id") for s in self.manifest.get("sources", [])]
        if len(ids) != len(set(ids)):
            self.fail("manifest 来源 ID 重复")
        for sid, src in self.sources.items():
            if not sid:
                self.fail("存在空来源 ID")
                continue
            for key in ("path", "sha256", "scope", "reason"):
                if not src.get(key):
                    self.fail(f"来源 {sid} 缺字段 {key}")
            if src.get("scope") not in ("FULL", "STRUCTURAL", "METADATA", "OUT_OF_SCOPE"):
                self.fail(f"来源 {sid} 的 scope 非法: {src.get('scope')}")
            p = self.source_root / src.get("path", "")
            if not p.is_file():
                self.fail(f"来源 {sid} 文件不存在: {p}")
                continue
            if src.get("scope") == "OUT_OF_SCOPE":
                continue
            if not self.skip_hash and sha256_file(p) != src.get("sha256"):
                self.fail(f"来源 {sid} 哈希与磁盘不符")
        for row in self.units:
            if row.get("source") and row["source"] not in self.sources:
                self.fail(f"覆盖单元引用未知来源 {row['source']}")
        if not self.failures:
            self.ok(f"阶段 1：来源 {len(self.sources)} 条，覆盖单元 {len(self.units)} 条")

    def phase2(self) -> None:
        ids = [r.get("id", "") for r in self.ledger]
        if len(ids) != len(set(ids)):
            self.fail("台账 ID 重复")
        idset = set(ids)
        for r in self.ledger:
            cid = r.get("id", "")
            typ = r.get("type", "")
            if typ not in ("F", "D", "U"):
                self.fail(f"{cid} 类型非法: {typ}（X 不得进入台账）")
                continue
            if typ == "F":
                if not r.get("source") or not r.get("locator") or r.get("excerpt") in ("", "-"):
                    self.fail(f"{cid} 为 F 但缺来源/定位符/逐字摘录")
                    continue
                if r["source"] not in self.sources:
                    self.fail(f"{cid} 引用未知来源 {r['source']}")
                    continue
                src = self.sources[r["source"]]
                status, span = resolve_locator(self.source_root, src.get("path", ""), r["locator"])
                if status != "ok":
                    self.fail(f"{cid} 定位符无效 ({status}): {r['locator']}")
                elif norm_ws(r["excerpt"]) not in norm_ws(span):
                    self.fail(f"{cid} 摘录与定位符内容不逐字匹配")
            if typ == "D" and not BASIS_REF.search(r.get("basis", "")):
                self.fail(f"{cid} 为 D 但缺推导依据")
            if typ == "U" and r.get("basis", "") in ("", "-"):
                self.fail(f"{cid} 为 U 但缺不确定原因")

        for row in self.units:
            disp = row.get("disposition", "")
            if disp not in ("covered", "not-applicable", "unresolved"):
                self.fail(f"覆盖单元 {row.get('unit')} 处置非法: {disp}")
            if disp == "covered":
                refs = [x for x in row.get("claim_ids", "").split(",") if x]
                if not refs:
                    self.fail(f"覆盖单元 {row.get('unit')} 标记 covered 但无主张")
                for ref in refs:
                    if ref not in idset:
                        self.fail(f"覆盖单元 {row.get('unit')} 引用不存在的主张 {ref}")
            if disp in ("not-applicable", "unresolved") and row.get("note", "") in ("", "-"):
                self.fail(f"覆盖单元 {row.get('unit')} 未写理由")
        if not self.failures:
            self.ok(f"阶段 2：台账 {len(self.ledger)} 条，覆盖单元 {len(self.units)} 条")

    def phase3(self) -> None:
        idset = {r.get("id") for r in self.ledger}
        types = {r.get("id"): r.get("type") for r in self.ledger}
        markers = set(MARKER.findall(self.findings))
        for m in markers:
            if m not in idset:
                self.fail(f"findings 引用不存在的主张 {m}")
        for cid in idset:
            if cid not in markers:
                self.fail(f"台账主张 {cid} 未在 findings 中引用")
        unresolved = [r for r in self.units if r.get("disposition") == "unresolved"]
        if unresolved:
            self.fail(f"覆盖清单仍有 {len(unresolved)} 个未决单元，不能声称全覆盖")
        if "全覆盖" in self.findings or "全量" in self.findings:
            if unresolved or any(r.get("disposition") == "" for r in self.units):
                self.fail("findings 声称全覆盖但覆盖清单未对账")
        for r in self.ledger:
            if r.get("type") == "D":
                for ref in BASIS_REF.findall(r.get("basis", "")):
                    if types.get(ref) != "F":
                        self.fail(f"{r['id']} 的推导依据 {ref} 不是 F 行或不存在")
        design_rows = parse_md_table(self.design, ("id", "source_facts", "claim", "rationale", "target"))
        for r in design_rows:
            refs = BASIS_REF.findall(r.get("source_facts", ""))
            # 规范要求：至少一条 F 行锚定；D 行可一并引用（其自身已回溯到 F），U 行不得作为依据。
            if not any(types.get(ref) == "F" for ref in refs):
                self.fail(f"设计增量 {r.get('id')} 未引用任何 F 行")
            for ref in refs:
                if types.get(ref) not in ("F", "D"):
                    self.fail(f"设计增量 {r.get('id')} 引用了不存在的行或 U 行 {ref}")
        if "X001" in self.findings or "设计增量" in self.findings and "C" not in self.findings:
            self.fail("findings 中出现设计增量内容，应移入 design-notes.md")
        if not self.failures:
            self.ok("阶段 3：引文、覆盖对账与主张闭环通过")

    def phase4(self) -> None:
        # 每条实质断言必须独占一行并以标记结尾：防止无来源的断言混入正文。
        for lineno, line in enumerate(self.findings.splitlines(), 1):
            s = line.strip()
            if not s or s.startswith("#") or s.startswith("|") or s.startswith("```"):
                continue
            if not MARKER.search(s):
                self.fail(f"findings 第 {lineno} 行是无标记断言，无法溯源")
        gate_map = {r.get("gate", ""): r.get("判定", "") for r in self.qa}
        for g in ("G1", "G2", "G3"):
            if gate_map.get(g) != "GREEN":
                self.fail(f"qa-report 中 {g} 非 GREEN: {gate_map.get(g)}")
        hard = parse_md_table(read_text(self.bundle / "qa-report.md"), ("#", "不合格项", "返工阶段", "状态"))
        for r in hard:
            if r.get("#", "") not in ("", "-"):
                self.fail(f"qa-report 存在未关闭硬失败项: {r.get('#')} {r.get('不合格项')}")
        if gate_map.get("G4") != "GREEN":
            self.fail(f"qa-report 中 G4 非 GREEN: {gate_map.get('G4')}")
        if not self.failures:
            self.ok("阶段 4：硬失败项为零，G1–G4 全绿")

    def phase5(self) -> None:
        arts = self.manifest.get("artifacts", {})
        for name in ARTIFACTS:
            p = self.bundle / name
            if not p.is_file():
                self.fail(f"归档缺工件 {name}")
                continue
            if name == "manifest.json":
                # manifest 不能自含哈希；其哈希记录在 audit.jsonl
                continue
            if name not in arts:
                self.fail(f"manifest.artifacts 缺 {name} 的哈希")
            elif arts[name] != sha256_file(p):
                self.fail(f"归档工件 {name} 哈希不符")
        gates = self.manifest.get("gates", {})
        for g in ("G1", "G2", "G3", "G4", "G5"):
            if gates.get(g) != "GREEN":
                self.fail(f"manifest.gates {g} 非 GREEN: {gates.get(g)}")
        if not self.failures:
            self.ok("阶段 5：六工件齐全，哈希与 Gate 记录完整")

    def run(self, phase: int) -> int:
        if not self.load():
            return 1
        steps = [self.phase1, self.phase2, self.phase3, self.phase4, self.phase5]
        for fn in steps[:phase]:
            fn()
        return 1 if self.failures else 0


def scaffold(bundle: Path) -> int:
    if bundle.exists():
        print(f"目录已存在: {bundle}", file=sys.stderr)
        return 2
    bundle.mkdir(parents=True)
    run_id = bundle.name
    manifest = {
        "run_id": run_id, "question": "", "created_at": "", "agent": "",
        "source_root": "", "sources": [],
        "gates": {"G1": "PENDING", "G2": "PENDING", "G3": "PENDING",
                  "G4": "PENDING", "G5": "PENDING"}, "artifacts": {}
    }
    (bundle / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (bundle / "ledger.md").write_text("# 主张台账\n\n| id | type | source | locator | claim | excerpt | basis |\n|---|---|---|---|---|---|---|\n", encoding="utf-8")
    (bundle / "coverage.md").write_text("# 覆盖清单\n\n## 单元层\n\n| unit | source | disposition | claim_ids | note |\n|---|---|---|---|---|\n\n## 关键项层\n\n| item | source | claim_ids | note |\n|---|---|---|---|\n", encoding="utf-8")
    (bundle / "findings.md").write_text("# 研究发现\n\n## 结论\n\n", encoding="utf-8")
    (bundle / "design-notes.md").write_text("# 设计增量\n\n| id | source_facts | claim | rationale | target |\n|---|---|---|---|---|\n", encoding="utf-8")
    qa = ["# 质量验收报告", "", "| gate | 判定 | 检查项 | 证据 |", "|---|---|---|---|"]
    qa += [f"| G{i} | PENDING | - | - |" for i in range(1, 6)]
    qa += ["", "## 冲突登记", "", "| topic | claim_a | locator_a | claim_b | locator_b | resolution |", "|---|---|---|---|---|---|", "| - | - | - | - | - | - |", "", "## 硬失败项", "", "| # | 不合格项 | 返工阶段 | 状态 |", "|---|---|---|---|", "| - | - | - | - |"]
    (bundle / "qa-report.md").write_text("\n".join(qa) + "\n", encoding="utf-8")
    print(f"已创建运行包骨架: {bundle}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="校验 research 运行包的五阶段 Gate")
    ap.add_argument("--bundle", type=Path, help="运行包目录")
    ap.add_argument("--phase", type=int, choices=range(1, 6), default=5, help="执行到第几阶段（累计），默认 5")
    ap.add_argument("--json", action="store_true", help="输出 JSON 结果")
    ap.add_argument("--skip-hash", action="store_true", help="跳过来源哈希复算")
    ap.add_argument("--init", type=Path, help="创建运行包骨架后退出")
    args = ap.parse_args()

    if args.init:
        return scaffold(args.init)
    if not args.bundle:
        ap.error("需要 --bundle 或 --init")
    if not args.bundle.is_dir():
        print(f"运行包目录不存在: {args.bundle}", file=sys.stderr)
        return 2

    checker = Checker(args.bundle, args.skip_hash)
    code = checker.run(args.phase)
    result = {
        "bundle": str(args.bundle), "phase": args.phase,
        "verdict": "PASS" if code == 0 else "FAIL",
        "passed": checker.passes, "failures": checker.failures,
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for line in checker.passes:
            print(f"[PASS] {line}")
        for line in checker.failures:
            print(f"[FAIL] {line}")
        print(f"判定: {result['verdict']} (阶段 1-{args.phase})")
    return code


if __name__ == "__main__":
    sys.exit(main())
