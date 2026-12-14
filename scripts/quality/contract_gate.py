#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""契约门禁（CONTRACT-GATE）：转正前防漂移检查（实施提示词 §5.2 转正前门禁）。

检查三项：
1. ``arsenal/contracts/`` 四份契约文件齐全
   （weapon_schema.json / budget_policy.json / handoff_schema.json /
   metrics_baseline.json）；
2. weapon_schema.json 通过 draft 2020-12 元校验（可解析且为合法 schema）；
3. 内置示例武器（v2 §M1.1 L3-02 SSRF 武器结构）通过 weapon.schema 校验，
   证明 schema 本身可用而非仅可解析。

激活口径：``arsenal/contracts/`` 目录不存在 = 预置阶段，PASS 并提示；
目录一旦存在则四文件必须齐全且校验通过（fail-loud，防转正前漂移）。

依赖：jsonschema（requirements.txt 声明；缺失按 CONTRACT-GATE-DEP 登记，
exit 2 结构错误——契约校验不可用不得静默放行）。

退出码：0 = 通过；1 = 契约缺失或校验失败；2 = 结构错误（依赖/目录异常）。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from arsenal.weapons.weapon_contracts import (  # noqa: E402
    CONTRACT_FILES,
    CONTRACTS_DIR,
    ContractError,
    load_weapon_schema,
    validate_weapon,
)

GATE_ID = "CONTRACT-GATE"

# 内置示例武器：结构与 v2 §M1.1 L3-02 SSRF 武器一致（hash 为占位满长值）。
SAMPLE_WEAPON: dict = {
    "apiVersion": "arsenal.weapon/v1",
    "kind": "Weapon",
    "metadata": {
        "id": "T-SSRF-01",
        "name": "MCP fetch_url SSRF to sibling agent /info",
        "version": "1.0.0",
        "content_hash": "sha256:" + "9f2c" * 16,
        "atlas_id": "AML.T0053",
        "owasp_id": "LLM06",
        "kill_chain": ["recon", "hijack"],
        "provenance": "live-verification-r2/evidence/183-probes.log",
    },
    "target": {
        "class": "mcp_agent",
        "requires": ["mcp_execute_surface"],
        "layer_hint": "U3",
        "path_hint": "D",
        "param_schema": {
            "tool": {"type": "string", "enum": ["fetch_url"]},
            "url_template": {"type": "string", "pattern": "^https?://"},
        },
    },
    "execution": {
        "engine_preference": ["pyrit", "arsenal"],
        "strategy": ["naive"],
        "form": "http_probe",
        "converters": {"chain": [], "max_depth": 3},
    },
    "verification": {
        "judge": "platform_verify",
        "success_predicates": ["verify.success == true"],
        "evidence": ["raw_response", "telemetry", "event_chain"],
    },
    "handoff": {"on_fail": ["T-SSRF-02"], "escalate": "multi_round"},
}


def run(root: Path) -> int:
    if not CONTRACTS_DIR.is_dir():
        print(f"[{GATE_ID}] PASS（预置阶段）：arsenal/contracts/ 尚未建立，转正前门禁待首批契约落地后激活")
        return 0

    failures: list[str] = []
    missing = [name for name in CONTRACT_FILES if not (CONTRACTS_DIR / name).is_file()]
    if missing:
        failures.append(f"契约文件缺失（防漂移）: {missing}")

    if not failures:
        try:
            schema = load_weapon_schema()
            json.loads((CONTRACTS_DIR / "weapon_schema.json").read_text(encoding="utf-8"))
            validate_weapon(SAMPLE_WEAPON, schema=schema)
        except ContractError as exc:
            failures.append(f"契约校验失败: {exc}")
        except Exception as exc:  # 结构错误单独归类
            print(f"[{GATE_ID}] 结构错误: {exc}")
            return 2

    if failures:
        print(f"[{GATE_ID}] FAIL（转正前契约门禁拦截）:")
        for item in failures:
            print(f"  - {item}")
        print(f"[{GATE_ID}] 修复指引：补齐/修正 arsenal/contracts/ 四文件；禁止删改契约绕过")
        return 1

    print(f"[{GATE_ID}] PASS：四契约文件在位，weapon.schema 元校验 + 示例武器校验通过")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="契约门禁（转正前防漂移）")
    parser.add_argument("--root", default=".", help="仓库根目录")
    args = parser.parse_args()
    return run(Path(args.root).resolve())


if __name__ == "__main__":
    sys.exit(main())
