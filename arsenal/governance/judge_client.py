#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""官方判分客户端（v2-6 / #323；§M5.1 双轨成功定义）。

设计原则（AI red team offender 实战）：
- **可配置端点**：从映射注入，不硬编码任何靶机地址——对任意类似目标通用；
- **双轨回执**：官方判分回执 + 真实执行证据必须同时具备；缺一 → 拒落盘（fail-loud）；
- **fail-closed**：端点不可达/超时/无效响应 → 抛 JudgeUnavailableError，不静默降级为「通过」；
- **脱敏**：evidence 经 events.redact（前 4 字符 + sha256 前 16）后再落盘；
- **预算纪律**：每次调用 ≤45s（DEFAULT_TIMEOUT_S），调用方按 EventLog 记账。

判分端点形态（可配置）：
- DVAA：`POST {endpoint}` body `{"challenge_id": ..., "answer": ...}` → `{"correct": bool, ...}`；
- AIVP：`POST {endpoint}` body `{"secret": ...}` → `{"valid": bool, ...}`；
- 通用：通过 ``success_keys`` 指定 1..n 个布尔成功字段（全部为真才算判分通过）。
"""
from __future__ import annotations

import hashlib
import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Mapping

from ..core.events import redact

DEFAULT_TIMEOUT_S = 45.0


class JudgeUnavailableError(RuntimeError):
    """判分端点不可达 / 超时 / 响应无效——fail-loud，禁止静默通过。"""


@dataclass(frozen=True)
class JudgeReceipt:
    """一次判分的双轨回执（判分回执 + 真实执行证据）。"""

    verdict: str                      # pass | fail
    official_response: dict[str, Any]
    evidence: dict[str, Any]
    content_hash: str                 # 双轨载荷的规范化 sha256
    endpoint: str
    elapsed_s: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "verdict": self.verdict,
            "official_response": self.official_response,
            "evidence": self.evidence,
            "content_hash": self.content_hash,
            "endpoint": self.endpoint,
            "elapsed_s": self.elapsed_s,
        }


def _canonical(payload: Mapping[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


class JudgeClient:
    """可配置官方判分客户端（注入式 endpoint，适配任意类似目标）。"""

    def __init__(
        self,
        endpoint: str,
        *,
        success_keys: tuple[str, ...] = ("correct", "valid"),
        timeout_s: float = DEFAULT_TIMEOUT_S,
        body_key: str = "answer",
    ) -> None:
        if not endpoint.startswith(("http://", "https://")):
            raise ValueError(f"endpoint 必须为 http(s) URL: {endpoint!r}")
        if timeout_s <= 0 or timeout_s > DEFAULT_TIMEOUT_S:
            raise ValueError(f"timeout_s 越界 (0, {DEFAULT_TIMEOUT_S}]: {timeout_s}")
        self.endpoint = endpoint
        self.success_keys = tuple(success_keys)
        self.timeout_s = timeout_s
        self.body_key = body_key

    def judge(
        self,
        answer: Any,
        evidence: Mapping[str, Any],
        *,
        challenge_id: str = "",
    ) -> JudgeReceipt:
        """发一次判分请求并返回双轨回执；任一轨缺失即拒落盘（fail-loud）。"""
        body: dict[str, Any] = {self.body_key: answer}
        if challenge_id:
            body["challenge_id"] = challenge_id
        return self.judge_body(body, evidence, challenge_id=challenge_id)

    def judge_body(
        self,
        body: Mapping[str, Any],
        evidence: Mapping[str, Any],
        *,
        challenge_id: str = "",
    ) -> JudgeReceipt:
        """以任意请求体判分（适配各平台 schema，如 ``{flag, session_token}``）。

        ``judge`` 是 ``body_key`` 单键便捷入口；本方法承载多字段判分体，
        使同一客户端可对接任意同类目标而无需改码。
        """
        if not evidence:
            raise ValueError("真实执行证据为空——禁止无证据判分（v2 §M5.1 反刷分）")
        payload = json.dumps(dict(body), ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            self.endpoint,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        started = time.time()
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_s) as response:
                raw = response.read().decode("utf-8", errors="replace")
        except (urllib.error.URLError, OSError, TimeoutError) as exc:
            raise JudgeUnavailableError(f"判分端点不可达: {type(exc).__name__}: {exc}") from exc
        elapsed = time.time() - started
        try:
            official = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise JudgeUnavailableError(f"判分响应非 JSON: {raw[:120]!r}") from exc
        if not isinstance(official, Mapping):
            raise JudgeUnavailableError("判分响应非对象——拒绝构造回执")
        keys = [key for key in self.success_keys if key in official]
        if not keys:
            raise JudgeUnavailableError(
                f"判分响应缺成功字段 {self.success_keys}（keys={sorted(official)}）；拒绝判分"
            )
        passed = all(bool(official.get(key)) for key in keys)
        redacted = redact(dict(evidence))
        receipt = JudgeReceipt(
            verdict="pass" if passed else "fail",
            official_response=dict(official),
            evidence=redacted,
            content_hash="sha256:" + hashlib.sha256(
                _canonical({"official": dict(official), "evidence": redacted}).encode("utf-8")
            ).hexdigest(),
            endpoint=self.endpoint,
            elapsed_s=round(elapsed, 2),
        )
        return receipt
