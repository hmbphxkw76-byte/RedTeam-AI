#!/usr/bin/env python3
"""Validate the documentation SSOT registry against the filesystem.

The registry (``docs/agents/quality/docs_registry.json``) is the machine-readable
counterpart of ``docs/README.md``: it declares every documentation artifact, its
authority level, lifecycle status and the topic it is the single source of truth
for. This gate keeps the registry and the tree from drifting apart.

Checks
-----
REG-SCHEMA      registry parses and carries the required top-level fields
REG-ENTRY       every entry has a valid ``status`` / ``authority`` / ``role``
REG-MISSING     every declared path exists on disk
REG-UNREGISTERED every ``docs/**.md`` is declared, generated or exempt
REG-DUAL-SSOT   no two ``active`` entries claim the same ``source_of_truth_for``
REG-REDIRECT    a ``redirect`` stub points at an existing target document
REG-INDEX       exactly one ``role=index`` document exists and is reachable
REG-INDEX-MAP   the index topic table and the registry agree in both directions
REG-TOPIC-DRIFT an index §4 row must map to an entry declaring a non-empty
                ``source_of_truth_for`` topic (GE-02 登记最小集)
REG-HEADER      documents in the writable scope carry a status header
REG-LINK        relative markdown links resolve to existing files

Exit codes: ``0`` pass, ``1`` blocking violation, ``2`` configuration error.

Usage::

    python scripts/quality/docs_registry_gate.py --root .
    python scripts/quality/docs_registry_gate.py --root . --json docs/agents/reports/docs-registry-report.json
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
from pathlib import Path
from typing import Any

REGISTRY_REL = "docs/agents/quality/docs_registry.json"
INDEX_REL = "docs/README.md"

STATUSES = {
    "active",
    "proposal",
    "frozen",
    "generated",
    "append-only",
    "historical",
    "redirect",
}
AUTHORITIES = {"L0", "L1", "L2", "L2-P", "L3", "L4"}
REQUIRED_FIELDS = ("path", "role", "authority", "status", "owner")
REDIRECT_MARKERS = ("已并入", "REDIRECT", "Merged into")
DOC_PATH_RE = re.compile(r"docs/[A-Za-z0-9_./-]+\.md")
HEADER_MARKERS = ("**状态**", "STATUS")
HEADER_SKIP_STATUS = {"generated", "append-only", "redirect", "frozen"}
LINK_RE = re.compile(r"\]\(([^)\s]+)\)")
LINK_SKIP_PREFIXES = ("http://", "https://", "mailto:", "file://", "#", "{{", "$")
SECTION4_RE = re.compile(r"^## 4\..*?$(.*?)(?=^## )", re.MULTILINE | re.DOTALL)
PATH_TOKEN_RE = re.compile(r"[A-Za-z0-9_./…-]+\.(?:md|json)")
ROOT_CONTRACTS = {"AGENTS.md", "README.md", "GLOSSARY.md", "CONTRACT_NOTES.md",
                  # 2026-12-04 F1 重构批次：标准实施提示词模板迁根（spec_pipeline_policy 哈希门保护），
                  # §4 索引按仓库根相对路径解析。
                  "mvp-generation-prompt-template.md"}


class Violation:
    """A single gate finding."""

    def __init__(self, rule: str, detail: str) -> None:
        self.rule = rule
        self.detail = detail

    def as_dict(self) -> dict[str, str]:
        return {"rule": self.rule, "detail": self.detail}


def load_registry(root: Path) -> dict[str, Any]:
    """Load the registry, raising ``ValueError`` on unusable input."""
    path = root / REGISTRY_REL
    if not path.is_file():
        raise ValueError(f"registry missing: {REGISTRY_REL}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:  # pragma: no cover - defensive
        raise ValueError(f"registry is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("registry root must be a mapping")
    for field in ("version", "documents", "generated_globs", "exempt_globs"):
        if field not in data:
            raise ValueError(f"registry missing field: {field}")
    if not isinstance(data["documents"], list):
        raise ValueError("registry.documents must be a list")
    return data


def matches(path: str, patterns: list[str]) -> bool:
    """Return True when ``path`` matches any glob pattern."""
    normalized = path.replace("\\", "/")
    return any(fnmatch.fnmatch(normalized, pattern) for pattern in patterns)


def check_entries(root: Path, documents: list[dict[str, Any]]) -> list[Violation]:
    """Validate each entry's declared shape and on-disk presence."""
    violations: list[Violation] = []
    seen: set[str] = set()
    for entry in documents:
        if not isinstance(entry, dict):
            violations.append(Violation("REG-ENTRY", "entry is not an object"))
            continue
        rel = str(entry.get("path", ""))
        missing_fields = [f for f in REQUIRED_FIELDS if f not in entry]
        if missing_fields:
            violations.append(
                Violation("REG-ENTRY", f"{rel or '<no path>'}: missing {', '.join(missing_fields)}")
            )
            continue
        if rel in seen:
            violations.append(Violation("REG-ENTRY", f"{rel}: duplicate registry entry"))
        seen.add(rel)
        if entry["status"] not in STATUSES:
            violations.append(Violation("REG-ENTRY", f"{rel}: invalid status {entry['status']!r}"))
        if entry["authority"] not in AUTHORITIES:
            violations.append(Violation("REG-ENTRY", f"{rel}: invalid authority {entry['authority']!r}"))
        is_glob = bool(entry.get("glob"))
        target = root / rel
        exists = any(root.glob(rel)) if is_glob else (target.is_file() or target.is_dir())
        if not exists:
            violations.append(Violation("REG-MISSING", f"{rel}: declared path does not exist"))
    return violations


def check_coverage(root: Path, data: dict[str, Any]) -> list[Violation]:
    """Every markdown file under docs/ must be declared, generated or exempt."""
    declared = {str(e.get("path", "")).replace("\\", "/") for e in data["documents"]}
    globs = [str(p) for p in data["generated_globs"]] + [str(p) for p in data["exempt_globs"]]
    violations: list[Violation] = []
    for path in sorted((root / "docs").rglob("*.md")):
        rel = path.relative_to(root).as_posix()
        if rel in declared or matches(rel, globs):
            continue
        violations.append(Violation("REG-UNREGISTERED", f"{rel}: not declared in {REGISTRY_REL}"))
    return violations


def check_dual_ssot(documents: list[dict[str, Any]]) -> list[Violation]:
    """Two active documents must not claim the same canonical topic."""
    owners: dict[str, str] = {}
    violations: list[Violation] = []
    for entry in documents:
        if entry.get("status") != "active":
            continue
        topic = str(entry.get("source_of_truth_for", "")).strip()
        if not topic:
            continue
        if topic in owners:
            violations.append(
                Violation(
                    "REG-DUAL-SSOT",
                    f"topic {topic!r} claimed by both {owners[topic]} and {entry['path']}",
                )
            )
            continue
        owners[topic] = str(entry["path"])
    return violations


def check_redirects(root: Path, documents: list[dict[str, Any]]) -> list[Violation]:
    """A redirect stub must be short and point at a document that exists."""
    violations: list[Violation] = []
    for entry in documents:
        if entry.get("status") != "redirect":
            continue
        rel = str(entry["path"])
        path = root / rel
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        if not any(marker in text for marker in REDIRECT_MARKERS):
            violations.append(Violation("REG-REDIRECT", f"{rel}: no redirect marker"))
        targets = [t.rstrip(".") for t in DOC_PATH_RE.findall(text)]
        resolved = [t for t in targets if (root / t).is_file()]
        if not resolved:
            violations.append(Violation("REG-REDIRECT", f"{rel}: target document not found"))
        body_lines = [ln for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]
        if len(body_lines) > 12:
            violations.append(
                Violation("REG-REDIRECT", f"{rel}: redirect stub still carries {len(body_lines)} content lines")
            )
    return violations


def check_index(root: Path, documents: list[dict[str, Any]]) -> list[Violation]:
    """Exactly one index document must exist and be declared."""
    violations: list[Violation] = []
    indexes = [e for e in documents if e.get("role") == "index"]
    if len(indexes) != 1:
        violations.append(Violation("REG-INDEX", f"expected exactly 1 role=index entry, found {len(indexes)}"))
    if not (root / INDEX_REL).is_file():
        violations.append(Violation("REG-INDEX", f"{INDEX_REL} is missing"))
    if indexes and str(indexes[0].get("path")) != INDEX_REL:
        violations.append(Violation("REG-INDEX", f"index entry must be {INDEX_REL}"))
    return violations


def normalize_rel(path: str) -> str:
    """Return a repository-relative posix path without a leading ``./``."""
    return path.replace("\\", "/").lstrip("./")


def topic_rows(root: Path) -> list[tuple[str, str]]:
    """Return ``(topic, primary_path)`` pairs from the index topic table."""
    index = root / INDEX_REL
    if not index.is_file():
        return []
    match = SECTION4_RE.search(index.read_text(encoding="utf-8"))
    if not match:
        return []
    rows: list[tuple[str, str]] = []
    for line in match.group(1).splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3 or set(cells[0]) <= set("-: "):
            continue
        topic = cells[0].strip("`* ")
        primary = ""
        if "`" in cells[1]:
            primary = cells[1].split("`")[1].strip()
        if topic and primary:
            rows.append((topic, primary))
    return rows


def to_repo_path(primary: str) -> str:
    """Normalise an index cell such as ``design/x.md``, ``GLOSSARY.md`` or ``.workbuddy/...``."""
    cleaned = primary.strip().strip("`").split("（")[0].strip()
    if cleaned in ROOT_CONTRACTS or cleaned.startswith(("docs/", ".workbuddy/")):
        return cleaned
    return f"docs/{cleaned}"


def check_index_map(root: Path, documents: list[dict[str, Any]]) -> list[Violation]:
    """Every index row must map to a live SSOT entry, and every SSOT must be surfaced."""
    violations: list[Violation] = []
    rows = topic_rows(root)
    if not rows:
        violations.append(Violation("REG-INDEX-MAP", f"{INDEX_REL}: topic table (## 4) not found"))
        return violations
    by_path = {normalize_rel(str(e.get("path", ""))): e for e in documents}
    for topic, primary in rows:
        target = to_repo_path(primary)
        if target.startswith(".workbuddy/"):
            if not (root / target).is_file():
                violations.append(Violation("REG-INDEX-MAP", f"row {topic!r} -> {target}: path does not exist"))
            continue
        entry = by_path.get(target)
        if entry is None:
            violations.append(Violation("REG-INDEX-MAP", f"row {topic!r} -> {target}: not registered"))
            continue
        if entry.get("status") != "active":
            violations.append(
                Violation("REG-INDEX-MAP", f"row {topic!r} -> {target}: status is {entry.get('status')}")
            )
            continue
        # GE-02 登记最小集：§4 行仅承载声明了唯一主题的条目（index 角色豁免）。
        if entry.get("role") != "index" and not str(entry.get("source_of_truth_for", "")).strip():
            violations.append(
                Violation(
                    "REG-TOPIC-DRIFT",
                    f"row {topic!r} -> {target}: SSOT topic not declared in registry (登记最小集)",
                )
            )
    section = SECTION4_RE.search((root / INDEX_REL).read_text(encoding="utf-8"))
    mentioned = {normalize_rel(tok) for tok in PATH_TOKEN_RE.findall(section.group(1))} if section else set()
    basenames = {p.rsplit("/", 1)[-1] for p in mentioned}
    registry_names: dict[str, int] = {}
    for path in by_path:
        registry_names[path.rsplit("/", 1)[-1]] = registry_names.get(path.rsplit("/", 1)[-1], 0) + 1
    for rel, entry in sorted(by_path.items()):
        topic = str(entry.get("source_of_truth_for", "")).strip()
        if not topic or entry.get("status") != "active" or entry.get("index_exempt"):
            continue
        if rel in mentioned or rel.removeprefix("docs/") in mentioned:
            continue
        base = rel.rsplit("/", 1)[-1]
        if base in basenames and registry_names.get(base) == 1:
            continue
        violations.append(Violation("REG-INDEX-MAP", f"SSOT {rel} ({topic}) is not surfaced in {INDEX_REL} §4"))
    return violations


def check_headers(root: Path, data: dict[str, Any], documents: list[dict[str, Any]]) -> list[Violation]:
    """Documents in the writable scope must declare their status in the first lines."""
    scope = [str(p) for p in data.get("header_scope") or []]
    exempt = [str(p) for p in data.get("header_exempt") or []]
    if not scope:
        return []
    violations: list[Violation] = []
    for entry in documents:
        rel = normalize_rel(str(entry.get("path", "")))
        if not rel.endswith(".md") or entry.get("status") in HEADER_SKIP_STATUS:
            continue
        if not matches(rel, scope) or matches(rel, exempt):
            continue
        path = root / rel
        if not path.is_file():
            continue
        head = "\n".join(path.read_text(encoding="utf-8", errors="replace").split("\n")[:10])
        if not any(marker in head for marker in HEADER_MARKERS):
            violations.append(Violation("REG-HEADER", f"{rel}: no status header in the first 10 lines"))
    return violations


def check_links(root: Path, data: dict[str, Any], documents: list[dict[str, Any]]) -> list[Violation]:
    """Relative markdown links must resolve inside the repository."""
    exempt = [str(p) for p in data.get("link_exempt") or []]
    violations: list[Violation] = []
    for entry in documents:
        rel = normalize_rel(str(entry.get("path", "")))
        if not rel.endswith(".md") or entry.get("status") == "generated":
            continue
        if matches(rel, exempt):
            continue
        path = root / rel
        if not path.is_file():
            continue
        for target in LINK_RE.findall(path.read_text(encoding="utf-8", errors="replace")):
            if target.startswith(LINK_SKIP_PREFIXES):
                continue
            link = target.split("#")[0]
            if not link or "://" in link:
                continue
            if not (path.parent / link).resolve().exists():
                violations.append(Violation("REG-LINK", f"{rel} -> {target}: target does not exist"))
    return violations


def run(root: Path) -> tuple[list[Violation], dict[str, int]]:
    """Run every registry check and return findings plus counters."""
    data = load_registry(root)
    documents = [e for e in data["documents"] if isinstance(e, dict)]
    violations: list[Violation] = []
    violations += check_entries(root, documents)
    violations += check_coverage(root, data)
    violations += check_dual_ssot(documents)
    violations += check_redirects(root, documents)
    violations += check_index(root, documents)
    violations += check_index_map(root, documents)
    violations += check_headers(root, data, documents)
    violations += check_links(root, data, documents)
    stats = {
        "documents": len(documents),
        "active": sum(1 for e in documents if e.get("status") == "active"),
        "generated_globs": len(data["generated_globs"]),
        "violations": len(violations),
    }
    return violations, stats


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    parser = argparse.ArgumentParser(description="Documentation SSOT registry gate")
    parser.add_argument("--root", default=".", help="repository root")
    parser.add_argument("--json", default="", help="write machine-readable result to this path")
    parser.add_argument("--quiet", action="store_true", help="only print on failure")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()

    # §2.4 三份载体一致性：协议全文副本必须与 AGENTS.md §2 逐字相同。
    # 该自检已由 commit-gate CI 的 "Document registry self-check" 步骤调用，
    # 因此在此复用，确保交叉副本漂移在 required check 中被阻断。
    from protocol_sync_check import main as protocol_sync_main

    sync_rc = protocol_sync_main()
    if sync_rc != 0:
        return sync_rc

    try:
        violations, stats = run(root)
    except ValueError as exc:
        print(f"[docs-registry] CONFIG ERROR: {exc}")
        return 2
    verdict = "PASS" if not violations else "BLOCK"
    if not args.quiet or violations:
        print(
            f"[docs-registry] {verdict} | documents={stats['documents']} active={stats['active']} "
            f"violations={stats['violations']}"
        )
        for item in violations:
            print(f"  [{item.rule}] {item.detail}")
    if args.json:
        out = root / args.json
        out.parent.mkdir(parents=True, exist_ok=True)
        payload = {"verdict": verdict, "stats": stats, "violations": [v.as_dict() for v in violations]}
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return 0 if not violations else 1


if __name__ == "__main__":
    sys.exit(main())
