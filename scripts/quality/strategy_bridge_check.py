# -*- coding: utf-8 -*-
"""AR-06: crescendo/tap 桥接面离线可用性验证（不执行 live 攻击）。"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Callable

STRATEGIES = ("naive", "crescendo", "tap")


def check_ladder(ladder: list[str], resolver: Callable[[str], bool]) -> dict[str, Any]:
    """resolver 由调用方注入；无 PyRIT 时返回 False → unimplemented（不冒充真实执行）。"""
    statuses = {name: ("available" if resolver(name) else "unimplemented") for name in ladder}
    return {
        "ladder": list(ladder),
        "ladder_status": statuses,
        "contract_only": not any(value == "available" for value in statuses.values()),
        "note": "offline constructability check only; no live attack executed",
    }


def pyrit_resolver(name: str) -> bool:
    """PyRIT 桥接面构造器解析（仅判断可用性，不执行攻击）。"""
    try:
        import arsenal.backends.pyrit_backend as backend
        module = backend.load_pyrit()
        backend._resolve_orchestration(module)
        return True
    except Exception:
        return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AR-06 PyRIT strategy bridge check")
    parser.add_argument("--out", default=".planning/reports/strategy-bridge.json", help="JSON output")
    args = parser.parse_args(argv)
    report = check_ladder(list(STRATEGIES), pyrit_resolver)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"[strategy-bridge] {report['ladder_status']} contract_only={report['contract_only']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
