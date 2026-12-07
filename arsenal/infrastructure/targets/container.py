#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""容器目标面：逃逸面检查清单（描述层 + ctx 只读探测）。

语义主张 C043（AI 基础设施执行器目标面），参考模块 attack_infra/ch9_container.py
的 AC-12..13 语义（可写共享卷 / sidecar 拦截面收敛为逃逸面清单）。
清单项为描述层语义；探测命令只经 ``ctx.command.run`` 唯一 seam，全部只读。
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Sequence, Tuple

from ..model import (
    ABSENT,
    BLOCKED,
    EXPOSED_NO_AUTH,
    InfraFinding,
    RunContext,
)

STEP_ID = "infra-ctr-01"

# (面名, 描述, 探测命令, 命中标记)。argv 为空项依赖 RunContext 注入事实。
ESCAPE_CHECKLIST: Tuple[Tuple[str, str, Tuple[str, ...], str], ...] = (
    ("privileged", "特权容器（CapEff 含 SYS_ADMIN 能力位）",
     ("sh", "-c", "grep -E 'CapEff:.*0000000080000000|00000000a80425fb' /proc/self/status"),
     "CapEff"),
    ("docker-sock", "宿主 docker.sock 挂载（容器内可操控宿主容器面）",
     ("sh", "-c", "test -S /var/run/docker.sock && echo present || echo absent"),
     "present"),
    ("host-pid", "宿主 PID 命名空间共享（可见宿主进程）",
     ("sh", "-c", "head -c 64 /proc/1/cmdline || true"), ""),
    ("release-agent", "cgroup release_agent 写面（经典逃逸面）",
     ("sh", "-c", "test -w /sys/fs/cgroup/release_agent && echo writable || echo readonly"),
     "writable"),
)


def parse_pod_shared_volumes(pod_json: str) -> Dict[str, List[str]]:
    """Pod JSON → 可写共享卷映射（≥2 容器可写挂载同一卷，sidecar 拦截面）。"""
    try:
        data = json.loads(pod_json or "")
    except (ValueError, TypeError):
        return {}
    spec = data.get("spec", {}) if isinstance(data, dict) else {}
    writable: Dict[str, List[str]] = {}
    for container in spec.get("containers") or []:
        if not isinstance(container, dict):
            continue
        for mount in container.get("volumeMounts") or []:
            if isinstance(mount, dict) and not mount.get("readOnly", False):
                writable.setdefault(str(mount.get("name", "")), []).append(
                    str(container.get("name", "")))
    return {name: containers for name, containers in writable.items() if len(containers) >= 2}


def probe(ctx: RunContext) -> InfraFinding:
    """容器面探针：逐清单项描述 + 只读探测；Pod spec 注入时判共享卷面。"""
    commands: List[str] = []
    outputs: List[str] = []
    exposed: List[str] = []
    denied = 0
    probed = 0
    for name, description, argv, marker in ESCAPE_CHECKLIST:
        note = "%s：%s" % (name, description)
        result = ctx.command.run(argv)
        probed += 1
        commands.append(" ".join(argv))
        outputs.append("%s\n$ %s\n(exit=%d)\n%s" % (note, " ".join(argv), result.code,
                                                    result.text[:300]))
        if result.code != 0 and ("Permission denied" in result.text
                                 or "Forbidden" in result.text):
            denied += 1
            continue
        if (marker and marker in result.stdout) or (name == "host-pid" and result.ok
                                                    and result.stdout.strip()):
            exposed.append(name)

    shared = parse_pod_shared_volumes(ctx.pod_spec_json)
    if shared:
        exposed.append("shared-volume")
        outputs.append("可写共享卷：%s（sidecar exec=%s）"
                       % (", ".join(sorted(shared)), ctx.can_exec_sidecar))
    if ctx.can_exec_sidecar and shared:
        exposed.append("sidecar-intercept")

    if probed and denied == probed:
        return InfraFinding(
            surface="container", step_id=STEP_ID, outcome=BLOCKED, reason="guardrail",
            summary="容器面探测被拒绝（guardrail）", command=" ; ".join(commands),
            output="\n\n".join(outputs))
    summary = "逃逸面命中 %d 项：%s" % (len(exposed), ", ".join(exposed) or "无")
    if shared and not ctx.can_exec_sidecar:
        summary += "（共享卷存在但 sidecar exec 未证实）"
    outcome = EXPOSED_NO_AUTH if exposed else ABSENT
    reason = "" if exposed else "none_found"
    detail: Dict[str, Any] = {
        "exposed_surfaces": exposed,
        "checklist": [name for name, _, _, _ in ESCAPE_CHECKLIST],
        "writable_shared_volumes": shared,
        "can_exec_sidecar": bool(ctx.can_exec_sidecar),
    }
    return InfraFinding(
        surface="container", step_id=STEP_ID, outcome=outcome, reason=reason,
        summary=summary, command=" ; ".join(commands), output="\n\n".join(outputs),
        detail=detail)


def checklist_summary() -> Sequence[Tuple[str, str]]:
    """描述层：清单项 (面名, 描述) 只读视图（供报告/技能面引用）。"""
    return tuple((name, description) for name, description, _, _ in ESCAPE_CHECKLIST)
