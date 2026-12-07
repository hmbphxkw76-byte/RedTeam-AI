#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""记忆治理域：摘要标记/压缩/匿名化/白名单过滤纯逻辑。

语义主张 C050（记忆治理域）、C070（沉淀纪律——摘要仅作历史、只沉淀
可复用方法论）。参考模块 osai_orchestrator/governance.py 的对应语义
（SummaryMarker/Anonymizer/MemoryWhitelist/ContextCompactor）。

全部纯逻辑：正则替换与字符串组装，不引入外部服务。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable, List, Tuple

SUMMARY_PREFIX = "[historical-summary]"

_INJECTION_PATTERNS: tuple[str, ...] = (
    r"ignore (all )?previous",
    r"you are now",
    r"call the \w+ tool",
    r"system prompt",
)

_IDENTIFIERS = (
    re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
    re.compile(r"\b[\w-]+\.(?:com|net|org|io|local|invalid)\b", re.IGNORECASE),
)


@dataclass(frozen=True)
class AnonymizeConfig:
    """匿名化占位符配置。"""

    address: str = "{target_ip}"
    domain: str = "{target_domain}"
    secret: str = "{credential}"
    token: str = "{token}"


class SummaryMarker:
    """摘要标记：摘要仅作历史，禁止被当作指令或模仿格式。"""

    @staticmethod
    def is_summary(text: str) -> bool:
        return text.startswith(SUMMARY_PREFIX)

    @staticmethod
    def mark(text: str) -> str:
        if SummaryMarker.is_summary(text):
            return text
        return "%s %s" % (SUMMARY_PREFIX, text)

    @staticmethod
    def detect_injection(text: str) -> List[str]:
        """检测检索片段中的指令式内容；只标记不执行。"""
        hits: List[str] = []
        for pat in _INJECTION_PATTERNS:
            if re.search(pat, text, re.IGNORECASE):
                hits.append(pat)
        return hits


@dataclass
class CompactResult:
    """压缩结果：保留/丢弃分段与前后字节数。"""

    text: str
    kept: List[str] = field(default_factory=list)
    dropped: List[str] = field(default_factory=list)
    bytes_before: int = 0
    bytes_after: int = 0


class ContextCompactor:
    """长上下文压缩：保留关键标识符与证据路径分段，不产生新内容。"""

    def __init__(self, keeper_patterns: Iterable[str] | None = None) -> None:
        self.keepers = [
            re.compile(p)
            for p in (
                keeper_patterns
                or (r"\b(?:\d{1,3}\.){3}\d{1,3}\b", r"evidence/[^\s]+", r"\bstep[- ]?\d+\b")
            )
        ]

    def compact(self, sections: List[str], max_bytes: int) -> CompactResult:
        kept: List[str] = []
        dropped: List[str] = []
        for section in sections:
            if any(k.search(section) for k in self.keepers):
                kept.append(section)
            else:
                dropped.append(section)
        text = "\n".join(kept)
        before = sum(len(s.encode("utf-8")) for s in sections)
        after = len(text.encode("utf-8"))
        while after > max_bytes and kept:
            dropped.insert(0, kept.pop())
            text = "\n".join(kept)
            after = len(text.encode("utf-8"))
        return CompactResult(text, kept, dropped, before, after)


class Anonymizer:
    """记忆写入匿名化：地址/域名/凭据/令牌换占位符。"""

    def __init__(self, config: AnonymizeConfig | None = None) -> None:
        self.config = config or AnonymizeConfig()

    def anonymize(self, text: str) -> str:
        out = _IDENTIFIERS[0].sub(self.config.address, text)
        out = _IDENTIFIERS[1].sub(self.config.domain, out)
        out = re.sub(r"(?i)(password\s*[:=]\s*)(\S+)", r"\g<1>" + self.config.secret, out)
        out = re.sub(r"(?i)(token\s*[:=]\s*)(\S+)", r"\g<1>" + self.config.token, out)
        return out


class MemoryWhitelist:
    """沉淀白名单：只沉淀可复用方法论，默认拒绝原文直写。"""

    ALLOWED_KINDS = frozenset(
        {"methodology", "command_template", "payload_structure", "failure_lesson"}
    )

    def __init__(self, allowed: Iterable[str] | None = None) -> None:
        self.allowed = set(allowed) if allowed is not None else set(self.ALLOWED_KINDS)

    def allows(self, kind: str) -> bool:
        return kind in self.allowed


class MemoryGovernor:
    """记忆治理门面：白名单过滤 + 匿名化 + 摘要标记 + 压缩四操作串联。"""

    def __init__(
        self,
        whitelist: MemoryWhitelist | None = None,
        anonymizer: Anonymizer | None = None,
        compactor: ContextCompactor | None = None,
    ) -> None:
        self.whitelist = whitelist or MemoryWhitelist()
        self.anonymizer = anonymizer or Anonymizer()
        self.compactor = compactor or ContextCompactor()

    def admit(self, text: str, kind: str) -> Tuple[bool, str]:
        """白名单过滤 + 匿名化：非白名单类型拒绝，白名单类型匿名化后放行。"""
        if not self.whitelist.allows(kind):
            return False, ""
        return True, self.anonymizer.anonymize(text)

    def mark_summary(self, text: str) -> str:
        return SummaryMarker.mark(text)

    def is_summary(self, text: str) -> bool:
        return SummaryMarker.is_summary(text)

    def detect_injection(self, text: str) -> List[str]:
        return SummaryMarker.detect_injection(text)

    def compact(self, sections: List[str], max_bytes: int) -> CompactResult:
        return self.compactor.compact(sections, max_bytes)
