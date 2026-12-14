# -*- coding: utf-8 -*-
"""目录结构治理策略：阈值、文件归属映射、豁免登记与合规路径建议。

策略唯一来源：docs/agents/quality/directory-policy.json。
本模块只做纯函数判定，不写文件，供 structure_gate、health_gate 与脚手架复用。
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
from pathlib import Path
from typing import Any, Optional

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

POLICY_REL = "docs/agents/quality/directory_policy.json"
DEFAULT_POLICY: dict[str, Any] = {
    "version": "0",
    "thresholds": {
        "max_depth": 7,
        "warn_depth": 5,
        "flat_file_limit": 8,
        "dir_file_cap_warn": 20,
        "dir_file_cap_block": 50,
    },
    "file_ownership": [],
    "exemptions": [],
}
PLACEHOLDER = re.compile(r"<(name|domain)>")

# 语义级域建议（建议 1）：文件名 token → 域章程关键词映射，按特异性排序。
# 关键词取自各域 __init__.py 章程与兄弟模块职责；命中即给出 arsenal/<域>/ 落位建议。
_DOMAIN_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("reporting", ("report", "matrix", "render", "assemble", "cleanup", "adapter")),
    ("weapons", ("weapon", "contract", "payload", "mutator", "scheduler",
                 "executor", "param", "registry")),
    ("recon", ("audit", "probe", "recon", "evidence", "fingerprint", "asset")),
    ("planner", ("plan", "compiler", "skill", "supervision", "tool_governance")),
    ("governance", ("approval", "scoring", "escalation", "review", "consistency",
                    "judge", "metrics", "alignment", "batch_review", "standards")),
    ("campaign", ("campaign", "workflow", "effect", "disrupt")),
    ("threat_model", ("threat", "model")),
    ("contracts", ("schema", "budget", "handoff", "baseline")),
    ("supply_chain", ("supply", "pickle", "modelscan", "poison")),
    ("backends", ("backend", "pyrit", "converter", "gateway")),
    ("infrastructure", ("infra", "scope", "deploy", "cloud", "run_all")),
    ("adapters", ("adapter", "http", "target")),
    ("inversion", ("inversion", "embed", "export", "beam", "triage")),
    ("mcp", ("mcp", "server", "protocol", "poison_server")),
    ("core", ("cli", "runtime", "config", "events", "credential", "server",
              "evidence_artifact", "artifact")),
)


def _domain_suggestion(policy: dict[str, Any], stem: str) -> Optional[str]:
    """arsenal 域文件按章程关键词匹配落域建议；未命中返回 None。"""
    domains = policy.get("domains", {})
    tokens = {t for t in re.split(r"[_\s-]+", stem.lower()) if t}
    for domain, keywords in _DOMAIN_KEYWORDS:
        if f"arsenal/{domain}" not in domains:
            continue
        if any(kw in tokens or kw in stem.lower() for kw in keywords):
            return f"arsenal/{domain}/"
    return None


def normalize(rel: str) -> str:
    """把任意平台路径规范化为相对仓库根的 POSIX 形式。"""
    return rel.replace("\\", "/").strip("/")


def load_policy(root: Path) -> dict[str, Any]:
    """加载策略文件；缺失或语法错误时退回内置最小策略，避免门禁不可用。"""
    path = root / POLICY_REL
    if not path.is_file():
        return dict(DEFAULT_POLICY)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return dict(DEFAULT_POLICY)
    merged = dict(DEFAULT_POLICY)
    merged.update(data)
    thresholds = dict(DEFAULT_POLICY["thresholds"])
    thresholds.update(data.get("thresholds", {}))
    merged["thresholds"] = thresholds
    return merged


def matches(rel: str, pattern: str) -> bool:
    """glob 判定：fnmatch 的 * 跨目录分隔，符合策略中 ** 的意图。

    normalize 会去掉路径尾部 /，但模式 arsenal/planner/** 要求 /planner/ 前缀；
    当路径无尾部 / 而模式以 /** 结尾时，补 / 再匹配。
    """
    rel = normalize(rel)
    if pattern.endswith("/**") and not rel.endswith("/"):
        rel += "/"
    return fnmatch.fnmatchcase(rel, pattern)


def exemption_for(policy: dict[str, Any], rel: str, rule: str) -> Optional[dict[str, Any]]:
    """返回登记在册的豁免记录；无登记返回 None。"""
    rel = normalize(rel)
    for item in policy.get("exemptions", []):
        if rule in item.get("rules", []) and matches(rel, item.get("path", "")):
            return item
    return None


def ownership_for(policy: dict[str, Any], rel: str) -> Optional[dict[str, Any]]:
    """按策略顺序返回第一个匹配的文件归属规则。"""
    rel = normalize(rel)
    for item in policy.get("file_ownership", []):
        if matches(rel, item.get("pattern", "")):
            return item
    return None


def placement_problem(policy: dict[str, Any], rel: str) -> Optional[tuple[str, str, str]]:
    """判定文件类型归属：命中 deny 或未命中任何 allowed 即返回违规三元组。"""
    rel = normalize(rel)
    rule = ownership_for(policy, rel)
    if rule is None:
        return None
    for denied in rule.get("deny", []):
        if matches(rel, denied):
            return (
                "FILE-PLACEMENT",
                f"文件 '{rel}' 属于规则 {rule['id']} 禁止的目录：{denied}",
                rule.get("suggest", "按文件类型归入对应功能目录"),
            )
    allowed = rule.get("allowed", [])
    if allowed and not any(matches(rel, pattern) for pattern in allowed):
        return (
            "FILE-PLACEMENT",
            f"文件 '{rel}' 命中 {rule['id']} 但未落入任何许可目录",
            rule.get("suggest", "按文件类型归入对应功能目录"),
        )
    return None


def cap_problem(
    policy: dict[str, Any], rel_dir: str, file_count: int, subdir_count: int
) -> Optional[tuple[str, str, str]]:
    """单目录文件数上限：软线给 WARN，硬线 BLOCK；有子目录仅豁免平铺规则。"""
    thresholds = policy.get("thresholds", {})
    warn = int(thresholds.get("dir_file_cap_warn", 20))
    block = int(thresholds.get("dir_file_cap_block", 50))
    if file_count > block:
        return (
            "DIR-FILE-CAP",
            f"目录 {rel_dir}/ 含 {file_count} 个文件，超过硬上限 {block}",
            "按功能域拆分到子目录；确需保留须在 directory-policy.json 登记带责任人与到期日的豁免",
        )
    if file_count > warn:
        return (
            "DIR-FILE-CAP-WARN",
            f"目录 {rel_dir}/ 含 {file_count} 个文件，超过软上限 {warn}",
            "规划拆分到子目录；此提示不阻断提交但计入目录健康度",
            "WARN",
        )
    return None


def suggest_paths(policy: dict[str, Any], rel: str, kind: str = "file") -> list[str]:
    """为创建/移动/重命名操作给出合规路径建议（1–3 条，按优先级排序）。"""
    rel = normalize(rel)
    name = Path(rel).name
    stem = Path(name).stem
    suffix = Path(name).suffix.lower()
    separator = "-" if suffix in (".md", ".yml", ".yaml") else "_"
    camel_split = re.sub(r"([a-z0-9])([A-Z])", r"\1-\2", stem)
    safe_stem = re.sub(r"[^a-z0-9]+", separator, camel_split.lower()).strip(separator) or "item"
    safe_name = safe_stem + suffix
    suggestions: list[str] = []
    if kind == "dir":
        safe = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "domain"
        suggestions.append(f"docs/{safe}/")
        suggestions.append(f"scripts/{safe}/")
        return suggestions[:3]
    rule = ownership_for(policy, rel)
    # 语义级域建议（建议 1）：arsenal 下 .py 文件按章程关键词匹配落域
    if rel.startswith("arsenal/") and suffix == ".py" and "/" in rel:
        domain_dir = _domain_suggestion(policy, stem)
        if domain_dir:
            suggestions.append(f"{domain_dir}{safe_name}")
    if rule is not None and rule.get("suggest"):
        template = rule["suggest"]
        for candidate in str(template).split(" 或 "):
            rendered = PLACEHOLDER.sub(
                lambda m: safe_stem if m.group(1) == "name" else "general", candidate
            )
            if "<" not in rendered:
                suggestions.append(rendered)
    if not suggestions:
        if safe_stem.startswith("test_"):
            suggestions.append(f"tests/{safe_name}")
        elif suffix == ".md":
            suggestions.append(f"docs/general/{safe_name}")
        else:
            suggestions.append(f"scripts/general/{safe_name}")
    if "/" not in rel:
        base = f"docs/general/{safe_name}" if suffix == ".md" else f"scripts/general/{safe_name}"
        if base not in suggestions:
            suggestions.append(base)
    unique: list[str] = []
    for item in suggestions:
        if item not in unique:
            unique.append(item)
    return unique[:3]


def main() -> int:
    parser = argparse.ArgumentParser(description="目录策略查询与合规路径建议")
    parser.add_argument("--root", default=".", help="仓库根目录")
    parser.add_argument("--path", required=True, help="待判定路径（相对仓库根）")
    parser.add_argument("--kind", choices=["file", "dir"], default="file")
    parser.add_argument("--json", action="store_true", help="输出 JSON 而非人类可读文本")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    policy = load_policy(root)
    rel = normalize(args.path)
    placement = placement_problem(policy, rel) if args.kind == "file" else None
    result = {
        "path": rel,
        "kind": args.kind,
        "ownership": (ownership_for(policy, rel) or {}).get("id"),
        "placement": placement,
        "suggestions": suggest_paths(policy, rel, args.kind),
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"路径：{rel}")
        print(f"归属规则：{result['ownership'] or '未匹配'}")
        if placement:
            print(f"违规：{placement[0]} — {placement[1]}")
        print("建议路径：" + "；".join(result["suggestions"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
