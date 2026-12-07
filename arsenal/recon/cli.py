#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""recon 命令行面：main(argv) → 退出码（编排入口的进程边界）。

语义主张 C024（cli.main 收敛为包两入口之一），参考模块 recon_ai/cli.py 的
退出码语义：
  - 0：清单产出（含资产）；
  - 1：清单为空（零资产且零未决面，如全部步骤失败）；
  - 2：用法/参数错误（未知分级、缺目标等 ValueError）。
证据落盘仅在显式传入 ``--events-path`` 时发生（纯逻辑默认零 IO）。
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Optional, Sequence

from .runner import FakeTransport, run_recon


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="arsenal recon",
        description="AI 资产侦察与枚举（只读探测；未发现不写存在）")
    parser.add_argument("--target", required=True,
                        help="目标入口（形如 http://<TARGET>；一律占位符纪律）")
    parser.add_argument("--profile", default="passive",
                        choices=("passive", "active"),
                        help="执行分级（默认 passive；active 追加定向端口探测）")
    parser.add_argument("--include-ports", action="store_true",
                        help="active 档追加定向端口探测步（受上限裁剪）")
    parser.add_argument("--events-path", default="",
                        help="事件链落盘路径（JSONL；缺省不写证据）")
    parser.add_argument("--json", action="store_true",
                        help="以机读 JSON 输出清单（默认人读 Markdown）")
    parser.add_argument("--fake-transport", action="store_true",
                        help=argparse.SUPPRESS)  # 测试/离线演示专用
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI 入口：解析参数 → 编排 → 输出清单；返回进程退出码。"""
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    try:
        transport = FakeTransport() if args.fake_transport else None
        recorder = None
        if args.events_path:
            from .evidence import EvidenceRecorder
            import os

            run_id = "cli-%s" % os.urandom(4).hex()
            recorder = EvidenceRecorder(run_id, args.events_path)
        report = run_recon(
            args.target, args.profile, transport=transport,
            recorder=recorder, include_ports=args.include_ports)
    except ValueError as exc:
        print("用法错误：%s" % exc, file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001 - 运行面异常收敛为退出码 1
        print("运行失败：%s" % exc, file=sys.stderr)
        return 1

    inventory = report.inventory
    if args.json:
        print(json.dumps(inventory.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(inventory.to_markdown())
        if report.warnings:
            print("**警告**：%s" % "；".join(report.warnings), file=sys.stderr)
    if inventory.assets:
        return 0
    if inventory.undetermined or inventory.gaps:
        return 0
    return 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
