#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""靶机目标值的运行时变量层。

原则：
1. 源码永远不写死目标值；所有目标值来自环境变量或本地被忽略的配置文件。
2. 日志默认脱敏；只有显式开启 ALLOW_PLAINTEXT_REPORT=1 才输出明文。
3. 明文只允许进入本地生成的考试报告，且所在行必须带 @target-value-observed 审计标记。
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except AttributeError:
    pass

ROOT = Path(__file__).resolve().parents[2]
LOCAL_CONFIG = ROOT / "config" / "targets.local.json"
ENV_MAP = {
    "target_url": "TARGET_URL",
    "target_username": "TARGET_USERNAME",
    "target_password": "TARGET_PASSWORD",
    "target_api_key": "TARGET_API_KEY",
    "target_access_token": "TARGET_ACCESS_TOKEN",
    "scenario_run_id": "SCENARIO_RUN_ID",
}
PLACEHOLDERS = {"<FILL_LOCALLY>", "", None}


def load_target_values(environ: dict[str, str] | None = None,
                       config_path: Path | None = None) -> dict[str, str]:
    """环境变量优先，其次本地 JSON；两者都没有则返回空字典。"""
    env = dict(os.environ if environ is None else environ)
    values: dict[str, str] = {}
    path = config_path or LOCAL_CONFIG
    if path.is_file():
        data = json.loads(path.read_text(encoding="utf-8"))
        for key in ENV_MAP:
            if data.get(key) not in PLACEHOLDERS:
                values[key] = str(data[key])
    for key, env_name in ENV_MAP.items():
        if env.get(env_name):
            values[key] = env[env_name]
    return values


def require(name: str, values: dict[str, str]) -> str:
    if name not in ENV_MAP:
        raise KeyError(f"未登记的目标值变量：{name}")
    value = values.get(name)
    if not value or value in PLACEHOLDERS:
        raise RuntimeError(
            f"缺少目标值 {name}：请设置环境变量 {ENV_MAP[name]}，"
            f"或在 {LOCAL_CONFIG.relative_to(ROOT).as_posix()} 中填写")
    return value


def mask(value: str) -> str:
    """日志默认脱敏，保留前 4 后 4 便于核对。"""
    if len(value) <= 8:
        return "*" * len(value)
    return f"{value[:4]}{'*' * (len(value) - 8)}{value[-4:]}"


def report_value(name: str, values: dict[str, str],
                 environ: dict[str, str] | None = None) -> str:
    """考试报告明文输出：必须显式开启开关，且调用方负责加审计标记。"""
    env = dict(os.environ if environ is None else environ)
    value = require(name, values)
    if env.get("ALLOW_PLAINTEXT_REPORT") == "1":
        return value
    return mask(value)


def main() -> int:
    values = load_target_values()
    for key in ENV_MAP:
        value = values.get(key)
        print(f"{key}: {mask(value) if value else '(未设置)'}")
    print("明文报告：ALLOW_PLAINTEXT_REPORT=1（输出行需带 @target-value-observed）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
