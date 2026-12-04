#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""spec-pipeline 实例登记脚手架（R-02，GA-02）。

为一份新的规范源文档生成 ``spec_pipeline_policy.json`` 实例登记草案：
自动计算源文档 SHA-256、机械抽取常见条款 ID 族计数、度量围栏/标题/变量等
结构指标期望值，并生成台账与冻结副本的建议路径。

本脚本**只产出草案，不写入策略 JSON**：草案经人工复核、补齐 ``ledger_families``
后，随 spec-change 以 PR 方式并入正式策略（策略 JSON 变更须经 PR 审核，
见 docs/agents/branching/branch-management.md §9）。

用法：
  python scripts/scaffold/new_spec_instance.py --source <docs/**/spec.md>
  python scripts/scaffold/new_spec_instance.py --source <spec.md> --output draft.json
  python scripts/scaffold/new_spec_instance.py --source <spec.md> --instance-id my-spec

退出码：0=草案已生成；1=源文档不存在或不可读；2=参数错误。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "quality"))

import spec_pipeline_gate as spg  # noqa: E402  复用对齐门的机械抽取与计数实现，避免口径分叉

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

PIPELINE_DOC = "docs/agents/spec-implementation-pipeline.md"
EVIDENCE_CONTRACT_DOC = "docs/agents/quality/spec-pipeline-evidence-contract.md"

# G1 机械抽取的常见条款族（spec-implementation-pipeline.md §G1 列举的 ID 形态）。
DEFAULT_ID_PATTERNS: list[dict[str, object]] = [
    {"rule": "ID-D", "pattern": r"\bD-\d{2}\b"},
    {"rule": "ID-F", "pattern": r"\bF-\d{2}\b"},
    {"rule": "ID-M", "pattern": r"\bM-\d{2}\b"},
    {"rule": "ID-BC", "pattern": r"\bBC-\d{2}\b"},
    {"rule": "ID-B", "pattern": r"\bB-\d{2}\b"},
]


def now_iso() -> str:
    return datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()


def default_instance_id(source_name: str) -> str:
    stem = Path(source_name).stem
    kebab = re.sub(r"[^a-z0-9]+", "-", stem.lower()).strip("-")
    return kebab or "new-instance"


def build_id_patterns(source_text: str) -> list[dict[str, object]]:
    """只保留源文档中真实出现（count>0）的条款族，并带上机械计数。"""
    patterns: list[dict[str, object]] = []
    for spec in DEFAULT_ID_PATTERNS:
        ids = spg.extract_ids(source_text, str(spec["pattern"]))
        if not ids:
            continue
        prefix = str(spec["rule"]).removeprefix("ID-") + "-"
        patterns.append({
            "rule": spec["rule"],
            "pattern": spec["pattern"],
            "count": len(ids),
            "sequential": spg.is_sequential(ids, prefix),
        })
    return patterns


# metric kind → 现有 spec_pipeline_policy.json 的规则名口径（不另造命名）。
METRIC_RULE_NAMES: dict[str, str] = {
    "fence_count": "METRIC-FENCE",
    "heading_count": "METRIC-HEADING",
    "variable_count": "METRIC-VARIABLE",
    "tree_entries": "METRIC-TREE",
    "cli_lines": "METRIC-CLI",
    "command_lines": "METRIC-COMMAND",
    "json_blocks": "METRIC-JSON",
}


def build_metrics(source_text: str) -> list[dict[str, object]]:
    kinds = ("fence_count", "heading_count", "variable_count",
             "tree_entries", "cli_lines", "command_lines", "json_blocks")
    return [{"rule": METRIC_RULE_NAMES[kind], "kind": kind,
             "expected": spg.metric_value(kind, source_text)}
            for kind in kinds]


def build_draft(source_file: Path, source_rel: str, instance_id: str,
                evidence_contract: bool) -> dict[str, object]:
    source_text = source_file.read_text(encoding="utf-8")
    name = Path(source_rel).name
    ledger_name = f"{Path(source_rel).stem}-coverage-ledger.md"
    return {
        "id": instance_id or default_instance_id(name),
        "pipeline": PIPELINE_DOC,
        "source": Path(source_rel).as_posix(),
        "frozen": f"docs/design/verbatim/{name}",
        "ledger": f"docs/agents/quality/{ledger_name}",
        "expected_sha256": spg.sha256(source_file),
        "id_patterns": build_id_patterns(source_text),
        "metrics": build_metrics(source_text),
        "ledger_families": [],
        "required_done_stages": ["G0", "G1"],
        "require_real_tickets": False,
        "evidence_contract": evidence_contract,
        "change_note": (
            f"草案：由 scripts/scaffold/new_spec_instance.py 于 {now_iso()} 生成，"
            "ledger_families 待人工按 G1 条款族补齐后随 spec-change 提交"
        ),
    }


def validate_draft(draft: dict[str, object]) -> list[str]:
    """用对齐门的实例校验器复核草案结构性，ledger_families 允许为空（待人工补齐）。"""
    problems = spg.validate_instance(draft, 0)
    return [p for p in problems if "ledger_families" not in p]


def main_with_args(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="spec pipeline instance scaffold")
    parser.add_argument("--source", required=True, help="规范源文档路径（相对仓库根）")
    parser.add_argument("--instance-id", default="", help="实例 ID（默认由文件名派生 kebab-case）")
    parser.add_argument("--output", default="", help="草案输出文件路径（默认打印到 stdout）")
    parser.add_argument("--evidence-contract", action="store_true",
                        help=f"启用通用证据契约校验（见 {EVIDENCE_CONTRACT_DOC}）")
    args = parser.parse_args(argv)

    source = Path(args.source)
    if not source.is_file():
        print(f"[new-spec-instance] 源文档不存在：{source}", file=sys.stderr)
        return 1
    if source.is_absolute():
        # 策略 JSON 禁止外部绝对路径（spec_pipeline_policy.json description），
        # 登记字段 source 必须是仓库根相对路径。
        print("[new-spec-instance] --source 必须是仓库根相对路径（禁止绝对路径）", file=sys.stderr)
        return 2

    draft = build_draft(source, args.source, args.instance_id, args.evidence_contract)
    problems = validate_draft(draft)
    if problems:
        for problem in problems:
            print(f"[new-spec-instance] 草案结构问题：{problem}", file=sys.stderr)
        return 2

    payload = json.dumps(draft, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(payload, encoding="utf-8", newline="\n")
        print(f"[new-spec-instance] 草案已写入 {out}（未写入正式策略 JSON）")
    else:
        sys.stdout.write(payload)
    families = draft["id_patterns"]
    print(f"[new-spec-instance] 提示：检测到 {len(families)} 个条款族"
          f"（{', '.join(str(f['rule']) for f in families) or '无'}）；"
          "ledger_families 需人工补齐；本草案不修改 spec_pipeline_policy.json。", file=sys.stderr)
    return 0


def main() -> int:
    return main_with_args(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
