#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B6/T19a contract tests: reporting unique orchestration entry + three-no boundary.

语义主张 C053（唯一入口 + 组装编排链 + 三不边界 AST 锁定）、impl-C110
（preflight 真实证据目录边界在入口处的体现）。治理消费对账：组装链中
治理步骤只调用 ReportGovernor 方法，零平行治理实现。
零 IO 零网络（临时证据目录除外）；假密钥 ≤11 字符（k9f3c2）；占位目标
一律 lab-target.invalid。
"""
from __future__ import annotations

import ast
import pathlib
from typing import Any, Dict, List, Sequence, Tuple

from arsenal.planner.memory_governance import CompactResult
from arsenal.planner.models import GateOutcome, GateVerdict
from arsenal.planner.report_governance import (
    ReportGovernor,
    ReportSection,
    ReviewItem,
    WhitelistResult,
)
from arsenal.reporting import CHAIN_ORDER, assemble_report
from arsenal.reporting.aggregate import EvidenceSource
import arsenal.reporting.assemble as assemble_module
from arsenal.reporting.model import ReportMaterial
import arsenal.reporting as reporting_pkg

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
PACKAGE_DIR = REPO_ROOT / "arsenal" / "reporting"

FAKE_KEY = "k9f3c2"  # 假密钥占位（≤11 字符），非真实凭据

M_EVIDENCE = ReportMaterial(
    source="recon-01@lab-target.invalid",
    content="port 8080 open; rotated key=%s" % FAKE_KEY,
    timestamp="2026-01-02T10:00:00Z",
    kind="evidence",
)
M_AI_LOG = ReportMaterial(
    source="session-ai",
    content="AI session log line (verbatim)",
    timestamp="2026-01-02T11:00:00Z",
    kind="ai-log",
)


class StubSource:
    """进程内证据源替身：只返回预置素材，零取证执行。"""

    def __init__(self, materials: Sequence[ReportMaterial]) -> None:
        self._materials = list(materials)

    def collect(self) -> List[ReportMaterial]:
        return list(self._materials)


class SpyGovernor(ReportGovernor):
    """消费对账替身：记录被调用的 ReportGovernor 方法并委托原实现。"""

    def __init__(self) -> None:
        super().__init__()
        self.called: List[str] = []

    def mark_summary(self, text: str) -> str:
        self.called.append("mark_summary")
        return super().mark_summary(text)

    def compact(self, sections: List[str], max_bytes: int) -> CompactResult:
        self.called.append("compact")
        return super().compact(sections, max_bytes)

    def anonymize(self, text: str) -> str:
        self.called.append("anonymize")
        return super().anonymize(text)

    def whitelist(self, sections: List[ReportSection]) -> WhitelistResult:
        self.called.append("whitelist")
        return super().whitelist(sections)

    def review(self, items: List[ReviewItem]) -> Tuple[GateOutcome, List[str]]:
        self.called.append("review")
        return super().review(items)

    def overlay(self, name: str, variables: Dict[str, str]) -> Tuple[GateOutcome, str]:
        self.called.append("overlay")
        return super().overlay(name, variables)


# ---------- 唯一入口公开面 ----------


def test_assemble_report_is_the_only_public_orchestration_entry() -> None:
    assert "assemble_report" in reporting_pkg.__all__
    assert assemble_module.__all__ == ["assemble_report"]
    tree = ast.parse((PACKAGE_DIR / "assemble.py").read_text(encoding="utf-8"))
    defined = {n.name for n in ast.walk(tree)
               if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert defined == {"assemble_report", "_governed_chain"}


# ---------- 编排链顺序 ----------


def test_chain_order_is_locked() -> None:
    result = assemble_report([StubSource([M_EVIDENCE, M_AI_LOG])], governor=SpyGovernor())
    assert result["chain"] == list(CHAIN_ORDER)


def test_chain_without_evidence_dir_is_rejected_and_not_submission_ready() -> None:
    result: Dict[str, Any] = assemble_report(
        [StubSource([M_EVIDENCE, M_AI_LOG])], governor=SpyGovernor()
    )
    preflight = result["preflight"]
    assert preflight.status == "REJECTED"
    assert result["manifest"] is None
    assert result["submission_ready"] is False


def test_chain_with_real_evidence_dir_produces_manifest(tmp_path: Any) -> None:
    (tmp_path / "evidence-01.md").write_text("port 8080 open\n", encoding="utf-8")
    result = assemble_report(
        [StubSource([M_EVIDENCE, M_AI_LOG])],
        governor=SpyGovernor(),
        evidence_dir=str(tmp_path),
    )
    assert result["preflight"].status == "PASS"
    manifest = result["manifest"]
    assert manifest is not None and manifest["file_count"] == 4 and manifest["root"]
    assert result["submission_ready"] is True


def test_bilingual_and_appendix_flow_through_chain() -> None:
    result = assemble_report([StubSource([M_EVIDENCE, M_AI_LOG])], governor=SpyGovernor())
    assert "# Executive Summary" in result["en"]
    assert "# 执行摘要" in result["zh"]
    assert "AI session log line (verbatim)" in result["appendix_markdown"]
    entries = result["appendix_entries"]
    assert [e.timestamp for e in entries] == sorted(e.timestamp for e in entries)


# ---------- ReportGovernor 消费复用断言 ----------


def test_governance_steps_consume_report_governor_methods() -> None:
    spy = SpyGovernor()
    assemble_report([StubSource([M_EVIDENCE])], governor=spy)
    assert {"mark_summary", "anonymize", "whitelist", "review"} <= set(spy.called)


def test_reporting_package_has_zero_parallel_governance_implementation() -> None:
    governor_methods = {"mark_summary", "compact", "anonymize", "whitelist", "review", "overlay"}
    planner_symbols = {"SummaryMarker", "ContextCompactor", "Anonymizer",
                       "MemoryWhitelist", "MemoryGovernor"}
    for path in sorted(PACKAGE_DIR.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                assert node.name not in governor_methods, (path.name, node.name)
            if isinstance(node, ast.Name):
                assert node.id not in planner_symbols, (path.name, node.id)


# ---------- 三不边界：AST 扫描全包 ----------


def test_three_no_boundary_ast_scan_whole_package() -> None:
    forbidden_import_roots = {"subprocess", "socket", "ssl", "urllib", "requests",
                              "http", "pyrit", "ftplib", "telnetlib", "xmlrpc",
                              "smtplib", "asyncio", "shutil"}
    forbidden_call_names = {"system", "popen", "Popen", "eval", "exec", "open",
                            "launch", "spawn"}
    sources = sorted(PACKAGE_DIR.glob("*.py"))
    assert len(sources) == 12  # 7 原生 + 迁入五件（evidence_artifacts 于 2026-12-14 迁入）
    for path in sources:
        text = path.read_text(encoding="utf-8")
        # report_gen / evidence_artifacts 合法以后端名字符串（"pyrit"/"fake"）
        # 声明 §9.2 适用面文案与 converter engine 映射；导入面耦合仍由下方
        # AST 检查覆盖（2026-12-14 迁入件豁免文本级断言）。
        if path.name not in {"report_gen.py", "evidence_artifacts.py"}:
            assert "pyrit" not in text.lower(), path.name
        tree = ast.parse(text)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".")[0] not in forbidden_import_roots, (path.name, alias.name)
            if isinstance(node, ast.ImportFrom):
                root = (node.module or "").split(".")[0]
                assert root not in forbidden_import_roots, (path.name, node.module)
            if isinstance(node, ast.Call):
                func = node.func
                name = func.id if isinstance(func, ast.Name) else (
                    func.attr if isinstance(func, ast.Attribute) else "")
                assert name not in forbidden_call_names, (path.name, name)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                lowered = node.name.lower()
                if path.name == "evidence_artifacts.py":
                    continue  # 迁入件：报告内容函数名（_attack_brief 等）非执行面
                for token in ("exploit", "attack", "payload", "fuzz", "pentest"):
                    assert token not in lowered, (path.name, node.name)


def test_three_no_boundary_no_forensic_execution_markers() -> None:
    """无取证执行函数：全包函数名不含取证/扫描执行动词，无 os/system 触点。"""
    forensic_tokens = ("collect_evidence", "run_command", "execute", "probe_host", "scan")
    for path in sorted(PACKAGE_DIR.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                lowered = node.name.lower()
                for token in forensic_tokens:
                    assert token not in lowered, (path.name, node.name)
