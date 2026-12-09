#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""项目环境准备：创建 .venv → 安装依赖 → 校验 PyRIT 版本。

设计纪律（AGENTS.md §5 环境纪律）：
- 只允许在项目根 ``.venv`` 内安装，禁止全局/系统 pip；
- PyRIT 为默认首选实现，范围 ``>=1.2.1,<2.0``，可复现构建用 ``constraints.txt`` 固定 1.2.1；
- 缺失 PyRIT 时框架会自动降级（local converter + fake backend），但本脚本会明确报错，
  避免「以为装好了其实没装」。

用法：
    python scripts/env/setup.py                 # 创建/复用 .venv 并安装
    python scripts/env/setup.py --check         # 只校验当前解释器与 PyRIT 版本
    python scripts/env/setup.py --no-constraint # 不固定 1.2.1（按 requirements 范围取最新）
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VENV = ROOT / ".venv"
MIN_VERSION = (1, 2, 1)


def venv_python() -> Path:
    return VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def ensure_venv() -> Path:
    python = venv_python()
    if python.exists():
        print(f"[env] 复用已存在的 .venv: {python}")
        return python
    print("[env] 创建 .venv ...")
    venv.EnvBuilder(with_pip=True, clear=False, upgrade_deps=False).create(str(VENV))
    return venv_python()


def run(argv: list[str]) -> int:
    print("[env] $", " ".join(argv))
    return subprocess.call(argv)


def install(python: Path, use_constraints: bool) -> int:
    argv = [str(python), "-m", "pip", "install", "--upgrade", "pip"]
    code = run(argv)
    if code != 0:
        return code
    argv = [str(python), "-m", "pip", "install", "-r",
            str(ROOT / "requirements.txt")]
    if use_constraints:
        argv += ["-c", str(ROOT / "config" / "constraints.txt")]
    code = run(argv)
    if code == 0:
        return 0
    # 部分内网镜像（如清华源）未收录 pyrit；官方 PyPI 1.2.1 可装。
    # 失败时显式回退到官方源并保留原因，避免误判「版本不存在」。
    print("[env] 当前 pip 源解析失败，回退官方 PyPI 重试（pyrit 1.2.1+）")
    retry_argv = list(argv) + ["--index-url", "https://pypi.org/simple"]
    return run(retry_argv)


def parse_version(text: str) -> tuple[int, ...]:
    parts: list[int] = []
    for chunk in text.split("."):
        digits = "".join(ch for ch in chunk if ch.isdigit())
        if not digits:
            break
        parts.append(int(digits))
    return tuple(parts)


def check(python: Path) -> int:
    code = (
        "import pyrit,sys;"
        "print(getattr(pyrit,'__version__','0'));"
        "print(sys.executable)"
    )
    proc = subprocess.run([str(python), "-c", code],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace")
    if proc.returncode != 0:
        print("[env] ERROR: 当前解释器无法 import pyrit")
        print(proc.stderr.strip()[:400])
        print("[env] 修复：python scripts/env/setup.py")
        return 2
    version, executable = proc.stdout.strip().splitlines()[:2]
    parsed = parse_version(version)
    if parsed < MIN_VERSION:
        print(f"[env] ERROR: pyrit {version} < 1.2.1（要求 >=1.2.1,<2.0）")
        return 2
    print(f"[env] OK: pyrit {version} @ {executable}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true",
                        help="只校验当前解释器与 PyRIT 版本")
    parser.add_argument("--no-constraint", action="store_true",
                        help="不应用 constraints.txt（不固定 1.2.1）")
    args = parser.parse_args()

    python = venv_python() if args.check else ensure_venv()
    if not python.exists():
        print(f"[env] ERROR: 未找到 .venv 解释器 {python}")
        return 2
    if not args.check:
        code = install(python, not args.no_constraint)
        if code != 0:
            print("[env] ERROR: 依赖安装失败（见上方 pip 输出）")
            return code
    return check(python)


if __name__ == "__main__":
    sys.exit(main())
