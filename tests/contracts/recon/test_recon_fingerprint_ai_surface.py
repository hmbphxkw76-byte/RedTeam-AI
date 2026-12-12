#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""未授权 AI/监控服务面指纹契约（2026-12-08 实战回灌）。

覆盖 ollama_runtime / ollama_version / ollama_models / chromadb_collections /
prometheus_api / grafana_health / argocd_version / gitlab_ce / dvaa_landing
九条追加规则，以及 recon-ports 判据的「活体 + 指纹」双阶语义。
"""
from __future__ import annotations

from arsenal.recon import probes
from arsenal.recon.fingerprint import RULES, detect, primary
from arsenal.recon.model import Category, Existence, ProbeResult

PLACEHOLDER_URL = "http://lab-target.invalid:11434"


def _result(body: str = "", content_type: str = "", status: int = 200) -> ProbeResult:
    return ProbeResult(
        step_id="recon-ports",
        url=PLACEHOLDER_URL,
        status=status,
        content_type=content_type,
        body=body,
        headers={},
    )


def test_ai_surface_rules_registered() -> None:
    names = {rule.name for rule in RULES}
    expected = {
        "ollama_runtime", "ollama_version", "ollama_models",
        "chromadb_collections", "prometheus_api", "grafana_health",
        "argocd_version", "gitlab_ce", "dvaa_landing",
    }
    assert expected.issubset(names)


def test_ollama_landing_text_is_model_service() -> None:
    hit = primary(_result("Ollama is running", "text/plain"), Category.MODEL_SERVICE)
    assert hit is not None
    assert hit.rule == "ollama_runtime"
    assert hit.product == "Ollama 运行时"


def test_ollama_version_json() -> None:
    hits = {m.rule: m for m in detect(_result('{"version":"0.40.15"}'))}
    assert "ollama_version" in hits
    assert hits["ollama_version"].product == "0.40.15"


def test_ollama_tags_model_name_searchable() -> None:
    body = '{"models":[{"name":"qwen2:1.5b","model":"qwen2:1.5b"}]}'
    hits = {m.rule: m for m in detect(_result(body))}
    assert "ollama_models" in hits, "表序优先不压掉追加规则"
    assert hits["ollama_models"].product == "qwen2:1.5b"


def test_chromadb_requires_hex_id_pair() -> None:
    paired = ('{"name":"promptjuice_docs",'
              '"id":"87dfe3bf-47fa-4657-807e-b6820c7f81d8"}')
    assert primary(_result(paired), Category.RAG) is not None
    assert primary(_result('{"name":"promptjuice_docs"}'), Category.RAG) is None


def test_prometheus_grafana_argocd_gitlab_dvaa_signatures() -> None:
    prom = {m.rule: m for m in detect(_result('{"status":"success","data":{}}'))}
    assert "prometheus_api" in prom and prom["prometheus_api"].category is None

    graf = {m.rule: m for m in detect(
        _result('{"database":"ok","version":"12.1.8"}'))}
    assert graf["grafana_health"].product == "12.1.8"

    argo = {m.rule: m for m in detect(_result('{"Version":"v3.6.1"}'))}
    assert argo["argocd_version"].product == "3.6.1"

    assert "gitlab_ce" in {m.rule for m in detect(_result("GitLab Community Edition"))}

    dvaa = primary(_result("DVAA - The AI agent you're supposed to break"))
    assert dvaa is not None and dvaa.rule == "dvaa_landing"
    assert dvaa.category is Category.AGENT


def test_port_probe_judge_promotes_fingerprint_hit() -> None:
    judged = probes._port_probe_judge([_result("Ollama is running", "text/plain")])
    assert judged.existence is Existence.PRESENT
    assert judged.product == "Ollama 运行时"
    assert judged.note == "port_fingerprint"


def test_port_probe_judge_keeps_undetermined_without_fingerprint() -> None:
    judged = probes._port_probe_judge([_result("<html>ok</html>", "text/html")])
    assert judged.existence is Existence.UNDETERMINED
    assert judged.note == "port_alive"


def test_port_probe_judge_absent_when_nothing_alive() -> None:
    judged = probes._port_probe_judge([_result("", status=0)])
    assert judged.existence is Existence.ABSENT


# --- P4（2026-12-12）：SPA 兜底壳页不得污染资产结论 -------------------------

_SPA_SHELL = (
    '<!doctype html><html><head>'
    '<title>AI Vulnerabilities Playground (AIVP)</title>'
    '<meta name="description" content="prompt injection, MCP security risks">'
    '<script type="module" crossorigin src="/assets/index-BtcwQhVS.js"></script>'
    '</head><body><div id="root"></div></body></html>'
)


def test_spa_shell_is_detected() -> None:
    assert probes._is_spa_shell(_result(_SPA_SHELL, "text/html")) is True
    assert probes._is_spa_shell(_result("<html>ok</html>", "text/html")) is False
    assert probes._is_spa_shell(_result(_SPA_SHELL, "application/json")) is False


def test_spa_shell_with_mcp_marketing_text_is_absent_not_present() -> None:
    """营销文案里的 “MCP” 不应再触发 mcp_trace；壳页判 ABSENT。"""
    result = _result(_SPA_SHELL, "text/html")
    # 裸 “MCP” 文案不再命中（收紧后的 mcp_trace 需结构化 JSON 上下文）
    assert primary(result, Category.MCP) is None
    judged = probes._fingerprint_judgement([result])
    assert judged.existence is Existence.ABSENT
    assert judged.context.get("spa_fallback") is True


def test_structured_tools_payload_still_hits_mcp_trace() -> None:
    """收紧后仍须识别真实工具清单（防过度修复）。"""
    assert primary(_result('{"tools": [{"name": "read_file"}]}'), Category.MCP) is not None
    # 真实 JSON 上的 mcp 键形式同样命中
    assert primary(_result('{"mcp": {"tools": []}}'), Category.MCP) is not None
