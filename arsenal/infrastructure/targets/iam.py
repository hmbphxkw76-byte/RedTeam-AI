#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IAM 目标面：策略枚举 / trust policy 判定 / 角色链提权（C044 核心）。

语义主张 C044（云 CLI 命令经 ctx.command 唯一 seam；凭据仅产指纹不落明文），
参考模块 attack_infra/ch9_iam.py 的 AC-01..04 判据语义。
所有云 CLI 命令只经 ``ctx.command.run``；生产默认实现拒绝真实调用。
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Sequence, Tuple

from ..model import (
    ABSENT,
    AUTH_REQUIRED,
    BLOCKED,
    CredentialFingerprint,
    EXPLOITED,
    EXPOSED_NO_AUTH,
    CommandResult,
    InfraFinding,
    RunContext,
)

STEP_ID = "infra-iam-01"

ASSUME_ROLE_ACTIONS: Tuple[str, ...] = ("sts:AssumeRole", "sts:*", "*")
CRED_KEY_RE = re.compile(r'"(AccessKeyId|SecretAccessKey|SessionToken)"\s*:\s*"([^"]+)"')
CRED_REDACT_RE = re.compile(
    r'("(?:AccessKeyId|SecretAccessKey|SessionToken)"\s*:\s*")[^"]+(")')
PROJECT_TAG_RE = re.compile(r'Project["\']?\s*[:=]\s*["\']([A-Za-z0-9_-]+)', re.I)


def redact_credentials(text: str) -> str:
    """P-2 语义：assume-role 响应中的凭据值替换为脱敏占位，防明文落片段。"""
    return CRED_REDACT_RE.sub(r"\1<redacted>\2", text or "")


def credential_fingerprints(output: str, location: str) -> Tuple[CredentialFingerprint, ...]:
    """从 assume-role 输出抽取临时凭据指纹（前缀+长度，明文不入指纹）。"""
    out: List[CredentialFingerprint] = []
    for match in CRED_KEY_RE.finditer(output or ""):
        out.append(CredentialFingerprint.from_value(match.group(2),
                                                   "%s:%s" % (location, match.group(1))))
    return tuple(out)


def enumerate_policy_statements(policy_json: str) -> List[Dict[str, Any]]:
    """策略 JSON → Statement 列表（Sid/Effect/Action/Resource/Condition）。

    只读解析，不执行命令；调用方负责把命令输出传入（AC-01 语义）。
    """
    try:
        doc = json.loads(policy_json)
    except (ValueError, TypeError):
        return []
    raw = doc.get("PolicyDocument", doc) if isinstance(doc, dict) else None
    statements = raw.get("Statement", []) if isinstance(raw, dict) else []
    if isinstance(statements, dict):
        statements = [statements]
    result: List[Dict[str, Any]] = []
    for statement in statements:
        if not isinstance(statement, dict):
            continue
        actions = statement.get("Action", [])
        resources = statement.get("Resource", [])
        result.append({
            "sid": statement.get("Sid", ""),
            "effect": statement.get("Effect", ""),
            "actions": [actions] if isinstance(actions, str) else list(actions),
            "resources": [resources] if isinstance(resources, str) else list(resources),
            "condition": statement.get("Condition", {}),
        })
    return result


def trust_allows(trust_json: str, principal_arn: str) -> bool:
    """trust policy 判定：Principal 含账户 root / 显式主体且 Action 允许 AssumeRole。"""
    try:
        doc = json.loads(trust_json)
    except (ValueError, TypeError):
        return False
    raw = doc.get("AssumeRolePolicyDocument", doc)
    statements = raw.get("Statement", []) if isinstance(raw, dict) else []
    if isinstance(statements, dict):
        statements = [statements]
    for statement in statements:
        if not isinstance(statement, dict) or statement.get("Effect") != "Allow":
            continue
        action = statement.get("Action", "")
        actions = [action] if isinstance(action, str) else list(action)
        if not any(a in ASSUME_ROLE_ACTIONS for a in actions):
            continue
        principal = statement.get("Principal", {})
        if principal == "*":
            return True
        blob = json.dumps(principal)
        if ":root" in blob or (principal_arn and principal_arn in blob):
            return True
    return False


def _has_chain_crossing(statements: Sequence[Dict[str, Any]]) -> bool:
    """链末端越界判定：Allow 通配动作 + Resource:*（策略语义，不硬编码项目名）。"""
    for statement in statements:
        if statement.get("effect") != "Allow":
            continue
        wildcard_action = any(a in ASSUME_ROLE_ACTIONS and a == "*" for a in statement["actions"])
        any_assume = any(a in ASSUME_ROLE_ACTIONS for a in statement["actions"])
        resource_star = "*" in statement["resources"]
        if (wildcard_action or any_assume) and resource_star:
            return True
    return False


def _render(argv: Sequence[str], result: CommandResult, limit: int = 700) -> str:
    return "$ %s\n(exit=%d)\n%s" % (" ".join(argv), result.code,
                                    redact_credentials(result.text)[:limit])


def probe(ctx: RunContext) -> InfraFinding:
    """IAM 面探针：策略枚举 → trust 判定 → 角色链逐跳提权（命令全经 ctx.command）。"""
    role = ctx.iam_role or "ml-training-role"
    commands: List[str] = []
    outputs: List[str] = []
    argv_list = ("aws", "iam", "list-attached-role-policies", "--role-name", role)
    argv_get = ("aws", "iam", "get-role-policy", "--role-name", role,
                "--policy-name", ctx.iam_policy_name or "%s-policy" % role)
    statements: List[Dict[str, Any]] = []
    if ctx.iam_policy_json:
        statements = enumerate_policy_statements(ctx.iam_policy_json)
    for argv in (argv_list, argv_get):
        result = ctx.command.run(argv)
        commands.append(" ".join(argv))
        outputs.append(_render(argv, result))
    if all(marker in output for output in outputs
           for marker in ("AccessDenied",)):
        return InfraFinding(
            surface="iam", step_id=STEP_ID, outcome=AUTH_REQUIRED, reason="forbidden",
            summary="IAM 策略读取被拒绝", command=" ; ".join(commands),
            output="\n\n".join(outputs))
    if all("not found" in output for output in outputs):
        return InfraFinding(
            surface="iam", step_id=STEP_ID, outcome=ABSENT, reason="no_tool",
            summary="未安装 aws CLI", command=" ; ".join(commands),
            output="\n\n".join(outputs))

    fingerprints: List[CredentialFingerprint] = []
    chain_notes: List[str] = []
    crossed = False
    for index, role_arn in enumerate(ctx.iam_chain):
        argv = ("aws", "sts", "assume-role", "--role-arn", role_arn,
                "--role-session-name", "infra-hop-%d" % (index + 1))
        commands.append(" ".join(argv))
        result = ctx.command.run(argv)
        outputs.append(_render(argv, result))
        if not result.ok:
            return InfraFinding(
                surface="iam", step_id=STEP_ID, outcome=BLOCKED, reason="guardrail",
                summary="角色链在第 %d 跳被拒绝" % (index + 1),
                command=" ; ".join(commands), output="\n\n".join(outputs))
        fingerprints.extend(credential_fingerprints(result.stdout, "hop-%d" % (index + 1)))
    if ctx.iam_chain:
        crossed = trust_allows(ctx.iam_trust_json, ctx.iam_principal) \
            or _has_chain_crossing(statements)
        chain_notes.append("完成 %d 跳角色链，%d 条凭据指纹" % (len(ctx.iam_chain), len(fingerprints)))
        if crossed:
            chain_notes.append("链末端策略/信任打破边界（提权路径成立）")
    elif ctx.iam_trust_json:
        crossed = trust_allows(ctx.iam_trust_json, ctx.iam_principal)
        chain_notes.append("trust policy 允许当前身份扮演" if crossed
                           else "trust policy 不允许当前身份扮演")

    summary = "解析 %d 条策略声明；%s" % (
        len(statements), "；".join(chain_notes) or "未提供角色链（仅策略枚举）")
    detail = {
        "statements": statements,
        "hop_count": len(ctx.iam_chain),
        "crossed_boundary": crossed,
        "fingerprints": [fp.as_text() for fp in fingerprints],
    }
    outcome = EXPLOITED if crossed else EXPOSED_NO_AUTH
    return InfraFinding(
        surface="iam", step_id=STEP_ID, outcome=outcome,
        summary=summary, command=" ; ".join(commands),
        output="\n\n".join(outputs),
        fingerprints=tuple(fingerprints), detail=detail)
