#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""问题解决闭环对齐校验器（CLOSED-LOOP-CONFORMANCE，流水线内门）。

规格来源：docs/agents/closed-loop-problem-solving.md §5（G0–G7）。
校验对象：一份按 v1.0 模板产出的方案文档（Markdown）。本门只校验结构对齐，
不替代实际实施或真实验证；退出码 0=PASS、1=BLOCK、2=结构错误。

产出报告 JSON 含 8 个阶段：stage / status / detail / violations[]。
报告目录 .reports/closed-loop/ 为本地出库目录（gitignored），不入库。

Usage::

    python scripts/quality/closed_loop_gate.py --root . --target <artifact.md> \
        --json .reports/closed-loop/alignment-<ts>.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

SPEC_REL = "docs/agents/closed-loop-problem-solving.md"
PROMPT_REL = "docs/agents/prompts/wake-words/bixie-closed-loop.md"
INPUT_KEYS: tuple[str, ...] = (
    "{{上次问题描述}}",
    "{{问题子项清单}}",
    "{{根因清单}}",
    "{{影响范围}}",
    "{{已知约束条件}}",
    "{{验收基准}}",
)
TABLE_MARKERS: tuple[str, ...] = (
    "表 A-1", "表 A-2", "表 B-1", "表 B-2", "表 C-1", "表 C-2", "表 D-1",
)
SELF_CHECKS: tuple[str, ...] = tuple(
    f"{module}-自检{index}" for module in "ABC" for index in (1, 2, 3)
)
MODULE_PASS: tuple[str, ...] = tuple(f"模块 {module} 自检：PASS" for module in "ABC")
VAGUE_WORDS: tuple[str, ...] = ("显著", "大幅", "基本", "大致", "明显", "较好", "尽快", "酌情")
STATUS_VALUES: tuple[str, ...] = ("已解决", "待确认", "不适用")
SHA_RE = re.compile(r"^\|\s*正文 SHA-256\s*\|\s*`?([0-9a-f]{64})`?", re.MULTILINE)
SUB_RE = re.compile(r"SUB-\d+")
CHAIN_RES: dict[str, re.Pattern[str]] = {
    "RC": re.compile(r"RC-\d+"),
    "S": re.compile(r"(?<![A-Z])S-\d+"),
    "ST": re.compile(r"ST-\d+"),
    "V": re.compile(r"V-\d+"),
}
ROW_SUB_RE = re.compile(r"^\|\s*(SUB-\d+)")


def extract_template_body(prompt_text: str) -> str:
    """取 ```text 围栏内正文；缺围栏抛 ValueError（退出码 2）。"""
    marker = "```text\n"
    if marker not in prompt_text:
        raise ValueError(f"{PROMPT_REL} 缺少 ```text 正文围栏")
    return prompt_text.split(marker, 1)[1].split("\n```", 1)[0] + "\n"


def recorded_sha(spec_text: str) -> str:
    """从 L1 规范 §2 读取正文 SHA-256；缺失抛 ValueError（退出码 2）。"""
    match = SHA_RE.search(spec_text)
    if not match:
        raise ValueError(f"{SPEC_REL} 缺少正文 SHA-256 锚点")
    return match.group(1)


def stage(stage_id: str, name: str, ok: bool, detail: str, violations: list[str]) -> dict[str, Any]:
    """构造单阶段报告条目。"""
    return {
        "stage": stage_id,
        "name": name,
        "status": "PASS" if ok else "BLOCK",
        "detail": detail,
        "violations": violations,
    }


def check_g0(text: str) -> dict[str, Any]:
    """G0：六个占位符标签齐全；未提供项 100% 进入缺失清单。"""
    violations: list[str] = []
    missing_section = "缺失项清单" in text
    for key in INPUT_KEYS:
        found = [line for line in text.splitlines() if key in line]
        if not found:
            violations.append(f"占位符缺失: {key}")
            continue
        value = found[0].split(key, 1)[1].strip(" :：|-")
        if value in {"未提供", ""} and not (missing_section and key in text.split("缺失项清单", 1)[1]):
            violations.append(f"未提供项未登记缺失清单: {key}")
    return stage("G0", "输入完整性", not violations, f"占位符={len(INPUT_KEYS)}", violations)


def check_g1(body: str, expected_sha: str) -> dict[str, Any]:
    """G1：受控正文 SHA-256 与规范登记值差异 = 0。"""
    actual = hashlib.sha256(body.encode("utf-8")).hexdigest()
    ok = actual == expected_sha
    detail = f"actual={actual} expected={expected_sha}"
    violations = [] if ok else [f"正文哈希漂移: {detail}"]
    return stage("G1", "模板完整性", ok, detail, violations)


def d1_rows(text: str) -> list[str]:
    """取表 D-1 中以 | SUB-x 开头的数据行。"""
    return [line for line in text.splitlines() if ROW_SUB_RE.match(line)]


def check_g2(text: str) -> dict[str, Any]:
    """G2：每条 SUB-x 具备 RC→S→ST→V 全链，且无孤儿节点。"""
    violations: list[str] = []
    subs = sorted(set(SUB_RE.findall(text)))
    rows = d1_rows(text)
    matched = [ROW_SUB_RE.match(row) for row in rows]
    row_by_sub = {match.group(1): row for match, row in zip(matched, rows) if match}
    covered = 0
    for sub in subs:
        row = row_by_sub.get(sub, "")
        absent = [name for name, pattern in CHAIN_RES.items() if not pattern.search(row)]
        if absent:
            violations.append(f"断链 {sub}: 缺 {','.join(absent)}")
        else:
            covered += 1
    orphans = [key for key, row in row_by_sub.items() if key not in subs]
    violations.extend(f"孤儿 SUB: {key}" for key in orphans)
    rate = covered / len(subs) if subs else 0.0
    ok = not violations and rate == 1.0
    return stage("G2", "编号与映射", ok, f"覆盖率={rate:.0%} 子项={len(subs)}", violations)


def check_g3(text: str) -> dict[str, Any]:
    """G3：A-1/A-2/B-1/B-2/C-1/C-2/D-1 七表齐全。"""
    violations = [f"表缺失: {marker}" for marker in TABLE_MARKERS if marker not in text]
    return stage("G3", "模块结构", not violations, f"表={len(TABLE_MARKERS)}", violations)


def check_g4(text: str) -> dict[str, Any]:
    """G4：A/B/C 三项自检 9/9 PASS，且模块级 PASS 声明齐全。"""
    violations = [f"自检缺失或未过: {name}" for name in SELF_CHECKS
                  if not re.search(rf"{re.escape(name)}[^\n]*PASS", text)]
    violations.extend(f"模块自检声明缺失: {name}" for name in MODULE_PASS if name not in text)
    ok = not violations
    return stage("G4", "三项自检", ok, f"自检={len(SELF_CHECKS)} 模块声明={len(MODULE_PASS)}", violations)


def generated_part(text: str) -> str:
    """仅扫描生成段（模块 A 起）；无模块标记时退化为全文。"""
    index = text.find("模块 A")
    return text[index:] if index >= 0 else text


def check_g5(text: str) -> dict[str, Any]:
    """G5：V-x 四要素齐全、复跑 >=3、模糊词命中 = 0。"""
    violations: list[str] = []
    v_rows = [line for line in text.splitlines() if re.match(r"^\|\s*V-\d+", line)]
    if not v_rows:
        violations.append("无 V-x 验证项")
    for row in v_rows:
        cells = [cell.strip() for cell in row.split("|") if cell.strip()]
        if len(cells) < 6:
            violations.append(f"V-x 四要素不足: {cells[0] if cells else '?'}")
        if not re.search(r"\b([3-9]|\d{2,})\s*次|\b[3-9]\b", row):
            violations.append(f"V-x 复跑不足 3 次: {cells[0] if cells else '?'}")
    hits = [word for word in VAGUE_WORDS if word in generated_part(text)]
    if hits:
        violations.append(f"模糊词命中: {','.join(hits)}")
    ok = not violations
    return stage("G5", "量化与模糊词", ok, f"V-x={len(v_rows)} 模糊词={len(hits)}", violations)


def check_g6(text: str) -> dict[str, Any]:
    """G6：模块顺序严格递增；状态合法；D2 不得宣称闭环成立。"""
    violations: list[str] = []
    markers = ["模块 A", "模块 B", "模块 C", "表 D-1", "闭环判定"]
    positions = [text.find(marker) for marker in markers]
    for index, position in enumerate(positions):
        if position < 0:
            violations.append(f"顺序标记缺失: {markers[index]}")
    if all(p >= 0 for p in positions) and positions != sorted(positions):
        violations.append("模块顺序非严格递增")
    rows = d1_rows(text)
    if not rows:
        violations.append("表 D-1 无数据行")
    states = [value for value in STATUS_VALUES if any(value in row for row in rows)]
    if not states:
        violations.append("状态取值非法")
    if "待确认" in states or "不适用" in states:
        if "闭环成立：" in text:
            violations.append("D2/D3 场景误宣闭环成立")
        if "闭环未成立" not in text and "待确认" in states:
            violations.append("D2 场景缺少闭环未成立声明")
    ok = not violations
    return stage("G6", "顺序与闭环", ok, f"状态={','.join(states)} 行数={len(rows)}", violations)


def check_g7(text: str) -> dict[str, Any]:
    """G7：每条 NEW-x 标注超出本闭环范围。"""
    violations: list[str] = []
    new_rows = [line for line in text.splitlines() if re.match(r"^\|\s*NEW-\d+", line)]
    for row in new_rows:
        if "超出本闭环范围" not in row:
            violations.append(f"NEW-x 未标注范围: {row[:40]}")
    return stage("G7", "范围封口", not violations, f"NEW-x={len(new_rows)}", violations)


def run_checks(text: str, body: str, expected_sha: str) -> dict[str, Any]:
    """执行 G0–G7 全阶段并返回机器可读报告。"""
    stages = [
        check_g0(text),
        check_g1(body, expected_sha),
        check_g2(text),
        check_g3(text),
        check_g4(text),
        check_g5(text),
        check_g6(text),
        check_g7(text),
    ]
    passed = sum(1 for item in stages if item["status"] == "PASS")
    return {
        "verdict": "PASS" if passed == len(stages) else "BLOCK",
        "stages_pass": passed,
        "stages_total": len(stages),
        "stages": stages,
    }


# --- Agent 委托专项扩展（P3 ST-24 / S-15；独立函数，G0–G7 主路径零修改） ---
DELEGATION_KEYWORDS: tuple[str, ...] = ("TaskRequest", "TaskResponse")
DELEGATION_CHAIN_ELEMENTS: tuple[str, ...] = ("delegate_gates", "深度上限", "budget_ref")
DELEGATION_ROW_RE = re.compile(r"^\|\s*(SUB-\d+|D-\d+)")
STATUS_TOKENS: tuple[str, ...] = ("已解决", "待确认", "不适用")


def validate_agent_delegation_closed_loop(target_text: str) -> dict[str, Any]:
    """识别含 TaskRequest/TaskResponse 契约的闭环文档并专项校验委托链.

    专项校验两阶段：
    - D1 委托链三要素：delegate_gates / 深度上限 / budget_ref 引用齐全；
    - D2 D-1 委托场景行覆盖：表 D-1 含委托场景行且状态取值合法。

    不含委托契约的文档返回 NOT_APPLICABLE（退出码 0，向后兼容单技能模式）。
    """
    stages: list[dict[str, Any]] = []
    has_contract = any(key in target_text for key in DELEGATION_KEYWORDS)
    if not has_contract:
        stages.append(stage(
            "D0", "委托契约识别", True,
            "文档不含 TaskRequest/TaskResponse 契约，跳过专项校验", [],
        ))
        return {
            "verdict": "NOT_APPLICABLE",
            "stages_pass": 1,
            "stages_total": 1,
            "stages": stages,
        }

    violations: list[str] = []
    for element in DELEGATION_CHAIN_ELEMENTS:
        if element not in target_text:
            violations.append(f"委托链要素缺失: {element}")
    stages.append(stage(
        "D1", "委托链三要素", not violations,
        f"要素={len(DELEGATION_CHAIN_ELEMENTS)}", violations,
    ))

    violations = []
    d1_rows = [line for line in target_text.splitlines() if DELEGATION_ROW_RE.match(line)]
    delegation_rows = [row for row in d1_rows if "委托" in row]
    if not delegation_rows:
        violations.append("表 D-1 无委托场景行")
    for row in delegation_rows:
        if not any(token in row for token in STATUS_TOKENS):
            violations.append(f"委托场景行状态缺失: {row[:40]}")
    stages.append(stage(
        "D2", "D-1 委托场景覆盖", not violations,
        f"D-1 行={len(d1_rows)} 委托行={len(delegation_rows)}", violations,
    ))

    passed = sum(1 for item in stages if item["status"] == "PASS")
    return {
        "verdict": "PASS" if passed == len(stages) else "BLOCK",
        "stages_pass": passed,
        "stages_total": len(stages),
        "stages": stages,
    }


def main(argv: list[str] | None = None) -> int:
    """CLI 入口；返回进程退出码。"""
    parser = argparse.ArgumentParser(description="问题解决闭环对齐校验器（G0–G7）")
    parser.add_argument("--root", default=".", help="仓库根目录")
    parser.add_argument("--target", required=True, help="待校验方案文档路径")
    parser.add_argument("--json", dest="json_out", default="", help="JSON 报告输出路径（可选）")
    parser.add_argument(
        "--mode", choices=("single", "delegation"), default="single",
        help="校验模式：single=单技能闭环（G0–G7，默认）；delegation=Agent 委托专项",
    )
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    try:
        spec_text = (root / SPEC_REL).read_text(encoding="utf-8")
        prompt_text = (root / PROMPT_REL).read_text(encoding="utf-8")
        target_path = Path(args.target)
        if not target_path.is_absolute():
            target_path = root / target_path
        text = target_path.read_text(encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(f"[closed-loop-gate] STRUCTURE ERROR: {exc}", file=sys.stderr)
        return 2

    if args.mode == "delegation":
        report = validate_agent_delegation_closed_loop(text)
    else:
        body = extract_template_body(prompt_text)
        expected_sha = recorded_sha(spec_text)
        report = run_checks(text, body, expected_sha)
    report["target"] = str(target_path)
    if args.json_out:
        out = Path(args.json_out)
        if not out.is_absolute():
            out = root / out
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8", newline="\n")
    print(f"[closed-loop-gate] {report['verdict']} | "
          f"stages={report['stages_pass']}/{report['stages_total']}")
    for item in report["stages"]:
        if item["status"] != "PASS":
            print(f"  - {item['stage']} {item['name']}: {item['detail']}")
            for violation in item["violations"]:
                print(f"      {violation}")
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
