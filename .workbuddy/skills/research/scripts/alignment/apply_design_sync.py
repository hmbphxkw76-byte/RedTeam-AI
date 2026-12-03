#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""研究变更 → design 自动同步执行器（带审批门禁、结构保护、日志与通知）。

流程：
  读取分类报告 → 架构变更且无审批则拒绝 → 运行 design_alignment.sync
  → 在目标章节追加托管研究增量块（不动原有文字/标题）
  → 复核标题结构签名 → 再次校验 → 写变更日志与通知载荷。

用法：
  python apply_design_sync.py --classification <json> [--approved-by NAME] [--commit SHA]
  python apply_design_sync.py --classification <json> --dry-run

退出码：0=已同步或无需同步；1=被门禁/校验阻断；2=内部错误。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

HERE = Path(__file__).resolve().parent
ALIGN = Path("docs/design/alignment")
DESIGN = Path("docs/design/skill-layer.md")
INC_START = "<!-- RESEARCH-INCREMENT:START"
INC_END = "<!-- RESEARCH-INCREMENT:END -->"
ALIGN_START = "<!-- RESEARCH-ALIGNMENT:START -->"
ALIGN_END = "<!-- RESEARCH-ALIGNMENT:END -->"


def now_iso() -> str:
    return datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()


def structure_signature(text: str) -> str:
    """只看非托管区块中的 Markdown 标题序列；标题变化即视为结构被破坏。"""
    cleaned: list[str] = []
    in_block = False
    for line in text.splitlines():
        if line.startswith((ALIGN_START, INC_START)):
            in_block = True
        if not in_block and re.match(r"^#{1,6}\s", line):
            cleaned.append(line.rstrip())
        if line.startswith((ALIGN_END, INC_END)):
            in_block = False
    return hashlib.sha256("\n".join(cleaned).encode("utf-8")).hexdigest()[:16]


def run_alignment(root: Path) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, str(HERE / "design_alignment.py"), "sync", "--root", str(root)],
        text=True, encoding="utf-8", errors="replace", capture_output=True)
    output = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode, output.strip()


def run_guard_cli(root: Path, *args: str) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, str(HERE.parent / "approval" / "design_guard.py"), "--root", str(root), *args],
        text=True, encoding="utf-8", errors="replace", capture_output=True)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def verify_alignment(root: Path) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, str(HERE / "design_alignment.py"), "verify", "--root", str(root)],
        text=True, encoding="utf-8", errors="replace", capture_output=True)
    output = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode, output.strip()


def section_spans(text: str) -> dict[str, tuple[int, int]]:
    """返回章节号 → (标题行索引, 下一标题行索引)，跳过托管区块。"""
    lines = text.splitlines()
    heads: list[tuple[str, int]] = []
    in_block = False
    for idx, line in enumerate(lines):
        if line.startswith((ALIGN_START, INC_START)):
            in_block = True
        if line.startswith((ALIGN_END, INC_END)):
            in_block = False
            continue
        if in_block:
            continue
        m = re.match(r"^#{2,6}\s+(\d+(?:\.\d+)*)(?:\s|\.|、|$)", line)
        if m:
            heads.append((m.group(1), idx))
    spans: dict[str, tuple[int, int]] = {}
    for n, (num, idx) in enumerate(heads):
        end = heads[n + 1][1] if n + 1 < len(heads) else len(lines)
        spans[num] = (idx, end)
    return spans


def render_increment(item: dict, decision: str, approved_by: str, commit: str) -> str:
    line = [
        f"{INC_START} id={item['id']} commit={commit}",
        f"> 研究增量自动同步；来源 `{item['doc']}:{item['line']}`；决策 {decision}"
        + (f"；审批 {approved_by}" if approved_by else ""),
        f"- {item['summary']} [{item['claim']}]",
        INC_END,
    ]
    return "\n".join(line)


def apply_increments(root: Path, result: dict, decision: str, approved_by: str,
                     commit: str, max_items: int) -> tuple[list[str], int, list[str]]:
    registry_path = root / ALIGN / "registry.json"
    if not registry_path.is_file():
        return [], 0, []
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    indexed = {i["id"]: i for i in registry.get("items", [])}
    design_path = root / DESIGN
    text = design_path.read_text(encoding="utf-8")
    spans = section_spans(text)
    lines = text.splitlines()

    # 已同步条目不重复写入；按 id 幂等
    existing = set(re.findall(rf"{re.escape(INC_START)} id=(\S+)", text))
    grouped: dict[str, list[str]] = defaultdict(list)
    applied: list[str] = []
    touched_sections: set[str] = set()
    for claim in result.get("claims", []):
        item = indexed.get(claim["id"])
        if not item or item["id"] in existing or item["id"] in applied:
            continue
        targets = [t.get("resolved") or t.get("requested", "")
                   for t in item.get("evaluation", {}).get("targets", [])]
        targets = [t for t in targets if t and t != "20" and t in spans]
        if not targets:
            continue
        if len(applied) >= max_items:
            break
        block = render_increment(item, decision, approved_by, commit)
        grouped[targets[0]].append(block)
        touched_sections.update(targets)
        applied.append(item["id"])

    # 从后往前插入，避免行号漂移
    for num in sorted(grouped, key=lambda s: -spans[s][1]):
        _, end = spans[num]
        lines[end:end] = [""] + [b for block in grouped[num] for b in block.splitlines()] + [""]
    design_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return applied, len(grouped), sorted(touched_sections)


def append_change_log(root: Path, entry: dict) -> Path:
    path = root / ALIGN / "reports/change-log.md"
    if not path.is_file():
        path.write_text("# research → design 自动同步变更日志\n\n"
                        "> 由 `apply_design_sync.py` 自动追加；每条含分类、审批、条目与校验结果。\n", encoding="utf-8")
    lines = [
        "", f"## {entry['time']} — {entry['decision']} — {entry['commit']}", "",
        f"- 分类理由：{entry['reason']}",
        f"- 审批人：{entry['approved_by'] or ('缺失（已阻断）' if entry['decision'] == 'ARCHITECTURE_CHANGE' else '无需审批（功能增强）')}",
        f"- 涉及条目：{', '.join(entry['claims']) or '无'}",
        f"- 目标章节：{', '.join('§' + s for s in entry['sections']) or '无'}",
        f"- 结构签名：{entry['structure_before']} → {entry['structure_after']}"
        f"（{'未变化' if entry['structure_before'] == entry['structure_after'] else '异常变化'}）",
        f"- 校验：{entry['verification']}",
        f"- 通知对象：{', '.join(entry['notify']) or '无'}", "",
    ]
    with path.open("a", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    return path


def write_notification(root: Path, entry: dict) -> Path:
    path = root / ALIGN / "reports/sync-notification.md"
    if entry["decision"] == "NO_CHANGE":
        text = f"[design-sync] {entry['time']} research 目录无实质变更，未执行 design 更新。\n"
    else:
        blocked = entry["decision"] == "ARCHITECTURE_CHANGE" and not entry["approved_by"]
        approval = (entry["approved_by"] or
                    ("缺失（已阻断）" if blocked else "自动放行（功能增强）"))
        outcome = "同步被阻断" if blocked else "同步完成"
        text = "\n".join([
            f"[design-sync] {entry['time']} research → design {outcome}", "",
            f"- 决策：{entry['decision']}（{entry['reason']}）",
            f"- 审批：{approval}",
            f"- 更新条目：{len(entry['claims'])}",
            f"- 目标章节：{', '.join('§' + s for s in entry['sections']) or '无'}",
            f"- 校验：{entry['verification']}",
            f"- 请查阅：docs/design/alignment/reports/change-log.md", "",
            "通知对象：" + ", ".join(entry["notify"]),
        ]) + "\n"
    path.write_text(text, encoding="utf-8")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description="research → design 审批与自动同步执行器")
    parser.add_argument("--root", default=".", help="仓库根目录")
    parser.add_argument("--classification", required=True, help="分类报告 JSON 路径")
    parser.add_argument("--approved-by", default="", help="架构变更审批人（必填项由分类结果决定）")
    parser.add_argument("--guard-request", default="", help="复用已由开发者批准的审批请求 ID")
    parser.add_argument("--commit", default="HEAD", help="触发变更的 commit SHA")
    parser.add_argument("--max-items", type=int, default=50, help="单次自动写入的最大条目数")
    parser.add_argument("--dry-run", action="store_true", help="只做门禁与结构检查，不写入")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    cls_path = Path(args.classification)
    if not cls_path.is_absolute():
        cls_path = root / cls_path
    if not cls_path.is_file():
        raise SystemExit(f"[sync] 分类报告不存在：{cls_path}")
    result = json.loads(cls_path.read_text(encoding="utf-8"))
    decision = result["decision"]
    design_path = root / DESIGN
    before_struct = structure_signature(design_path.read_text(encoding="utf-8"))

    entry = {
        "time": now_iso(), "decision": decision, "commit": args.commit,
        "reason": result.get("reason", ""), "approved_by": args.approved_by,
        "claims": [], "sections": result.get("target_sections", []),
        "structure_before": before_struct, "structure_after": before_struct,
        "verification": "未执行", "notify": result.get("notify", []),
    }

    if decision == "NO_CHANGE":
        print("[sync] NO_CHANGE：跳过 design 更新")
        append_change_log(root, entry)
        write_notification(root, entry)
        return 0

    if decision == "ARCHITECTURE_CHANGE" and not args.approved_by and not args.guard_request:
        print("[sync] BLOCK：架构变更必须提供 --approved-by（人工审批通过后执行）")
        entry["verification"] = "阻断：缺少人工审批"
        append_change_log(root, entry)
        write_notification(root, entry)
        return 1

    if args.dry_run:
        print("[sync] DRY-RUN：门禁通过，未写入 design 文档")
        return 0

    # 所有写入前必须先过原生审批闸门：架构变更挂起等待批准，增强类自动放行
    guard_plan_rel = ALIGN / "reports/guard-plan.json"
    guard_plan = {
        "source": "research-ci", "commit": args.commit,
        "reason": result.get("reason", ""),
        "sync_alignment": True,
        "changes": [{
            "op": "append_block", "path": DESIGN.as_posix(), "section": "",
            "content": f"研究同步（{decision}）：{result.get('reason','')}；条目 "
                       + ", ".join(c["id"] for c in result.get("claims", [])[:20]),
        }],
    }
    (root / guard_plan_rel).write_text(
        json.dumps(guard_plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.guard_request:
        guard_id = args.guard_request
    else:
        grc, gout = run_guard_cli(root, "submit", "--plan", guard_plan_rel.as_posix(),
                                 "--source", "research-ci")
        if grc != 0:
            print(f"[sync] BLOCK：审批请求创建失败\n{gout}")
            entry["verification"] = "阻断：审批请求创建失败"
            append_change_log(root, entry)
            write_notification(root, entry)
            return 1
        m = re.search(r"\d{14}-[0-9a-f]{6}", gout)
        guard_id = m.group(0) if m else ""
        if decision == "ARCHITECTURE_CHANGE":
            arc, aout = run_guard_cli(root, "approve", guard_id,
                                      "--approver", args.approved_by,
                                      "--note", "架构变更人工审批")
            if arc != 0:
                print(f"[sync] BLOCK：架构变更未获批准，不执行任何文档更新\n{aout}")
                entry["verification"] = "阻断：审批未通过"
                append_change_log(root, entry)
                write_notification(root, entry)
                return 1
    entry["guard_request"] = guard_id

    rc, out = run_alignment(root)
    if rc != 0:
        print(f"[sync] BLOCK：design_alignment.run 失败\n{out}")
        entry["verification"] = "阻断：对齐校验未通过"
        append_change_log(root, entry)
        write_notification(root, entry)
        return 1

    applied, section_count, touched_sections = apply_increments(
        root, result, decision, args.approved_by, args.commit, args.max_items)
    if touched_sections:
        entry["sections"] = touched_sections
    # 增量块进入目标章节后状态会改变，必须再同步一次以刷新托管追溯矩阵，否则 ANN-STALE
    rc_refresh, out_refresh = run_alignment(root)
    if rc_refresh != 0:
        print(f"[sync] BLOCK：刷新追溯矩阵失败\n{out_refresh}")
        entry["verification"] = "阻断：刷新追溯矩阵失败"
        append_change_log(root, entry)
        write_notification(root, entry)
        return 1
    after_struct = structure_signature(design_path.read_text(encoding="utf-8"))
    entry["structure_after"] = after_struct
    if after_struct != before_struct:
        print("[sync] BLOCK：文档标题结构发生变化，已中止")
        entry["verification"] = "阻断：文档结构签名变化"
        append_change_log(root, entry)
        write_notification(root, entry)
        return 1

    rc2, out2 = verify_alignment(root)
    if rc2 != 0:
        print(f"[sync] BLOCK：增量写入后校验失败\n{out2}")
        entry["verification"] = "阻断：增量写入后对齐校验失败"
        append_change_log(root, entry)
        write_notification(root, entry)
        return 1

    frc, fout = run_guard_cli(root, "finalize", guard_id)
    if frc != 0:
        print(f"[sync] BLOCK：审批凭证登记失败\n{fout}")
        entry["verification"] = "阻断：审批凭证登记失败"
        append_change_log(root, entry)
        write_notification(root, entry)
        return 1

    entry["claims"] = applied
    entry["verification"] = "PASS：结构未变、对齐校验通过、审批凭证已登记"
    append_change_log(root, entry)
    write_notification(root, entry)
    (root / ALIGN / "reports/sync-result.json").write_text(
        json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[sync] PASS：{len(applied)} 条增量写入 {section_count} 个章节；"
          f"结构签名 {before_struct} 未变化")
    return 0


if __name__ == "__main__":
    sys.exit(main())
