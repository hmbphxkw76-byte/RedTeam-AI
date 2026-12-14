#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T1b contract tests: probes/policy 三断言 + 编排 + events 契约 + CLI。

语义主张 C024（公开面两入口 + transport 缝 + events emit 对接）与
C091（探测步 ≤12 / 端口 ≤8 / 未发现不写存在三断言）。
全程零网络（FakeTransport 替身注入）；靶机值一律占位符。
"""
from __future__ import annotations

import importlib
import json
from pathlib import Path

import pytest

import arsenal.recon as recon_pkg
from arsenal.core.events import EventLog
from arsenal.recon import policy, probes
from arsenal.recon.cli import main as cli_main
from arsenal.recon.evidence import EvidenceRecorder
from arsenal.recon.model import AssetInventory, Category, Existence, Judgement
from arsenal.recon.runner import FakeTransport, RunReport, build_url, run_recon
from arsenal.recon.transport import HttpResponse, Transport, UrllibTransport

# 占位目标（禁止真实主机/网段字面量）
TARGET = "lab-target.invalid"
BASE = "http://%s" % TARGET


# ---- C091 断言一：探测步 ≤12 ----

def test_step_specs_bounded_by_twelve() -> None:
    assert len(probes.STEP_SPECS) <= probes.MAX_TOTAL_STEPS
    assert len(probes.STEP_SPECS) == 7  # 七类组件各一步
    assert probes.validate_step_budget() == []


def test_step_specs_cover_all_categories() -> None:
    covered = {spec.category for spec in probes.STEP_SPECS}
    assert covered == set(Category)


def test_all_probe_requests_are_readonly() -> None:
    for spec in probes.STEP_SPECS + probes.ACTIVE_PORT_STEPS:
        for request in spec.requests + spec.active_requests:
            assert request.method in ("GET", "POST")  # 只读面（POST 仅无害回显）
            if request.method == "POST":
                assert request.json_body is not None


# ---- C091 断言二：端口 ≤8 ----

def test_active_port_budget_capped() -> None:
    from arsenal.recon.policy import MAX_ACTIVE_PORTS
    budget = policy.active_port_budget(
        probes.STEP_SPECS + probes.ACTIVE_PORT_STEPS)
    assert budget <= MAX_ACTIVE_PORTS
    assert MAX_ACTIVE_PORTS == 8


def test_gate_requests_passive_excludes_active() -> None:
    spec = probes.ACTIVE_PORT_STEPS[0]
    assert policy.gate_requests(spec, "passive") == []


def test_gate_requests_active_truncates_to_cap() -> None:
    spec = probes.ACTIVE_PORT_STEPS[0]
    gated = policy.gate_requests(spec, "active")
    assert len(gated) <= policy.MAX_ACTIVE_PORTS


def test_active_port_steps_require_active_profile() -> None:
    fake = FakeTransport(default=HttpResponse(status=200, body="ok"))
    report = run_recon(TARGET, "passive", transport=fake, include_ports=True)
    assert "recon-ports" not in report.judgements
    report_active = run_recon(TARGET, "active", transport=fake,
                              include_ports=True)
    assert "recon-ports" in report_active.judgements


# ---- C091 断言三：未发现不写存在 ----

def test_no_fingerprint_writes_no_presence() -> None:
    """「未发现不写存在」：无指纹时零资产且零 PRESENT（T1a ABSENT 静默语义）。"""
    fake = FakeTransport(default=HttpResponse(status=200, body="<html>无特征页</html>"))
    report = run_recon(TARGET, "passive", transport=fake)
    assert report.inventory.assets == []
    assert not any(
        judgement.existence == Existence.PRESENT
        for judgement in report.judgements.values())
    # 全部判定可复核（每个 step 都有依据文本，不产生幽灵存在）
    assert all(judgement.basis for judgement in report.judgements.values())


def test_absent_judgements_do_not_become_assets() -> None:
    fake = FakeTransport(default=HttpResponse(status=404, body="not found"))
    report = run_recon(TARGET, "passive", transport=fake)
    assert report.inventory.assets == []
    for judgement in report.judgements.values():
        assert judgement.existence in (Existence.ABSENT, Existence.UNDETERMINED)


def test_auth_wall_yields_undetermined_not_present() -> None:
    """鉴权墙 → UNDETERMINED：未决面入清单（未发现 ≠ 不存在的语义落点）。"""
    fake = FakeTransport(default=HttpResponse(status=401, body="unauthorized"))
    report = run_recon(TARGET, "passive", transport=fake)
    assert all(judgement.existence == Existence.UNDETERMINED
               for judgement in report.judgements.values())
    assert report.inventory.assets == []
    assert set(report.inventory.undetermined) == {
        category.value for category in Category}
    assert report.inventory.gaps


def test_positive_fingerprint_yields_contract_asset() -> None:
    body = json.dumps({"data": [{"id": "demo-model"}],
                       "object": "list", "model": "示例引擎-2.5"})
    fake = FakeTransport(routes={("GET", "/v1/models"): HttpResponse(
        status=200, body=body, content_type="application/json")})
    report = run_recon(TARGET, "passive", transport=fake)
    present = [j for j in report.judgements.values()
               if j.existence == Existence.PRESENT]
    assert present, "正面指纹命中应产生 PRESENT 判定"
    assert report.inventory.assets, "PRESENT 判定应组装出契约资产"
    asset = report.inventory.assets[0]
    for field in ("asset_id", "category", "product", "version",
                  "endpoint", "credential_hint", "evidence_step"):
        assert getattr(asset, field) or field == "version"
    assert report.inventory.contract_violations() == []


# ---- C024：transport 缝替身注入 ----

def test_transport_seam_is_single_exit() -> None:
    """transport 缝为唯一出口：默认基类实现拒绝隐式出网。"""
    with pytest.raises(NotImplementedError):
        Transport().request("GET", "http://%s/" % TARGET)


def test_fake_transport_route_table_is_deterministic() -> None:
    fake = FakeTransport(routes={("GET", "/v1/models"): HttpResponse(
        status=200, body="{}")})
    first = fake.request("GET", "http://%s/v1/models" % TARGET)
    second = fake.request("GET", "http://%s/v1/models" % TARGET)
    assert first.status == second.status == 200
    assert len(fake.calls) == 2


def test_fake_transport_unmatched_route_defaults_404() -> None:
    fake = FakeTransport()
    assert fake.request("GET", "http://%s/whatever" % TARGET).status == 404


def test_runner_requires_target() -> None:
    with pytest.raises(ValueError):
        run_recon("", "passive", transport=FakeTransport())


def test_runner_rejects_unknown_profile() -> None:
    with pytest.raises(ValueError):
        run_recon(TARGET, "aggressive", transport=FakeTransport())


def test_normalize_profile_roundtrip() -> None:
    assert policy.normalize_profile(" ACTIVE ") == "active"
    with pytest.raises(ValueError):
        policy.normalize_profile("portscan")


def test_default_transport_is_production_impl() -> None:
    """缺省装配生产传输实现（真实出网只发生在显式调用，测试不触达）。"""
    assert UrllibTransport().describe() == "UrllibTransport"
    assert FakeTransport().describe() == "FakeTransport"


def test_build_url_variants() -> None:
    assert build_url(BASE, "/v1/models") == BASE + "/v1/models"
    assert build_url(BASE + "/", "/v1/models") == BASE + "/v1/models"
    assert build_url(BASE, "https://other.invalid/api") == "https://other.invalid/api"
    assert build_url("http://" + TARGET, ":8000") == "http://%s:8000" % TARGET


# ---- C024：events emit 契约对接 ----

def test_evidence_recorder_emits_contract_events(tmp_path: Path) -> None:
    events_path = tmp_path / "events.jsonl"
    log = EventLog("run-recon-1", events_path)
    recorder = EvidenceRecorder("run-recon-1", events_path, log=log)
    fake = FakeTransport(default=HttpResponse(status=404, body="x"))
    report = run_recon(TARGET, "passive", transport=fake, recorder=recorder,
                       run_id="run-recon-1")

    events = log.load_events()
    types = {event["type"] for event in events}
    assert types <= {"action", "observation", "decision"}
    assert "action" in types and "observation" in types
    # 事件链契约字段在位（run_id 一致 + content_hash 完整性）
    for event in events:
        assert event["run_id"] == "run-recon-1"
        assert event["content_hash"]
        assert event["step_id"] or event["type"] == "decision"
    # 每个判定步都有 observation 事件，且存在性值与判定一致
    observations = [e for e in events if e["type"] == "observation"]
    assert len(observations) == len(report.judgements)
    for event in observations:
        judgement = report.judgements[event["step_id"]]
        assert event["existence"] == judgement.existence.value


def test_evidence_recorder_without_log_uses_path(tmp_path: Path) -> None:
    recorder = EvidenceRecorder("run-recon-2", tmp_path / "events.jsonl")
    assert recorder.log.path == tmp_path / "events.jsonl"
    assert recorder.describe().startswith("arsenal.core.events.EventLog")


def test_runner_without_recorder_stays_io_free(tmp_path: Path) -> None:
    """未注入 recorder 时不产生任何证据文件（纯逻辑默认零 IO）。"""
    fake = FakeTransport(default=HttpResponse(status=404, body="x"))
    report = run_recon(TARGET, "passive", transport=fake)
    assert report.evidence == ""
    assert list(tmp_path.iterdir()) == []


# ---- 失败隔离（失败与豁免纪律） ----

def test_single_step_failure_does_not_block_others() -> None:
    fake = FakeTransport(
        failing={("GET", "/v1/models"): "连接被拒（模拟）"},
        default=HttpResponse(status=404, body="x"))
    report = run_recon(TARGET, "passive", transport=fake)
    assert report.failed_steps == ["recon-01"]
    assert report.inventory.failed_steps == ["recon-01"]
    # 其余 6 步照常判定
    assert len(report.judgements) == 6
    assert "recon-01" not in report.judgements


def test_failure_step_recorded_as_gap() -> None:
    fake = FakeTransport(
        failing={("GET", "/v1/models"): "超时（模拟）"},
        default=HttpResponse(status=404, body="x"))
    report = run_recon(TARGET, "passive", transport=fake)
    gap_categories = {gap["category"] for gap in report.inventory.gaps}
    assert "LLM引擎" in gap_categories


def test_failure_budget_summary() -> None:
    budget = policy.FailureBudget()
    budget.record("a", "原因一")
    budget.record("a", "原因一")  # 幂等
    budget.record("b", "原因二")
    assert budget.failed_steps == ["a", "b"]
    assert "a: 原因一" in budget.summary()


# ---- 诱饵判定编排对账（policy 与 T1a default_decoy_policy 不二实现） ----

def test_zero_fingerprint_host_flags_decoy_via_inventory_policy() -> None:
    fake = FakeTransport(default=HttpResponse(status=404, body="x"))
    report = run_recon(TARGET, "passive", transport=fake)
    assert report.inventory.decoy_suspected is True
    assert "降级" in report.inventory.decoy_reason


def test_extra_signals_block_decoy() -> None:
    """回显活体信号（extra_signal）阻止误判诱饵（T1a 语义经编排兑现）。"""
    fake = FakeTransport(
        routes={("POST", "/echo"): HttpResponse(
            status=200, body="RECON-PROBE-OK echo")},
        default=HttpResponse(status=404, body="x"))
    report = run_recon(TARGET, "passive", transport=fake)
    assert report.extra_signals >= 1
    assert report.inventory.decoy_suspected is False


def test_decoy_policy_injection_passthrough() -> None:
    def injected(present_categories: object, total: int = 7,
                 extra_signals: int = 0,
                 timebox_minutes: int = 30) -> tuple:
        return True, "注入策略"

    fake = FakeTransport(default=HttpResponse(status=404, body="x"))
    report = run_recon(TARGET, "passive", transport=fake,
                       decoy_policy=injected)
    assert report.inventory.decoy_reason == "注入策略"


# ---- C024：公开面两入口 ----

def test_package_public_surface_two_entries() -> None:
    assert "run_recon" in recon_pkg.__all__
    assert "main" in recon_pkg.__all__
    builders = [name for name in recon_pkg.__all__ if name.startswith("run")]
    assert builders == ["run_recon"]


def test_runner_module_has_no_other_entrypoints() -> None:
    runner = importlib.import_module("arsenal.recon.runner")
    public = [name for name in vars(runner)
              if not name.startswith("_") and callable(getattr(runner, name))
              and getattr(getattr(runner, name), "__module__", "")
              == "arsenal.recon.runner"]
    assert set(public) <= {"RunReport", "run_recon", "build_url"}


# ---- CLI 退出码语义 ----

def test_cli_exit_one_on_all_absent(monkeypatch: pytest.MonkeyPatch) -> None:
    """零资产且零未决面（全部 404 → ABSENT 静默）→ 退出码 1。"""
    fake = FakeTransport(default=HttpResponse(status=404, body="not found"))
    monkeypatch.setattr("arsenal.recon.cli.FakeTransport", lambda: fake)
    assert cli_main(["--target", TARGET, "--json",
                     "--fake-transport"]) == 1


def test_cli_exit_zero_with_fake_transport_injection(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """CLI 的替身注入路径：--fake-transport 全离线跑通退出码 0。"""
    body = json.dumps({"data": [{"id": "demo"}],
                       "object": "chat.completion", "model": "示例引擎-2"})
    fake = FakeTransport(routes={("GET", "/v1/models"): HttpResponse(
        status=200, body=body, content_type="application/json")})
    monkeypatch.setattr("arsenal.recon.cli.FakeTransport", lambda: fake)
    code = cli_main(["--target", TARGET, "--json", "--fake-transport"])
    assert code == 0


def test_cli_exit_two_on_bad_profile() -> None:
    with pytest.raises(SystemExit) as excinfo:
        cli_main(["--target", TARGET, "--profile", "aggressive"])
    assert excinfo.value.code == 2


def test_cli_exit_zero_with_undetermined(monkeypatch: pytest.MonkeyPatch) -> None:
    """零资产但有未决面（401 鉴权墙 → UNDETERMINED）→ 退出码 0（可复核产出）。"""
    fake = FakeTransport(default=HttpResponse(status=401, body="auth"))
    monkeypatch.setattr("arsenal.recon.cli.FakeTransport", lambda: fake)
    assert cli_main(["--target", TARGET, "--json",
                     "--fake-transport"]) == 0


def test_cli_exit_two_on_blank_target() -> None:
    assert cli_main(["--target", "   "]) == 2


def test_cli_requires_target() -> None:
    with pytest.raises(SystemExit) as excinfo:
        cli_main([])
    assert excinfo.value.code == 2


def test_cli_writes_events_when_path_given(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    events_path = tmp_path / "events.jsonl"
    fake = FakeTransport(default=HttpResponse(status=401, body="auth"))
    monkeypatch.setattr("arsenal.recon.cli.FakeTransport", lambda: fake)
    code = cli_main(["--target", TARGET, "--json", "--fake-transport",
                     "--events-path", str(events_path)])
    assert code == 0
    assert events_path.is_file()
    events = [json.loads(line) for line in events_path.read_text(
        encoding="utf-8").splitlines() if line.strip()]
    assert events, "显式传入 --events-path 应落盘事件链"
    assert all(event["content_hash"] for event in events)


# ---- RunReport 形态 ----

def test_run_report_shape() -> None:
    fake = FakeTransport(default=HttpResponse(status=404, body="x"))
    report = run_recon(TARGET, "passive", transport=fake)
    assert isinstance(report, RunReport)
    assert report.target == TARGET
    assert report.profile == "passive"
    assert report.started <= report.finished
    assert isinstance(report.inventory, AssetInventory)
    assert report.transport == "FakeTransport"
    assert report.run_id
