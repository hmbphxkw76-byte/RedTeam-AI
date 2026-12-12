#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""治理漂移检查门（GOVERNANCE-DRIFT-CHECK / LEGACY-GOVERNANCE-DRIFT，G2 批次）。

四项检查（验证方案 dual-track-governance-verification-plan.md §6 设计）：
- D-A 三策略 JSON schema 校验 + 关键字段存在性（含冻结模板 SHA 三方一致）
- D-B 门禁三向对账：policy legacy_checks ↔ 注册文档锚点 ↔ 命令目标（零孤儿门 / 零悬空指针）
- D-C 顶层目录与扩展名触发面覆盖（杜绝新增即逃逸；与 structure gate FO 归属规则组合成闭环）
- D-D 豁免台账核验（allowed_rules / ≥8 字理由 / 不可跳过前缀双保险）

纯标准库；退出码 0=PASS，1=BLOCK。触发面 when=["**"]，每次提交运行。
覆盖组成说明：D-C 的触发面并集含 file_types 模式——新增目录放 .yml/.md 等已知
类型文件时由 structure gate 的 FO 归属规则拦截错位，本门拦截未知类型与无触发面目录。
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

REQUIRED_L6_GATES = (
    "AGENTS-CHANGE-CONTROL",
    "BOUNDARY-DIRECTIONS",
    "LEGACY-GITIGNORE-GUARD",
    "LEGACY-ASSET-MANIFEST",
    "LEGACY-GOVERNANCE-DRIFT",
)
REQUIRED_NON_SKIPPABLE = ("SEC-*", "SCOPE-*", "CM-*", "LEGACY-*")
REQUIRED_TRIGGER_PATHS = (
    "scripts/",
    "tests/",
    ".workbuddy/skills/research/scripts/",
    "arsenal/",
    "exam/",
    "config/",
    "skills/",
    ".githooks/",
)
REQUIRED_FO02_ALLOWED = ("arsenal/**", "engagements/**", "exam/**")
DIR_WHITELIST = {".git", ".planning", ".reports", ".venv", ".workbuddy", "evidence", ".idea"}
EXT_WHITELIST = {
    ".txt", ".tmpl", ".toml", ".ps1", ".html", ".gitkeep",
    ".gitignore", ".editorconfig", ".gitattributes", ".cfg", ".example", ".constraints",
    # 2026-12-12：engagements/*/recon/*.err 为侦察 stderr 取证附件（engagement
    # 证据树不可变产物），登记为已知扩展名；不进 commit-gate lint 触发面。
    ".err",
}
NESTED_PRUNE = {".git", "__pycache__", ".idea", ".pytest_cache", ".ruff_cache", ".mypy_cache", "node_modules"}
FROZEN_TEMPLATE = "mvp-generation-prompt-template.md"
FROZEN_VERBATIM = "docs/design/verbatim/mvp-generation-prompt-template.md"
SKIP_LEDGER = "docs/agents/reports/commit-gate-skip.jsonl"
ANCHOR_FILES = ("AGENTS.md", "docs/agents/agents-md-change-control.md", "docs/agents/quality/docs_registry.json")
ANCHOR_SCAN_DIR = "docs/agents/quality"


def load_json(root: Path, rel: str, findings: list[str]) -> dict[str, Any] | None:
    """读取仓库内 JSON；失败记入 findings 并返回 None。"""
    path = root / rel
    if not path.is_file():
        findings.append(f"DRIFT 缺失文件: {rel}")
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        findings.append(f"DRIFT JSON 解析失败: {rel}: {exc}")
        return None


def _find_sha256(obj: Any) -> str | None:
    """深度优先查找 expected_sha256（spec_pipeline_policy 中该键嵌于 instances 列表内）。"""
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key == "expected_sha256" and isinstance(value, str):
                return value
            found = _find_sha256(value)
            if found:
                return found
    elif isinstance(obj, list):
        for item in obj:
            found = _find_sha256(item)
            if found:
                return found
    return None


def check_da(root: Path, cg: dict[str, Any], dp: dict[str, Any], sp: dict[str, Any]) -> list[str]:
    """D-A：三策略 schema 与关键字段；冻结模板 SHA 三方一致。"""
    f: list[str] = []
    layers = {layer.get("id"): layer.get("rules", []) for layer in cg.get("layers", [])}
    if list(layers.keys()) != [f"L{i}" for i in range(7)]:
        f.append(f"D-A commit_gate_policy layers 异常: {list(layers.keys())}")
    l6_rules = layers.get("L6", [])
    for gate in REQUIRED_L6_GATES:
        if gate not in l6_rules:
            f.append(f"D-A L6 rules 缺少 {gate}")
    check_ids = {c.get("id") for c in cg.get("legacy_checks", [])}
    for gate in REQUIRED_L6_GATES:
        if gate not in check_ids:
            f.append(f"D-A legacy_checks 缺少 {gate}")
    non_skippable = set(cg.get("skip", {}).get("non_skippable_prefixes", []))
    for prefix in REQUIRED_NON_SKIPPABLE:
        if prefix not in non_skippable:
            f.append(f"D-A skip.non_skippable_prefixes 缺少 {prefix}")
    trigger_paths = set(cg.get("unit_test", {}).get("trigger_paths", []))
    for path_ in REQUIRED_TRIGGER_PATHS:
        if path_ not in trigger_paths:
            f.append(f"D-A unit_test.trigger_paths 缺少 {path_}")
    if len(cg.get("gitignore_required", [])) < 15:
        f.append("D-A gitignore_required 条目数 <15（安全与隔离清单缩水）")

    fo = {o.get("id"): o for o in dp.get("file_ownership", [])}
    expected_fo = [f"FO-{i:02d}" for i in range(1, 11)]
    if sorted(fo.keys()) != expected_fo:
        f.append(f"D-A directory_policy file_ownership 异常: {sorted(fo.keys())}")
    fo02 = set(fo.get("FO-02", {}).get("allowed", []))
    for path_ in REQUIRED_FO02_ALLOWED:
        if path_ not in fo02:
            f.append(f"D-A FO-02.allowed 缺少 {path_}")
    for fo_id, needed in (
        ("FO-03", ("engagements/**", "exam/**")),
        ("FO-05", ("assets/**", "engagements/**", "exam/**")),
        ("FO-06", ("engagements/**", "exam/**")),
        ("FO-10", ("engagements/**", "exam/**")),
    ):
        allowed = set(fo.get(fo_id, {}).get("allowed", []))
        for path_ in needed:
            if path_ not in allowed:
                f.append(f"D-A {fo_id}.allowed 缺少 {path_}")
    for item in dp.get("exemptions", []):
        if not item.get("expires"):
            f.append(f"D-A 豁免 {item.get('id')} 缺 expires")

    expected_sha = _find_sha256(sp)
    if not expected_sha:
        f.append("D-A spec_pipeline_policy 缺 expected_sha256")
    else:
        sha_root = hashlib.sha256((root / FROZEN_TEMPLATE).read_bytes()).hexdigest()
        sha_verbatim = hashlib.sha256((root / FROZEN_VERBATIM).read_bytes()).hexdigest()
        if not (expected_sha == sha_root == sha_verbatim):
            f.append(f"D-A 冻结模板 SHA 三方不一致 policy={expected_sha[:12]} "
                     f"根={sha_root[:12]} verbatim={sha_verbatim[:12]}（实体变更须重算并递增 version）")
    return f


def build_anchor_text(root: Path) -> str:
    """聚合门禁锚点文本：根契约 + change-control + quality 域全部 md + registry。"""
    parts: list[str] = []
    for rel in ANCHOR_FILES:
        path = root / rel
        if path.is_file():
            parts.append(path.read_text(encoding="utf-8", errors="replace"))
    scan = root / ANCHOR_SCAN_DIR
    if scan.is_dir():
        for path in sorted(scan.glob("*.md")):
            parts.append(path.read_text(encoding="utf-8", errors="replace"))
    return "\n".join(parts)


def check_db(root: Path, cg: dict[str, Any], anchor_text: str) -> list[str]:
    """D-B：零悬空指针（命令目标存在）+ 零孤儿门（id 逐字或家族通配锚定）。"""
    f: list[str] = []
    for check in cg.get("legacy_checks", []):
        gid = check.get("id", "?")
        for arg in check.get("command", []):
            if "/" in arg and arg.endswith((".py", ".sh", ".bat")):
                if arg.startswith(".workbuddy/"):
                    continue  # 可选环境脚本（gitignored 工具域），存在性不强制（CI 无此目录）
                if not (root / arg).is_file():
                    f.append(f"D-B 悬空指针 {gid}: 命令目标不存在 {arg}")
        for when in check.get("when", []):
            if when.endswith(".py") and not when.startswith(".workbuddy/"):
                if not (root / when).is_file():
                    f.append(f"D-B 悬空 when {gid}: {when} 不存在")
    for check in cg.get("legacy_checks", []):
        gid = check.get("id", "?")
        if gid in anchor_text:
            continue
        family = gid.split("-")[0] + "-*"
        if family in anchor_text:
            continue
        f.append(f"D-B 孤儿门 {gid}: 无文档锚点（须在 AGENTS.md/quality 文档/registry 逐字或家族通配出现）")
    return f


def _triggers(cg: dict[str, Any]) -> list[str]:
    """实质触发面并集：legacy whens（排除 "**"）+ trigger_paths + file_types 模式（排除 "*"）。

    排除 "**"/"*" 全捕模式：前者（PORTABILITY/PATHS）与后者（TEXT 系规则）对一切文件
    生效，纳入会使覆盖判定恒真而失去「新增即逃逸」的拦截意义。
    """
    triggers: list[str] = []
    for check in cg.get("legacy_checks", []):
        for when in check.get("when", []):
            if when != "**":
                triggers.append(when)
    for path_ in cg.get("unit_test", {}).get("trigger_paths", []):
        triggers.append(path_)
    for spec in cg.get("file_types", {}).values():
        for pattern in spec.get("patterns", []):
            if pattern != "*":
                triggers.append(pattern)
    return triggers


def _dir_covered(name: str, triggers: list[str]) -> bool:
    """目录被覆盖 = 存在触发面，其首段为该目录名或首段为通配（如 "*.yml"）。"""
    for trigger in triggers:
        head = trigger.split("/")[0]
        if head == name or head.startswith("*"):
            return True
    return False


def check_dc(root: Path, cg: dict[str, Any]) -> list[str]:
    """D-C：顶层目录触发面覆盖 + 全仓扩展名登记（新增即逃逸拦截）。"""
    f: list[str] = []
    triggers = _triggers(cg)
    for entry in sorted(root.iterdir()):
        if not entry.is_dir() or entry.name in DIR_WHITELIST:
            continue
        if not _dir_covered(entry.name, triggers):
            f.append(f"D-C 顶层目录 {entry.name}/ 未命中任何门禁触发面（新增目录须登记触发面或进白名单）")
    known_ext = {p[1:] for p in triggers if p.startswith("*.") and "/" not in p} | EXT_WHITELIST
    flagged = 0
    for dirpath, dirnames, filenames in os.walk(root):
        rel = Path(dirpath).relative_to(root)
        if rel.parts and rel.parts[0] in DIR_WHITELIST:
            dirnames[:] = []
            continue
        # 研究运行包的只读证据快照不构成仓库文件类型面：与 structure_gate
        # is_exempt 同语义（runs 实体按 ADR-008 不入库，仅本地取证）。
        # os.walk 给出的目录 rel 不带尾斜杠，旧的尾斜杠 token 对目录本身
        # 永不命中，导致 sources / derived / _tools 的直属文件漏豁免；
        # 改为按路径段匹配（runs/<id>/ 下任一层的这三个目录均整枝剪除）。
        parts = rel.parts
        if (len(parts) > 3 and parts[:3] == ("docs", "research", "runs")
                and any(seg in ("sources", "derived", "_tools") for seg in parts[3:])):
            dirnames[:] = []
            continue
        dirnames[:] = [d for d in dirnames if d not in NESTED_PRUNE]
        for name in filenames:
            ext = Path(name).suffix.lower()
            if ext and ext not in known_ext and flagged < 10:
                f.append(f"D-C 未知扩展名 {Path(dirpath).relative_to(root) / name}"
                         f"（须登记 commit_gate_policy.file_types 或 EXT_WHITELIST）")
                flagged += 1
    return f


def check_dd(root: Path, cg: dict[str, Any]) -> list[str]:
    """D-D：豁免台账逐行核验（JSON 有效 / rule 合法 / 理由 ≥8 字 / 不可跳过前缀）。"""
    f: list[str] = []
    ledger = root / SKIP_LEDGER
    if not ledger.is_file():
        return f  # 无跳过历史 = 通过
    allowed = set(cg.get("skip", {}).get("allowed_rules", []))
    non_skippable = list(cg.get("skip", {}).get("non_skippable_prefixes", []))
    for lineno, line in enumerate(ledger.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            f.append(f"D-D 台账第{lineno}行 JSON 无效: {exc}")
            continue
        rule = row.get("rule", "")
        reason = row.get("reason", "")
        if rule not in allowed:
            f.append(f"D-D 台账第{lineno}行 rule={rule} 不在 skip.allowed_rules")
        if len(reason) < 8:
            f.append(f"D-D 台账第{lineno}行 理由不足 8 字")
        if any(fnmatch.fnmatch(rule, prefix) for prefix in non_skippable):
            f.append(f"D-D 台账第{lineno}行 rule={rule} 命中不可跳过前缀（运行时应拒，台账层双保险）")
    return f


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="治理漂移检查门（D-A/D-B/D-C/D-D）")
    parser.add_argument("--root", default=".", help="仓库根目录")
    parser.add_argument("--quiet", action="store_true", help="仅输出 BLOCK 行与结论")
    parser.add_argument("--json", dest="json_out", default=None, help="机器可读报告输出路径")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()

    findings: list[str] = []
    cg = load_json(root, "docs/agents/quality/commit_gate_policy.json", findings)
    dp = load_json(root, "docs/agents/quality/directory_policy.json", findings)
    sp = load_json(root, "docs/agents/quality/spec_pipeline_policy.json", findings)
    if cg is not None:
        findings += check_da(root, cg, dp or {}, sp or {})
        findings += check_db(root, cg, build_anchor_text(root))
        findings += check_dc(root, cg)
        findings += check_dd(root, cg)

    if args.json_out:
        report = {"root": str(root), "blocks": findings, "result": "PASS" if not findings else "BLOCK"}
        (root / args.json_out).parent.mkdir(parents=True, exist_ok=True)
        (root / args.json_out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if not args.quiet:
        for line in findings:
            print(line)
    if findings:
        print(f"[governance-drift] 检查 4 项，拦截 {len(findings)} 项")
        return 1
    print("[governance-drift] 检查 4 项，拦截 0 项")
    return 0


if __name__ == "__main__":
    sys.exit(main())
