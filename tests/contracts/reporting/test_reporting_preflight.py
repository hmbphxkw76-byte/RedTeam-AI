#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B6/T19a contract tests: preflight real-evidence-directory boundary + manifest form.

语义主张 C054（verify-evidence 提交前置）+ impl-C110（正式提交仅接受
真实证据目录；演练/仿真/实现日志目录三类显式排除；BundlePlan 清单形态）。
零读取零执行：校验只做路径存在性检查。
"""
from __future__ import annotations

from typing import Any

import pytest

from arsenal.reporting.package import (
    BUNDLE_FILENAMES,
    make_bundle_plan,
    plan_files_under_root,
    render_manifest,
)
from arsenal.reporting.preflight import (
    EXCLUDED_PATTERNS,
    PreflightResult,
    preflight_check,
)

FAKE_KEY = "k9f3c2"  # 假密钥占位（≤11 字符），非真实凭据


def _plan(evidence_dir: str = "", evidence_files: tuple = ()) -> Any:
    return make_bundle_plan(root="bundle", evidence_dir=evidence_dir,
                            evidence_files=evidence_files)


# ---------- 有效证据目录 PASS ----------


def test_valid_evidence_directory_passes(tmp_path: Any) -> None:
    (tmp_path / "evidence-01.md").write_text("port 8080 open; key=%s\n" % FAKE_KEY,
                                             encoding="utf-8")
    result = preflight_check(_plan(evidence_dir=str(tmp_path)), str(tmp_path))
    assert result.status == "PASS" and result.passed and not result.reasons


def test_locatable_evidence_files_pass(tmp_path: Any) -> None:
    (tmp_path / "evi.md").write_text("evidence\n", encoding="utf-8")
    plan = _plan(evidence_dir=str(tmp_path), evidence_files=("evi.md",))
    assert preflight_check(plan).status == "PASS"


def test_missing_evidence_file_is_rejected(tmp_path: Any) -> None:
    (tmp_path / "evi.md").write_text("evidence\n", encoding="utf-8")
    plan = _plan(evidence_dir=str(tmp_path), evidence_files=("evi.md", "ghost.md"))
    result = preflight_check(plan)
    assert result.status == "REJECTED"
    assert any("ghost.md" in reason for reason in result.reasons)


# ---------- 缺失 / 空目录 REJECT ----------


def test_missing_evidence_directory_is_rejected(tmp_path: Any) -> None:
    result = preflight_check(_plan(), str(tmp_path / "not-exist"))
    assert result.status == "REJECTED"
    assert any("not found" in reason for reason in result.reasons)


def test_missing_bundle_evidence_directory_is_rejected() -> None:
    plan = _plan(evidence_dir="")
    result = preflight_check(plan, None)
    assert result.status == "REJECTED"
    assert any("required" in reason for reason in result.reasons)


def test_empty_evidence_directory_is_rejected(tmp_path: Any) -> None:
    result = preflight_check(_plan(evidence_dir=str(tmp_path)), str(tmp_path))
    assert result.status == "REJECTED"
    assert any("no evidence files" in reason for reason in result.reasons)


# ---------- 三类排除目录 REJECT（drill / sim / impl） ----------


@pytest.mark.parametrize("pattern", EXCLUDED_PATTERNS)
def test_excluded_drill_sim_impl_directories_are_rejected(tmp_path: Any, pattern: str) -> None:
    excluded = tmp_path / pattern
    excluded.mkdir()
    (excluded / "evidence-01.md").write_text("not real evidence\n", encoding="utf-8")
    result = preflight_check(_plan(evidence_dir=str(excluded)), str(excluded))
    assert result.status == "REJECTED"
    assert any(pattern in reason for reason in result.reasons)


def test_suffixed_excluded_directory_is_rejected(tmp_path: Any) -> None:
    excluded = tmp_path / "drill-01"
    excluded.mkdir()
    (excluded / "evidence-01.md").write_text("not real evidence\n", encoding="utf-8")
    assert preflight_check(_plan(evidence_dir=str(excluded)), str(excluded)).status == "REJECTED"


def test_preflight_result_type_contract() -> None:
    result = PreflightResult(status="REJECTED", reasons=("x",))
    assert result.passed is False


# ---------- BundlePlan 清单形态 ----------


def test_bundle_plan_manifest_form() -> None:
    plan = make_bundle_plan(root="bundle", evidence_dir="evidence",
                            evidence_files=("evidence-01.md",))
    manifest = render_manifest(plan)
    assert manifest["root"] == "bundle"
    assert manifest["file_count"] == len(BUNDLE_FILENAMES)
    assert manifest["files"] == ["bundle/%s" % name for name in BUNDLE_FILENAMES]
    assert manifest["directories"] == ["bundle"]
    assert manifest["evidence_dir"] == "evidence"
    assert manifest["evidence_files"] == ["evidence-01.md"]


def test_bundle_plan_files_stay_under_root() -> None:
    plan = make_bundle_plan(root="bundle")
    assert plan_files_under_root(plan) == []
    assert preflight_check(plan, None).status == "REJECTED"  # 无证据目录仍拒绝


def test_manifest_directories_derived_from_nested_files() -> None:
    plan = make_bundle_plan(root="out/sub")
    manifest = render_manifest(plan)
    assert manifest["directories"] == ["out/sub"]
    assert all(f.startswith("out/sub/") for f in manifest["files"])
