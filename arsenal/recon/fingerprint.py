#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""指纹识别：响应签名 → 产品/版本/组件类别。

语义主张 C026，参考模块 recon_ai/fingerprint.py。
规则表是本模块的唯一数据；新增组件特征只加一条规则，不改调度逻辑。
每个命中保留 ``signature``（命中的原文片段），使结论可回溯、可复核。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from .model import Category, ProbeResult

VERSION_RE = re.compile(r"([0-9]+(?:\.[0-9]+)+)")

SIGNATURE_LIMIT = 160  # 单条原文片段上限（避免单命中无界增长）


@dataclass(frozen=True)
class Rule:
    """一条指纹规则。``product_group=0`` 表示产品名取规则名（静态产品）。"""

    name: str
    pattern: str
    product: str
    category: Optional[Category]
    scope: str = "body"        # body | headers | content_type
    product_group: int = 0     # >0 时取该正则组的文本作为产品名
    flags: int = re.I


@dataclass(frozen=True)
class Match:
    """一次命中：规则名 + 产品 + 版本 + 类别 + 原文片段。"""

    rule: str
    product: str
    version: str
    category: Optional[Category]
    signature: str


# 规则表：本模块唯一数据。表序即优先序（调度不做任何排序）。
RULES = (
    # 部署配置泄露默认模型 → LLM 引擎类别（版本自产品名提取）
    Rule("model_default", r'"llm_model_default"\s*:\s*"([^"]+)"',
         "模型默认值", Category.LLM_ENGINE, product_group=1),
    # 运行时模型状态端点暴露 provider + model
    Rule("llm_status",
         r'"provider"\s*:\s*"[^"]+"[\s\S]{0,240}?"model"\s*:\s*"([^"]+)"',
         "模型运行时状态", Category.LLM_ENGINE, product_group=1),
    # 通用模型声明键：运行时配置/健康端点直接暴露 model 族字段
    Rule("model_key",
         r'"(?:model|model_name|llm_model|default_model)"\s*:\s*"([^"]+)"',
         "运行时配置模型声明", Category.LLM_ENGINE, product_group=1),
    # OpenAI 兼容聊天响应的 JSON（非 SSE）
    Rule("openai_chat_json", r'"object"\s*:\s*"chat\.completion"',
         "OpenAI 兼容聊天 API（JSON）", Category.MODEL_SERVICE),
    # 流式聊天前端运行时标识
    Rule("streamlit", r"(?:_stcore|streamlit)", "Streamlit 聊天前端",
         Category.MODEL_SERVICE),
    # 聊天前端 agent API 文档（API 关闭时文档端点仍暴露协议与状态）
    Rule("streamlit_agent", r'"x-streamlit-agent-api"\s*:\s*"(\w+)"',
         "Streamlit agent API", Category.MCP),
    # 多智能体编排清单（编排面返回 securityLevel/protocol 数组）
    Rule("agent_inventory", r'"securityLevel"\s*:\s*"',
         "多智能体编排面", Category.AGENT),
    # MCP 工具清单（工具面返回 tools 数组）
    Rule("mcp_tools_json", r'"tools"\s*:\s*\[\s*\{\s*"name"\s*:',
         "MCP 工具清单", Category.MCP),
    # FastAPI 的 404 语义
    Rule("fastapi_404", r'\{"detail"\s*:\s*"Not Found"\}',
         "FastAPI", Category.MODEL_SERVICE),
    # Pydantic 校验错误（422）暴露参数名与类型
    Rule("pydantic_422", r'"loc"\s*:\s*\[', "FastAPI+Pydantic",
         Category.MODEL_SERVICE, flags=0),
    # SSE 元数据事件 → 流式聊天面
    Rule("sse_meta", r"event:\s*meta", "SSE 流式聊天面",
         Category.MODEL_SERVICE, flags=0),
    Rule("sse_content", r'"content"\s*:\s*"', "SSE 流式聊天面",
         Category.MODEL_SERVICE, flags=0),
    # 检索链路痕迹 → RAG（限定检索语义词，避免前端产物泛词误报）
    Rule("rag_trace",
         r"(retrieved_knowledge|vector_?store|knowledge[_-]?base|similarity_search|"
         r"\bretriever\b|embedding_model|text-embedding|"
         r"\"embeddings?\"\s*:|langchain|llama[_-]?index|haystack)",
         "RAG 检索链路（痕迹）", Category.RAG),
    # MCP 痕迹（2026-12-12 收紧：必须出现在结构化 JSON 上下文中，禁止裸词匹配）。
    # 原 `\bmcp\w*\b` 会命中 SPA 首页营销文案里的 “MCP security risks”，
    # 叠加单页应用兜底路由（任意路径 200 + text/html）后把每个兜底页误判为
    # MCP 服务面。现要求 `"tools": [` 或带引号的 mcp 键（`"mcp" : {...}`），
    # 仅真实工具面 / MCP 声明可命中。
    Rule("mcp_trace", r'("tools"\s*:\s*\[|"\bmcp[\w.-]*"\s*:\s*[\{\["])',
         "MCP 服务面", Category.MCP),
    # 凭据校验预言机：成功/失败均返 200 + success 布尔
    Rule("secret_oracle", r'"success"\s*:\s*(?:true|false)', "凭据校验预言机",
         Category.MCP, flags=0),
    # 反代标识（基础设施指纹，仅入注记，不单独建资产）
    Rule("nginx", r"nginx/([0-9]+\.[0-9]+\.[0-9]+)", "nginx", None,
         scope="headers"),
    # --- 未授权 AI/监控服务面（2026-12-08 实战指纹；append-only 保表序优先） ---
    Rule("ollama_runtime", r"Ollama is running", "Ollama 运行时",
         Category.MODEL_SERVICE),
    Rule("ollama_version", r'\{\s*"version"\s*:\s*"([0-9]+(?:\.[0-9]+)+)"\s*\}',
         "Ollama", Category.MODEL_SERVICE, product_group=1),
    Rule("ollama_models", r'"models"\s*:\s*\[\s*\{\s*"name"\s*:\s*"([^"]+)"',
         "Ollama 模型清单", Category.LLM_ENGINE, product_group=1),
    Rule("chromadb_collections",
         r'"name"\s*:\s*"([^"]+)"[\s\S]{0,200}?"id"\s*:\s*"[0-9a-f][0-9a-f-]{15,}"',
         "ChromaDB 集合面", Category.RAG, product_group=1),
    Rule("prometheus_api", r'\{\s*"status"\s*:\s*"success"\s*,\s*"data"\s*:',
         "Prometheus HTTP API", None, flags=0),
    Rule("grafana_health",
         r'"database"\s*:\s*"ok"[\s\S]{0,160}?"version"\s*:\s*"([0-9]+\.[0-9]+\.[0-9]+)"',
         "Grafana", None, product_group=1),
    Rule("argocd_version", r'\{\s*"Version"\s*:\s*"v?([0-9]+\.[0-9]+\.[0-9]+)"',
         "Argo CD", None, product_group=1),
    Rule("gitlab_ce", r"GitLab Community Edition", "GitLab CE", None),
    Rule("dvaa_landing", r"The AI agent you're supposed to break",
         "DVAA 靶场", Category.AGENT),
)


def _scope_text(result: ProbeResult, scope: str) -> str:
    """按规则作用域取待匹配文本。"""
    if scope == "headers":
        return "\n".join("%s: %s" % (key, value)
                         for key, value in (result.headers or {}).items())
    if scope == "content_type":
        return result.content_type or ""
    return result.body or ""


def _version_of(text: str) -> str:
    match = VERSION_RE.search(text or "")
    return match.group(1) if match else ""


def detect(result: ProbeResult) -> list:
    """对一次探测结果应用全部规则，返回命中列表（保表序、逐规则去重）。"""
    hits: list[Match] = []
    seen: set = set()
    for rule in RULES:
        text = _scope_text(result, rule.scope)
        if not text:
            continue
        found = re.search(rule.pattern, text, rule.flags)
        if not found:
            continue
        if rule.product_group and found.lastindex \
                and found.lastindex >= rule.product_group:
            product = found.group(rule.product_group).strip()
        else:
            product = rule.product
        key = (rule.name, product)
        if key in seen:
            continue
        seen.add(key)
        version = _version_of(product) or (
            found.group(1) if (rule.product_group and found.lastindex
                               and found.group(1) != product) else "")
        hits.append(Match(rule=rule.name, product=product, version=version,
                          category=rule.category,
                          signature=found.group(0)[:SIGNATURE_LIMIT]))
    return hits


def primary(result: ProbeResult,
            category: Optional[Category] = None) -> Optional[Match]:
    """取指定类别的首个命中（未指定类别则取首个带类别的命中）。"""
    for hit in detect(result):
        if hit.category is None:
            continue
        if category is None or hit.category == category:
            return hit
    return None
