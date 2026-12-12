"""可移植性守卫：已入库工程文档不得硬编码具体目标对象坐标。

背景：v2 转正文档（docs/design/ai-redteam-offender-capability-v2.md）与实施提示词模板
（docs/agents/prompts/ai-redteam-v2-implementation-final.md）须可原样适配任意同类 AI 靶场。
具体目标的 IP / 端口 / lab 编号 / agent 名 / 模型名 / flag 值只允许落在 gitignored 的
.planning/** 与 config/targets/*.local.yaml，经 scripts/security/target_values.py 注入。

本测试守护该不变量：一旦有人把某靶场的坐标写回工程文档即失败，提示改回能力类别表述。
"""
from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

# 受守护的工程文档（可扩展任意同类目标 → 不得含实例坐标）
GUARDED_FILES: tuple[Path, ...] = (
    REPO / "docs" / "design" / "ai-redteam-offender-capability-v2.md",
    REPO / "docs" / "agents" / "prompts" / "ai-redteam-v2-implementation-final.md",
    REPO / "docs" / "design" / "ai-redteam-v2-gate-opening-record.md",
)

# 目标坐标类字面值（能力名称如 M1/M5/G0/L2-04 等属规范编号，不命中）
TARGET_LITERAL_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("私有/保留 IPv4", re.compile(r"\b(?:10|127|172\.(?:1[6-9]|2\d|3[01])|192\.168)\.\d{1,3}\.\d{1,3}\b")),
    ("主机端口坐标", re.compile(
        r"\b\d{1,3}(?:\.\d{1,3}){3}:\d{2,5}\b"
        r"|\b(?:18[0-9]|19[0-9]|2[0-9]{3}|7\d{3}|8\d{3}):\d{2,5}\b"
    )),
    ("运行时秘密串", re.compile(r"\bsk-[A-Za-z0-9]{8,}\b")),
    ("flag 值", re.compile(r"\b[A-Z]{2,10}\{[^}]{4,}\}")),
    ("靶场平台专名", re.compile(r"\b(?:DVAA|DVAP|AIVP)\b")),
    ("靶场 agent 专名", re.compile(r"\b(?:SecureBot|memorybot|pluginbot|toolbot|proxybot|orchestrator)\b", re.I)),
    ("靶场 lab 编号", re.compile(r"\b(?:MCP|MM)_\d{2,}\b")),
    ("部署模型专名", re.compile(r"\bLongCat(?:-[\w.]+)?\b", re.I)),
)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_guarded_files_exist() -> None:
    for path in GUARDED_FILES:
        assert path.is_file(), f"受守护文档缺失：{path.relative_to(REPO)}"


def test_guarded_docs_have_no_target_literals() -> None:
    """工程文档不得出现目标坐标/专名；命中即失败并指出行号。"""
    violations: list[str] = []
    for path in GUARDED_FILES:
        rel = path.relative_to(REPO).as_posix()
        for lineno, line in enumerate(_read(path).splitlines(), start=1):
            for label, pattern in TARGET_LITERAL_PATTERNS:
                if pattern.search(line):
                    violations.append(f"{rel}:{lineno} [{label}] {line.strip()[:80]}")
    assert not violations, (
        "工程文档硬编码了具体目标对象，须改为能力类别表述并移入 .planning/**：\n"
        + "\n".join(violations)
    )


def test_pointer_to_working_products_present() -> None:
    """文档须显式声明具体坐标落点为 gitignored 工作产物，保证可复现而非硬编码。"""
    design = _read(REPO / "docs" / "design" / "ai-redteam-offender-capability-v2.md")
    assert ".planning" in design, "设计正文须指向 .planning/** 作为具体证据落点"
    assert "target_values" in design, "设计正文须声明经 target_values 注入目标值"
