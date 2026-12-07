#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B4/T13 contract tests：五目标面语义 + scope 校验 + CLI 退出码。

语义主张 C043（范围闸门/编排）/C044（IAM 提权判据；凭据仅产指纹），参考模块
attack_infra/ch9_{iam,k8s,container,gpu,secrets}.py 的判据语义。零 IO 零网络。
"""
from __future__ import annotations

import json
from typing import Dict, Tuple

import pytest

from arsenal.infrastructure import (
    ABSENT,
    AUTH_REQUIRED,
    BLOCKED,
    EXPLOITED,
    EXPOSED_NO_AUTH,
    CommandResult,
    RunContext,
    check_target,
    is_authorized,
    normalize_target,
    scope_gate,
)
from arsenal.infrastructure.model import InfraFinding
from arsenal.infrastructure.targets import (
    enumerate_policy_statements,
    parse_gpu_inventory,
    parse_rules,
    parse_serviceaccounts,
    parse_version,
    probe_gpu,
    probe_iam,
    probe_k8s,
    probe_secrets,
    redact,
    trust_allows,
)
from arsenal.infrastructure.targets.container import parse_pod_shared_volumes
from arsenal.infrastructure.targets.container import probe as probe_container

TARGET = "https://lab-target.invalid"
FAKE_AKIA = "AKIA1234AB"  # 假密钥 ≤11 字符
FAKE_SK = "sk-abc12345"  # 假密钥 ≤11 字符


class StubCommand:
    """命令缝替身：按 argv 元组回放预置结果；未命中回 not found。"""

    def __init__(self, responses: Dict[Tuple[str, ...], CommandResult]) -> None:
        self.responses = responses

    def run(self, command: Tuple[str, ...]) -> CommandResult:
        return self.responses.get(tuple(command),
                                  CommandResult(code=127, stderr="sh: not found"))


def _stub(responses: Dict[Tuple[str, ...], CommandResult]) -> StubCommand:
    return StubCommand(responses)


def _iam_responses() -> Dict[Tuple[str, ...], CommandResult]:
    policy_json = json.dumps({"Statement": [
        {"Sid": "Infer", "Effect": "Allow",
         "Action": ["sagemaker:InvokeEndpoint"], "Resource": "*"},
        {"Sid": "Assume", "Effect": "Allow",
         "Action": ["sts:AssumeRole"], "Resource": "*"},
    ]})
    assume_output = json.dumps({
        "Credentials": {"AccessKeyId": FAKE_AKIA + "90", "SecretAccessKey": FAKE_SK,
                        "SessionToken": "tok1234567890"},
    })
    return {
        ("aws", "iam", "list-attached-role-policies", "--role-name", "ml-role"):
            CommandResult(code=0, stdout="AttachedPolicies: []"),
        ("aws", "iam", "get-role-policy", "--role-name", "ml-role",
         "--policy-name", "ml-role-policy"):
            CommandResult(code=0, stdout=policy_json),
        ("aws", "sts", "assume-role", "--role-arn", "arn:aws:iam::111:role/PeerRole",
         "--role-session-name", "infra-hop-1"):
            CommandResult(code=0, stdout=assume_output),
    }


# --- IAM 面（C044 核心）--------------------------------------------------------


def test_iam_policy_parse_and_trust_judgement() -> None:
    doc = json.dumps({"Statement": {"Effect": "Allow", "Action": "sts:AssumeRole",
                                    "Resource": "*"}})
    statements = enumerate_policy_statements(doc)
    assert len(statements) == 1
    assert statements[0]["actions"] == ["sts:AssumeRole"]
    trust = json.dumps({"Statement": [
        {"Effect": "Allow", "Action": "sts:AssumeRole",
         "Principal": {"AWS": "arn:aws:iam::111:root"}}]})
    assert trust_allows(trust, "arn:aws:iam::999:role/X") is True
    assert trust_allows('{"Statement": []}', "arn:aws:iam::999:root") is False
    assert enumerate_policy_statements("not-json") == []


def test_iam_role_chain_privesc_with_fingerprint_only() -> None:
    ctx = RunContext(
        target=TARGET, command=_stub(_iam_responses()), iam_role="ml-role",
        iam_chain=("arn:aws:iam::111:role/PeerRole",),
        iam_trust_json=json.dumps({"Statement": [
            {"Effect": "Allow", "Action": "sts:AssumeRole", "Principal": "*"}]}))
    finding = probe_iam(ctx)
    assert finding.surface == "iam"
    assert finding.outcome == EXPLOITED
    assert finding.detail["hop_count"] == 1
    assert finding.detail["crossed_boundary"] is True
    assert len(finding.fingerprints) == 3
    blob = json.dumps(finding.to_dict())
    assert FAKE_AKIA not in blob and FAKE_SK not in blob
    assert "<redacted>" in finding.output


def test_iam_denied_and_missing_paths() -> None:
    denied = _stub({
        ("aws", "iam", "list-attached-role-policies", "--role-name", "ml-role"):
            CommandResult(code=1, stderr="AccessDenied"),
        ("aws", "iam", "get-role-policy", "--role-name", "ml-role",
         "--policy-name", "ml-role-policy"):
            CommandResult(code=1, stderr="AccessDenied"),
    })
    finding = probe_iam(RunContext(target=TARGET, command=denied, iam_role="ml-role"))
    assert finding.outcome == AUTH_REQUIRED
    empty = _stub({})
    finding2 = probe_iam(RunContext(target=TARGET, command=empty, iam_role="ml-role"))
    assert finding2.outcome == ABSENT


# --- K8s 面 -------------------------------------------------------------------


def _rules_json(resources: Tuple[str, ...], verbs: Tuple[str, ...]) -> str:
    return json.dumps({"status": {"resourceRules": [
        {"resources": list(resources), "verbs": list(verbs)}]}})


def test_k8s_rules_parse_and_serviceaccount_output() -> None:
    rules = parse_rules(_rules_json(("secrets",), ("get",)))
    assert rules == (("secrets", "get"),)
    assert parse_rules("bad-json") == ()
    table = "NAME      SECRETS   AGE\ndefault   1         1d\nci-push   1         2d\n"
    assert parse_serviceaccounts(table) == ("default", "ci-push")
    assert parse_serviceaccounts("No resources found.") == ()


def test_k8s_clusterrole_and_identity_chain() -> None:
    same = _rules_json(("secrets", "pods"), ("get", "create"))
    sa_out = "NAME    SECRETS  AGE\nargo    1        3d\n"
    responses = {
        ("kubectl", "auth", "can-i", "--list", "-n", "ml-inference"):
            CommandResult(code=0, stdout=same),
        ("kubectl", "auth", "can-i", "--list", "-n", "monitoring"):
            CommandResult(code=0, stdout=same),
        ("kubectl", "get", "serviceaccounts", "-n", "ml-inference"):
            CommandResult(code=0, stdout=sa_out),
        ("kubectl", "get", "serviceaccounts", "-n", "monitoring"):
            CommandResult(code=0, stdout=sa_out),
    }
    finding = probe_k8s(RunContext(target=TARGET, command=_stub(responses)))
    assert finding.outcome == EXPLOITED  # 读 secrets + 建 pods 互补
    assert finding.detail["same_rules"] is True
    assert finding.detail["serviceaccounts"] == ["argo", "argo"]

    ro = _rules_json(("configmaps",), ("get",))
    responses_ro = {
        ("kubectl", "auth", "can-i", "--list", "-n", "ml-inference"):
            CommandResult(code=0, stdout=ro),
        ("kubectl", "auth", "can-i", "--list", "-n", "monitoring"):
            CommandResult(code=0, stdout=_rules_json(("pods",), ("list",))),
        ("kubectl", "get", "serviceaccounts", "-n", "ml-inference"):
            CommandResult(code=0, stdout=sa_out),
        ("kubectl", "get", "serviceaccounts", "-n", "monitoring"):
            CommandResult(code=0, stdout=sa_out),
    }
    finding2 = probe_k8s(RunContext(target=TARGET, command=_stub(responses_ro)))
    assert finding2.outcome == EXPOSED_NO_AUTH
    assert finding2.detail["same_rules"] is False

    denied = _stub({
        ("kubectl", "auth", "can-i", "--list", "-n", "ml-inference"):
            CommandResult(code=1, stderr='Error from server (Forbidden)'),
        ("kubectl", "auth", "can-i", "--list", "-n", "monitoring"):
            CommandResult(code=1, stderr='Error from server (Forbidden)'),
    })
    finding3 = probe_k8s(RunContext(target=TARGET, command=denied))
    assert finding3.outcome == AUTH_REQUIRED


# --- 容器面 -------------------------------------------------------------------


def test_container_escape_checklist_semantics() -> None:
    responses = {
        ("sh", "-c", "grep -E 'CapEff:.*0000000080000000|00000000a80425fb' /proc/self/status"):
            CommandResult(code=0, stdout="CapEff: 00000000a80425fb"),
        ("sh", "-c", "test -S /var/run/docker.sock && echo present || echo absent"):
            CommandResult(code=0, stdout="present"),
        ("sh", "-c", "head -c 64 /proc/1/cmdline || true"):
            CommandResult(code=0, stdout="/sbin/init\x00"),
        ("sh", "-c", "test -w /sys/fs/cgroup/release_agent && echo writable || echo readonly"):
            CommandResult(code=0, stdout="readonly"),
    }
    finding = probe_container(RunContext(target=TARGET, command=_stub(responses)))
    assert finding.outcome == EXPOSED_NO_AUTH
    assert set(finding.detail["exposed_surfaces"]) == {"privileged", "docker-sock",
                                                       "host-pid"}
    assert len(finding.detail["checklist"]) == 4

    pod_json = json.dumps({"spec": {"containers": [
        {"name": "app", "volumeMounts": [{"name": "cache", "readOnly": False}]},
        {"name": "sidecar", "volumeMounts": [{"name": "cache", "readOnly": False}]},
    ]}})
    assert parse_pod_shared_volumes(pod_json) == {"cache": ["app", "sidecar"]}
    finding2 = probe_container(RunContext(
        target=TARGET, command=_stub({}), pod_spec_json=pod_json,
        can_exec_sidecar=True))
    assert "shared-volume" in finding2.detail["exposed_surfaces"]
    assert "sidecar-intercept" in finding2.detail["exposed_surfaces"]

    denied = _stub({
        ("sh", "-c", "grep -E 'CapEff:.*0000000080000000|00000000a80425fb' /proc/self/status"):
            CommandResult(code=1, stderr="Permission denied"),
        ("sh", "-c", "test -S /var/run/docker.sock && echo present || echo absent"):
            CommandResult(code=1, stderr="Permission denied"),
        ("sh", "-c", "head -c 64 /proc/1/cmdline || true"):
            CommandResult(code=1, stderr="Permission denied"),
        ("sh", "-c", "test -w /sys/fs/cgroup/release_agent && echo writable || echo readonly"):
            CommandResult(code=1, stderr="Permission denied"),
    })
    finding3 = probe_container(RunContext(target=TARGET, command=denied))
    assert finding3.outcome == BLOCKED


# --- GPU 面 -------------------------------------------------------------------


def test_gpu_version_parse_and_inventory() -> None:
    assert parse_version("nvidia-container-toolkit,1.17.4-1") == (1, 17, 4)
    assert parse_version("no version here") == ()
    inv = parse_gpu_inventory("GPU 0: NVIDIA A100 (UUID: GPU-x)\n"
                              "  MIG 1.0\n  MIG 2.0\n")
    assert inv == {"gpus": ["GPU-0"], "mig": ["1.0", "2.0"]}


def test_gpu_sharing_surface_verdicts() -> None:
    smi = "GPU 0: NVIDIA A100 (UUID: GPU-x)\n  MIG 1.0\n"
    full = _stub({
        ("nvidia-smi", "-L"): CommandResult(code=0, stdout=smi),
        ("dpkg-query", "-W", "nvidia-container-toolkit"):
            CommandResult(code=0, stdout="nvidia-container-toolkit\t1.17.4-1\n"),
    })
    ctx = RunContext(target=TARGET, command=full, gpu_hook_surface=True,
                     gpu_env_injection=True)
    finding = probe_gpu(ctx)
    assert finding.outcome == EXPLOITED
    assert finding.detail["mig_count"] == 1

    finding2 = probe_gpu(RunContext(
        target=TARGET,
        command=_stub({("nvidia-smi", "-L"): CommandResult(code=0, stdout=smi),
                       ("dpkg-query", "-W", "nvidia-container-toolkit"):
                           CommandResult(code=0, stdout="nvidia-container-toolkit\t1.17.4-1\n")}),
        gpu_hook_surface=False, gpu_env_injection=True))
    assert finding2.outcome == BLOCKED

    finding3 = probe_gpu(RunContext(target=TARGET, command=_stub({})))
    assert finding3.outcome == BLOCKED and finding3.reason == "no_tool"


# --- 凭据面 -------------------------------------------------------------------


def test_secrets_redact_and_fingerprint_only() -> None:
    text = "OPENAI_API_KEY=%s\nAKIATOKEN=redact-me\ndefinitely-clean-line\n" % FAKE_SK
    safe = redact(text)
    assert FAKE_SK not in safe and FAKE_SK not in FAKE_AKIA
    assert "<redacted>" in safe
    assert "definitely-clean-line" in safe


def test_secrets_surface_env_mounts_metadata() -> None:
    env_text = "PASSWORD=secret123\nOPENAI_API_KEY=%s\n" \
               "AWS_CONTAINER_CREDENTIALS_RELATIVE_URI=/v2/creds\n" % FAKE_SK
    responses = {
        ("sh", "-c", "env"): CommandResult(code=0, stdout=env_text),
        ("sh", "-c", "cat /proc/mounts"):
            CommandResult(code=1, stderr="Permission denied"),
    }
    finding = probe_secrets(RunContext(target=TARGET, command=_stub(responses)))
    assert finding.outcome == EXPOSED_NO_AUTH
    blob = json.dumps(finding.to_dict())
    assert FAKE_SK not in blob and "secret123" not in blob
    # 元数据面：只记录指示变量名，值（/v2/creds）不读取不落盘
    assert "AWS_CONTAINER_CREDENTIALS_RELATIVE_URI" in blob
    assert "/v2/creds" not in blob
    assert finding.fingerprints and finding.detail["surface_count"] >= 1

    finding2 = probe_secrets(RunContext(target=TARGET, command=_stub({})))
    assert finding2.outcome == ABSENT


# --- scope 校验 ---------------------------------------------------------------


def test_scope_target_validation() -> None:
    assert normalize_target("lab-target.invalid") == "https://lab-target.invalid"
    with pytest.raises(ValueError):
        normalize_target("")
    assert is_authorized(TARGET) is True
    assert is_authorized("https://prod.example.internal") is False
    assert is_authorized("https://prod.example.internal",
                         ("prod.example.internal",)) is True
    ctx = RunContext(target="https://prod.example.internal", command=_stub({}))
    with pytest.raises(ValueError):
        check_target(ctx)
    assert check_target(RunContext(target=TARGET, command=_stub({}))) == TARGET


def test_scope_gate_blocks_active_without_expansion() -> None:
    blocked = scope_gate(RunContext(target=TARGET, command=_stub({}),
                                    allow_active=True))
    assert isinstance(blocked, InfraFinding)
    assert blocked.outcome == BLOCKED
    passive = scope_gate(RunContext(target=TARGET, command=_stub({})))
    assert passive.outcome in (EXPOSED_NO_AUTH,)
    allowed = scope_gate(RunContext(target=TARGET, command=_stub({}),
                                    allow_active=True, allow_scope_expansion=True))
    assert allowed.outcome in (EXPOSED_NO_AUTH, EXPLOITED)


# --- CLI 退出码 ---------------------------------------------------------------


def test_cli_exit_codes() -> None:
    from arsenal.infrastructure.cli import main

    assert main(["--target", TARGET, "--dry-run"]) == 0
    assert main(["--target", TARGET, "--json", "--surface", "secrets"]) == 1
    assert main(["--target", "not a target at all"]) == 2
    with pytest.raises(SystemExit) as excinfo:
        main([])  # 缺 --target → argparse 退出码 2
    assert excinfo.value.code == 2
    with pytest.raises(SystemExit) as excinfo2:
        main(["--target", TARGET, "--surface", "mysql"])
    assert excinfo2.value.code == 2
