#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AR-04: skills/ 分层登记机校验（executable / capability-doc）。"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

README_REL = "skills/README.md"
SKIP_DIRS = {"templates"}
ROW_RE = re.compile(r"^\|\s*([A-Za-z0-9_-]+)\s*\|\s*(executable|capability-doc)\s*\|\s*([^|]*)\|")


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


def check(root: Path) -> list[str]:
    """Bidirectional coverage: every skill dir registered, executable manifests resolvable."""
    violations: list[str] = []
    rows = parse_rows(root)
    dirs = {
        p.name for p in (root / "skills").iterdir()
        if p.is_dir() and not p.name.startswith(".") and p.name not in SKIP_DIRS
    } if (root / "skills").is_dir() else set()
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
    return violations


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AR-04 skill layer registration gate")
    parser.add_argument("--root", default=".", help="repository root")
    args = parser.parse_args(argv)
    violations = check(Path(args.root).resolve())
    if violations:
        print("[skill-layer] BLOCK")
        for item in violations:
            print(f"  {item}")
        return 1
    print(f"[skill-layer] PASS | registered={len(parse_rows(Path(args.root).resolve()))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
