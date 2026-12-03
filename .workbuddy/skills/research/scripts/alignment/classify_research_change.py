#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""研究变更类型识别器。

读取 docs/research 的 git diff，识别新增/删除/修改的 [Cnnn] 主张，判定：
  - ARCHITECTURE_CHANGE：涉及架构职责边界、模块划分、接口/协议契约、数据模型、
    判定模型、门禁状态机、治理结构或废弃/替换既有条款 —— 必须人工审批；
  - ENHANCEMENT：既有架构上的功能增强/事实补充/参数细化 —— 自动同步；
  - NO_CHANGE：研究目录无实质内容变更。

用法：
  python classify_research_change.py --since HEAD^
  python classify_research_change.py --diff /tmp/research.diff
  python classify_research_change.py --diff-file - < research.diff

退出码：0=正常完成（含 ARCHITECTURE_CHANGE）；2=内部/用法错误。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

ROOT_MARKER = "docs/design/alignment"
CLAIM = re.compile(r"\[(C\d{3})\]")

# 架构变更信号：命中任一条即要求人工审批（白名单式，宁可多审不可漏审）
ARCH_SIGNALS: "OrderedDict[str, list[str]]" = OrderedDict([
    ("structure", [
        "架构调整", "架构变更", "架构重构", "架构改为", "架构替换",
        "新增模块", "删除模块", "模块划分", "模块调整", "分层调整", "分层变更",
        "职责边界", "职责调整", "职责变更", "新增层", "删除层", "新增组件", "删除组件",
    ]),
    ("contract", [
        "接口变更", "接口调整", "接口不兼容", "协议变更", "协议调整", "契约变更",
        "契约调整", "数据模型", "字段删除", "字段重命名", "字段类型变更",
        "schema 变更", "schema 调整", "不兼容变更",
    ]),
    ("trust_boundary", [
        "信任边界", "权限模型", "权限边界", "安全边界", "隔离策略", "隔离域",
        "认证模型", "授权模型", "信任关系", "治理层", "RACI",
    ]),
    ("decision_model", [
        "判定模型", "判定逻辑", "判定规则", "状态机", "门禁调整", "门禁变更",
        "新增门禁", "删除门禁", "提交门禁", "结果分级", "三态",
    ]),
    ("replacement", [
        "不再支持", "废弃", "移除", "下线", "取代", "替换为", "改为",
        " retiring", "deprecated", "removed", "replaced by",
    ]),
])

ENHANCEMENT_SIGNALS = [
    "补充", "细化", "增加", "扩展", "新增字段", "示例", "证据", "参数",
    "阈值", "指标", "说明", "支持", "覆盖", "修正", "优化", " clarif",
    "extend", "enhance", "document",
]


def now_iso() -> str:
    return datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()


def parse_diff(text: str) -> list[dict]:
    """解析 unified diff，返回变更行列表。"""
    changes: list[dict] = []
    current_file = ""
    for line in text.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:]
            continue
        if line.startswith("diff --git "):
            m = re.search(r" b/(\S+)", line)
            current_file = m.group(1) if m else ""
            continue
        if not current_file.startswith("docs/research/"):
            continue
        if line.startswith(("+++", "---", "@@", "index ", "new file", "deleted file")):
            continue
        if line.startswith("+"):
            changes.append({"action": "added", "file": current_file, "text": line[1:]})
        elif line.startswith("-"):
            changes.append({"action": "removed", "file": current_file, "text": line[1:]})
    return changes


def git_diff(root: Path, since: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(root), "diff", since, "HEAD", "--", "docs/research"],
        text=True, encoding="utf-8", errors="replace", capture_output=True)
    if proc.returncode != 0:
        raise SystemExit(f"[classify] git diff 失败：{proc.stderr.strip()}")
    return proc.stdout


def load_registry(root: Path) -> dict[str, dict]:
    path = root / ROOT_MARKER / "registry.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}
    return {i["id"]: i for i in data.get("items", [])}


def load_owners(root: Path) -> dict:
    path = root / ROOT_MARKER / "owners.json"
    if not path.is_file():
        return {"architecture_reviewers": ["@architecture-owner"],
                "notify": ["@architecture-owner"], "email": []}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {"architecture_reviewers": ["@architecture-owner"],
                "notify": ["@architecture-owner"], "email": []}


def classify(changes: list[dict], registry: dict[str, dict], owners: dict) -> dict:
    additions: "OrderedDict[str, dict]" = OrderedDict()
    removals: "OrderedDict[str, dict]" = OrderedDict()
    for ch in changes:
        text = ch["text"].strip()
        claims = CLAIM.findall(text)
        target = additions if ch["action"] == "added" else removals
        for claim in claims:
            doc = Path(ch["file"]).stem
            item_id = f"{doc}::{claim}"
            target.setdefault(item_id, {
                "id": item_id, "action": ch["action"], "text": text,
                "file": ch["file"],
            })
        if not claims:
            # 无标记的结构性行（章节标题/表格行）也纳入信号匹配
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]
            key = f"{ch['file']}::{ch['action']}::{digest}"
            target.setdefault(key, {
                "id": key, "action": ch["action"], "text": text, "file": ch["file"],
            })

    modified = [cid for cid in additions if cid in removals]
    for cid in modified:
        additions[cid]["action"] = "modified"
        removals.pop(cid, None)

    matched: list[dict] = []
    for cid, entry in OrderedDict(list(additions.items()) + list(removals.items())).items():
        text = entry["text"].lower()
        for group, patterns in ARCH_SIGNALS.items():
            for pattern in patterns:
                if pattern.lower() in text:
                    matched.append({"group": group, "pattern": pattern,
                                    "claim": cid, "text": entry["text"][:220]})
    enhanced: list[dict] = []
    for cid, entry in additions.items():
        text = entry["text"].lower()
        for pattern in ENHANCEMENT_SIGNALS:
            if pattern in text:
                enhanced.append({"pattern": pattern, "claim": cid,
                                 "text": entry["text"][:220]})
                break

    actual_claims = [v for v in list(additions.values()) + list(removals.values())
                     if re.fullmatch(r"[^:]+::C\d{3}", v["id"])]
    if not additions and not removals:
        decision, reason = "NO_CHANGE", "research 目录无新增或删除的实质内容行"
    elif matched:
        decision, reason = "ARCHITECTURE_CHANGE", (
            f"命中 {len(matched)} 条架构变更信号（{', '.join(sorted({m['group'] for m in matched}))}）")
    elif removals:
        decision, reason = "ARCHITECTURE_CHANGE", (
            f"删除既有研究依据 {len(removals)} 处，需人工确认是否改变架构结论")
    else:
        decision, reason = "ENHANCEMENT", (
            f"仅新增/补充 {len(additions)} 处，未命中架构变更信号"
            + (f"；其中 {len(enhanced)} 处命中增强信号" if enhanced else ""))

    claims_out: list[dict] = []
    sections: set[str] = set()
    for cid, entry in OrderedDict(list(additions.items()) + list(removals.items())).items():
        reg = registry.get(cid, {})
        targets = [t.get("resolved") or t.get("requested", "")
                   for t in reg.get("evaluation", {}).get("targets", [])] or reg.get("targets", [])
        sections.update(t for t in targets if t)
        claims_out.append({
            "id": cid, "action": entry["action"], "file": entry["file"],
            "text": entry["text"][:300],
            "category": reg.get("category_label", ""),
            "targets": targets,
        })

    return {
        "version": "1.0.0",
        "generated_at": now_iso(),
        "decision": decision,
        "reason": reason,
        "requires_approval": decision == "ARCHITECTURE_CHANGE",
        "signals": matched[:50],
        "enhancement_signals": enhanced[:50],
        "stats": {
            "changed_lines": len(changes),
            "added": len(additions), "removed": len(removals),
            "modified": len(modified), "claims": len(actual_claims),
        },
        "claims": claims_out[:200],
        "target_sections": sorted(sections),
        "reviewers": owners.get("architecture_reviewers", []),
        "notify": owners.get("notify", []),
        "email": owners.get("email", []),
    }


def write_markdown(result: dict, path: Path) -> None:
    lines = [
        "# 研究变更类型识别报告", "",
        f"- 生成时间：{result['generated_at']}",
        f"- 判定：**{result['decision']}**",
        f"- 理由：{result['reason']}",
        f"- 是否需人工审批：{'是' if result['requires_approval'] else '否'}",
        f"- 变更统计：新增 {result['stats']['added']}、删除 {result['stats']['removed']}、"
        f"修改 {result['stats']['modified']}、涉及主张 {result['stats']['claims']}",
        "", "## 命中信号", "",
    ]
    if result["signals"]:
        lines += ["| 信号组 | 关键词 | 条目 | 变更文本 |", "|---|---|---|---|"]
        for s in result["signals"]:
            lines.append("| " + " | ".join(str(s[k]).replace("|", "\\|") for k in
                                         ("group", "pattern", "claim", "text")) + " |")
    else:
        lines.append("无架构变更信号。")
    lines += ["", "## 目标章节", "", ", ".join("§" + s for s in result["target_sections"]) or "无",
              "", "## 审批与通知", "",
              f"- 审批人：{', '.join(result['reviewers']) or '未配置'}",
              f"- 通知对象：{', '.join(result['notify']) or '未配置'}", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="识别 research 变更类型")
    parser.add_argument("--root", default=".", help="仓库根目录")
    parser.add_argument("--since", help="git diff 基线 ref，如 HEAD^")
    parser.add_argument("--diff", dest="diff_path", help="unified diff 文件路径，- 表示 stdin")
    parser.add_argument("--json", dest="json_path", default=str(Path(ROOT_MARKER) / "reports/change-classification.json"))
    parser.add_argument("--markdown", dest="md_path", default=str(Path(ROOT_MARKER) / "reports/change-classification.md"))
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if args.diff_path:
        text = sys.stdin.read() if args.diff_path == "-" else Path(args.diff_path).read_text(encoding="utf-8")
    elif args.since:
        text = git_diff(root, args.since)
    else:
        raise SystemExit("[classify] 需要 --since 或 --diff 之一")

    result = classify(parse_diff(text), load_registry(root), load_owners(root))
    for key in ("json_path", "md_path"):
        p = root / getattr(args, key)
        p.parent.mkdir(parents=True, exist_ok=True)
    (root / args.json_path).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_markdown(result, root / args.md_path)
    print(f"[classify] {result['decision']}｜{result['reason']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
