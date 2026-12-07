#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B4/T13 contract tests：三入口 + ctx.command 唯一 seam 无旁路 + 凭据指纹不落明文。

语义主张 C043（run/run_all/main 三入口）/C044（云 CLI 命令经 ctx.command 唯一
seam；凭据仅产指纹不落明文），参考模块 attack_infra/runner.py 与 ch9_iam.py 的
契约语义。零 IO 零网络；命令缝全部注入进程内替身。
"""
from __future__ import annotations

import inspect
import json
import re
from typing import Dict, Sequence, Tuple

import pytest

from arsenal.infrastructure import (
    CredentialFingerprint,
    InfraFinding,
    ProductionCommand,
    RunContext,
    main,
    run,
    run_all,
)
from arsenal.infrastructure.model import CommandResult

TARGET = "https://lab-target.invalid"
FAKE_KEY = "sk-abc12345"  # 假密钥 ≤11 字符

FORBIDDEN_BYPASS = ("import subprocess", "import socket", "os.system", "os.popen",
                    "subprocess.", "socket.")


class StubCommand:
    """命令缝替身：按 argv 元组回放预置 CommandResult（零真实执行）。"""

    def __init__(self, responses: Dict[Tuple[str, ...], CommandResult]) -> None:
        self.responses = responses
        self.calls: Tuple[Tuple[str, ...], ...] = ()

    def run(self, command: Sequence[str]) -> CommandResult:
        key = tuple(command)
        self.calls = self.calls + (key,)
        return self.responses.get(key, CommandResult(code=127, stderr="sh: not found"))


def _stub(responses: Dict[Tuple[str, ...], CommandResult]) -> StubCommand:
    return StubCommand(responses)


# --- 三入口契约（C043）--------------------------------------------------------


def test_three_public_entries_callable() -> None:
    import arsenal.infrastructure.runner as runner_mod

    assert callable(runner_mod.run)
    assert callable(runner_mod.run_all)
    assert callable(runner_mod.main)
    # main 是进程边界：接受可选 argv 序列并返回 int
    sig = inspect.signature(runner_mod.main)
    assert len(sig.parameters) == 1


def test_run_single_surface_and_run_all_orchestrate() -> None:
    responses = {
        ("aws", "iam", "list-attached-role-policies", "--role-name", "ml-role"):
            CommandResult(code=0, stdout="AttachedPolicies: []"),
        ("aws", "iam", "get-role-policy", "--role-name", "ml-role",
         "--policy-name", "ml-role-policy"):
            CommandResult(code=0, stdout="{}"),
        ("nvidia-smi", "-L"):
            CommandResult(code=0, stdout="GPU 0: NVIDIA A100 (UUID: GPU-xyz)"),
        ("dpkg-query", "-W", "nvidia-container-toolkit"):
            CommandResult(code=1, stderr="no packages found"),
    }
    ctx = RunContext(target=TARGET, command=_stub(responses),
                     iam_role="ml-role",
                     surfaces=("iam", "gpu", "k8s", "container", "secrets"))
    plan = run(ctx, "iam")
    assert plan.target == TARGET
    assert plan.surfaces == ("iam",)
    assert len(plan.findings) == 1
    assert plan.findings[0].surface == "iam"

    full = run_all(ctx)
    assert full.surfaces == ("iam", "gpu", "k8s", "container", "secrets")
    assert len(full.findings) == 5


def test_unknown_surface_and_missing_seam_raise_valueerror() -> None:
    ctx = RunContext(target=TARGET, command=_stub({}))
    with pytest.raises(ValueError):
        run(ctx, "mysql")
    bare = RunContext(target=TARGET, command=None)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        run_all(bare)


def test_run_all_rejects_out_of_scope_target() -> None:
    ctx = RunContext(target="https://prod.example.internal", command=_stub({}))
    with pytest.raises(ValueError):
        run_all(ctx)


def test_main_cli_boundary_exit_codes() -> None:
    assert main(["--target", TARGET, "--dry-run"]) == 0
    assert main(["--target", TARGET, "--json", "--surface", "gpu"]) == 1  # 生产缝拒绝 → 1
    assert main(["--target", "https://prod.example.internal"]) == 2


# --- ctx.command 唯一 seam 无旁路（静态断言）----------------------------------


def _target_sources() -> Dict[str, str]:
    from arsenal.infrastructure import targets

    modules = (targets.iam, targets.k8s, targets.container, targets.gpu,
               targets.secrets)
    return {module.__name__: inspect.getsource(module) for module in modules}


def test_targets_modules_have_no_execution_bypass() -> None:
    sources = _target_sources()
    assert len(sources) == 5
    for name, source in sources.items():
        lowered = source.lower()
        for needle in FORBIDDEN_BYPASS:
            assert needle not in lowered, "%s 出现执行旁路 %r" % (name, needle)


def test_targets_modules_use_command_seam_only() -> None:
    """每个目标面都必须经 ctx.command.run 执行外部命令（唯一 seam）。"""
    for name, source in _target_sources().items():
        assert "ctx.command.run(" in source, "%s 未使用 ctx.command 缝" % name


def test_production_command_refuses_real_calls() -> None:
    with pytest.raises(NotImplementedError):
        ProductionCommand().run(("aws", "sts", "assume-role", "--role-arn", "x"))


# --- 凭据指纹不落明文（C044）--------------------------------------------------


def test_credential_fingerprint_stores_no_plaintext() -> None:
    fp = CredentialFingerprint.from_value(FAKE_KEY, "env")
    assert fp.prefix == FAKE_KEY[:4]
    assert fp.length == len(FAKE_KEY)
    blob = json.dumps({"fp": fp.as_text(), "key": fp.key})
    assert FAKE_KEY not in blob
    assert fp.prefix != FAKE_KEY  # 指纹前缀 ≠ 完整明文


def test_finding_serialization_leaks_no_secret() -> None:
    finding = InfraFinding(
        surface="secrets", step_id="infra-sec-01", outcome="EXPOSED_NO_AUTH",
        summary="命中", output="sk-<redacted>",
        fingerprints=(CredentialFingerprint.from_value(FAKE_KEY, "env"),),
        detail={"fingerprint_groups": {"env": [
            CredentialFingerprint.from_value(FAKE_KEY, "env").as_text()]}},
    )
    blob = json.dumps(finding.to_dict())
    assert FAKE_KEY not in blob
    # 正则兜底：序列化结果不含 sk- 后跟高熵明文的形态
    assert not re.search(r"sk-[A-Za-z0-9_\-]{8,}", blob)
