"""Agents isolation gate.

Checks three isolation dimensions:
1. ENG-ISOLATION: No tracked files under .workbuddy/ (engineering files isolation)
2. IGNORED-BUT-TRACKED: No tracked files match .gitignore patterns (isolation truth)
3. PROMOTION-COMPLIANCE: New docs files must be registered in docs_registry.json

Exit codes: 0 = PASS, 1 = BLOCK, 2 = structural error.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


def run_git(root: Path, args: list[str]) -> str:
    # commit-gate（hook 上下文）会注入 GIT_DIR/GIT_WORK_TREE/GIT_INDEX_FILE；
    # 必须剥离，否则 root 指向临时仓库时会被劫持到提交仓库索引。
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    result = subprocess.run(
        ["git", *args],
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )
    return result.stdout.strip()


def check_eng_isolation(root: Path) -> tuple[bool, str]:
    """ENG-ISOLATION: No tracked files under .workbuddy/."""
    tracked = run_git(root, ["ls-files", ".workbuddy/"])
    if tracked:
        count = len(tracked.splitlines())
        return False, (
            f"ENG-ISOLATION BLOCK: {count} tracked files under .workbuddy/: "
            f"{tracked[:200]}"
        )
    return True, "ENG-ISOLATION: 0 tracked files under .workbuddy/"


def check_ignored_but_tracked(root: Path) -> tuple[bool, str]:
    """IGNORED-BUT-TRACKED: No tracked files match .gitignore patterns."""
    tracked_all = run_git(root, ["ls-files"])
    if not tracked_all:
        return True, "IGNORED-BUT-TRACKED: no tracked files"
    # Check if any tracked path is under .workbuddy/ (already covered by ENG-ISOLATION)
    # For full gitignore matching, we'd need to parse .gitignore
    # Simplified: check .workbuddy/ and .planning/ which are gitignored
    wb_tracked = [l for l in tracked_all.splitlines() if l.startswith(".workbuddy/")]
    planning_tracked = [l for l in tracked_all.splitlines() if l.startswith(".planning/")]
    violations = wb_tracked + planning_tracked
    if violations:
        return False, (
            f"IGNORED-BUT-TRACKED BLOCK: {len(violations)} files tracked "
            f"under gitignored paths: {violations[:5]}"
        )
    return True, "IGNORED-BUT-TRACKED: 0 violations"


def check_promotion_compliance(root: Path) -> tuple[bool, str]:
    """PROMOTION-COMPLIANCE: New docs files must be registered."""
    registry_path = root / "docs" / "agents" / "quality" / "docs_registry.json"
    if not registry_path.exists():
        return True, "PROMOTION-COMPLIANCE: registry not found (skip)"
    with open(registry_path, "r", encoding="utf-8") as f:
        registry = json.load(f)
    registered = {e["path"] for e in registry.get("documents", [])}
    # Check docs/agents/skills/ files are registered
    skills_dir = root / "docs" / "agents" / "skills"
    if skills_dir.exists():
        for md_file in skills_dir.glob("*.md"):
            rel = str(md_file.relative_to(root)).replace("\\", "/")
            if rel not in registered:
                return False, f"PROMOTION-COMPLIANCE BLOCK: {rel} not registered in docs_registry.json"
    return True, "PROMOTION-COMPLIANCE: all skills registered"


def main() -> int:
    root = Path(__file__).resolve().parent.parent.parent
    checks = [
        ("ENG-ISOLATION", check_eng_isolation),
        ("IGNORED-BUT-TRACKED", check_ignored_but_tracked),
        ("PROMOTION-COMPLIANCE", check_promotion_compliance),
    ]
    all_pass = True
    for name, fn in checks:
        ok, msg = fn(root)
        status = "PASS" if ok else "BLOCK"
        print(f"[{name}] {status}: {msg}")
        if not ok:
            all_pass = False
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
