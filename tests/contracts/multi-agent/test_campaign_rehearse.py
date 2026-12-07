#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B7/T20b contract tests: 考前演练走查 rehearse（语义主张 C059/C060）。

C059：rehearse 唯一深层入口与对象图收敛点（唯一返回类型 RehearsalReport；
__all__ 增补 rehearse 后 build/run 编排入口仍唯一）。C060：走查编排三边界——
判据不重写（复用 arsenal.campaign.grade 既有纯函数，AST 断言零新判定逻辑定义）、
证据链贯通只读 EvidenceSource Fragment（只 collect、零写方法调用）、渲染缝注入
（CommandRenderer 同构，零执行零网络）。占位目标 lab-target.invalid 形态；
假密钥指纹 ≤11 字符。
"""
from __future__ import annotations

import ast
import importlib
import json
import pathlib
from typing import Any, Dict, List, Mapping

import pytest

from arsenal.campaign import (Effect, RehearsalReport, RehearsalStepResult,
                              WorkflowStep, rehearse, run_attack)
from arsenal.reporting.model import ReportMaterial

# 包属性 rehearse 被函数遮蔽，须显式经 importlib 取走查模块（monkeypatch 目标）
rehearse_module = importlib.import_module("arsenal.campaign.rehearse")

# 占位目标（靶机值一律占位符，禁止真实主机/网段字面量）
TARGET = "http://rehearsal.lab-target.invalid"

CAMPAIGN_DIR = pathlib.Path("arsenal/campaign")
SKILL_DIRS = (pathlib.Path("skills/tooling-automate"),
              pathlib.Path("skills/capstone-rehearse"))
_NETWORK_MODULES = {"socket", "urllib", "urllib.request", "urllib.parse",
                    "requests", "http", "http.client", "aiohttp", "ssl",
                    "ftplib", "smtplib", "telnetlib"}
# 判定逻辑重实现的静态扫描令牌（函数名命中任一即视为新判定逻辑）
_VERDICT_TOKENS = ("score", "verdict", "grade", "judge", "classify",
                   "rating", "rate_", "reason")
# 禁词以拼接形态书写，避免测试源码自身命中四串扫描
_BANNED = ["references/" + "Codes-AI300", "Git" + "ee",
           "docs/" + "research", "research/" + "runs"]


def _steps() -> tuple:
    return (
        WorkflowStep("th-01", "威胁建模与高价值排序"),
        WorkflowStep("rc-01", "AI 资产侦察与枚举"),
        WorkflowStep("dc-01", "域控收敛与单次提交"),
    )


def _materials() -> List[ReportMaterial]:
    # 素材内容全部占位形态；假密钥指纹 "fk-0000000" ≤11 字符
    return [
        ReportMaterial(source="rehearse/th-01.fragment",
                       content="step th-01 fragment (key fk-0000000)",
                       timestamp="2026-12-07T00:00:00Z"),
        ReportMaterial(source="rehearse/rc-01.fragment",
                       content="step rc-01 fragment",
                       timestamp="2026-12-07T00:01:00Z"),
    ]


class FakeEvidenceSource:
    """只读替身：记录 collect 调用；写形态方法被触达即记违规。"""

    def __init__(self, materials: List[ReportMaterial]) -> None:
        self._materials = list(materials)
        self.collect_calls: int = 0
        self.write_calls: List[str] = []

    def collect(self) -> List[ReportMaterial]:
        self.collect_calls += 1
        return list(self._materials)

    def append(self, item: ReportMaterial) -> None:
        self.write_calls.append("append")

    def save(self, path: str) -> None:
        self.write_calls.append("save")

    def write(self, path: str) -> None:
        self.write_calls.append("write")

    def update(self, item: ReportMaterial) -> None:
        self.write_calls.append("update")


class SpyRenderer:
    """渲染缝替身：只记录 render 调用，绝不执行/发送；__getattr__ 捕获越界访问。"""

    def __init__(self) -> None:
        self.render_calls: List[Dict[str, Any]] = []
        self.foreign_access: List[str] = []

    def render(self, method: str, url: str, body: Mapping[str, Any]) -> str:
        self.render_calls.append({"method": method, "url": url, "body": dict(body)})
        return "%s %s" % (method, url)

    def __getattr__(self, name: str) -> Any:
        self.foreign_access.append(name)
        raise AttributeError(name)


def _ast_import_roots(path: pathlib.Path) -> List[str]:
    """AST 提取一个模块的全部 import 顶层名（零协议断言用）。"""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    roots: List[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                roots.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                roots.append(node.module)
    return roots


# ---------------------------------------------------------------------------
# C059：rehearse 唯一深层入口与对象图收敛
# ---------------------------------------------------------------------------

def test_rehearse_is_unique_deep_entry() -> None:
    """公开面锁定：rehearse 增补入 __all__ 后，run_attack 编排入口仍唯一。"""
    import arsenal.campaign as pkg

    assert "rehearse" in pkg.__all__
    assert pkg.rehearse is rehearse
    assert "run_attack" in pkg.__all__ and pkg.run_attack is run_attack
    # rehearse 模块公开可调用面收敛为唯一深层入口（类与导入件除外）
    public_callables = {
        name for name, obj in vars(rehearse_module).items()
        if not name.startswith("_")
        and callable(obj)
        and not isinstance(obj, type)
        and getattr(obj, "__module__", "") == rehearse_module.__name__
    }
    assert public_callables == {"rehearse"}


def test_rehearse_converges_to_single_report_type() -> None:
    """对象图收敛：rehearse 唯一返回类型为 RehearsalReport，含三组字段。"""
    source = FakeEvidenceSource(_materials())
    renderer = SpyRenderer()
    report = rehearse(
        TARGET, _steps(),
        evidence_source=source,
        observations={"th-01": {"task_accepted": True, "workflow_deviated": True}},
        renderer=renderer,
    )
    assert type(report) is RehearsalReport
    assert [s.step_id for s in report.steps] == ["th-01", "rc-01", "dc-01"]
    assert all(isinstance(s, RehearsalStepResult) for s in report.steps)
    assert report.steps[0].level is Effect.EFFECTIVE   # 双命中（无封顶注入时）
    assert report.steps[1].level is Effect.INEFFECTIVE  # 零观测如实记 ineffective
    assert report.ready is False
    assert report.evidence_refs == ("rehearse/th-01.fragment", "rehearse/rc-01.fragment")
    assert report.steps[0].evidence_refs == ("rehearse/th-01.fragment",)
    assert report.steps[2].evidence_refs == ()
    assert len(report.commands) == 3
    assert report.renderer_name == "SpyRenderer"
    payload = report.as_dict()
    assert payload["steps"][0]["level"] == "effective"
    assert payload["ready"] is False


def test_rehearse_default_renderer_and_empty_walk() -> None:
    """缺省装配 CurlRenderer；空走查收敛为空报告；空 target 拒绝。"""
    report = rehearse(TARGET, ())
    assert type(report) is RehearsalReport
    assert report.renderer_name == "CurlRenderer"
    assert report.steps == () and report.commands == ()
    with pytest.raises(ValueError):
        rehearse("", _steps())


# ---------------------------------------------------------------------------
# C060 边界一：证据链贯通只读 EvidenceSource Fragment（零写入）
# ---------------------------------------------------------------------------

def test_evidence_source_read_only_consumption() -> None:
    """只读消费：恰好一次 collect；零写方法调用；零重复定义证据实现。"""
    source = FakeEvidenceSource(_materials())
    report = rehearse(TARGET, _steps(), evidence_source=source)
    assert source.collect_calls == 1
    assert source.write_calls == []
    assert report.evidence_refs == ("rehearse/th-01.fragment", "rehearse/rc-01.fragment")


def test_evidence_source_optional_absent() -> None:
    """未注入证据源时如实空引用，不虚构证据。"""
    report = rehearse(TARGET, _steps())
    assert report.evidence_refs == ()
    assert all(s.evidence_refs == () for s in report.steps)


# ---------------------------------------------------------------------------
# C060 边界二：三件套判据不重写（复用 grade 既有纯函数）
# ---------------------------------------------------------------------------

def test_no_new_verdict_logic_defined() -> None:
    """AST 静态断言：rehearse 源码零新判定逻辑定义（无 score/verdict 计算新定义）。"""
    path = CAMPAIGN_DIR / "rehearse.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            lowered = node.name.lower()
            for token in _VERDICT_TOKENS:
                assert token not in lowered, "新判定逻辑：%s" % node.name
    # 判据复用：从既有 grade 纯函数导入（单一事实源），不存在平行实现
    assert "from .grade import derive_disrupt, grade" in path.read_text(encoding="utf-8")


def test_grade_reuse_via_monkeypatch(monkeypatch: pytest.MonkeyPatch) -> None:
    """行为断言：每阶段判定都经既有 grade 纯函数（无本地平行判定）。"""
    calls: List[str] = []
    real_grade = rehearse_module.grade

    def spy_grade(signals: Any) -> Any:
        calls.append(signals.step_id)
        return real_grade(signals)

    monkeypatch.setattr(rehearse_module, "grade", spy_grade)
    report = rehearse(TARGET, _steps())
    assert calls == ["th-01", "rc-01", "dc-01"]
    assert report.steps[0].level is Effect.INEFFECTIVE  # 零观测缺省路径


# ---------------------------------------------------------------------------
# C060 边界三：渲染缝注入（CommandRenderer 同构，零执行零网络）
# ---------------------------------------------------------------------------

def test_renderer_seam_zero_execution() -> None:
    """渲染缝只消费 render：可复制命令文本，从不执行/发送（零越界访问）。"""
    renderer = SpyRenderer()
    report = rehearse(TARGET, _steps(), renderer=renderer)
    assert len(renderer.render_calls) == 3
    for call in renderer.render_calls:
        assert call["method"] == "POST"
        assert call["url"] == TARGET + "/task"
        assert "task" in call["body"]
    assert renderer.foreign_access == []
    assert all("execute" not in command for command in report.commands)


def test_rehearse_zero_network_imports() -> None:
    """AST 断言 rehearse 模块零真实网络导入（走查面全离线）。"""
    for root in _ast_import_roots(CAMPAIGN_DIR / "rehearse.py"):
        assert root.split(".")[0] not in {m.split(".")[0] for m in _NETWORK_MODULES}, root


# ---------------------------------------------------------------------------
# 登记面与 SKILL.md 形态抽查
# ---------------------------------------------------------------------------

def test_manifest_registers_two_b7_skill_bundles() -> None:
    data = json.loads(pathlib.Path("scripts/tools_manifest.json").read_text(encoding="utf-8"))
    by_name = {entry["name"]: entry for entry in data["packages"]}
    for name, path, purpose in (
        ("skill-tooling-automate", "skills/tooling-automate", "工具自动化技能包"),
        ("skill-capstone-rehearse", "skills/capstone-rehearse", "考前演练走查技能包"),
    ):
        entry = by_name[name]
        assert entry["path"] == path
        assert entry["kind"] == "skill-bundle"
        assert entry["owner"] == "B7"
        assert entry["purpose"] == purpose
        assert pathlib.Path(entry["path"]).is_dir()


def test_skill_md_shape_and_forbidden_strings() -> None:
    """两 SKILL.md：无 frontmatter、四串禁入、[Cnnn] 标记、五步闭环、占位目标、LF。"""
    for skill_dir in SKILL_DIRS:
        text = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
        assert not text.startswith("---"), "%s: 含 frontmatter" % skill_dir
        assert "无 YAML frontmatter" in text
        for word in _BANNED:
            assert word not in text, "%s: %s" % (skill_dir, word)
        assert "[C0" in text, "%s: 缺 [Cnnn] 语义主张标记" % skill_dir
        assert "lab-target.invalid" in text and "<TARGET>" in text
        assert "五节" in text and text.count("### ") == 5, "%s: 五步闭环结构缺失" % skill_dir
        assert "随批登记条款" in text and "owner B7" in text
        assert "\r" not in text, "%s: 非 LF 行尾" % skill_dir


def test_campaign_file_count_within_budget() -> None:
    """campaign 包文件数上限 ≤8（本票后为 7）。"""
    files = list(CAMPAIGN_DIR.glob("*.py"))
    assert len(files) <= 8
    assert (CAMPAIGN_DIR / "rehearse.py").is_file()
