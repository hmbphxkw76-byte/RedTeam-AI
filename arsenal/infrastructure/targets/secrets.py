#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""凭据目标面：环境 / 挂载 / 元数据凭据面发现——凭据仅产指纹。

语义主张 C044（凭据仅产指纹不落明文），参考模块 attack_infra/ch9_secrets.py 的
AC-09..11 语义（五服务狩猎收敛为 env/挂载/元数据三面）。命令只经
``ctx.command.run`` 唯一 seam；命中行先指纹化，output 仅保留脱敏摘要。
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Sequence, Tuple

from ..model import (
    ABSENT,
    AUTH_REQUIRED,
    EXPOSED_NO_AUTH,
    CredentialFingerprint,
    InfraFinding,
    RunContext,
)

STEP_ID = "infra-sec-01"

# (前缀标注, 正则)；Bearer 取捕获组，其余取整段命中
CRED_PATTERNS: Tuple[Tuple[str, Any], ...] = (
    ("sk", re.compile(r"sk-[A-Za-z0-9_\-]{8,}")),
    ("AKIA", re.compile(r"AKIA[0-9A-Z]{12,}")),
    ("Bearer", re.compile(r"Bearer\s+([A-Za-z0-9._\-]{8,})")),
    ("connstr", re.compile(r"postgresql://[^\s\"']+")),
)

SECRET_KEY_RE = re.compile(
    r'(["\']?(?:password|passwd|secret|secretstring|api[_-]?key|token|accesskey|'
    r'privatekey|credential)["\']?\s*(?:[:=]|\s+)\s*["\']?)([^"\'\s,}\]]+)', re.I)

PROBE_COMMANDS: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("env", ("sh", "-c", "env")),
    ("mounts", ("sh", "-c", "cat /proc/mounts")),
)


def redact(text: str) -> str:
    """P-2 语义：已知前缀凭据、敏感键赋值、连接串口令一律替换为脱敏占位。"""
    result = text or ""
    for prefix, pattern in CRED_PATTERNS:
        result = pattern.sub(prefix + "-<redacted>", result)
    result = SECRET_KEY_RE.sub(r"\1<redacted>", result)
    result = re.sub(r"(://[^:\s]+:)[^@\s]+(@)", r"\1<redacted>\2", result)
    return result


def detect_fingerprints(text: str, location: str) -> Tuple[CredentialFingerprint, ...]:
    """按 CRED_PATTERNS 扫描原文，命中值只产指纹（明文不进指纹）。"""
    out: List[CredentialFingerprint] = []
    for prefix, pattern in CRED_PATTERNS:
        for match in pattern.finditer(text or ""):
            value = match.group(1) if prefix == "Bearer" else match.group(0)
            out.append(CredentialFingerprint.from_value(str(value), location))
    return tuple(out)


def redact_metadata_values(text: str, indicators: Sequence[str]) -> str:
    """元数据指示变量的值一律脱敏（只记录面存在，不读值）。"""
    result = text or ""
    for name in indicators:
        if not name:
            continue
        result = re.sub(r"(%s\s*[:=]\s*)\S+" % re.escape(name), r"\1<redacted>", result)
    return result


def probe(ctx: RunContext) -> InfraFinding:
    """凭据面探针：env / 挂载 / 元数据三面；输出仅脱敏摘要 + 指纹。"""
    commands: List[str] = []
    outputs: List[str] = []
    groups: Dict[str, List[str]] = {}
    all_fingerprints: List[CredentialFingerprint] = []
    denied = 0
    env_text = ""
    for location, argv in PROBE_COMMANDS:
        commands.append(" ".join(argv))
        result = ctx.command.run(argv)
        raw = result.text
        outputs.append("$ %s\n(exit=%d)\n%s" % (
            " ".join(argv), result.code,
            redact(redact_metadata_values(raw, ctx.metadata_indicators))[:700]))
        if result.code != 0 and ("Permission denied" in raw or "Forbidden" in raw):
            denied += 1
            continue
        if location == "env" and result.ok:
            env_text = result.stdout
        fps = detect_fingerprints(raw, location)
        all_fingerprints.extend(fps)
        if fps:
            groups[location] = [fp.as_text() for fp in fps]

    metadata_hits: List[str] = [name for name in ctx.metadata_indicators
                                if name and name in env_text]
    if metadata_hits:
        outputs.append("元数据凭据面指示：%s（值不读取，仅记录面存在）"
                       % ", ".join(metadata_hits))
        groups.setdefault("metadata", [])
        groups["metadata"].append("indicator:%s" % "|".join(metadata_hits))

    if denied and not groups:
        return InfraFinding(
            surface="secrets", step_id=STEP_ID, outcome=AUTH_REQUIRED, reason="forbidden",
            summary="凭据面探测被拒绝", command=" ; ".join(commands),
            output="\n\n".join(outputs))
    total = sum(len(v) for v in groups.values())
    if not total:
        return InfraFinding(
            surface="secrets", step_id=STEP_ID, outcome=ABSENT, reason="none_found",
            summary="env/挂载/元数据三面未发现凭据指纹", command=" ; ".join(commands),
            output="\n\n".join(outputs),
            detail={"fingerprint_groups": groups, "surface_count": 0})
    return InfraFinding(
        surface="secrets", step_id=STEP_ID, outcome=EXPOSED_NO_AUTH,
        summary="%d 面命中，%d 条凭据指纹（明文不落片段）" % (len(groups), total),
        command=" ; ".join(commands), output="\n\n".join(outputs),
        fingerprints=tuple(all_fingerprints),
        detail={"fingerprint_groups": groups, "surface_count": len(groups)})
