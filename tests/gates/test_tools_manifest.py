"""tools_manifest ↔ 磁盘双向一致门（C081/C082；US-5/US-6）。

登记面（manifest → 磁盘）：每个登记 script/package 的 path 必须在磁盘存在；
script path 禁止重复登记；schema_version 必须为 1。
磁盘面（磁盘 → manifest）：scripts/**/*.py（排除 __init__.py 与 __pycache__）
必须全部登记。__init__.py 按 SSOT 惯例不入登记（包初始化文件由包条目承载，
目录包自身已在 packages/scripts 中登记），故磁盘扫描显式排除。
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = ROOT / "scripts" / "tools_manifest.json"


def _load_manifest() -> dict:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def _disk_python_scripts() -> set[str]:
    """扫描 scripts/**/*.py，排除 __init__.py 与 __pycache__（见模块 docstring）。"""
    found: set[str] = set()
    for path in sorted((ROOT / "scripts").rglob("*.py")):
        if "__pycache__" in path.parts or path.name == "__init__.py":
            continue
        found.add(path.relative_to(ROOT).as_posix())
    return found


def test_schema_version_is_1() -> None:
    data = _load_manifest()
    assert data.get("schema_version") == 1, "schema_version 必须为 1"


def test_registered_script_paths_exist() -> None:
    scripts = _load_manifest().get("scripts") or []
    assert scripts, "manifest scripts 登记区为空"
    missing = [
        entry["path"]
        for entry in scripts
        if not (ROOT / entry["path"]).is_file()
    ]
    assert not missing, f"登记脚本在磁盘不存在: {missing}"


def test_no_duplicate_registered_paths() -> None:
    data = _load_manifest()
    for section in ("scripts", "packages"):
        paths = [entry["path"] for entry in data.get(section) or []]
        duplicates = sorted({p for p in paths if paths.count(p) > 1})
        assert not duplicates, f"{section} 存在重复登记: {duplicates}"


def test_package_paths_exist() -> None:
    packages = _load_manifest().get("packages") or []
    assert packages, "manifest packages 登记区为空"
    missing = [
        entry["path"]
        for entry in packages
        if not (ROOT / entry["path"]).exists()
    ]
    assert not missing, f"登记包在磁盘不存在: {missing}"


def test_all_disk_scripts_registered() -> None:
    registered = {entry["path"] for entry in _load_manifest().get("scripts") or []}
    unregistered = sorted(_disk_python_scripts() - registered)
    assert not unregistered, (
        "磁盘脚本未登记（tools_manifest.json 是编译清单 SSOT，"
        "新增脚本必须先登记；__init__.py 按惯例排除）: "
        f"{unregistered}"
    )
