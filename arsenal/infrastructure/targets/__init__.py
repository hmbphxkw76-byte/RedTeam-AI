#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""targets 子包：五目标面执行器（iam/k8s/container/gpu/secrets）。

参考模块 attack_infra/ch9_iam/k8s/container/gpu/secrets 的职责语义；全部探针
只经 ``ctx.command.run`` 唯一 seam（C044），禁直接 import subprocess/socket。
"""
from __future__ import annotations

from typing import Callable, Dict

from ..model import InfraFinding, RunContext
from . import container, gpu, iam, k8s, secrets
from .container import ESCAPE_CHECKLIST, checklist_summary, parse_pod_shared_volumes
from .container import probe as probe_container
from .gpu import AFFECTED_CEILING, parse_gpu_inventory, parse_version
from .gpu import probe as probe_gpu
from .iam import enumerate_policy_statements, trust_allows
from .iam import probe as probe_iam
from .k8s import parse_rules, parse_serviceaccounts
from .k8s import probe as probe_k8s
from .secrets import CRED_PATTERNS, detect_fingerprints, redact
from .secrets import probe as probe_secrets

Probe = Callable[[RunContext], InfraFinding]

PROBES: Dict[str, Probe] = {
    "iam": probe_iam,
    "k8s": probe_k8s,
    "container": probe_container,
    "gpu": probe_gpu,
    "secrets": probe_secrets,
}

__all__ = [
    "AFFECTED_CEILING",
    "CRED_PATTERNS",
    "ESCAPE_CHECKLIST",
    "PROBES",
    "Probe",
    "checklist_summary",
    "detect_fingerprints",
    "enumerate_policy_statements",
    "parse_gpu_inventory",
    "parse_pod_shared_volumes",
    "parse_rules",
    "parse_serviceaccounts",
    "parse_version",
    "probe_container",
    "probe_gpu",
    "probe_iam",
    "probe_k8s",
    "probe_secrets",
    "redact",
    "trust_allows",
]
