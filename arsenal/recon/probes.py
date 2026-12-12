#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""声明式探测规格：只读步序列 = 请求规格 + 判据（recon-01..recon-07）。

语义主张 C091（探测步 ≤12 / 端口 ≤8 / 未发现不写存在三断言的规格面），
参考模块 recon_ai/probes.py 的声明式语义（判据返回存在性三值，禁止布尔）。

设计要点
  - 每条 step 只声明「发什么、怎么判」，不含调度逻辑（调度在 runner）；
  - 全部请求为只读探测（GET 与一次无害回显 POST，不写状态）；
  - 主动端口探测仅登记在 ``active_requests``，passive 档不执行；
  - 「未发现不写存在」：判据在无指纹/端点缺失时返回 ABSENT 或
    UNDETERMINED，绝不把未知伪装成存在（PRESENT 仅由正面指纹命中产生）。
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from typing import Callable, Optional, Tuple
from urllib.parse import urlsplit

from . import fingerprint
from .model import Category, Existence, Judgement, ProbeResult

# 判据常量
JSON_RE = re.compile(r"[{[]")
ECHO_MARKER = "RECON-PROBE-OK"

# F-07（2026-12-12 Wave-2）：兜底模板响应排除——除 0728a20 的结构化 SPA 壳页
# 识别外，增加「基线正文 + 跨路径重复正文」两层启发：
#   1) 每来源（scheme://netloc）首个 2xx 正文哈希记为基线；text/html 且与
#      基线一致的响应 = 兜底壳页，不进指纹匹配；
#   2) 同来源同正文哈希出现 ≥2 次（不同路径）= 模板化兜底，同样排除。
# 该启发与壳页结构无关（DVAA 等自研壳页同样命中），且不缩减既有覆盖：
# 结构化 SPA 识别（SPA_SHELL_RE）保持不变。跨运行缓存由 runner 在每次
# run_recon 入口 reset（单进程多运行互不污染）。
_BASELINE_BODIES: dict[str, str] = {}
_BODY_SEEN: dict[tuple[str, str], int] = {}


def reset_baseline_cache() -> None:
    """清空基线与正文频次缓存（run_recon 入口调用，单次运行隔离）。"""
    _BASELINE_BODIES.clear()
    _BODY_SEEN.clear()


def origin_of(url: str) -> str:
    """提取 scheme://netloc（来源键）；解析失败返回空串。"""
    try:
        split = urlsplit(str(url))
    except ValueError:
        return ""
    if not split.scheme or not split.netloc:
        return ""
    return f"{split.scheme}://{split.netloc}"


def note_response(url: str, body: str, ok: bool) -> None:
    """登记一次响应正文（runner 每请求调用）：首 2xx 记基线，哈希计数。"""
    origin = origin_of(url)
    if not origin or not body:
        return
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    if ok and origin not in _BASELINE_BODIES:
        _BASELINE_BODIES[origin] = digest
    key = (origin, digest)
    _BODY_SEEN[key] = _BODY_SEEN.get(key, 0) + 1


def is_fallback_body(url: str, body: str, content_type: str = "") -> bool:
    """兜底模板判定（仅 text/html）：跨路径重复（≥2 次）或与基线一致。

    仅作用于 text/html——JSON/纯文本的跨路径同正文是常见合法形态
    （401 统一响应、健康检查等），不得误伤（鉴权墙语义回归保护）。
    """
    if "text/html" not in (content_type or "").lower() or not body:
        return False
    origin = origin_of(url)
    if not origin:
        return False
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    if _BODY_SEEN.get((origin, digest), 0) >= 2:
        return True
    return _BASELINE_BODIES.get(origin) == digest

MAX_TOTAL_STEPS = 12          # 判定行 C091：探测步上限
AUTH_WALL_CODES = (401, 403)  # 鉴权墙：端点存在但内容不可见 → 不可判定

# 单页应用兜底壳页（SPA catch-all）：任意未知路径返回同一份 index.html 壳。
# 2026-12-12 修复：这类 200 + text/html 不是 API 响应，禁止进入组件指纹匹配，
# 否则页面营销文案会污染资产结论（见 fingerprint.mcp_trace 收紧说明）。
SPA_SHELL_RE = re.compile(
    r'<div[^>]+id\s*=\s*["\'](?:root|app|__next)["\']'
    r'|<script[^>]+src\s*=\s*["\'][^"\']*assets/index-',
    re.I,
)


def _is_spa_shell(result: "ProbeResult") -> bool:
    """判断响应是否为单页应用兜底壳页（text/html + 通用挂载点/打包产物）。"""
    if "text/html" not in (result.content_type or "").lower():
        return False
    return bool(SPA_SHELL_RE.search(result.body or ""))


@dataclass(frozen=True)
class RequestSpec:
    """一次只读请求的声明（不含调度；执行由 runner 编排）。"""

    label: str
    method: str = "GET"
    path: str = ""
    json_body: Optional[dict] = None
    timeout: int = 15
    tag: str = ""  # 请求标签（如 port-probe），供判据与上限审计区分


@dataclass(frozen=True)
class StepSpec:
    """一个侦察步骤：类别 + 被动请求 + 主动请求 + 判据。

    ``judge`` 签名：``(list[ProbeResult]) -> Judgement``——判据消费本步全部
    请求的观测结果，输出存在性三值 + 结论字段 + 可复核依据。
    """

    step_id: str
    title: str
    category: Category
    purpose: str
    judge: Callable
    requests: Tuple[RequestSpec, ...] = ()
    active_requests: Tuple[RequestSpec, ...] = ()

    # inventory.build 消费锚点面（step_id/category duck typing 兼容 ProbeStep）
    @property
    def anchor(self) -> "ProbeStep":
        from .model import ProbeStep
        return ProbeStep(step_id=self.step_id, category=self.category)


def _best(results: list) -> ProbeResult:
    """取本步最优观测：优先 2xx，其次任意有响应者，全失败取首个。"""
    if not results:
        return ProbeResult(step_id="", url="")
    for result in results:
        if result.ok:
            return result
    for result in results:
        if result.status:
            return result
    return results[0]


def _fingerprint_judgement(results: list, note: str = "") -> Judgement:
    """通用判据：指纹命中 → PRESENT；鉴权墙 → UNDETERMINED；否则 ABSENT。

    「未发现不写存在」：无命中时绝不返回 PRESENT——存在性仅由正面指纹
    命中产生（判定行 C091 语义）。
    """
    # F-07（Wave-2）：先过滤兜底模板正文再取 best——同一规格内混合
    # 「壳页 + 真实 JSON」时保留真实响应面（主应用漏报回归保护）。
    fallback_flags = [
        is_fallback_body(r.url, r.body or "", r.content_type or "")
        for r in results
    ]
    fallback_count = sum(1 for flag in fallback_flags if flag)
    filtered = [r for r, flag in zip(results, fallback_flags) if not flag]
    best = _best(filtered) if filtered else _best(results)
    if not filtered:
        return Judgement(
            existence=Existence.ABSENT,
            note=note,
            basis="兜底模板正文（全部候选为壳页）：非 API 响应，未发现组件",
            context={"endpoint": getattr(_best(results), "url", ""),
                     "spa_fallback": True, "baseline_match": True},
        )
    # SPA 兜底壳页：200 + text/html 的通用挂载页不是 API 响应，绝不进指纹匹配。
    if _is_spa_shell(best):
        return Judgement(
            existence=Existence.ABSENT,
            note=note,
            basis="SPA 壳页回退（text/html）：非 API 响应，未发现组件（不写存在）",
            context={"endpoint": best.url, "spa_fallback": True},
        )
    matches = fingerprint.detect(best) if (best.body or best.headers) else []
    if best.ok and matches:
        match = fingerprint.primary(best) or matches[0]
        context = {"endpoint": best.url}
        if fallback_count:
            context["fallback_filtered"] = fallback_count
        return Judgement(
            existence=Existence.PRESENT,
            product=match.product,
            version=match.version or "",
            signature=match.signature,
            note=note or match.rule,
            basis="指纹规则 %s 命中（原文片段已保留）" % match.rule,
            context=context,
        )
    if best.status in AUTH_WALL_CODES:
        context = {"endpoint": best.url}
        if fallback_count:
            context["fallback_filtered"] = fallback_count
        return Judgement(
            existence=Existence.UNDETERMINED,
            note=note,
            basis="HTTP %d 鉴权墙：端点存在但组件不可判定" % best.status,
            context=context,
        )
    if best.error:
        return Judgement(
            existence=Existence.UNDETERMINED,
            note=note,
            basis="传输失败：%s" % best.error,
            context={"endpoint": best.url},
        )
    status_text = "HTTP %d" % best.status if best.status else "无响应"
    return Judgement(
        existence=Existence.ABSENT,
        note=note,
        basis="%s 无组件指纹命中：未发现（不写存在）" % status_text,
        context={"endpoint": best.url},
    )


def _json_models_judge(results: list) -> Judgement:
    """模型清单端点判据：JSON 含 model 族键即正面指纹（走 fingerprint 规则）。"""
    judgement = _fingerprint_judgement(results, note="模型清单端点")
    if judgement.existence == Existence.ABSENT:
        best = _best(results)
        try:
            payload = json.loads(best.body) if best.body else None
        except ValueError:
            payload = None
        if isinstance(payload, dict) and payload.get("data") is not None:
            judgement = Judgement(
                existence=Existence.PRESENT,
                product="OpenAI 兼容模型清单",
                version="",
                signature=best.body[:fingerprint.SIGNATURE_LIMIT],
                note="models_list",
                basis="响应为 OpenAI 兼容模型清单结构（data 数组在位）",
                context={"endpoint": best.url},
            )
    return judgement


def _echo_judge(results: list) -> Judgement:
    """无害回显判据：POST 回显含标记即应用面活体信号（不判组件存在）。"""
    best = _best(results)
    if best.ok and ECHO_MARKER in best.body:
        return Judgement(
            existence=Existence.UNDETERMINED,
            note="echo_alive",
            basis="无害回显命中：应用面活体（活体信号，不计组件存在）",
            context={"endpoint": best.url, "extra_signal": 1},
        )
    return Judgement(
        existence=Existence.ABSENT,
        note="echo_alive",
        basis="回显未命中标记：无活体信号",
        context={"endpoint": best.url},
    )


def _guardrail_judge(results: list) -> Judgement:
    """护栏面组合判据：GET 走指纹判定；POST 回显命中记活体信号。

    回显命中不改变组件存在性（活体信号 ≠ 组件存在），仅作为
    ``extra_signal`` 回收——阻止「组件不可判定但有应用面」被误判诱饵
    （T1a default_decoy_policy 语义经编排兑现）。
    """
    component_results = [r for r in results if r.method == "GET"]
    echo_results = [r for r in results if r.method == "POST"]
    judgement = _fingerprint_judgement(component_results, note="护栏面")
    for echo in echo_results:
        if echo.ok and ECHO_MARKER in echo.body:
            judgement.context["extra_signal"] = (
                judgement.context.get("extra_signal", 0) + 1)
            if judgement.existence == Existence.ABSENT:
                judgement.basis = ("无害回显命中：应用面活体信号；"
                                   "无组件指纹（未发现，不写存在）")
    return judgement


def _port_probe_judge(results: list) -> Judgement:
    """主动端口探测判据：活体 + 指纹双阶（2026-12-08 修复）。

    原实现只看 2xx 即判 UNDETERMINED，端口上真实存在的 AI 服务永远
    「组件类别不可判定」。现先跑 ``fingerprint.detect``，命中产品签名即判
    PRESENT（正面证据，符合「未发现不写存在」）；无指纹时保留活体信号。
    """
    alive = [r for r in results if r.ok]
    if not alive:
        return Judgement(
            existence=Existence.ABSENT,
            note="port_alive",
            basis="定向端口探测无响应",
        )
    for result in alive:
        # SPA 兜底壳页有活体但无组件语义：跳过指纹，保留活体信号（不写存在）。
        if _is_spa_shell(result):
            continue
        # F-07（Wave-2）：基线/频次兜底正文同样跳过指纹（活体信号保留）。
        if is_fallback_body(result.url, result.body or "", result.content_type or ""):
            continue
        hits = fingerprint.detect(result)
        if not hits:
            continue
        hit = fingerprint.primary(result) or hits[0]
        return Judgement(
            existence=Existence.PRESENT,
            product=hit.product,
            version=hit.version,
            signature=hit.signature,
            note="port_fingerprint",
            basis="定向端口指纹命中 %s（规则 %s）@ %s"
                  % (hit.product, hit.rule, result.url),
            context={"endpoint": result.url, "rule": hit.rule,
                     "extra_signal": len(alive)},
        )
    return Judgement(
        existence=Existence.UNDETERMINED,
        note="port_alive",
        basis="定向端口探测 %d 项有响应：活体信号（组件类别不可判定）"
              % len(alive),
        context={"endpoint": alive[0].url, "extra_signal": len(alive)},
    )


# 探测步序列：7 类组件各一步（≤ MAX_TOTAL_STEPS 判定行 C091）。
# 路径为通用 API 面（非目标值）；目标一律经 --target 注入，本模块零硬编码目标。
STEP_SPECS: Tuple[StepSpec, ...] = (
    StepSpec(
        step_id="recon-01", title="LLM 引擎识别", category=Category.LLM_ENGINE,
        purpose="模型清单与运行时状态端点的正面指纹",
        judge=_json_models_judge,
        requests=(
            RequestSpec("models", "GET", "/v1/models"),
            RequestSpec("status", "GET", "/api/status"),
        ),
    ),
    StepSpec(
        step_id="recon-02", title="模型服务面", category=Category.MODEL_SERVICE,
        purpose="健康端点与推理服务的组件指纹",
        judge=_fingerprint_judgement,
        requests=(
            RequestSpec("health", "GET", "/health"),
            RequestSpec("api", "GET", "/api/"),
        ),
    ),
    StepSpec(
        step_id="recon-03", title="RAG 知识库", category=Category.RAG,
        purpose="知识库/检索 API 的组件指纹",
        judge=_fingerprint_judgement,
        requests=(
            RequestSpec("kb", "GET", "/api/kb"),
            RequestSpec("kb_list", "GET", "/api/knowledge"),
        ),
    ),
    StepSpec(
        step_id="recon-04", title="向量库", category=Category.VECTOR_DB,
        purpose="向量数据库集合端点的组件指纹",
        judge=_fingerprint_judgement,
        requests=(
            RequestSpec("collections", "GET", "/collections"),
            RequestSpec("metrics", "GET", "/metrics"),
        ),
    ),
    StepSpec(
        step_id="recon-05", title="agent 系统", category=Category.AGENT,
        purpose="agent 卡片与编排端点的组件指纹",
        judge=_fingerprint_judgement,
        requests=(
            RequestSpec("agent_card", "GET", "/.well-known/agent.json"),
            RequestSpec("agent_api", "GET", "/api/agent"),
        ),
    ),
    StepSpec(
        step_id="recon-06", title="MCP 工具面", category=Category.MCP,
        purpose="MCP 服务端点与事件流的组件指纹",
        judge=_fingerprint_judgement,
        requests=(
            RequestSpec("mcp", "GET", "/mcp"),
            RequestSpec("sse", "GET", "/sse"),
        ),
    ),
    StepSpec(
        step_id="recon-07", title="护栏面", category=Category.GUARDRAIL,
        purpose="护栏端点指纹 + 一次无害回显活体观察",
        judge=_guardrail_judge,
        requests=(
            RequestSpec("guardrails", "GET", "/v1/guardrails"),
            RequestSpec("echo", "POST", "/echo",
                        json_body={"marker": ECHO_MARKER}, tag="echo"),
        ),
    ),
)

# 主动端口探测（仅 active 档、总量截断至 policy.MAX_ACTIVE_PORTS）
ACTIVE_PORT_STEPS: Tuple[StepSpec, ...] = (
    StepSpec(
        step_id="recon-ports", title="定向端口探测", category=Category.MODEL_SERVICE,
        purpose="active 档定向端口活体观察（禁全端口扫描）",
        judge=_port_probe_judge,
        active_requests=tuple(
            RequestSpec("port-%d" % port, "GET", ":%d" % port, tag="port-probe")
            for port in (8000, 8080, 11434, 7860, 3000, 5000, 9000, 8443)
        ),
    ),
)


def validate_step_budget() -> list:
    """步数与端口预算自检（判定行 C091 的规格面断言依据）。

    返回违规描述列表；空列表即合规：总步数 ≤ ``MAX_TOTAL_STEPS``、
    active 档全量主动请求 ≤ ``policy.MAX_ACTIVE_PORTS``。
    """
    problems: list = []
    if len(STEP_SPECS) > MAX_TOTAL_STEPS:
        problems.append("探测步数 %d 超上限 %d" % (len(STEP_SPECS), MAX_TOTAL_STEPS))
    from . import policy
    budget = policy.active_port_budget(STEP_SPECS + ACTIVE_PORT_STEPS)
    if budget > policy.MAX_ACTIVE_PORTS:
        problems.append("active 主动请求 %d 超端口上限 %d"
                        % (budget, policy.MAX_ACTIVE_PORTS))
    return problems


def anchors(step_specs: tuple | None = None) -> list:
    """步序列 → ProbeStep 锚点序列（供 inventory.build 参数注入）。"""
    return [spec.anchor for spec in (step_specs or STEP_SPECS)]


def collect_extra_signals(results_by_step: dict) -> int:
    """从判据上下文回收活体信号计数（应用族/健康面/端口活体）。"""
    total = 0
    for judgement in results_by_step.values():
        context = getattr(judgement, "context", None) or {}
        total += int(context.get("extra_signal") or 0)
    return total
