# -*- coding: utf-8 -*-
"""scenario 唯一归集守卫（Plan B 配套，P-06 整改落地）。

四条规则（失败即 BLOCK，exit 1；全部通过 exit 0）：
  R1 scenarios/** 下禁止 *osai* / *oasi* 文件名（osai 官方资料不直接入scenario目录）。
  R2 scenarios.registry.SCENARIOS 每个 dispatch 目标模块必须存在于 scenarios/objectives/。
  R3 scenarios/index.md 必须登记全部scenario内容落点（scenarios/、tests/scenarios/、
     assets/datasets/agent-payloads/、skills/rag-indirect-injection/）。
  R4 scenarios/evidence/ 下明文文件必须使用 .local.{md,txt,json} 后缀，且 .gitignore
     含对应排除模式（与 gitignore_guard 同源，防误入库）。

只读判定，不写文件；标准库实现。供 commit-gate L6 SCENARIOS-PATH-GUARD 调用。
"""
from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

SCENARIO_SUBDIRS = (
    "scenarios/",
    "tests/scenarios/",
    "assets/datasets/agent-payloads/",
    "skills/rag-indirect-injection/",
)
OSAI_RE = re.compile(r"osai|oasi", re.IGNORECASE)
LOCAL_OK_RE = re.compile(r"\.local\.(md|txt|json)$", re.IGNORECASE)
GITIGNORE_PATTERNS = (
    "scenarios/evidence/*.local.md",
    "scenarios/evidence/*.local.txt",
    "scenarios/evidence/*.local.json",
)


def _registry_dispatch(root: Path) -> dict[str, str]:
    """从 scenarios/registry.py 读取 SCENARIOS 的 dispatch 字段（AST 提取，零导入副作用）。"""
    registry = root / "scenarios" / "registry.py"
    if not registry.is_file():
        return {}
    tree = ast.parse(registry.read_text(encoding="utf-8"))
    dispatch: dict[str, str] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        keywords = {kw.arg: kw.value for kw in node.keywords if kw.arg}
        sid = keywords.get("scenario_id")
        dsp = keywords.get("dispatch")
        if isinstance(sid, ast.Constant) and isinstance(dsp, ast.Constant):
            dispatch[str(sid.value)] = str(dsp.value)
    return dispatch


def rule1_no_osai(root: Path, problems: list[str]) -> None:
    scenarios_root = root / "scenarios"
    if not scenarios_root.is_dir():
        return
    for path in scenarios_root.rglob("*"):
        if path.is_file() and OSAI_RE.search(path.name):
            problems.append(f"R1 scenarios/ 内存在 osai/oasi 命名文件：{path.relative_to(root)}")


def rule2_dispatch_targets(root: Path, problems: list[str]) -> None:
    dispatch = _registry_dispatch(root)
    for scenario_id, module_path in sorted(dispatch.items()):
        if not module_path:
            problems.append(f"R2 场景 {scenario_id} 的 dispatch 为空（fail-closed 要求全量登记）")
            continue
        rel = module_path.replace(".", "/") + ".py"
        if not (root / rel).is_file():
            problems.append(f"R2 场景 {scenario_id} 的 dispatch 目标缺失：{rel}")


def rule3_index_registration(root: Path, problems: list[str]) -> None:
    index = root / "scenarios" / "index.md"
    if not index.is_file():
        problems.append("R3 缺少 scenarios/index.md（scenario内容索引）")
        return
    text = index.read_text(encoding="utf-8", errors="replace")
    for subdir in SCENARIO_SUBDIRS:
        if subdir not in text:
            problems.append(f"R3 scenarios/index.md 未登记scenario内容落点：{subdir}")


def rule4_local_evidence(root: Path, problems: list[str]) -> None:
    evidence = root / "scenarios" / "evidence"
    if evidence.is_dir():
        for path in evidence.rglob("*"):
            if (
                path.is_file()
                and "__pycache__" not in path.parts
                and path.suffix not in (".py", ".pyc")
                and path.name not in (".gitkeep", "README.md")
                and not LOCAL_OK_RE.search(path.name)
            ):
                problems.append(f"R4 scenarios/evidence/ 明文文件未用 .local.* 后缀：{path.relative_to(root)}")
    gitignore = root / ".gitignore"
    if not gitignore.is_file():
        problems.append("R4 .gitignore 缺少：仓库根目录无 .gitignore，scenario明文排除模式无法核验")
        return
    text = gitignore.read_text(encoding="utf-8", errors="replace")
    for pattern in GITIGNORE_PATTERNS:
        if pattern not in text:
            problems.append(f"R4 .gitignore 缺少scenario明文排除模式：{pattern}")


def run(root: Path) -> tuple[bool, list[str]]:
    problems: list[str] = []
    rule1_no_osai(root, problems)
    rule2_dispatch_targets(root, problems)
    rule3_index_registration(root, problems)
    rule4_local_evidence(root, problems)
    return (not problems), problems


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    root = Path(args[args.index("--root") + 1]) if "--root" in args else Path.cwd()
    ok, problems = run(root)
    for item in problems:
        print(f"[scenarios-path-guard][FAIL] {item}")
    print(
        f"[scenarios-path-guard] {'PASS' if ok else 'BLOCK'}｜规则 4 条｜问题 {len(problems)} 项"
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
