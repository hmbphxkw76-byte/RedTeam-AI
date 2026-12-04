#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""research → design 端到端对齐工具。

子命令：
  sync    扫描 docs/research 的全部 [Cnnn] 主张，生成 registry 并把逐项映射物化到
          design 文档的托管追溯矩阵区块（RESEARCH-ALIGNMENT:START/END）。
  verify  逐项比对研究主张、registry、design 章节与追溯矩阵，输出 JSON/MD/HTML 差异报告。
  run     sync + verify（CI 使用）。

退出码：0=PASS；1=存在阻塞项；2=配置/内部错误。
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except AttributeError:
    pass

HERE = Path(__file__).resolve().parent
ALIGN_DIR = Path("docs/design/alignment")
RULES_FILE = ALIGN_DIR / "routing_rules.json"
POLICY_FILE = ALIGN_DIR / "policy.json"
REGISTRY_FILE = ALIGN_DIR / "registry.json"
BASELINE_FILE = ALIGN_DIR / "baseline.json"
REPORT_DIR = ALIGN_DIR / "reports"
FENCE = "```"


def write_preserving_newline(path: Path, text: str) -> None:
    """写回时保持文件既有行尾，避免"没人改内容却哈希漂移"。

    ``docs/design/skill-layer.md`` 受 ``design_guard`` 逐字节哈希约束；Windows 下
    ``write_text`` 默认 CRLF，会把一次纯文本改写变成整文件字节变化并触发 ``HASH-DRIFT``。
    """
    newline = "\r\n" if path.is_file() and b"\r\n" in path.read_bytes() else "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline=newline)


def now_iso() -> str:
    return datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"[design-alignment] 无法读取配置 {path}: {exc}")


def rel(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def slugify(text: str) -> str:
    text = re.sub(r"[^A-Za-z0-9\u4e00-\u9fff]+", "-", text).strip("-")
    return text[:60] or "section"


class Alignment:
    def __init__(self, root: Path, strict: bool = False):
        self.root = root
        self.strict = strict
        self.rules = load_json(root / RULES_FILE)
        self.policy = load_json(root / POLICY_FILE)
        self.design_rel = self.policy["design_doc"]
        self.design_path = root / self.design_rel
        self.research_root = root / self.policy["research_root"]
        self.thresholds = self.policy["thresholds"]
        self.annex = self.policy["annex"]
        # 设计文档正文（排除托管区块）的中文 2-gram 词表，仅用于过滤研究侧的
        # 跨词切分噪声（如「任关」「即继」）；命中比对仍只在目标章节内进行。
        self.design_vocab: set[str] = set()
        if self.design_path.is_file():
            body = self.design_path.read_text(encoding="utf-8").split(
                self.annex["start_marker"])[0]
            self.design_vocab = set(re.findall(r"[\u4e00-\u9fff]{2}", body))
        self.items: list[dict] = []
        self.design_sections: dict[str, dict] = {}
        self.registry: dict = {}
        self.baseline: dict = {}
        self.issues: list[dict] = []
        self.doc_hashes: dict[str, str] = {}

    # ---------- 研究侧提取 ----------
    def discover_docs(self) -> list[Path]:
        if not self.research_root.is_dir():
            raise SystemExit(f"[design-alignment] 研究目录不存在：{self.research_root}")
        return sorted(p for p in self.research_root.glob("*.md") if p.is_file())

    def classify(self, text: str, heading: str) -> dict:
        haystack = f"{heading} {text}"
        for cat in self.rules["categories"]:
            for pat in cat["patterns"]:
                if re.search(re.escape(pat), haystack, re.I):
                    return {"id": cat["id"], "label": cat["label"], "matched": pat}
        fallback = self.rules["categories"][-1]
        return {"id": fallback["id"], "label": fallback["label"], "matched": ""}

    def evidence_terms(self, text: str) -> list[dict]:
        cfg = self.rules["evidence_extraction"]
        raw: list[tuple[str, int]] = []
        for pat in (cfg["backtick_regex"], cfg["acronym_regex"], cfg["number_unit_regex"],
                    cfg["word_regex"]):
            for m in re.finditer(pat, text):
                token = m.group(1) if m.lastindex else m.group(0)
                token = token.strip().lower()
                if len(token) < 2 or token in cfg["stopwords"]:
                    continue
                weight = self.thresholds["strong_term_weight"] if pat in (
                    cfg["backtick_regex"], cfg["acronym_regex"], cfg["number_unit_regex"]) else 1
                raw.append((token, weight))
        # 中文双字词：补足纯中文主张的证据信号
        cjk = re.findall(r"[\u4e00-\u9fff]{2,}", text)
        for chunk in cjk:
            for i in range(len(chunk) - 1):
                token = chunk[i:i + 2]
                if token in cfg["stopwords"] or any(ch in token for ch in "的了是在与和而有其为这那并或被将把对从中上下"):
                    continue
                # 只保留设计文档中真实出现过的双字组合，避免滑动窗口把
                # 「信任关系」切成「任关」这类伪词并计入缺失，造成假偏差。
                if self.design_vocab and token not in self.design_vocab:
                    continue
                raw.append((token, 1))
        seen: dict[str, int] = {}
        for token, weight in raw:
            seen[token] = max(seen.get(token, 0), weight)
        # 强证据优先；截断前按权重降序、再按长度降序，保证确定性
        ordered = sorted(seen.items(), key=lambda kv: (-kv[1], -len(kv[0]), kv[0]))
        ordered = ordered[:cfg["max_terms"]]
        return [{"term": t, "weight": w} for t, w in ordered]

    def embedded_map(self) -> dict[str, list[str]]:
        """解析研究文档中的显式台账→章节映射表。"""
        result: dict[str, list[str]] = {}
        for path in self.discover_docs():
            text = path.read_text(encoding="utf-8")
            for line in text.splitlines():
                if not line.startswith("|"):
                    continue
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if len(cells) < 2:
                    continue
                claims = re.findall(r"C\d{3}", cells[0])
                sections = re.findall(r"§(\d+(?:\.\d+)*)", cells[1])
                for claim in claims:
                    result.setdefault(f"{path.stem}::{claim}", []).extend(sections)
        return result

    def extract_items(self) -> list[dict]:
        marker = re.compile(self.rules["item_contract"]["marker_regex"])
        section_ref = re.compile(self.rules["section_reference_regex"])
        embedded = self.embedded_map()
        items: list[dict] = []
        seen: set[str] = set()
        for path in self.discover_docs():
            text = path.read_text(encoding="utf-8")
            self.doc_hashes[path.name] = sha256_text(text)
            in_fence = False
            heading = ""
            for lineno, line in enumerate(text.splitlines(), 1):
                if line.lstrip().startswith(FENCE):
                    in_fence = not in_fence
                    continue
                if in_fence:
                    continue
                h = re.match(r"^#{2,6}\s+(.*)$", line)
                if h:
                    heading = h.group(1).strip()
                claims = marker.findall(line)
                if not claims:
                    continue
                summary = marker.sub("", line).strip().lstrip("- ").strip()
                summary = re.sub(r"\s+", " ", summary)[:self.thresholds["summary_chars"]]
                for claim in claims:
                    item_id = f"{path.stem}::{claim}"
                    if item_id in seen:
                        continue
                    seen.add(item_id)
                    cat = self.classify(summary, heading)
                    claim_refs = section_ref.findall(line)
                    heading_refs = section_ref.findall(heading)
                    targets, rule_id, confidence = self.route(
                        path.stem, heading, summary, claim_refs, heading_refs, embedded, item_id)
                    items.append({
                        "id": item_id,
                        "doc": path.name,
                        "claim": claim,
                        "line": lineno,
                        "heading": heading,
                        "category": cat["id"],
                        "category_label": cat["label"],
                        "summary": summary,
                        "summary_hash": sha256_text(summary),
                        "proposed_targets": targets,
                        "targets": list(targets),
                        "route_rule": rule_id,
                        "confidence": confidence,
                        "evidence": self.evidence_terms(summary),
                        "decision": "mapped",
                        "reviewer": "",
                        "rationale": "",
                    })
        # 稳定顺序：文档名、行号
        items.sort(key=lambda x: (x["doc"], x["line"], x["claim"]))
        return items

    def route(self, doc: str, heading: str, summary: str, claim_refs: list[str],
              heading_refs: list[str], embedded: dict[str, list[str]], item_id: str):
        for rule in sorted(self.rules["rules"], key=lambda r: r["priority"]):
            match = rule.get("match", {})
            if "doc_regex" in match and not re.search(match["doc_regex"], doc):
                continue
            if "heading_regex" in match and not re.search(match["heading_regex"], heading):
                continue
            if "claim_regex" in match and not re.search(match["claim_regex"], summary):
                continue
            source = rule.get("targets_from")
            if source == "claim_section_refs" and claim_refs:
                return claim_refs, rule["id"], rule["confidence"]
            if source == "heading_section_refs" and heading_refs:
                return heading_refs, rule["id"], rule["confidence"]
            if source == "embedded_mapping_table" and embedded.get(item_id):
                return embedded[item_id], rule["id"], rule["confidence"]
            for kw in rule.get("targets_by_keyword", []):
                if re.search(kw["pattern"], heading, re.I) or re.search(kw["pattern"], summary, re.I):
                    return kw["targets"], rule["id"], rule["confidence"]
        default = self.rules["doc_defaults"].get(doc, ["16.4"])
        return list(default), "R-DEFAULT", "fallback"

    # ---------- design 侧解析 ----------
    def parse_design_sections(self) -> None:
        if not self.design_path.is_file():
            raise SystemExit(f"[design-alignment] design 文档不存在：{self.design_path}")
        text = self.design_path.read_text(encoding="utf-8")
        start_marker = self.annex["start_marker"]
        body = text.split(start_marker)[0] if start_marker in text else text
        lines = body.splitlines()
        # 注意：design 文档存在不成对的孤立 ``` 行（如 v5.10 第 213 行），
        # 不能用简单的围栏翻转来判定章节；只按行首编号标题解析，代码块内的
        # 注释行（# xxx）不满足编号标题格式，不会误命中。
        headings: list[tuple[str, str, int]] = []
        for idx, line in enumerate(lines):
            m = re.match(r"^#{2,6}\s+(\d+(?:\.\d+)*)(?:\s|\.|、|$)", line)
            if m:
                headings.append((m.group(1), line.strip("# "), idx))
        for i, (num, title, idx) in enumerate(headings):
            end = headings[i + 1][2] if i + 1 < len(headings) else len(lines)
            content = "\n".join(lines[idx + 1:end])
            self.design_sections[num] = {
                "number": num,
                "title": title,
                "line": idx + 1,
                "content": content,
                "content_lower": content.lower(),
            }

    def resolve_target(self, number: str) -> tuple[str, bool]:
        if number in self.design_sections:
            return number, True
        parts = number.split(".")
        while len(parts) > 1:
            parts.pop()
            candidate = ".".join(parts)
            if candidate in self.design_sections:
                return candidate, False
        return "", False

    # ---------- registry ----------
    def sync_registry(self) -> None:
        existing: dict[str, dict] = {}
        path = self.root / REGISTRY_FILE
        if path.is_file():
            try:
                existing = {i["id"]: i for i in json.loads(path.read_text(encoding="utf-8")).get("items", [])}
            except (json.JSONDecodeError, KeyError, TypeError):
                existing = {}
        manual_keys = ("decision", "reviewer", "rationale", "targets")
        for item in self.items:
            old = existing.get(item["id"])
            if old:
                # 人工结论优先保留；自动字段以本次扫描为准
                for key in manual_keys:
                    if key in old and old[key] != item.get(key):
                        if key == "targets" and old.get("rationale"):
                            item[key] = old[key]
                        elif key in ("decision", "reviewer", "rationale"):
                            item[key] = old[key]
        registry = {
            "version": self.rules["version"],
            "generated_at": now_iso(),
            "design_doc": self.design_rel,
            "research_root": self.policy["research_root"],
            "documents": [
                {"name": name, "sha256": digest,
                 "claims": sum(1 for i in self.items if i["doc"] == name)}
                for name, digest in sorted(self.doc_hashes.items())
            ],
            "items": self.items,
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        write_preserving_newline(path, json.dumps(registry, ensure_ascii=False, indent=2) + "\n")

    def load_registry(self) -> None:
        path = self.root / REGISTRY_FILE
        if not path.is_file():
            raise SystemExit("[design-alignment] registry.json 不存在，请先运行 sync")
        self.registry = load_json(path)
        self.items = self.registry.get("items", [])

    # ---------- 语义比对 ----------
    def evaluate(self, item: dict) -> dict:
        targets = item.get("targets") or []
        resolved: list[dict] = []
        for num in targets:
            target, exact = self.resolve_target(num)
            resolved.append({"requested": num, "resolved": target, "exact": exact})
        valid = [r["resolved"] for r in resolved if r["resolved"]]
        combined = "\n".join(self.design_sections[t]["content_lower"] for t in valid)
        evidence = item.get("evidence", [])
        matched = [e for e in evidence if e["term"] in combined]
        total_w = sum(e["weight"] for e in evidence)
        match_w = sum(e["weight"] for e in matched)
        ratio = (match_w / total_w) if total_w else 1.0
        if not evidence:
            semantic = "covered"
            mode = "no-evidence"
        elif match_w >= self.thresholds["min_weight_for_covered"] and ratio >= self.thresholds["covered_ratio"]:
            semantic = "covered"
            mode = "lexical"
        elif matched:
            semantic = "partial"
            mode = "lexical"
        else:
            semantic = "absent"
            mode = "lexical"
        if not valid:
            status = "TGT-MISSING"
        elif item.get("decision") == "needs_review":
            status = "REVIEW-UNRESOLVED"
        elif semantic == "covered":
            status = "ALIGNED"
        else:
            status = "DEVIATION"
        return {
            "targets": resolved,
            "semantic": semantic,
            "semantic_mode": mode,
            "match_ratio": round(ratio, 3),
            "matched_terms": [e["term"] for e in matched],
            "status": status,
            "signature": sha256_text(f"{item['id']}|{item.get('summary_hash','')}|{','.join(valid)}"),
        }

    def add_issue(self, rule: str, severity: str, item: str, doc: str, target: str,
                  message: str, remediation: str) -> None:
        self.issues.append({
            "rule": rule, "severity": severity, "item": item, "doc": doc,
            "target": target, "message": message, "remediation": remediation,
        })

    def check(self) -> dict:
        self.issues = []
        self.parse_design_sections()
        indexed: dict[str, int] = {}
        for n, item in enumerate(self.items):
            if item["id"] in indexed:
                self.add_issue("ID-DUPLICATE", "BLOCK", item["id"], item.get("doc", ""), "",
                               "同一研究主张出现重复登记", "重新运行 sync 生成 registry")
            indexed[item["id"]] = n
            ev = self.evaluate(item)
            item["evaluation"] = ev
            if ev["semantic"] == "no-evidence":
                self.add_issue("EVIDENCE-NONE", "WARN", item["id"], item.get("doc", ""),
                               ",".join(r["requested"] for r in ev["targets"]),
                               "主张无可用证据词，无法做语义比对", "补充可机读标识或数值以提升可验证性")
            if any(not r["exact"] for r in ev["targets"]):
                requested = ",".join(r["requested"] for r in ev["targets"] if not r["exact"])
                self.add_issue("TGT-INEXACT", "WARN", item["id"], item.get("doc", ""), requested,
                               "目标章节尚不存在，已回退到最近父章节", "在 design 中落地该章节后重新 sync")
            if ev["targets"] and not any(r["resolved"] for r in ev["targets"]) and ev["targets"][0]["resolved"] == "":
                self.add_issue("TGT-MISSING", "BLOCK", item["id"], item.get("doc", ""),
                               ",".join(r["requested"] for r in ev["targets"]),
                               "所有目标章节均无法解析到 design 文档", "修正 routing_rules.json 或人工指定 targets")
            if ev["status"] == "REVIEW-UNRESOLVED":
                self.add_issue("REVIEW-UNRESOLVED", "BLOCK", item["id"], item.get("doc", ""),
                               ",".join(r["resolved"] or r["requested"] for r in ev["targets"]),
                               "人工复核未完成，不得进入架构设计",
                               "在 registry.json 填写 decision/reviewer/rationale 后重新 sync")
        # 研究文档哈希漂移
        for doc in self.registry.get("documents", []):
            current = sha256_text((self.research_root / doc["name"]).read_text(encoding="utf-8")) \
                if (self.research_root / doc["name"]).is_file() else "missing"
            if current != doc.get("sha256"):
                self.add_issue("HASH-DRIFT", "BLOCK", doc["name"], doc["name"], "",
                               "registry 登记的研究文档哈希与磁盘内容不一致", "重新运行 sync 更新 registry 与追溯矩阵")
        # 研究治理门登记状态：未登记研究成果给出提示，避免绕过 /research 治理链路
        gate_report = self.root / "docs/research/reports/gate-report.md"
        if gate_report.is_file():
            registered: dict[str, str] = {}
            for line in gate_report.read_text(encoding="utf-8").splitlines():
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if len(cells) == 2 and cells[0].endswith(".md") and cells[1] in (
                        "registered", "exempt", "unmanaged", "orphan"):
                    registered[cells[0]] = cells[1]
            for doc in sorted({i["doc"] for i in self.items}):
                state = registered.get(doc, "unknown")
                if state in ("unmanaged", "orphan", "unknown"):
                    self.add_issue("DOC-UNREGISTERED", "WARN", doc, doc, "",
                                   f"研究输出登记状态为 {state}",
                                   "在运行包 manifest.outputs 登记，或纳入 legacy_exemptions.json")
        # 追溯矩阵完整性
        annex_rows = self.scan_annex_rows()
        item_ids = {i["id"] for i in self.items}
        for item_id in sorted(item_ids - set(annex_rows)):
            self.add_issue("ANN-MISSING", "BLOCK", item_id, "", "",
                           "research 条目未在 design 追溯矩阵中出现", "运行 sync 重新物化追溯矩阵")
        for item_id in sorted(set(annex_rows) - item_ids):
            self.add_issue("ANN-ORPHAN", "BLOCK", item_id, "", "",
                           "追溯矩阵存在无对应研究条目的孤儿行", "运行 sync 重新物化追溯矩阵")
        for item_id, row in annex_rows.items():
            item = next((i for i in self.items if i["id"] == item_id), None)
            if not item:
                continue
            expected = self.annex_row(item)[4]
            if row[4] != expected:
                self.add_issue("ANN-STALE", "BLOCK", item_id, item["doc"], "",
                               "追溯矩阵状态与当前校验结果不一致", "运行 sync 重新物化追溯矩阵")
        # 基线对比
        self.check_baseline()
        return self.summary()

    def check_baseline(self) -> None:
        path = self.root / BASELINE_FILE
        if path.is_file():
            self.baseline = load_json(path)
        if self.strict:
            for item in self.items:
                ev = item.get("evaluation", {})
                if ev.get("status") not in ("ALIGNED",):
                    self.add_issue("NEW-DEVIATION", "BLOCK", item["id"], item.get("doc", ""),
                                   ",".join(r["resolved"] or r["requested"] for r in ev.get("targets", [])),
                                   f"严格模式要求全量语义覆盖，当前状态 {ev.get('status')}，匹配度 {ev.get('match_ratio', 0):.0%}",
                                   "在目标章节补充该主张的技术内容")
            return
        if not self.policy["baseline"]["enabled"] or not self.baseline:
            for item in self.items:
                ev = item.get("evaluation", {})
                if ev.get("status") not in ("ALIGNED",):
                    self.add_issue("NEW-DEVIATION", "BLOCK", item["id"], item.get("doc", ""),
                                   ",".join(r["resolved"] or r["requested"] for r in ev.get("targets", [])),
                                   "无基线文件，任何偏差均阻断",
                                   "补齐 design 内容或按流程生成 baseline.json")
            return
        expires = self.policy["baseline"].get("expires_on", "")
        if expires and datetime.now(timezone(timedelta(hours=8))).date().isoformat() > expires:
            self.add_issue("BASELINE-EXPIRED", "BLOCK", "baseline", "", "",
                           f"对齐债基线已于 {expires} 到期", "消除偏差后更新或删除基线")
            return
        recorded = {e["signature"]: e for e in self.baseline.get("entries", [])}
        current_sigs: set[str] = set()
        for item in self.items:
            ev = item.get("evaluation", {})
            sig = ev.get("signature", "")
            current_sigs.add(sig)
            if ev.get("status") == "ALIGNED":
                continue
            if sig not in recorded:
                self.add_issue("NEW-DEVIATION", "BLOCK", item["id"], item.get("doc", ""), "",
                               "新增偏差未登记在基线中", "补齐 design 内容或走豁免流程写入 baseline.json")
            elif recorded[sig].get("status") == "ALIGNED":
                self.add_issue("NEW-COVERAGE-LOSS", "BLOCK", item["id"], item.get("doc", ""), "",
                               "原已对齐条目退化为偏差", "恢复目标章节内容或重新评审并更新基线")
            else:
                self.add_issue("BASELINE-USED", "WARN", item["id"], item.get("doc", ""), "",
                               f"存量对齐债：{recorded[sig].get('reason_code','')}",
                               "按 baseline.json 的 remediation 计划偿还")
        for sig, entry in recorded.items():
            if sig not in current_sigs:
                self.add_issue("REG-MISSING", "BLOCK", entry.get("id", sig), "", "",
                               "基线登记项在最新研究中已消失", "重新生成基线，确认无遗漏")

    def summary(self) -> dict:
        by_status = Counter(i.get("evaluation", {}).get("status", "UNKNOWN") for i in self.items)
        by_doc: dict[str, dict] = {}
        for item in self.items:
            d = by_doc.setdefault(item["doc"], {"total": 0, "aligned": 0, "deviation": 0})
            d["total"] += 1
            if item.get("evaluation", {}).get("status") == "ALIGNED":
                d["aligned"] += 1
            elif item.get("evaluation", {}).get("status") == "DEVIATION":
                d["deviation"] += 1
        by_cat = Counter(i.get("category_label", "证据事实") for i in self.items)
        blocking = [i for i in self.issues if i["severity"] == "BLOCK"]
        warnings = [i for i in self.issues if i["severity"] == "WARN"]
        return {
            "verdict": "BLOCK" if blocking else "PASS",
            "generated_at": now_iso(),
            "strict": self.strict,
            "total_items": len(self.items),
            "aligned": by_status.get("ALIGNED", 0),
            "deviations": by_status.get("DEVIATION", 0),
            "blocking_issues": len(blocking),
            "warning_issues": len(warnings),
            "coverage": round(by_status.get("ALIGNED", 0) / len(self.items) * 100, 1) if self.items else 0,
            "by_status": dict(by_status),
            "by_document": by_doc,
            "by_category": dict(by_cat),
            "design_sections": len(self.design_sections),
        }

    # ---------- 追溯矩阵物化 ----------
    def annex_row(self, item: dict) -> list[str]:
        ev = item.get("evaluation", {})
        status = ev.get("status", "PENDING")
        targets = ",".join("§" + r["resolved"] if r["resolved"] else "§" + r["requested"]
                           for r in ev.get("targets", []))
        summary = re.sub(r"[|\n\r]", " ", item.get("summary", ""))
        return [
            item["id"],
            item.get("category_label", ""),
            f"{item['doc']}:{item['line']}",
            targets,
            status,
            summary,
        ]

    def scan_annex_rows(self) -> dict[str, list[str]]:
        if not self.design_path.is_file():
            return {}
        text = self.design_path.read_text(encoding="utf-8")
        s, e = self.annex["start_marker"], self.annex["end_marker"]
        if s not in text or e not in text:
            return {}
        block = text.split(s, 1)[1].split(e, 1)[0]
        rows: dict[str, list[str]] = {}
        for line in block.splitlines():
            if not line.startswith("| "):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) == 6 and "::" in cells[0] and cells[0] != "项 ID":
                rows[cells[0]] = cells
        return rows

    def render_annex(self) -> str:
        s = self.annex["start_marker"]
        e = self.annex["end_marker"]
        lines = [
            s,
            f"## {self.annex['heading']}",
            "",
            "> 本区块由 `design_alignment.py sync` 自动生成并托管，禁止手工编辑。",
            "> 研究条目来源：`docs/research/*.md` 中全部 `[Cnnn]` 主张；规则见 `docs/design/alignment/routing_rules.json`。",
            f"> 生成时间：{now_iso()}；条目数：{len(self.items)}。",
            "",
            "### 20.1 覆盖汇总",
            "",
            "| 研究文档 | 条目数 | 对齐 | 偏差 | 覆盖率 |",
            "|---|---:|---:|---:|---:|",
        ]
        per_doc: dict[str, list[dict]] = defaultdict(list)
        for item in self.items:
            per_doc[item["doc"]].append(item)
        for doc, entries in sorted(per_doc.items()):
            aligned = sum(1 for i in entries if i.get("evaluation", {}).get("status") == "ALIGNED")
            dev = sum(1 for i in entries if i.get("evaluation", {}).get("status") == "DEVIATION")
            lines.append(f"| `{doc}` | {len(entries)} | {aligned} | {dev} | {aligned / len(entries):.0%} |")
        lines += ["", "### 20.2 逐项映射", "",
                  "| 项 ID | 类别 | 研究位置 | 目标章节 | 状态 | 内容摘要 |",
                  "|---|---|---|---|---|---|"]
        for item in self.items:
            lines.append("| " + " | ".join(self.annex_row(item)) + " |")
        lines += ["", "### 20.3 状态定义", "",
                  "- `ALIGNED`：目标章节存在且证据词命中；`DEVIATION`：证据不足，需补设计内容或登记基线。",
                  "- `TGT-MISSING` / `ANN-*` / `HASH-DRIFT`：结构性问题，CI 直接阻断。",
                  "- 状态由校验器写入，人工修正请改 `registry.json` 的 `targets` / `rationale` 后重新 sync。",
                  "", e]
        return "\n".join(lines) + "\n"

    def write_annex(self) -> None:
        text = self.design_path.read_text(encoding="utf-8")
        s, e = self.annex["start_marker"], self.annex["end_marker"]
        block = self.render_annex()
        if s in text and e in text:
            head, rest = text.split(s, 1)
            _, tail = rest.split(e, 1)
            text = head + block + tail.lstrip("\n")
        else:
            text = text.rstrip() + "\n\n" + block
        write_preserving_newline(self.design_path, text)

    # ---------- 差异报告 ----------
    def build_report(self) -> dict:
        summary = self.summary()
        return {
            "summary": summary,
            "issues": self.issues,
            "items": [
                {
                    "id": i["id"], "doc": i["doc"], "line": i["line"],
                    "category": i["category_label"], "summary": i["summary"],
                    "status": i.get("evaluation", {}).get("status", "UNKNOWN"),
                    "targets": i.get("evaluation", {}).get("targets", []),
                    "match_ratio": i.get("evaluation", {}).get("match_ratio", 0),
                    "matched_terms": i.get("evaluation", {}).get("matched_terms", []),
                    "missing_terms": [e["term"] for e in i.get("evidence", [])
                                      if e["term"] not in i.get("evaluation", {}).get("matched_terms", [])],
                }
                for i in self.items
            ],
        }

    def write_markdown_report(self, report: dict, path: Path) -> None:
        s = report["summary"]
        lines = [
            "# research → design 对齐校验报告", "",
            f"- 生成时间：{s['generated_at']}",
            f"- 终判：**{s['verdict']}**（{'允许' if s['verdict'] == 'PASS' else '禁止'}进入架构设计/合并/发布）",
            f"- 条目总数：{s['total_items']}，对齐：{s['aligned']}，偏差：{s['deviations']}，覆盖率：{s['coverage']}%",
            f"- 阻塞项：{s['blocking_issues']}，提示项：{s['warning_issues']}，design 章节：{s['design_sections']}",
            "", "## 按文档覆盖", "", "| 研究文档 | 条目 | 对齐 | 偏差 | 覆盖率 |", "|---|---:|---:|---:|---:|",
        ]
        for doc, stat in sorted(s["by_document"].items()):
            rate = stat["aligned"] / stat["total"] * 100 if stat["total"] else 0
            lines.append(f"| `{doc}` | {stat['total']} | {stat['aligned']} | {stat['deviation']} | {rate:.1f}% |")
        lines += ["", "## 差异明细", ""]
        blocking = [i for i in report["issues"] if i["severity"] == "BLOCK"]
        if not blocking:
            lines.append("无阻塞差异。")
        else:
            lines += ["| 规则 | 条目 | 文档 | 目标 | 说明 | 修正 |", "|---|---|---|---|---|---|"]
            for issue in blocking[:200]:
                lines.append("| " + " | ".join(
                    str(x).replace("|", "\\|") for x in (
                        issue["rule"], issue["item"], issue["doc"], issue["target"],
                        issue["message"], issue["remediation"])) + " |")
            if len(blocking) > 200:
                lines.append(f"\n> 仅展示前 200 项，完整清单见 JSON/HTML 报告（共 {len(blocking)} 项）。")
        lines += ["", "## 复跑命令", "", "```bash",
                  "python .workbuddy/skills/research/scripts/alignment/design_alignment.py run", "```", ""]
        path.write_text("\n".join(lines), encoding="utf-8", newline="\n")

    def write_html_report(self, report: dict, path: Path) -> None:
        s = report["summary"]
        esc = html.escape
        verdict_color = "#1a7f37" if s["verdict"] == "PASS" else "#b42318"
        docs = sorted(s["by_document"].items())
        bar_rows = []
        for doc, stat in docs:
            rate = stat["aligned"] / stat["total"] * 100 if stat["total"] else 0
            bar_rows.append(
                f'<div class="bar-row"><div class="bar-label" title="{esc(doc)}">{esc(doc)}</div>'
                f'<div class="bar-track"><div class="bar-fill" style="width:{rate:.1f}%"></div></div>'
                f'<div class="bar-value">{rate:.0f}% <span>({stat["aligned"]}/{stat["total"]})</span></div></div>')
        cat_rows = "".join(
            f"<tr><td>{esc(cat)}</td><td class='num'>{n}</td></tr>"
            for cat, n in sorted(s["by_category"].items(), key=lambda kv: -kv[1]))
        blocking = [i for i in report["issues"] if i["severity"] == "BLOCK"]
        warnings = [i for i in report["issues"] if i["severity"] == "WARN"]
        issue_rows = "".join(
            f"<tr><td><span class='rule'>{esc(i['rule'])}</span></td><td class='mono'>{esc(i['item'])}</td>"
            f"<td>{esc(i['doc'])}</td><td class='mono'>{esc(i['target'])}</td>"
            f"<td>{esc(i['message'])}</td><td>{esc(i['remediation'])}</td></tr>"
            for i in blocking[:300]) or "<tr><td colspan='6'>无阻塞差异</td></tr>"
        matrix_rows = "".join(
            f"<tr class='{esc(i['status'].lower())}'><td class='mono'>{esc(i['id'])}</td>"
            f"<td>{esc(i['category'])}</td><td class='mono'>{esc(i['doc'])}:{i['line']}</td>"
            f"<td class='mono'>{esc(', '.join('§' + (t.get('resolved') or t.get('requested','')) for t in i['targets']))}</td>"
            f"<td><span class='badge {esc(i['status'].lower())}'>{esc(i['status'])}</span></td>"
            f"<td>{esc(i['summary'])}</td>"
            f"<td class='mono terms'>+{esc(', '.join(i['matched_terms'][:4]))} / -{esc(', '.join(i['missing_terms'][:4]))}</td></tr>"
            for i in report["items"])
        html_text = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>research → design 对齐差异报告</title>
<style>
:root{{--bg:#f6f8fa;--card:#fff;--text:#1f2328;--muted:#57606a;--border:#d0d7de;--accent:#0969da;--green:#1a7f37;--red:#b42318;--amber:#9a6700}}
*{{box-sizing:border-box}}body{{margin:0;padding:28px;background:var(--bg);color:var(--text);font:14px/1.55 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif}}
main{{max-width:1400px;margin:auto}}h1{{font-size:24px;margin:0 0 6px}}h2{{font-size:17px;margin:28px 0 12px;border-bottom:1px solid var(--border);padding-bottom:8px}}
.sub{{color:var(--muted);margin-bottom:20px}}cards{{display:grid}} .cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}}
.card{{background:var(--card);border:1px solid var(--border);border-radius:8px;padding:14px 16px}} .card h3{{margin:0;font-size:12px;color:var(--muted);font-weight:600;text-transform:uppercase}}
.card .value{{font-size:26px;font-weight:700;margin-top:6px}} .verdict{{color:{verdict_color}}}
.panel{{background:var(--card);border:1px solid var(--border);border-radius:8px;padding:16px;margin-top:8px}}
.bar-row{{display:grid;grid-template-columns:340px 1fr 140px;gap:12px;align-items:center;margin:8px 0}}
.bar-label{{font:12px ui-monospace,Consolas,monospace;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
.bar-track{{background:#eaeef2;border-radius:6px;height:12px;overflow:hidden}} .bar-fill{{height:100%;background:var(--accent)}}
.bar-value{{font-variant-numeric:tabular-nums;font-weight:600}} .bar-value span{{color:var(--muted);font-weight:400}}
table{{border-collapse:collapse;width:100%;font-size:12px}}th,td{{border:1px solid var(--border);padding:6px 8px;text-align:left;vertical-align:top}}
th{{background:#f0f3f6;position:sticky;top:0}}td.num{{text-align:right;font-variant-numeric:tabular-nums}}
.mono{{font:11px ui-monospace,Consolas,monospace;word-break:break-all}}.rule{{color:var(--red);font-weight:600}}
.badge{{padding:1px 6px;border-radius:10px;font-size:11px;background:#eaeef2}}.badge.aligned{{background:#dafbe1;color:var(--green)}}
.badge.deviation{{background:#ffebe9;color:var(--red)}}.badge.tgt-missing{{background:#fff1e5;color:var(--amber)}}
.terms{{color:var(--muted);max-width:260px}}tr.deviation td{{background:#fffaf9}}details{{margin-top:12px}}summary{{cursor:pointer;color:var(--accent)}}
.scroll{{max-height:620px;overflow:auto;border:1px solid var(--border);border-radius:6px}}
.note{{color:var(--muted);font-size:12px}}
</style></head><body><main>
<h1>research → design 对齐差异报告</h1>
<div class="sub">生成时间 {esc(s['generated_at'])} · design: {esc(self.design_rel)} · 严格模式: {s['strict']}</div>
<div class="cards">
<div class="card"><h3>终判</h3><div class="value verdict">{esc(s['verdict'])}</div></div>
<div class="card"><h3>条目总数</h3><div class="value">{s['total_items']}</div></div>
<div class="card"><h3>语义对齐</h3><div class="value" style="color:var(--green)">{s['aligned']}</div></div>
<div class="card"><h3>偏差</h3><div class="value" style="color:var(--red)">{s['deviations']}</div></div>
<div class="card"><h3>覆盖率</h3><div class="value">{s['coverage']}%</div></div>
<div class="card"><h3>阻塞 / 提示</h3><div class="value">{s['blocking_issues']} / {s['warning_issues']}</div></div>
</div>
<h2>按研究文档覆盖</h2><div class="panel">{''.join(bar_rows)}</div>
<h2>按内容类别</h2><div class="panel"><table><thead><tr><th>类别</th><th>条目数</th></tr></thead><tbody>{cat_rows}</tbody></table></div>
<h2>阻塞差异（{len(blocking)}）</h2><div class="scroll"><table><thead><tr><th>规则</th><th>条目</th><th>文档</th><th>目标章节</th><th>说明</th><th>修正</th></tr></thead><tbody>{issue_rows}</tbody></table></div>
<h2>提示项（{len(warnings)}）</h2><div class="panel note">提示项不阻断流水线，但需在评审中确认。明细见 JSON 报告。</div>
<h2>逐项映射矩阵（{s['total_items']}）</h2>
<details><summary>展开完整矩阵</summary><div class="scroll"><table><thead><tr><th>项 ID</th><th>类别</th><th>研究位置</th><th>目标</th><th>状态</th><th>内容摘要</th><th>证据词命中/缺失</th></tr></thead><tbody>{matrix_rows}</tbody></table></div></details>
<p class="note">报告由 <code>design_alignment.py</code> 生成；基线策略见 <code>docs/design/alignment/policy.json</code>。</p>
</main></body></html>"""
        path.write_text(html_text, encoding="utf-8", newline="\n")

    def write_debt_report(self, report: dict, path: Path) -> None:
        """按目标章节聚合同步缺口，给出可执行的偿还顺序。"""
        grouped: dict[str, list[dict]] = defaultdict(list)
        for item in report["items"]:
            if item["status"] == "ALIGNED":
                continue
            target = ",".join("§" + (t.get("resolved") or t.get("requested", ""))
                              for t in item["targets"]) or "未解析"
            grouped[target].append(item)
        lines = [
            "# research → design 对齐债清单", "",
            f"- 生成时间：{report['summary']['generated_at']}",
            f"- 未对齐条目：{sum(len(v) for v in grouped.values())}，涉及目标章节：{len(grouped)}",
            "- 本清单由 `design_alignment.py` 按目标章节聚合；偿还一条后重新 `sync`，该条目自动退出基线。",
            "", "## 按目标章节分布", "",
            "| 目标章节 | 未对齐条目 | 主要来源 |", "|---|---:|---|",
        ]
        for target, entries in sorted(grouped.items(), key=lambda kv: -len(kv[1])):
            docs = Counter(e["doc"] for e in entries).most_common(2)
            doc_text = "、".join(f"{d}({n})" for d, n in docs)
            lines.append(f"| {target} | {len(entries)} | {doc_text} |")
        lines += ["", "## 逐章节明细", ""]
        for target, entries in sorted(grouped.items(), key=lambda kv: -len(kv[1])):
            lines += [f"### {target}（{len(entries)} 条）", ""]
            for item in entries:
                lines.append(f"- `{item['id']}`（{item['category']}，匹配度 {item['match_ratio']:.0%}）"
                             f" {item['summary']}")
            lines.append("")
        path.write_text("\n".join(lines), encoding="utf-8", newline="\n")

    def write_ci_comment(self, report: dict, path: Path) -> None:
        s = report["summary"]
        lines = [f"## research → design 对齐门：{s['verdict']}", "",
                 f"- 条目 {s['total_items']}｜对齐 {s['aligned']}｜偏差 {s['deviations']}｜覆盖率 {s['coverage']}%",
                 f"- 阻塞 {s['blocking_issues']}｜提示 {s['warning_issues']}"]
        for issue in [i for i in report["issues"] if i["severity"] == "BLOCK"][:20]:
            lines.append(f"- `{issue['rule']}` {issue['item']} — {issue['message']}")
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

    # ---------- 基线 ----------
    def create_baseline(self) -> None:
        entries: list[dict] = []
        deviations = 0
        for item in self.items:
            ev = item.get("evaluation", {})
            status = ev.get("status", "UNKNOWN")
            entry = {
                "id": item["id"],
                "signature": ev["signature"],
                "status": status,
                "targets": [r.get("resolved") or r.get("requested", "") for r in ev.get("targets", [])],
                "created_at": now_iso(),
            }
            if status == "ALIGNED":
                entry["note"] = "基线记录：当前已对齐，后续退化将被阻断"
            else:
                deviations += 1
                entry.update({
                    "reason_code": "DESIGN_INCREMENT_PENDING" if item.get("confidence") != "explicit"
                                   else "SOURCE_NOT_ELABORATED",
                    "note": "初始化基线：存量研究事实尚未在目标章节展开，纳入对齐债跟踪",
                    "remediation": "在目标章节补充该主张或直接相关设计约束后重新 sync",
                    "owner": "architecture",
                })
            entries.append(entry)
        data = {
            "version": "1.1.0",
            "created_at": now_iso(),
            "note": "全量条目基线：记录对齐状态，新增偏差与已对齐条目退化均阻断；修复后条目状态改善。",
            "deviation_count": deviations,
            "entries": entries,
        }
        write_preserving_newline(self.root / BASELINE_FILE, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        return deviations


def main() -> int:
    parser = argparse.ArgumentParser(description="research → design 对齐同步与校验")
    parser.add_argument("command", nargs="?", default="run", choices=["sync", "verify", "run", "baseline"])
    parser.add_argument("--root", default=".", help="仓库根目录（默认当前目录）")
    parser.add_argument("--strict", action="store_true", help="忽略基线，要求全部条目语义覆盖")
    parser.add_argument("--json", dest="json_path", help="JSON 报告路径")
    parser.add_argument("--report", dest="md_path", help="Markdown 报告路径")
    parser.add_argument("--html", dest="html_path", help="HTML 可视化报告路径")
    parser.add_argument("--comment", dest="comment_path", help="CI 注释文件路径")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    aln = Alignment(root, strict=args.strict)
    if args.command in ("sync", "run"):
        aln.items = aln.extract_items()
        aln.parse_design_sections()
        for item in aln.items:
            item["evaluation"] = aln.evaluate(item)
        aln.sync_registry()
        aln.write_annex()
        print(f"[design-alignment] sync 完成：{len(aln.items)} 条研究主张，已物化到 {aln.design_rel}")
        if args.command == "sync":
            return 0
    else:
        aln.load_registry()

    if args.command in ("verify", "run"):
        aln.check()
    report = aln.build_report()

    if args.command == "baseline":
        aln.check()
        aln.create_baseline()
        created = json.loads((root / BASELINE_FILE).read_text(encoding="utf-8"))
        print(f"[design-alignment] 基线生成：{created['deviation_count']} 条存量偏差"
              f"（共登记 {len(created['entries'])} 条状态）")
        return 0

    s = report["summary"]
    print(f"[design-alignment] {s['verdict']}｜条目 {s['total_items']}｜对齐 {s['aligned']}｜"
          f"偏差 {s['deviations']}｜阻塞 {s['blocking_issues']}｜覆盖率 {s['coverage']}%")

    paths = {
        "json": args.json_path or str(REPORT_DIR / "alignment-report.json"),
        "md": args.md_path or str(REPORT_DIR / "alignment-report.md"),
        "html": args.html_path or str(REPORT_DIR / "alignment-report.html"),
        "comment": args.comment_path or str(REPORT_DIR / "ci-comment.md"),
        "debt": str(REPORT_DIR / "alignment-debt.md"),
    }
    for key in ("json", "md", "html", "comment", "debt"):
        p = root / paths[key]
        p.parent.mkdir(parents=True, exist_ok=True)
        if key == "json":
            p.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
                     newline="\n")
        elif key == "md":
            aln.write_markdown_report(report, p)
        elif key == "html":
            aln.write_html_report(report, p)
        elif key == "debt":
            aln.write_debt_report(report, p)
        else:
            aln.write_ci_comment(report, p)
    print(f"[design-alignment] 报告：{paths['html']} / {paths['md']} / {paths['json']}")
    return 1 if s["verdict"] == "BLOCK" else 0


if __name__ == "__main__":
    sys.exit(main())
