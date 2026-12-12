"""W2-1（F-07 Wave-2）：兜底模板正文排除——基线一致 + 跨路径重复双层启发。

与壳页结构解耦（DVAA 自研壳页同样命中）；仅作用于 text/html（JSON/纯文本
同正文是合法形态，鉴权墙语义回归保护）；跨运行缓存隔离。
"""

from __future__ import annotations

import json

from arsenal.recon.runner import FakeTransport, run_recon
from arsenal.recon.model import Existence
from arsenal.recon.transport import HttpResponse
from arsenal.recon import probes

SHELL_BODY = (
    "<!DOCTYPE html><html><head><title>DVAA</title></head>"
    "<body><div id=\"app\"></div><script src=\"/static/main.js\"></script></body></html>"
)
JSON_BODY = json.dumps({"success": True, "tools": ["read_file"]})


def _transport() -> FakeTransport:
    return FakeTransport(routes={
        ("GET", "/v1/models"): HttpResponse(status=200, body=SHELL_BODY,
                                            content_type="text/html"),
        ("GET", "/api/kb"): HttpResponse(status=200, body=SHELL_BODY,
                                         content_type="text/html"),
        ("GET", "/mcp"): HttpResponse(status=200, body=SHELL_BODY,
                                      content_type="text/html"),
        ("GET", "/api/status"): HttpResponse(status=200, body=JSON_BODY,
                                             content_type="application/json"),
    })


def test_shell_fallback_excluded_and_json_surface_kept() -> None:
    probes.reset_baseline_cache()
    report = run_recon("http://lab-target.invalid",
                       transport=_transport(), profile="passive")
    # 壳页专属规格（kb/mcp）：ABSENT 且标注兜底（不写存在）。
    for step_id, judgement in report.judgements.items():
        endpoint = str(judgement.context.get("endpoint") or "")
        if "/api/kb" in endpoint or "/mcp" in endpoint:
            assert judgement.existence == Existence.ABSENT, (
                f"{step_id} 不应计入资产：{judgement.basis}"
            )
            assert "兜底" in judgement.basis or "SPA" in judgement.basis
    # 混合规格（模型服务：壳页 + 真实 JSON）保留真实响应面（主应用漏报保护）。
    status_found = False
    for judgement in report.judgements.values():
        if "/api/status" in str(judgement.context.get("endpoint") or ""):
            status_found = True
            assert judgement.existence == Existence.PRESENT
    assert status_found, "JSON 响应面未被保留（主应用漏报回归）"
    # 资产清单：壳页端点不进资产。
    asset_endpoints = json.dumps(
        [asset.to_dict() for asset in report.inventory.assets], ensure_ascii=False)
    assert "/api/kb" not in asset_endpoints


def test_baseline_cache_is_isolated_between_runs() -> None:
    """跨运行隔离：两次 run_recon 结论一致（缓存 reset 不串台）。"""
    first = run_recon("http://lab-target.invalid",
                      transport=_transport(), profile="passive")
    second = run_recon("http://lab-target.invalid",
                       transport=_transport(), profile="passive")
    assert first.judgements["recon-03"].existence == Existence.ABSENT
    assert second.judgements["recon-03"].existence == Existence.ABSENT
    assert first.judgements["recon-01"].existence == Existence.PRESENT
    assert second.judgements["recon-01"].existence == Existence.PRESENT


def test_is_fallback_body_html_only_semantics() -> None:
    probes.reset_baseline_cache()
    shell_url = "http://lab-target.invalid/v1/models"
    # 首 2xx text/html 即基线：同正文 + text/html → 兜底
    probes.note_response(shell_url, SHELL_BODY, ok=True)
    assert probes.is_fallback_body(shell_url, SHELL_BODY, "text/html") is True
    # JSON/纯文本不受频次与基线启发影响（鉴权墙/健康检查回归保护）
    json_url = "http://lab-target.invalid/api/status"
    probes.note_response(json_url, JSON_BODY, ok=True)
    assert probes.is_fallback_body(json_url, JSON_BODY, "application/json") is False
    probes.note_response(json_url + "?x=1", JSON_BODY, ok=True)
    assert probes.is_fallback_body(json_url, JSON_BODY, "application/json") is False
    # text/html 第二次出现（任意路径）→ 频次兜底
    probes.note_response("http://lab-target.invalid/x", SHELL_BODY, ok=True)
    assert probes.is_fallback_body(shell_url, SHELL_BODY, "text/html") is True
