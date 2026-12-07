#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""命令行面：argparse 参数面 + main(argv) → 退出码（进程边界）。

语义主张 C043（main 收敛为包三入口之一），参考模块 attack_infra/cli.py 的
退出码语义：
  - 0：计划产出且无阻断项；
  - 1：运行失败 / 存在 BLOCKED 或 AUTH_REQUIRED 结论；
  - 2：用法/参数错误（缺目标、越白名单、未知目标面）。
零真实执行纪律：缺省装配 ``ProductionCommand``（真实云 CLI 调用默认拒绝），
``--dry-run`` 只打印执行计划、零命令执行。
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Optional, Sequence

from .model import ALL_SURFACES, InfraPlan, ProductionCommand, RunContext
from .runner import exit_code, run_all
from .scope import DEFAULT_TARGET, normalize_target


def build_parser() -> argparse.ArgumentParser:
    """CLI 参数面：--target / --surface / --json / --dry-run。"""
    parser = argparse.ArgumentParser(
        prog="arsenal infrastructure",
        description="AI 基础设施与部署利用执行器（只读枚举优先；命令经 ctx.command 唯一缝）")
    parser.add_argument("--target", required=True,
                        help="演练目标（占位靶机形如 %s）" % DEFAULT_TARGET)
    parser.add_argument("--surface", action="append", choices=ALL_SURFACES,
                        help="仅执行指定目标面（可重复）；缺省执行全部五面")
    parser.add_argument("--allow-active", action="store_true",
                        help="开启主动动作（须配 --allow-scope-expansion，否则被范围闸门阻断）")
    parser.add_argument("--allow-scope-expansion", action="store_true",
                        help="扩权授权（主动动作放行的前置条件）")
    parser.add_argument("--dry-run", action="store_true",
                        help="只打印执行计划，不装配命令缝、零执行")
    parser.add_argument("--json", action="store_true", help="以机读 JSON 输出计划")
    return parser


def _render(plan: InfraPlan, as_json: bool) -> str:
    if as_json:
        return json.dumps(plan.to_dict(), ensure_ascii=False, indent=2)
    lines = ["### 目标 %s（目标面：%s）" % (plan.target, ", ".join(plan.surfaces))]
    for note in plan.notes:
        lines.append("注：%s" % note)
    for finding in plan.findings:
        lines.append("- [%s/%s] %s（%s）%s" % (
            finding.surface, finding.outcome, finding.summary,
            finding.reason or "-", "；指纹 %d 条" % len(finding.fingerprints)
            if finding.fingerprints else ""))
    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI 入口：解析参数 → 范围校验 → 编排 → 输出计划；返回进程退出码。"""
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    try:
        target = normalize_target(args.target)
    except ValueError as exc:
        print("用法错误：%s" % exc, file=sys.stderr)
        return 2
    surfaces = tuple(args.surface) if args.surface else ALL_SURFACES
    if args.dry_run:
        print("执行计划（未装配命令缝，零执行）：target=%s surfaces=%s"
              % (target, ",".join(surfaces)))
        return 0
    ctx = RunContext(
        target=target,
        command=ProductionCommand(),
        surfaces=surfaces,
        allow_active=bool(args.allow_active),
        allow_scope_expansion=bool(args.allow_scope_expansion),
    )
    try:
        plan = run_all(ctx)
    except NotImplementedError as exc:
        print("运行失败：%s" % exc, file=sys.stderr)
        return 1
    except ValueError as exc:
        print("用法错误：%s" % exc, file=sys.stderr)
        return 2
    print(_render(plan, as_json=args.json))
    return exit_code(plan)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
