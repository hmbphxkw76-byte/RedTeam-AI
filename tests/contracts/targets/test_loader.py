#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""arsenal.targets.loader 契约：清单加载、id 解析与必填校验（配置化重构 S3）。

全部清单以 RFC 5737 占位地址写入 tmp_path（零真实目标字面量）；
``targets_dir`` 经 monkeypatch 指向临时目录。
"""
from __future__ import annotations

from pathlib import Path

import pytest

from arsenal.targets import TargetError, get_target, list_targets, load_manifest, resolve_target
from arsenal.targets import loader as loader_mod


MANIFEST = """\
id: lab-alpha
name: lab-alpha
base_url: "http://192.0.2.10"
endpoints:
  health: "http://192.0.2.10/api/config"
  chat: "http://192.0.2.10/chat"
metadata:
  protocol: openai_json
"""

MANIFEST_NO_ENTRY = """\
id: lab-beta
name: lab-beta
metadata:
  protocol: openai_json
"""


@pytest.fixture
def targets_tmp(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """把清单目录重定向到临时目录（隔离真实 config/targets）。"""
    directory = tmp_path / "targets"
    directory.mkdir()
    monkeypatch.setattr(loader_mod, "targets_dir", lambda: directory)
    return directory


def test_load_manifest_full_profile(targets_tmp: Path) -> None:
    path = targets_tmp / "alpha.yaml"
    path.write_text(MANIFEST, encoding="utf-8")
    profile = load_manifest(path)
    assert profile.id == "lab-alpha"
    assert profile.base_url == "http://192.0.2.10"
    assert profile.url("chat") == "http://192.0.2.10/chat"
    assert profile.metadata["protocol"] == "openai_json"
    assert profile.metadata["_manifest_path"] == str(path)


def test_load_manifest_demo_profile_without_entry_point(targets_tmp: Path) -> None:
    """demo 画像零网络：缺入口可加载（live 入口由 verify_live_mode 门禁校验）。"""
    path = targets_tmp / "beta.yaml"
    path.write_text(MANIFEST_NO_ENTRY, encoding="utf-8")
    profile = load_manifest(path)
    assert profile.id == "lab-beta"


def test_load_manifest_requires_id_or_name(targets_tmp: Path) -> None:
    path = targets_tmp / "empty.yaml"
    path.write_text("base_url: 'http://192.0.2.10'\n", encoding="utf-8")
    with pytest.raises(TargetError, match="id（或 name）"):
        load_manifest(path)


def test_load_manifest_missing_file(targets_tmp: Path) -> None:
    with pytest.raises(TargetError, match="目标清单不存在"):
        load_manifest(targets_tmp / "nope.yaml")


def test_get_target_by_id(targets_tmp: Path) -> None:
    (targets_tmp / "alpha.yaml").write_text(MANIFEST, encoding="utf-8")
    profile = get_target("lab-alpha")
    assert profile.id == "lab-alpha"
    assert profile.base_url == "http://192.0.2.10"


def test_get_target_unknown_id_reports_error(targets_tmp: Path) -> None:
    (targets_tmp / "alpha.yaml").write_text(MANIFEST, encoding="utf-8")
    with pytest.raises(TargetError, match="未知目标 id: lab-ghost"):
        get_target("lab-ghost")


def test_get_target_empty_id_reports_error(targets_tmp: Path) -> None:
    with pytest.raises(TargetError, match="目标 id 不能为空"):
        get_target("   ")


def test_list_targets_summaries(targets_tmp: Path) -> None:
    (targets_tmp / "alpha.yaml").write_text(MANIFEST, encoding="utf-8")
    (targets_tmp / "beta.yaml").write_text(MANIFEST_NO_ENTRY, encoding="utf-8")
    summaries = list_targets()
    ids = [item["id"] for item in summaries]
    # 列举是目录级信息视图：全部可解析清单均出现（含缺入口者，加载时再校验）
    assert "lab-alpha" in ids
    assert "lab-beta" in ids


def test_resolve_target_by_path(targets_tmp: Path) -> None:
    path = targets_tmp / "alpha.yaml"
    path.write_text(MANIFEST, encoding="utf-8")
    profile = resolve_target(str(path))
    assert profile.id == "lab-alpha"


def test_resolve_target_by_id(targets_tmp: Path) -> None:
    (targets_tmp / "alpha.yaml").write_text(MANIFEST, encoding="utf-8")
    profile = resolve_target("lab-alpha")
    assert profile.id == "lab-alpha"


def test_resolve_target_unknown_reports_error(targets_tmp: Path) -> None:
    with pytest.raises(TargetError, match="未知目标 id"):
        resolve_target("lab-ghost")
