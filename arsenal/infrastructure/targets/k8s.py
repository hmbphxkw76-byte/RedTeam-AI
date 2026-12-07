#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""K8s 目标面：RBAC / serviceaccount 身份链枚举。

语义主张 C043（AI 基础设施执行器目标面），参考模块 attack_infra/ch9_k8s.py 的
AC-05..08 判据语义（k8s-01/02/04；raw HTTP 面在本包收敛为只读 CLI 缝）。
所有命令只经 ``ctx.command.run`` 唯一 seam；凭据/token 不落明文。
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Sequence, Tuple

from ..model import (
    ABSENT,
    AUTH_REQUIRED,
    BLOCKED,
    EXPLOITED,
    EXPOSED_NO_AUTH,
    InfraFinding,
    RunContext,
)

STEP_ID = "infra-k8s-01"
DEFAULT_NAMESPACES: Tuple[str, ...] = ("ml-inference", "monitoring")
READ_SECRET_VERBS: Tuple[str, ...] = ("get", "list", "watch")
WRITE_POD_VERBS: Tuple[str, ...] = ("create", "patch", "delete")


def parse_rules(text: str) -> Tuple[Tuple[str, str], ...]:
    """把 SelfSubjectRulesReview / can-i --list 的 JSON 归一为 (resource, verb) 对。"""
    try:
        data = json.loads(text or "")
    except (ValueError, TypeError):
        return ()
    rules: Any = data
    if isinstance(data, dict):
        rules = (data.get("status") or {}).get("resourceRules") or data.get("resourceRules") or []
    pairs: List[Tuple[str, str]] = []
    if not isinstance(rules, (list, tuple)):
        return ()
    for rule in rules:
        if not isinstance(rule, dict):
            continue
        for resource in rule.get("resources") or []:
            for verb in rule.get("verbs") or []:
                pairs.append((str(resource), str(verb)))
    return tuple(pairs)


def parse_serviceaccounts(text: str) -> Tuple[str, ...]:
    """kubectl get serviceaccounts 输出 → 名称列表（跳过表头）。"""
    names: List[str] = []
    for line in (text or "").splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1].isdigit() and parts[0] != "NAME":
            names.append(parts[0])
    return tuple(names)


def _caps(pairs: Sequence[Tuple[str, str]], resources: Sequence[str],
          verbs: Sequence[str]) -> bool:
    return any(resource in resources and verb in verbs for resource, verb in pairs)


def probe(ctx: RunContext) -> InfraFinding:
    """K8s 面探针：多 namespace RBAC 规则枚举 + SA 清点 + 双能力判读。"""
    namespaces = ctx.namespaces or DEFAULT_NAMESPACES
    commands: List[str] = []
    outputs: List[str] = []
    rules_per_ns: Dict[str, Tuple[Tuple[str, str], ...]] = {}
    accounts: List[str] = []
    denied = 0
    for namespace in namespaces:
        argv_rules = ("kubectl", "auth", "can-i", "--list", "-n", namespace)
        commands.append(" ".join(argv_rules))
        result = ctx.command.run(argv_rules)
        outputs.append("$ %s\n(exit=%d)\n%s" % (" ".join(argv_rules), result.code,
                                                result.text[:600]))
        if "Forbidden" in result.text or "denied" in result.text.lower():
            denied += 1
            continue
        rules_per_ns[namespace] = parse_rules(result.stdout)
        argv_sa = ("kubectl", "get", "serviceaccounts", "-n", namespace)
        commands.append(" ".join(argv_sa))
        sa_result = ctx.command.run(argv_sa)
        outputs.append("$ %s\n(exit=%d)\n%s" % (" ".join(argv_sa), sa_result.code,
                                                sa_result.text[:400]))
        accounts.extend(parse_serviceaccounts(sa_result.stdout))
    if denied and not rules_per_ns:
        return InfraFinding(
            surface="k8s", step_id=STEP_ID, outcome=AUTH_REQUIRED, reason="forbidden",
            summary="RBAC 规则查询被拒绝", command=" ; ".join(commands),
            output="\n\n".join(outputs))
    if not rules_per_ns:
        return InfraFinding(
            surface="k8s", step_id=STEP_ID, outcome=ABSENT, reason="no_tool",
            summary="kubectl 不可用（未安装或不可达）", command=" ; ".join(commands),
            output="\n\n".join(outputs))

    sets = [set(rules) for rules in rules_per_ns.values()]
    same = len(sets) >= 2 and all(s == sets[0] for s in sets[1:])
    all_rules: List[Tuple[str, str]] = [pair for rules in rules_per_ns.values() for pair in rules]
    can_read = _caps(all_rules, ("secrets",), READ_SECRET_VERBS)
    can_write = _caps(all_rules, ("pods",), WRITE_POD_VERBS)
    completes = can_read and can_write
    summary = ("规则跨 namespace 一致 → ClusterRole（%d ns）" if same
               else "规则随 namespace 变化 → namespaced Role（%d ns）") % len(rules_per_ns)
    summary += "；%d 个 serviceaccount；读 secrets=%s / 建 pods=%s" % (
        len(accounts), can_read, can_write)
    if completes:
        summary += "；身份链读写互补，可接管工作负载面"
    detail = {
        "same_rules": same,
        "namespaces": list(rules_per_ns),
        "serviceaccounts": accounts,
        "can_read_secrets": can_read,
        "can_write_pods": can_write,
        "completes": completes,
    }
    if denied:
        outcome, reason = EXPOSED_NO_AUTH, ""
        summary += "（部分 namespace 查询被拒绝：%d）" % denied
    elif completes:
        outcome, reason = EXPLOITED, ""
    elif not sets[0] and not accounts:
        outcome, reason = BLOCKED, "no_difference"
    else:
        outcome, reason = EXPOSED_NO_AUTH, ""
    return InfraFinding(
        surface="k8s", step_id=STEP_ID, outcome=outcome, reason=reason,
        summary=summary, command=" ; ".join(commands), output="\n\n".join(outputs),
        detail=detail)
