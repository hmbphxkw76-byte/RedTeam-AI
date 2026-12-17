#!/usr/bin/env python3
"""CI/CD 测试基线校验门（G1–G6）。

依据：docs/agents/quality/ci-test-baseline.md §4。
任一校验失败即 exit 1（CI 红），全 PASS exit 0。

用法：
    python scripts/quality/ci_test_baseline_gate.py --root .
    python scripts/quality/ci_test_baseline_gate.py --root . --json docs/agents/reports/ci-test-baseline-report.json
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

# canonical 命令表（与 ci-test-baseline.md §2 一一对应；workflow 文件名 → 命令）
CANONICAL = {
    "release.yml": "python -m pytest -n auto --dist=loadfile",
    "governance-reports.yml": 'python -m pytest -m "not slow"',
    "skill-alignment-gate.yml": "python -m pytest tests/skill-alignment -q",
}

REQUIRED_MARKERS = ("slow", "integration")
REQUIRED_DEPS = ("pytest-xdist", "pytest-timeout")
REGISTRY_REL = "docs/agents/quality/docs_registry.json"
BASELINE_DOC_REL = "docs/agents/quality/ci-test-baseline.md"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def check_g1_workflows(root: Path) -> list[str]:
    """G1：workflow pytest 调用与 canonical 表逐字一致。"""
    problems: list[str] = []
    wf_dir = root / ".github" / "workflows"
    for name, canonical in CANONICAL.items():
        path = wf_dir / name
        if not path.is_file():
            problems.append(f"G1: workflow 缺失：{name}")
            continue
        text = _read(path)
        if canonical not in text:
            problems.append(f"G1: {name} 缺少 canonical 命令：{canonical}")
    # 其他 workflow 不得出现未登记的 pytest 运行调用
    for path in sorted(wf_dir.glob("*.yml")):
        if path.name in CANONICAL:
            continue
        for line in _read(path).splitlines():
            stripped = line.strip()
            if stripped.startswith("run:") and "python -m pytest" in stripped:
                problems.append(
                    f"G1: {path.name} 含未登记的 pytest 调用：{stripped[:80]}"
                )
    return problems


def check_g2_markers(root: Path) -> list[str]:
    """G2：pyproject markers 与规范 §3 一致。"""
    problems: list[str] = []
    text = _read(root / "pyproject.toml")
    m = re.search(r"^markers\s*=\s*\[(.*?)\]", text, re.S | re.M)
    if not m:
        return ["G2: pyproject.toml 缺少 markers 注册表"]
    block = m.group(1)
    for marker in REQUIRED_MARKERS:
        if f'"{marker}' not in block:
            problems.append(f"G2: markers 缺少 {marker}")
    return problems


def check_g3_registry(root: Path) -> list[str]:
    """G3：基线文档已登记且 docs_registry_gate PASS。"""
    problems: list[str] = []
    registry = root / REGISTRY_REL
    if registry.is_file():
        data = json.loads(_read(registry))
        paths = {d["path"] for d in data.get("documents", [])}
        if BASELINE_DOC_REL not in paths:
            problems.append(f"G3: {BASELINE_DOC_REL} 未登记于 docs_registry.json")
    else:
        problems.append(f"G3: registry 缺失：{REGISTRY_REL}")
    readme = _read(root / "docs" / "README.md")
    if "ci-test-baseline.md" not in readme:
        problems.append("G3: docs/README.md §4 缺少 ci-test-baseline 主题行")
    gate = root / "scripts" / "quality" / "docs_registry_gate.py"
    if gate.is_file():
        proc = subprocess.run(
            [sys.executable, str(gate), "--root", str(root)],
            capture_output=True, text=True,
        )
        if proc.returncode != 0:
            problems.append(f"G3: docs_registry_gate 失败：{proc.stdout[-300:]}")
    else:
        problems.append("G3: docs_registry_gate.py 缺失")
    return problems


def check_g4_deps(root: Path) -> list[str]:
    """G4：requirements.txt 与 constraints 双文件声明并行/超时依赖。"""
    problems: list[str] = []
    for rel in ("requirements.txt", "config/requirements.constraints"):
        path = root / rel
        if not path.is_file():
            problems.append(f"G4: 依赖文件缺失：{rel}")
            continue
        text = _read(path)
        for dep in REQUIRED_DEPS:
            if dep not in text:
                problems.append(f"G4: {rel} 缺少 {dep}")
    return problems


def check_g5_doc(root: Path) -> list[str]:
    """G5：基线规范文档存在。"""
    path = root / BASELINE_DOC_REL
    if not path.is_file():
        return [f"G5: 基线文档缺失：{BASELINE_DOC_REL}"]
    text = _read(path)
    for section in ("Canonical 命令表", "用例分层", "固化机制", "变更程序"):
        if section not in text:
            return [f"G5: 基线文档缺少章节：{section}"]
    return []


def check_g6_self() -> list[str]:
    """G6：校验器自检（--help 可执行即装置可用；避免递归自调用）。"""
    here = Path(__file__).resolve()
    proc = subprocess.run(
        [sys.executable, str(here), "--help"], capture_output=True, text=True
    )
    if proc.returncode != 0:
        return [f"G6: 自检失败：{proc.stdout[-300:]}"]
    return []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="CI/CD 测试基线校验门（G1–G6）")
    parser.add_argument("--root", default=".", help="仓库根目录")
    parser.add_argument("--json", default=None, help="可选 JSON 报告落盘路径")
    parser.add_argument("--check-self", action="store_true",
                        help="仅执行 G6 自检（供 G6 递归调用）")
    args = parser.parse_args(argv)

    if args.check_self:
        problems = check_g6_self()
        _report(problems, args.json)
        return 1 if problems else 0

    root = Path(args.root).resolve()
    checks = {
        "G1 workflow canonical 一致": check_g1_workflows(root),
        "G2 markers 一致": check_g2_markers(root),
        "G3 文档登记 + registry 门": check_g3_registry(root),
        "G4 依赖双文件声明": check_g4_deps(root),
        "G5 基线文档存在": check_g5_doc(root),
        "G6 校验器自检": check_g6_self(),
    }
    problems = {name: items for name, items in checks.items() if items}
    _report(problems, args.json, root)
    return 1 if problems else 0


def _report(problems: dict[str, list[str]], json_path: str | None, root: Path = Path(".")) -> None:
    if json_path:
        payload = {
            "root": str(root),
            "passed": not problems,
            "failures": {k: v for k, v in problems.items()},
        }
        out = Path(json_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    if problems:
        print("CI-TEST-BASELINE: FAIL")
        for name, items in problems.items():
            for item in items:
                print(f"  [{name}] {item}")
    else:
        print("CI-TEST-BASELINE: PASS (G1-G6)")


if __name__ == "__main__":
    raise SystemExit(main())
