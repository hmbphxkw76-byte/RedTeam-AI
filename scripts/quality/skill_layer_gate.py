#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AR-04: skills/ 分层登记机校验（executable / capability-doc）+ Agent↔skill 迁移对账."""
from __future__ import annotations

import argparse
import importlib
import re
import sys
from pathlib import Path

README_REL = "skills/README.md"
SKIP_DIRS = {"templates"}
ROW_RE = re.compile(r"^\|\s*([A-Za-z0-9_-]+)\s*\|\s*(executable|capability-doc)\s*\|\s*([^|]*)\|")
LEDGER_REL = "docs/agents/skill-to-agent-migration.md"
LEDGER_ROW_RE = re.compile(
    r"^\|\s*\d+\s*\|\s*([a-z0-9][a-z0-9-]*)\s*\|\s*([^|]+?)\s*\|\s*[^|]+?\s*\|\s*([a-z][a-z-]*)"
)
LEDGER_STATUSES = {"migrated", "partial", "pending"}
PENDING_MARKERS = ("待扩容", "—", "无")


def parse_rows(root: Path) -> dict[str, tuple[str, str]]:
    """Return {directory: (category, executable_declaration)} from the README table."""
    path = root / README_REL
    if not path.is_file():
        return {}
    rows: dict[str, tuple[str, str]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = ROW_RE.match(line)
        if not match:
            continue
        rows[match.group(1)] = (match.group(2), match.group(3).strip())
    return rows


def _skill_dirs(root: Path) -> set[str]:
    skills_root = root / "skills"
    if not skills_root.is_dir():
        return set()
    return {
        p.name for p in skills_root.iterdir()
        if p.is_dir() and not p.name.startswith(".") and p.name not in SKIP_DIRS
    }


def check(root: Path) -> list[str]:
    """Bidirectional coverage: every skill dir registered, executable manifests resolvable."""
    violations: list[str] = []
    rows = parse_rows(root)
    dirs = _skill_dirs(root)
    for name in sorted(dirs - set(rows)):
        violations.append(f"{name}: skill directory not registered in {README_REL}")
    for name in sorted(set(rows) - dirs):
        violations.append(f"{name}: registry row has no skill directory")
    for name, (category, declaration) in sorted(rows.items()):
        manifest = (root / "skills" / name / "skill.manifest.yaml").is_file()
        if category == "executable" and not manifest:
            violations.append(f"{name}: executable row has no resolvable skill.manifest.yaml")
        if category == "capability-doc" and (manifest or declaration not in ("无", "none", "")):
            violations.append(f"{name}: capability-doc must not declare manifest/executable entry")
    violations.extend(check_agent_mapping(root))
    return violations


def parse_ledger(root: Path) -> dict[str, tuple[str, str]]:
    """Parse migration ledger §3 table -> {skill: (target_agent, status)}."""
    path = root / LEDGER_REL
    if not path.is_file():
        return {}
    rows: dict[str, tuple[str, str]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = LEDGER_ROW_RE.match(line)
        if not match:
            continue
        rows[match.group(1)] = (match.group(2).strip(), match.group(3).strip())
    return rows


def _registered_agents(root: Path) -> dict[str, str]:
    """Return {agent_id: role} from arsenal.agents registration registry."""
    root_str = str(root.resolve())
    if root_str not in sys.path:
        sys.path.insert(0, root_str)
    importlib.import_module("arsenal.agents")
    base = importlib.import_module("arsenal.agents.base")
    registry = getattr(base, "AGENT_REGISTRY", {})
    return {agent_id: str(card.role) for agent_id, card in registry.items()}


def check_agent_mapping(root: Path) -> list[str]:
    """Reconcile skills dirs <-> migration ledger §3 <-> arsenal.agents registry."""
    violations: list[str] = []
    ledger_path = root / LEDGER_REL
    if not ledger_path.is_file():
        if (root / "arsenal").is_dir():
            return [f"missing migration ledger: {LEDGER_REL}"]
        return []
    rows = parse_ledger(root)
    if not rows:
        return [f"unparseable migration ledger: {LEDGER_REL}"]
    dirs = _skill_dirs(root)
    for name in sorted(dirs - set(rows)):
        violations.append(f"{name}: skill directory missing from migration ledger")
    for name in sorted(set(rows) - dirs):
        violations.append(f"{name}: migration ledger row has no skill directory")
    agents = _registered_agents(root) if (root / "arsenal").is_dir() else {}
    for skill, (target, status) in sorted(rows.items()):
        if status not in LEDGER_STATUSES:
            violations.append(f"{skill}: unknown migration status in ledger: {status}")
            continue
        if status in ("migrated", "partial"):
            if target not in agents:
                violations.append(
                    f"{skill}: ledger status={status} requires registered agent, missing: {target}"
                )
        else:  # pending
            if target in agents:
                violations.append(
                    f"{skill}: ledger status=pending contradicts registered agent: {target}"
                )
            if not any(marker in target for marker in PENDING_MARKERS):
                violations.append(f"{skill}: pending row must use 待扩容 marker, got: {target}")
            for agent_id, role in sorted(agents.items()):
                if role == skill or agent_id == f"{skill}-agent":
                    violations.append(
                        f"{skill}: ledger status=pending contradicts registered agent: {agent_id}"
                    )
    return violations


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AR-04 skill layer registration gate")
    parser.add_argument("--root", default=".", help="repository root")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    violations = check(root)
    if violations:
        print("[skill-layer] BLOCK")
        for item in violations:
            print(f"  {item}")
        return 1
    mapped = len(parse_ledger(root))
    print(f"[skill-layer] PASS | registered={len(parse_rows(root))} | agent-mapping={mapped}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
