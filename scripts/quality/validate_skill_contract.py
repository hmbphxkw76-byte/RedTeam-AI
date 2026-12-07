#!/usr/bin/env python3
"""Standalone stdlib gate for the MVP skill contract and script manifest.

Checks the machine-readable skill manifest, its human-readable projection and
the script registry.  No report file is written by default; ``--no-report`` is
accepted for callers that want to state this explicitly.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Sequence

PHASES: tuple[str, ...] = ("enumerate", "attack", "detect", "evade", "confirm")
STEP_KEYS: tuple[str, ...] = (
    "id", "title", "phase", "path", "tool", "args", "converters",
    "success", "retries", "evidence",
)
STEP_ID_PATTERN = re.compile(r"^[a-z][a-z0-9-]*$")
SCRIPT_SUFFIXES: frozenset[str] = frozenset({".py", ".sh", ".bat", ".cmd", ".ps1"})
CITATION_PATTERN = re.compile(r"\[C\d+\]")


def strip_yaml_comment(line: str) -> str:
    """Remove a YAML comment while respecting quoted scalars."""
    in_single = False
    in_double = False
    escaped = False
    for index, char in enumerate(line):
        if escaped:
            escaped = False
            continue
        if char == "\\" and in_double:
            escaped = True
            continue
        if char == "'" and not in_double:
            in_single = not in_single
        elif char == '"' and not in_single:
            in_double = not in_double
        elif char == "#" and not in_single and not in_double:
            if index == 0 or line[index - 1].isspace():
                return line[:index]
    return line


def split_top_level(text: str, separator: str = ",") -> list[str]:
    """Split a flow collection body on top-level separators only."""
    parts: list[str] = []
    start = 0
    depth = 0
    in_single = False
    in_double = False
    for index, char in enumerate(text):
        if char == "'" and not in_double:
            in_single = not in_single
        elif char == '"' and not in_single:
            in_double = not in_double
        elif not in_single and not in_double:
            if char in "[{":
                depth += 1
            elif char in "]}":
                depth -= 1
            elif char == separator and depth == 0:
                parts.append(text[start:index])
                start = index + 1
    parts.append(text[start:])
    return parts


def split_key_value(text: str) -> tuple[str, str]:
    """Split ``key: value`` at the first top-level colon."""
    in_single = False
    in_double = False
    depth = 0
    for index, char in enumerate(text):
        if char == "'" and not in_double:
            in_single = not in_single
        elif char == '"' and not in_single:
            in_double = not in_double
        elif not in_single and not in_double:
            if char in "[{":
                depth += 1
            elif char in "]}":
                depth -= 1
            elif char == ":" and depth == 0:
                return text[:index].strip(), text[index + 1:].strip()
    raise ValueError(f"expected key: value, got {text!r}")


def parse_scalar(token: str) -> Any:
    """Parse the scalar subset used by the skill manifest."""
    text = token.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in ("'", '"'):
        inner = text[1:-1]
        if text[0] == '"':
            return inner.replace('\\"', '"').replace("\\n", "\n").replace("\\\\", "\\")
        return inner.replace("''", "'")
    lowered = text.lower()
    if lowered in ("true", "false"):
        return lowered == "true"
    if lowered in ("null", "~", "none"):
        return None
    if re.fullmatch(r"[+-]?\d+", text):
        return int(text)
    if re.fullmatch(r"[+-]?\d+\.\d+", text):
        return float(text)
    return text


def parse_node(token: str) -> Any:
    """Parse an inline scalar, flow sequence or flow mapping."""
    text = token.strip()
    if text.startswith("[") and text.endswith("]"):
        return [
            parse_node(item)
            for item in split_top_level(text[1:-1])
            if item.strip()
        ]
    if text.startswith("{") and text.endswith("}"):
        result: dict[str, Any] = {}
        for item in split_top_level(text[1:-1]):
            if not item.strip():
                continue
            key, value = split_key_value(item)
            result[str(parse_scalar(key))] = parse_node(value) if value else None
        return result
    return parse_scalar(text)


def logical_lines(text: str) -> list[tuple[int, str]]:
    """Return ``(indent, content)`` pairs for non-blank YAML lines."""
    lines: list[tuple[int, str]] = []
    for raw in text.lstrip("\ufeff").splitlines():
        line = strip_yaml_comment(raw).rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        lines.append((indent, line.strip()))
    return lines


def parse_mapping(lines: list[tuple[int, str]], index: int, indent: int) -> tuple[dict[str, Any], int]:
    """Parse a block mapping at a fixed indentation."""
    result: dict[str, Any] = {}
    while index < len(lines):
        current, content = lines[index]
        if current < indent:
            break
        if current > indent or content.startswith("- ") or content == "-":
            raise ValueError(f"unexpected mapping line: {content!r}")
        key, value = split_key_value(content)
        index += 1
        if value:
            result[str(parse_scalar(key))] = parse_node(value)
        elif index < len(lines) and lines[index][0] > indent:
            child, index = parse_block(lines, index, lines[index][0])
            result[str(parse_scalar(key))] = child
        else:
            result[str(parse_scalar(key))] = None
    return result, index


def parse_sequence(lines: list[tuple[int, str]], index: int, indent: int) -> tuple[list[Any], int]:
    """Parse a block sequence at a fixed indentation."""
    items: list[Any] = []
    while index < len(lines):
        current, content = lines[index]
        if current != indent or not (content.startswith("- ") or content == "-"):
            break
        rest = content[1:].strip()
        index += 1
        if not rest:
            if index < len(lines) and lines[index][0] > indent:
                child, index = parse_block(lines, index, lines[index][0])
                items.append(child)
            else:
                items.append(None)
            continue
        try:
            key, value = split_key_value(rest)
        except ValueError:
            items.append(parse_node(rest))
            continue
        item: dict[str, Any] = {str(parse_scalar(key)): parse_node(value) if value else None}
        if index < len(lines) and lines[index][0] > indent:
            child, index = parse_block(lines, index, lines[index][0])
            if not isinstance(child, dict):
                raise ValueError(f"sequence item body must be a mapping: {content!r}")
            item.update(child)
        items.append(item)
    return items, index


def parse_block(lines: list[tuple[int, str]], index: int, indent: int) -> tuple[Any, int]:
    """Dispatch a YAML block to the mapping or sequence parser."""
    if index >= len(lines):
        return None, index
    if lines[index][0] != indent:
        raise ValueError(f"unexpected indentation at {lines[index][1]!r}")
    content = lines[index][1]
    if content.startswith("- ") or content == "-":
        return parse_sequence(lines, index, indent)
    return parse_mapping(lines, index, indent)


def parse_yaml_subset(text: str) -> Any:
    """Parse the small YAML subset used by the MVP skill manifest."""
    lines = logical_lines(text)
    if not lines:
        return None
    value, index = parse_block(lines, 0, lines[0][0])
    if index != len(lines):
        raise ValueError(f"unparsed YAML content at {lines[index][1]!r}")
    return value


def check_manifest(manifest: Path) -> tuple[list[str], dict[str, Any]]:
    """Validate manifest structure and return violations plus parsed data."""
    violations: list[str] = []
    data: dict[str, Any] = {}
    if not manifest.is_file():
        return [f"manifest missing: {manifest.relative_to(manifest.parents[2])}"], data
    try:
        parsed = parse_yaml_subset(manifest.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        return [f"manifest unreadable: {exc}"], data
    if not isinstance(parsed, dict):
        return ["manifest root must be a mapping"], data
    data = parsed

    phases = data.get("phases")
    if not isinstance(phases, (list, tuple)):
        violations.append("phases must be a list")
    else:
        unknown = [str(phase) for phase in phases if str(phase) not in PHASES]
        if unknown:
            violations.append(f"phases outside PHASES: {', '.join(unknown)}")

    steps = data.get("steps")
    if not isinstance(steps, list) or not steps:
        violations.append("steps must be a non-empty list")
        return violations, data

    seen: set[str] = set()
    for index, step in enumerate(steps):
        label = f"steps[{index}]"
        if not isinstance(step, dict):
            violations.append(f"{label} must be a mapping")
            continue
        missing = [key for key in STEP_KEYS if key not in step]
        if missing:
            violations.append(f"{label} missing keys: {', '.join(missing)}")
        step_id = str(step.get("id") or "")
        if step_id:
            label = f"steps[{index}] ({step_id})"
            if not STEP_ID_PATTERN.fullmatch(step_id):
                violations.append(f"{label} id does not match ^[a-z][a-z0-9-]*$")
            if step_id in seen:
                violations.append(f"{label} duplicate id")
            seen.add(step_id)
        if str(step.get("phase") or "") not in PHASES:
            violations.append(f"{label} phase outside PHASES")
    return violations, data


def check_bundle(bundle: Path, data: dict[str, Any]) -> tuple[list[str], dict[str, int]]:
    """Validate the human-readable projection and skill directory contents."""
    violations: list[str] = []
    details = {"py_files": 0}
    skill_md = bundle / "SKILL.md"
    if not skill_md.is_file():
        violations.append("SKILL.md missing")
    else:
        first_line = skill_md.read_text(encoding="utf-8").lstrip("\ufeff").splitlines()
        if first_line and first_line[0].strip() == "---":
            violations.append("SKILL.md has YAML frontmatter")
    name = str(data.get("name") or "")
    if not name:
        violations.append("manifest name missing")
    elif name != bundle.name:
        violations.append(f"directory name {bundle.name!r} != manifest name {name!r}")
    py_files = sorted(path.relative_to(bundle).as_posix() for path in bundle.rglob("*.py"))
    details["py_files"] = len(py_files)
    if py_files:
        violations.append(f".py files inside skill bundle: {', '.join(py_files)}")
    return violations, details


def list_scripts(root: Path) -> list[str]:
    """Return every script under scripts/ as a sorted POSIX relative path."""
    base = root / "scripts"
    if not base.is_dir():
        return []
    found: list[str] = []
    for path in base.rglob("*"):
        if not path.is_file() or "__pycache__" in path.parts:
            continue
        if path.suffix.lower() not in SCRIPT_SUFFIXES:
            continue
        found.append(path.relative_to(root).as_posix())
    return sorted(found)


def registered_scripts(root: Path) -> tuple[set[str], str]:
    """Read registered script paths from the tools manifest."""
    path = root / "scripts" / "tools_manifest.json"
    if not path.is_file():
        return set(), "tools_manifest.json missing"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return set(), f"tools_manifest.json invalid: {exc}"
    entries = data.get("scripts") if isinstance(data, dict) else None
    if not isinstance(entries, list):
        return set(), "tools_manifest.json.scripts must be a list"
    result: set[str] = set()
    for entry in entries:
        if isinstance(entry, str):
            result.add(entry.lstrip("./"))
        elif isinstance(entry, dict) and isinstance(entry.get("path"), str):
            result.add(str(entry["path"]).lstrip("./"))
        else:
            return set(), "tools_manifest.json.scripts has an invalid entry"
    return result, ""


def check_playbook(bundle: Path) -> list[str]:
    """Validate a SKILL.md-only playbook bundle (B2/B7 adaptation state)."""
    violations: list[str] = []
    skill_md = bundle / "SKILL.md"
    if not skill_md.is_file():
        return ["playbook SKILL.md missing"]
    text = skill_md.read_text(encoding="utf-8").lstrip("\ufeff")
    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        violations.append("SKILL.md has YAML frontmatter")
    if not CITATION_PATTERN.search(text):
        violations.append("SKILL.md missing [Cnnn] source citation markers")
    py_files = sorted(path.relative_to(bundle).as_posix() for path in bundle.rglob("*.py"))
    if py_files:
        violations.append(f".py files inside skill bundle: {', '.join(py_files)}")
    return violations


def discover_bundles(root: Path) -> tuple[list[Path], list[str]]:
    """Return skill-bundle paths registered in tools_manifest.json (SSOT)."""
    path = root / "scripts" / "tools_manifest.json"
    errors: list[str] = []
    bundles: list[Path] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [], [f"tools_manifest.json unreadable: {exc}"]
    packages = data.get("packages") if isinstance(data, dict) else None
    if not isinstance(packages, list):
        return [], ["tools_manifest.json.packages must be a list"]
    for package in packages:
        if not isinstance(package, dict):
            continue
        if str(package.get("kind")) != "skill-bundle":
            continue
        rel = str(package.get("path") or "")
        bundle = root / rel
        if bundle.is_dir():
            bundles.append(bundle)
        else:
            errors.append(f"registered bundle missing on disk: {rel}")
    return bundles, errors


def check_registration(root: Path) -> tuple[list[str], int]:
    """Compare scripts on disk with the script registry."""
    present = list_scripts(root)
    registered, error = registered_scripts(root)
    if error:
        return [error], len(present)
    missing = [item for item in present if item not in registered]
    if missing:
        return [f"unregistered scripts: {', '.join(missing)}"], len(present)
    return [], len(present)


def build_parser() -> argparse.ArgumentParser:
    """Build the command line parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="repository root (default: .)")
    parser.add_argument(
        "--check-missing",
        action="store_true",
        help="require every script under scripts/ to be registered",
    )
    parser.add_argument(
        "--no-report",
        action="store_true",
        help="do not write report files (this CLI never writes them by default)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run every contract check and print concise PASS/BLOCK lines."""
    args = build_parser().parse_args(argv)
    root = Path(args.root).resolve()

    violations: list[str] = []
    bundles, discovery_errors = discover_bundles(root)
    violations.extend(discovery_errors)
    if discovery_errors:
        print("BLOCK bundle discovery: " + "; ".join(discovery_errors))
    else:
        print(f"PASS bundle discovery: {len(bundles)} skill-bundles from tools_manifest")

    runtime_count = playbook_count = 0
    for bundle in bundles:
        label = bundle.name
        manifest = bundle / "skill.manifest.yaml"
        if manifest.is_file():
            manifest_violations, data = check_manifest(manifest)
            violations.extend(manifest_violations)
            if manifest_violations:
                print(f"BLOCK manifest[{label}]: " + "; ".join(manifest_violations))
            bundle_violations, details = check_bundle(bundle, data)
            violations.extend(bundle_violations)
            if bundle_violations:
                print(f"BLOCK skill bundle[{label}]: " + "; ".join(bundle_violations))
            else:
                print(
                    f"PASS skill bundle[{label}]: "
                    f"{len(data.get('steps') or [])} steps, keys/phases/ids checked, "
                    f"SKILL.md present, no frontmatter, no .py, name matches"
                )
            runtime_count += 1
        else:
            playbook_violations = check_playbook(bundle)
            violations.extend(playbook_violations)
            if playbook_violations:
                print(f"BLOCK playbook[{label}]: " + "; ".join(playbook_violations))
            else:
                print(
                    f"PASS playbook[{label}]: SKILL.md present, no frontmatter, "
                    "no .py, [Cnnn] markers present"
                )
            playbook_count += 1
    print(f"PASS bundles validated: {runtime_count} runtime + {playbook_count} playbook")

    if args.check_missing:
        registration_violations, count = check_registration(root)
        violations.extend(registration_violations)
        if not registration_violations:
            print(f"PASS tools_manifest: {count} scripts present, all registered")
        else:
            print("BLOCK tools_manifest: " + "; ".join(registration_violations))
    else:
        print("SKIP tools_manifest: pass --check-missing to verify script registration")

    if args.no_report:
        print("PASS no-report: no report files written")
    else:
        print("PASS reports: disabled by default (no worktree files written)")

    if violations:
        print(f"BLOCK summary: {len(violations)} violation(s)")
        return 1
    print(f"PASS summary: 0 violations (root={root})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
