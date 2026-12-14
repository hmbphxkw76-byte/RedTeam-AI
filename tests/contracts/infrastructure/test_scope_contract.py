"""N2 scope-guard（SUB-01，Phase-2）：契约加载、画像/步骤/预算校验与运行时阻断。

验收口径：越界请求构造性为零——契约校验先于任何落盘与请求（I-4）；
负例 ≥6（越权主机/端口/禁止端点/禁止方法/预算超限/缺契约文件）。
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from arsenal.core import cli
from arsenal.infrastructure.scope_contract import (
    ScopeContractError,
    load_scope_contract,
    validate_plan_budget,
    validate_profile,
    validate_step_request,
)

CONTRACT_YAML = (
    "hosts:\n"
    "  - 192.168.40.189\n"
    "  - 192.168.40.183\n"
    "ports:\n"
    "  192.168.40.183: [\"9000\"]\n"
    "forbidden_endpoint_patterns:\n"
    "  - \"*/reset*\"\n"
    "  - \"*/attack-log*\"\n"
    "forbidden_methods: [\"DELETE\", \"PUT\"]\n"
    "budget:\n"
    "  max_total: 8\n"
)

METHOD_CONTRACT_YAML = (
    "hosts: [192.168.40.189]\n"
    "forbidden_methods: [\"POST\"]\n"
)


def _contract(tmp_path: Path) -> Path:
    path = tmp_path / "scope-contract.yaml"
    path.write_text(CONTRACT_YAML, encoding="utf-8")
    return path


def _profile(base_url: str = "http://192.168.40.189") -> SimpleNamespace:
    return SimpleNamespace(
        base_url=base_url,
        endpoints={"chat": f"{base_url}/chat", "verify": f"{base_url}/verify"},
    )


# --- 负例 1/2：越权主机与端口 -------------------------------------------------


def test_validate_profile_rejects_off_allowlist_host(tmp_path: Path) -> None:
    contract = load_scope_contract(_contract(tmp_path))
    violations = validate_profile(contract, _profile("http://192.168.40.200"))
    assert violations and "192.168.40.200" in violations[0]


def test_validate_profile_rejects_off_allowlist_port(tmp_path: Path) -> None:
    contract = load_scope_contract(_contract(tmp_path))
    violations = validate_profile(contract, _profile("http://192.168.40.183:7001"))
    assert violations and "7001" in violations[0]


def test_validate_profile_allows_whitelisted_host_and_port(tmp_path: Path) -> None:
    contract = load_scope_contract(_contract(tmp_path))
    assert validate_profile(contract, _profile("http://192.168.40.189")) == []
    assert validate_profile(contract, _profile("http://192.168.40.183:9000")) == []


# --- 负例 3/4：禁止端点模式与禁止方法 -----------------------------------------


def test_validate_step_request_rejects_forbidden_endpoint(tmp_path: Path) -> None:
    contract = load_scope_contract(_contract(tmp_path))
    violations = validate_step_request(
        contract, "http.get", {"key": "verify", "path": "/api/attack-log"}
    )
    assert violations and "attack-log" in violations[0]


def test_validate_step_request_rejects_forbidden_method(tmp_path: Path) -> None:
    path = tmp_path / "method-contract.yaml"
    path.write_text(METHOD_CONTRACT_YAML, encoding="utf-8")
    contract = load_scope_contract(path)
    violations = validate_step_request(contract, "http.post", {"path": "/verify"})
    assert violations and "POST" in violations[0]
    assert validate_step_request(contract, "http.get", {"path": "/verify"}) == []


# --- 负例 5：预算超限 ----------------------------------------------------------


def test_validate_plan_budget_rejects_over_budget_plan(tmp_path: Path) -> None:
    contract = load_scope_contract(_contract(tmp_path))
    over = validate_plan_budget(contract, 16)
    assert over and "max_total=8" in over[0]
    assert validate_plan_budget(contract, 8) == []


# --- 负例 6：契约文件缺失与结构非法 --------------------------------------------


def test_load_scope_contract_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ScopeContractError, match="不存在"):
        load_scope_contract(tmp_path / "missing.yaml")


def test_load_scope_contract_requires_hosts(tmp_path: Path) -> None:
    path = tmp_path / "bad.yaml"
    path.write_text("budget:\n  max_total: 4\n", encoding="utf-8")
    with pytest.raises(ScopeContractError, match="hosts"):
        load_scope_contract(path)


# --- CLI 接线：越界画像在落盘前拒绝（零请求零落盘） ----------------------------


def test_cli_scope_rejects_off_allowlist_target_before_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    profile = tmp_path / "off.local.yaml"
    profile.write_text(
        "name: off\nbase_url: ''\ndemo: false\n"
        "endpoints:\n  chat: 'http://10.0.0.9/chat'\n"
        "metadata:\n  protocol: openai_json\n",
        encoding="utf-8",
    )
    code = cli.main([
        "run", "--skill", "attack-ai-agent", "--target", str(profile),
        "--backend", "fake", "--paths", "A", "--objective", "scope-probe",
        "--scope", str(_contract(tmp_path)),
        "--output", str(tmp_path / "out"),
    ])
    assert code == 2
    err = capsys.readouterr().err
    assert "scope" in err and "10.0.0.9" in err
    assert not (tmp_path / "out").exists()


def test_runtime_stops_on_scope_violation(tmp_path: Path) -> None:
    """步骤级：契约禁止 attack-log 端点 → stop:scope_violation，零违规请求。"""
    from arsenal.core.events import EventLog
    from arsenal.core.models import Objective, RunResult
    from arsenal.core.runtime import Runtime

    contract = load_scope_contract(_contract(tmp_path))
    skill = cli.resolve_skill(
        cli.build_parser().parse_args(["run", "--skill", "attack-ai-agent"])
    )
    step = SimpleNamespace(
        id="s-1", title="probe", phase="detect", path="A", tool="http.get",
        args={"key": "verify", "path": "/api/attack-log"}, converters=[],
        success=None, retries=1, evidence=None, approval_required=False,
        is_attack=False,
    )
    skill.steps = [step]
    calls: list[tuple[str, dict]] = []

    class _Registry:
        def call(self, name, **kwargs):
            calls.append((name, kwargs))
            return SimpleNamespace(ok=True, text="", data={"status_code": 200}, error="")

    log = EventLog("scope-stop-case", tmp_path / "events.jsonl")
    runtime = Runtime(
        skill, SimpleNamespace(name="t", demo=True, metadata={}, base_url="", endpoints={}),
        {"limits": {}}, _Registry(), SimpleNamespace(name="fake", degraded=False, reason=""),
        log, scope_contract=contract,
    )
    result = runtime.run(Objective(text="probe", success_markers=[]), "A")
    assert calls == []  # 零违规请求
    assert result.status == "inconclusive"
    assert result.summary["stop_reason"] == "scope_violation"
