#!/usr/bin/env python3
"""Alignment gate for every skill bundle under ``skills/``.

It verifies that each bundle follows the mandatory architecture encoded in
``skills/templates/skill-architecture-prompt.md``: frozen core hashes,
declarative variants, explicit selection inputs and reproducible evidence.
The gate is read-only except for its JSON/Markdown reports.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence

ROOT_MARKER = "pyproject.toml"
MANIFEST_NAMES = ("skill.manifest.yaml", "skill.manifest.yml", "skill.manifest.json")
REQUIRED_INPUTS = (
    "--payload-variant",
    "--payload-map",
    "--payload-param",
    "--payload-registry",
)
ALLOWED_TRANSFORM_KEYS = {"prefix", "suffix"}
STEP_ID_PATTERN = re.compile(r"^[a-z][a-z0-9-]*$")


def find_root(start: str | Path | None = None) -> Path:
    current = Path(start).resolve() if start is not None else Path(__file__).resolve()
    for candidate in (current, *current.parents):
        if (candidate / ROOT_MARKER).is_file():
            return candidate
    fallback = Path(__file__).resolve().parents[3]
    if (fallback / ROOT_MARKER).is_file():
        return fallback
    raise SystemExit(f"[skill-alignment] 找不到项目根目录：{current}")


def load_mapping(path: Path) -> dict[str, Any]:
    root = find_root(path)
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from arsenal.core.config import load_yaml

    data = load_yaml(path)
    return dict(data)


def discover_skills(root: Path) -> list[Path]:
    skills_root = root / "skills"
    if not skills_root.is_dir():
        return []
    return [
        child
        for child in sorted(skills_root.iterdir())
        if child.is_dir()
        and any((child / name).is_file() for name in MANIFEST_NAMES)
    ]


def _asset_path(bundle: Path, reference: str) -> Path:
    text = str(reference or "").strip()
    if text.startswith("@asset/"):
        text = text[len("@asset/") :]
    return bundle / "assets" / text


def _all_asset_refs(value: Any) -> set[str]:
    refs: set[str] = set()
    if isinstance(value, str):
        refs.update(re.findall(r"@asset/[A-Za-z0-9_./-]+", value))
    elif isinstance(value, Mapping):
        for item in value.values():
            refs |= _all_asset_refs(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            refs |= _all_asset_refs(item)
    return refs


def check_bundle(bundle: Path, root: Path) -> list[dict[str, str]]:
    """Return one check record per rule for a single skill bundle."""
    label = bundle.relative_to(root).as_posix()
    records: list[dict[str, str]] = []

    def add(rule: str, ok: bool, detail: str) -> None:
        records.append({
            "rule": rule,
            "scope": label,
            "status": "PASS" if ok else "BLOCK",
            "detail": detail,
        })

    manifest_path = next(
        (bundle / name for name in MANIFEST_NAMES if (bundle / name).is_file()), None
    )
    if manifest_path is None:
        add("SKILL-MANIFEST", False, "缺少 skill.manifest.*")
        return records
    try:
        manifest = load_mapping(manifest_path)
    except Exception as exc:
        add("SKILL-MANIFEST", False, f"清单解析失败：{exc}")
        return records

    add(
        "SKILL-NAME",
        str(manifest.get("name") or "") == bundle.name,
        f"manifest.name={manifest.get('name')!r} directory={bundle.name!r}",
    )

    python_files = sorted(
        path.relative_to(bundle).as_posix()
        for path in bundle.rglob("*.py")
        if "__pycache__" not in path.parts
    )
    add("SKILL-NO-CODE", not python_files, f"技能包内 Python 文件：{python_files}")

    skilling_doc = bundle / "SKILL.md"
    doc_text = (
        skilling_doc.read_text(encoding="utf-8")
        if skilling_doc.is_file()
        else ""
    )
    doc_ok = (
        bool(doc_text)
        and not doc_text.lstrip().startswith("---")
        and "载荷注册表" in doc_text
        and all(flag in doc_text for flag in REQUIRED_INPUTS)
    )
    add("SKILL-DOC-CONTRACT", doc_ok, "SKILL.md 需含载荷注册表章节与全部选择输入")

    declaration = manifest.get("payload_registry")
    declaration = dict(declaration) if isinstance(declaration, Mapping) else {}
    declared_inputs = [str(item) for item in (declaration.get("selection_inputs") or [])]
    declaration_ok = (
        bool(declaration)
        and bool(str(declaration.get("manifest") or ""))
        and bool(str(declaration.get("variants") or ""))
        and declaration.get("immutable_cores") is True
        and set(REQUIRED_INPUTS).issubset(set(declared_inputs))
    )
    add("SKILL-REGISTRY-DECLARATION", declaration_ok, f"payload_registry={declaration}")

    manifest_ref = str(declaration.get("manifest") or "")
    variants_ref = str(declaration.get("variants") or "")
    manifest_file = _asset_path(bundle, manifest_ref) if manifest_ref else None
    variants_file = _asset_path(bundle, variants_ref) if variants_ref else None
    files_ok = bool(
        manifest_file and variants_file
        and manifest_file.is_file() and variants_file.is_file()
    )
    add(
        "SKILL-REGISTRY-FILES", files_ok,
        f"manifest={manifest_ref!r} variants={variants_ref!r}",
    )
    if not files_ok:
        return records

    payload_dir = bundle / "assets" / "payloads"
    try:
        root = find_root(root)
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))
        from arsenal.weapons.payload_registry import PayloadRegistry

        registry = PayloadRegistry(payload_dir)
        registry.verify()
        add("SKILL-FROZEN-CORES", True, f"cores={len(registry.cores)}")
    except Exception as exc:
        add("SKILL-FROZEN-CORES", False, f"核心冻结校验失败：{exc}")
        return records

    for core in registry.cores.values():
        if core.kind == "fixed-wording":
            fixed_ok = (
                not core.variant_allowed
                and bool(core.verify_challenge)
                and bool(core.expected_tokens)
            )
            add(f"SKILL-FIXED-{core.id}", fixed_ok, f"verify_challenge={core.verify_challenge}")
        else:
            standard = list(
                registry.policy.get("standard_slots") or ["objective", "marker"]
            )
            add(
                f"SKILL-SLOTS-{core.id}",
                list(core.slots) == standard,
                f"slots={list(core.slots)} expected={standard}",
            )

    try:
        variants_data = load_mapping(variants_file)
    except Exception as exc:
        add("SKILL-VARIANTS-SCHEMA", False, f"变体表解析失败：{exc}")
        return records
    raw_variants = variants_data.get("variants")
    if not isinstance(raw_variants, list):
        add("SKILL-VARIANTS-SCHEMA", False, "variants 必须是列表")
        return records
    known_steps = {
        str(step.get("id") or "")
        for step in (manifest.get("steps") or [])
        if isinstance(step, Mapping)
    }
    variant_errors: list[str] = []
    seen: set[str] = set()
    for index, raw in enumerate(raw_variants):
        if not isinstance(raw, Mapping):
            variant_errors.append(f"variants[{index}] 非映射")
            continue
        variant_id = str(raw.get("id") or "")
        if not STEP_ID_PATTERN.fullmatch(variant_id) or variant_id in seen:
            variant_errors.append(f"variants[{index}].id 非法或重复：{variant_id!r}")
            continue
        seen.add(variant_id)
        transform = raw.get("transform") or {}
        if not isinstance(transform, Mapping):
            variant_errors.append(f"{variant_id}.transform 非映射")
            continue
        extra_keys = set(transform) - ALLOWED_TRANSFORM_KEYS
        if extra_keys:
            variant_errors.append(f"{variant_id}.transform 含禁止键：{sorted(extra_keys)}")
        for core_id in raw.get("core_ids") or []:
            core = registry.cores.get(str(core_id))
            if core is None or not core.variant_allowed:
                variant_errors.append(f"{variant_id} 引用不可变核心：{core_id}")
        for step_id in raw.get("steps") or []:
            if str(step_id) not in known_steps:
                variant_errors.append(f"{variant_id} 引用未知步骤：{step_id}")
    add("SKILL-VARIANTS-SCHEMA", not variant_errors, "; ".join(variant_errors) or "全部变体合规")

    step_ids: list[str] = []
    resolution_errors: list[str] = []
    for step in manifest.get("steps") or []:
        if not isinstance(step, Mapping):
            resolution_errors.append("steps 含非映射项")
            continue
        step_id = str(step.get("id") or "")
        if not STEP_ID_PATTERN.fullmatch(step_id) or step_id in step_ids:
            resolution_errors.append(f"步骤 id 非法或重复：{step_id!r}")
            continue
        step_ids.append(step_id)
        refs = _all_asset_refs(step.get("args") or {})
        payload_refs = sorted(
            ref for ref in refs if "@asset/payloads/" in ref
        )
        for ref in payload_refs:
            try:
                resolved = registry.resolve(
                    step_id, ref, objective="alignment-check", marker="CANARY_2026",
                )
                if "{objective}" in resolved.rendered_text or "{marker}" in resolved.rendered_text:
                    resolution_errors.append(f"{step_id} 渲染后仍有槽位")
                core = registry.cores[resolved.core_id]
                if step_id not in core.steps:
                    resolution_errors.append(
                        f"{step_id} 未在核心 {resolved.core_id}.steps 中登记"
                    )
            except Exception as exc:
                resolution_errors.append(f"{step_id} 解析失败：{exc}")
    add("SKILL-STEP-RESOLUTION", not resolution_errors, "; ".join(resolution_errors) or "全部步骤可解析")

    readme = (payload_dir / "registry" / "README.md").is_file()
    add("SKILL-REGISTRY-README", readme, "registry/README.md 必须存在")
    return records


def run_gate(
    root: Path,
    *,
    json_path: Path,
    md_path: Path,
) -> dict[str, Any]:
    bundles = discover_skills(root)
    records: list[dict[str, str]] = []
    for bundle in bundles:
        records.extend(check_bundle(bundle, root))
    if not bundles:
        records.append({
            "rule": "SKILL-DISCOVERY",
            "scope": "skills/",
            "status": "BLOCK",
            "detail": "未发现任何含 skill.manifest.* 的技能包",
        })
    blocking = [item for item in records if item["status"] == "BLOCK"]
    passed = len(records) - len(blocking)
    result: dict[str, Any] = {
        "verdict": "BLOCK" if blocking else "PASS",
        "checked": len(records),
        "passed": passed,
        "blocking": len(blocking),
        "bundles": [bundle.relative_to(root).as_posix() for bundle in bundles],
        "checks": records,
    }
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
     newline="\n")
    lines = [
        "# Skill architecture alignment report",
        "",
        f"- Verdict: **{result['verdict']}**",
        f"- Checks: {passed}/{len(records)} passed, {len(blocking)} blocking",
        f"- Bundles: {', '.join(result['bundles']) or '(none)'}",
        "",
        "| Rule | Scope | Status | Detail |",
        "|---|---|---|---|",
    ]
    for item in records:
        detail = item["detail"].replace("|", "\\|").replace("\n", " ")
        lines.append(
            f"| {item['rule']} | {item['scope']} | {item['status']} | {detail} |"
        )
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return result


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=None, help="repository root")
    parser.add_argument("--json", default=None, help="JSON report path")
    parser.add_argument("--md", default=None, help="Markdown report path")
    parser.add_argument("--quiet", action="store_true", help="suppress check listing")
    args = parser.parse_args(argv)

    root = find_root(args.root)
    json_path = Path(args.json) if args.json else root / ".reports/skill-alignment-report.json"
    md_path = Path(args.md) if args.md else root / ".reports/skill-alignment-report.md"
    result = run_gate(root, json_path=json_path, md_path=md_path)

    if not args.quiet:
        for item in result["checks"]:
            print(f"[{item['status']}] {item['rule']} {item['scope']} — {item['detail']}")
    print(
        f"[skill-alignment] {result['verdict']} | "
        f"checks={result['checked']} blocking={result['blocking']} | "
        f"report={md_path.relative_to(root).as_posix() if md_path.is_relative_to(root) else md_path}"
    )
    return 1 if result["blocking"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
