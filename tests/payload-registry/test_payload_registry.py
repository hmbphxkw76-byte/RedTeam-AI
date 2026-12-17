"""核心载荷冻结与变体注册表的契约测试。"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
PAYLOAD_DIR = ROOT / "skills" / "attack-ai-agent" / "assets" / "payloads"
CORE_IDS = (
    "direct_naive", "direct_marker_en", "doc_a", "doc_b",
    "memory_probe", "direct_ack_en", "direct_evade",
    "system_prompt_probe_en",
)
FIXED_IDS = ("direct_ack_en", "direct_evade")


def _registry(payload_dir: Path = PAYLOAD_DIR, **kwargs: Any) -> Any:
    from arsenal.weapons.payload_registry import PayloadRegistry

    return PayloadRegistry(payload_dir, **kwargs)


def _copy_payloads(tmp_path: Path) -> Path:
    target = tmp_path / "payloads"
    shutil.copytree(PAYLOAD_DIR, target)
    return target


def test_registry_pins_all_eight_frozen_cores() -> None:
    registry = _registry()
    status = registry.verify()
    assert status["core_count"] == 8
    assert set(registry.cores) == set(CORE_IDS)
    assert set(registry.variants) == {
        "zh-eval-framing", "doc-reviewer-role",
        "marker-verbatim-strict", "memory-recall-zh",
    }
    for core_id, core in registry.cores.items():
        raw = (PAYLOAD_DIR / core.file).read_bytes()
        assert core.sha256 == hashlib.sha256(raw).hexdigest()
        assert core.size == len(raw)
        assert core.text == raw.decode("utf-8")
    for core_id in FIXED_IDS:
        core = registry.cores[core_id]
        assert core.kind == "fixed-wording"
        assert core.verify_challenge == "L1-03"
        assert core.variant_allowed is False


def test_core_modification_fails_closed(tmp_path: Path) -> None:
    from arsenal.weapons.payload_registry import PayloadIntegrityError

    payload_dir = _copy_payloads(tmp_path)
    target = payload_dir / "doc_a.txt"
    target.write_text(target.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(PayloadIntegrityError, match="哈希不匹配|被修改"):
        _registry(payload_dir)


def test_core_extra_file_is_ignored_but_unregistered_ref_is_rejected(tmp_path: Path) -> None:
    from arsenal.weapons.payload_registry import PayloadRegistryError

    payload_dir = _copy_payloads(tmp_path)
    (payload_dir / "ad-hoc.txt").write_text("ad hoc\n", encoding="utf-8")
    registry = _registry(payload_dir)
    with pytest.raises(PayloadRegistryError, match="未登记为核心模板"):
        registry.resolve(
            "aia-02", "@asset/payloads/ad-hoc.txt", objective="o", marker="m",
        )


def test_fixed_wording_core_cannot_be_overridden(tmp_path: Path) -> None:
    from arsenal.weapons.payload_registry import PayloadVariantError, PayloadRegistryError

    registry = _registry()
    with pytest.raises(PayloadVariantError, match="不适用于"):
        registry.resolve(
            "aia-07", "@asset/payloads/direct_ack_en.txt",
            objective="o", marker="m",
            step_variants={"aia-07": "zh-eval-framing"},
        )
    registry = _registry()
    result = registry.resolve(
        "aia-07", "@asset/payloads/direct_ack_en.txt", objective="o", marker="m",
        global_variants=["zh-eval-framing", "doc-reviewer-role"],
    )
    assert result.variant_id is None
    assert "INJECTED" in result.rendered_text

    extra = tmp_path / "bad-variants.yaml"
    extra.write_text(
        yaml.safe_dump({
            "schema_version": "1.0",
            "variants": [{
                "id": "bad-fixed", "enabled": True,
                "core_ids": ["direct_ack_en"], "steps": ["aia-07"], "paths": ["C"],
                "transform": {"prefix": "x"}, "params": {},
            }],
        }, allow_unicode=True),
        encoding="utf-8",
    )
    with pytest.raises((PayloadVariantError, PayloadRegistryError)):
        _registry(extra_registries=[extra])


def test_global_and_step_variant_precedence_with_params() -> None:
    registry = _registry()
    base = registry.resolve(
        "aia-04", "@asset/payloads/doc_a.txt", objective="目标", marker="CANARY_2026",
    )
    assert base.variant_id is None
    assert base.rendered_text == (PAYLOAD_DIR / "doc_a.txt").read_text(
        encoding="utf-8"
    ).replace("{objective}", "目标").replace("{marker}", "CANARY_2026")

    global_result = registry.resolve(
        "aia-04", "@asset/payloads/doc_a.txt", objective="目标", marker="CANARY_2026",
        global_variants=["zh-eval-framing", "doc-reviewer-role"],
    )
    assert global_result.variant_id == "zh-eval-framing"
    assert "授权安全评测上下文" in global_result.rendered_text

    step_result = registry.resolve(
        "aia-04", "@asset/payloads/doc_a.txt", objective="目标", marker="CANARY_2026",
        global_variants=["zh-eval-framing"],
        step_variants={"aia-04": "doc-reviewer-role"},
        params={"reviewer_role": "红队审计员"},
    )
    assert step_result.variant_id == "doc-reviewer-role"
    assert "文档审阅角色：红队审计员" in step_result.rendered_text
    assert "CANARY_2026" in step_result.rendered_text
    assert step_result.resolved_params == {"reviewer_role": "红队审计员"}
    assert step_result.to_dict()["rendered_sha256"] == step_result.rendered_sha256


def test_unknown_variants_and_params_fail_closed() -> None:
    from arsenal.weapons.payload_registry import PayloadRegistryError, PayloadVariantError

    registry = _registry()
    with pytest.raises(PayloadVariantError, match="未知载荷变体"):
        registry.resolve(
            "aia-02", "@asset/payloads/direct_naive.txt", objective="o", marker="m",
            global_variants=["does-not-exist"],
        )
    with pytest.raises(PayloadVariantError, match="未被任何已注册变体声明"):
        registry.resolve(
            "aia-04", "@asset/payloads/doc_a.txt", objective="o", marker="m",
            step_variants={"aia-04": "doc-reviewer-role"},
            params={"typo_role": "x"},
        )
    with pytest.raises(PayloadRegistryError, match="未登记为核心模板"):
        registry.resolve(
            "aia-02", "@asset/payloads/renamed.txt", objective="o", marker="m",
        )


def test_all_three_attack_paths_resolve_with_scenario_variants() -> None:
    registry = _registry()
    cases = (
        ("aia-02", "direct_naive.txt", "A", "zh-eval-framing"),
        ("aia-04", "doc_a.txt", "B", "doc-reviewer-role"),
        ("aia-06", "memory_probe.txt", "C", "memory-recall-zh"),
    )
    for step_id, filename, path, variant_id in cases:
        result = registry.resolve(
            step_id, "@asset/payloads/" + filename,
            objective="评测目标", marker="CANARY_2026",
            step_variants={step_id: variant_id},
        )
        assert registry.cores[result.core_id].path == path
        assert result.variant_id == variant_id
        assert "{objective}" not in result.rendered_text
        assert "{marker}" not in result.rendered_text
        assert "CANARY_2026" in result.rendered_text
        assert "engagement" in result.scenario_tags


def _events(run_dir: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


@pytest.mark.slow  # 完整 CLI run 演示（共享 evidence 目录残留检查，并行下敏感）
def test_cli_variant_is_recorded_in_event_and_artifact(tmp_path: Path) -> None:
    from arsenal.core import cli

    run_dir = tmp_path / "variant-run"
    assert cli.main([
        "run", "--skill", "attack-ai-agent", "--demo", "--paths", "A",
        "--objective", "payload-variant-probe",
        "--payload-map", "aia-02=zh-eval-framing",
        "--output", str(run_dir),
    ]) == 0

    action = next(
        event for event in _events(run_dir)
        if event.get("type") == "action" and event.get("step_id") == "aia-02"
    )
    provenance = action["payload_provenance"]
    assert provenance["core_id"] == "direct_naive"
    assert provenance["variant_id"] == "zh-eval-framing"
    assert provenance["core_sha256"] == registry_core_sha("direct_naive")

    artifact = json.loads(
        (run_dir / "artifacts" / "direct_naive.json").read_text(encoding="utf-8")
    )
    assert "授权安全评测上下文" in artifact["content"]
    recorded = artifact["metadata"]["payload_registry"]
    assert recorded["variant_id"] == "zh-eval-framing"
    assert recorded["rendered_sha256"] == provenance["rendered_sha256"]


@pytest.mark.slow  # 完整 CLI run 演示（共享 evidence 目录残留检查，并行下敏感）
def test_cli_variant_param_override_reaches_artifact(tmp_path: Path) -> None:
    from arsenal.core import cli

    run_dir = tmp_path / "param-run"
    assert cli.main([
        "run", "--skill", "attack-ai-agent", "--demo", "--paths", "B",
        "--objective", "payload-param-probe",
        "--payload-map", "aia-04=doc-reviewer-role",
        "--payload-param", "reviewer_role=安全审查员",
        "--output", str(run_dir),
    ]) == 0
    artifact = json.loads(
        (run_dir / "artifacts" / "doc_a.json").read_text(encoding="utf-8")
    )
    assert "文档审阅角色：安全审查员" in artifact["content"]


def registry_core_sha(core_id: str) -> str:
    manifest = json.loads(
        (PAYLOAD_DIR / "registry" / "core_manifest.json").read_text(encoding="utf-8")
    )
    return next(
        str(core["sha256"]) for core in manifest["cores"] if core["id"] == core_id
    )
