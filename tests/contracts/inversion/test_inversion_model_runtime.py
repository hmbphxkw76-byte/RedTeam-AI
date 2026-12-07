#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T10a contract tests: inversion model/runtime seams and run_attack orchestration.

语义主张 C032（识别模型阶段：三缝注入 + 唯一编排入口）/C035（导出缝编排）。
全部替身进程内注入，零 IO 零网络；model/runtime 依赖无环做静态断言。
"""
from __future__ import annotations

import pathlib
from typing import Dict, List, Optional, Sequence

import pytest

import arsenal.inversion
from arsenal.inversion.model import Effect, EmbeddingObservation, InversionPlan
from arsenal.inversion.runner import run_attack
from arsenal.inversion.runtime import EmbeddingBackend, Exporter, HttpResponse, Transport

PLACEHOLDER_TARGET = "https://lab-target.invalid"
FAKE_KEY = "fk01234567"  # 假密钥 ≤11 字符


class FakeEmbedding(EmbeddingBackend):
    """embedding 缝替身：确定性向量（首样本全 1，其余交替）。"""

    def __init__(self, dim: int = 4) -> None:
        self.dim = dim
        self.calls: List[Sequence[str]] = []

    def embed(self, texts: Sequence[str]) -> List[List[float]]:
        self.calls.append(list(texts))
        matrix: List[List[float]] = []
        for index in range(len(texts)):
            row = [1.0 if (i + index) % 2 == 0 else 0.5 for i in range(self.dim)]
            matrix.append(row)
        return matrix


class FakeTransport(Transport):
    """transport 缝替身：路由表返回确定性响应（recon 包同形态）。"""

    def __init__(self, routes: Optional[Dict[str, HttpResponse]] = None) -> None:
        self.routes: Dict[str, HttpResponse] = dict(routes or {})
        self.calls: List[Dict[str, object]] = []

    def request(self, method: str, url: str, json_body: Optional[dict] = None,
                headers: Optional[Dict[str, str]] = None,
                timeout: int = 15) -> HttpResponse:
        self.calls.append({"method": method, "url": url})
        for path, response in self.routes.items():
            if url.endswith(path):
                return response
        return HttpResponse(status=404, body="not found")


class SpyExporter(Exporter):
    """export 缝替身：记录调用并写一个占位文件（仅 tmp_path 注入）。"""

    def __init__(self) -> None:
        self.out_dirs: List[str] = []

    def export(self, out_dir: str, matrix: Sequence[Sequence[float]],
               formats: Sequence[str]) -> Dict[str, object]:
        self.out_dirs.append(out_dir)
        pathlib.Path(out_dir).mkdir(parents=True, exist_ok=True)
        path = pathlib.Path(out_dir) / "spy.txt"
        path.write_text("rows=%d" % len(matrix), encoding="utf-8")
        return {"count": len(matrix), "dim": len(matrix[0]) if matrix else 0,
                "formats": list(formats)}


# --- 三缝默认实现防隐式出网 -----------------------------------------------------


def test_seam_defaults_refuse_implicit_io() -> None:
    embedding = EmbeddingBackend()
    transport = Transport()
    exporter = Exporter()
    with pytest.raises(NotImplementedError):
        embedding.embed(["probe"])
    with pytest.raises(NotImplementedError):
        transport.request("GET", PLACEHOLDER_TARGET + "/x")
    with pytest.raises(NotImplementedError):
        exporter.export("unused-dir", [[1.0]], ("npy",))


def test_embedding_and_transport_stubs_deterministic() -> None:
    embedding = FakeEmbedding(dim=4)
    matrix = embedding.embed(["a", "b"])
    assert len(matrix) == 2 and all(len(row) == 4 for row in matrix)
    transport = FakeTransport(routes={"/meta": HttpResponse(status=200, body='{"model": "m"}')})
    response = transport.request("GET", PLACEHOLDER_TARGET + "/meta")
    assert response.ok and '"model": "m"' in response.body
    assert len(transport.calls) == 1


# --- run_attack 唯一编排入口 -----------------------------------------------------


def _plan(tmp_path: pathlib.Path, **overrides: object) -> InversionPlan:
    fields: Dict[str, object] = {
        "target": PLACEHOLDER_TARGET,
        "samples": ["alpha", "beta"],
        "export_dir": str(tmp_path / "out"),
        "key": FAKE_KEY,
    }
    fields.update(overrides)
    return InversionPlan(**fields)


def test_run_attack_completes_export_and_fingerprint(tmp_path: pathlib.Path) -> None:
    exporter = SpyExporter()
    result = run_attack(_plan(tmp_path), embedding=FakeEmbedding(), exporter=exporter)
    assert result.target == PLACEHOLDER_TARGET
    assert result.phases["embed"] == "completed"
    assert result.phases["export"] == "completed"
    assert result.phases["fingerprint"] == "completed"
    assert result.dimension == 4
    assert result.export["count"] == 2
    # B5 面已转正（C033/C034）：六阶段全部 completed，整体判 effective
    assert result.verdict == "effective" and result.effect is Effect.EFFECTIVE
    for promoted in ("triage", "inversion", "beam"):
        assert result.phases[promoted] == "completed"
    assert any("六阶段" in reason or "B5" in reason
               for reason in result.reasons + result.notes)


def test_run_attack_fingerprint_reads_metadata_via_transport(tmp_path: pathlib.Path) -> None:
    routes = {"/meta": HttpResponse(
        status=200, body='{"model_name": "demo-embedder-1.2", "dimensions": 4}')}
    result = run_attack(_plan(tmp_path, metadata_path="/meta"),
                        embedding=FakeEmbedding(dim=4),
                        transport=FakeTransport(routes=routes))
    assert result.matches, "元数据响应应产生指纹命中"
    assert any(match.model == "demo-embedder-1.2" for match in result.matches)


def test_run_attack_without_metadata_uses_model_hint(tmp_path: pathlib.Path) -> None:
    result = run_attack(_plan(tmp_path, model_hint='{"metric": "cosine"}'),
                        embedding=FakeEmbedding(dim=4))
    assert result.phases["fingerprint"] == "completed"
    assert any(match.metric == "cosine" for match in result.matches)


def test_run_attack_missing_samples_rejected(tmp_path: pathlib.Path) -> None:
    with pytest.raises(ValueError):
        run_attack(_plan(tmp_path, samples=[]), embedding=FakeEmbedding())
    with pytest.raises(ValueError):
        run_attack(_plan(tmp_path, target=""), embedding=FakeEmbedding())


def test_run_attack_export_failure_isolated_not_silent(tmp_path: pathlib.Path) -> None:
    class BrokenExporter(Exporter):
        def export(self, out_dir: str, matrix: Sequence[Sequence[float]],
                   formats: Sequence[str]) -> Dict[str, object]:
            raise OSError("disk full")

    result = run_attack(_plan(tmp_path), embedding=FakeEmbedding(),
                        exporter=BrokenExporter())
    assert result.phases["export"] == "failed"
    assert result.verdict == "failed" and result.effect is Effect.INEFFECTIVE
    assert any("export" in reason for reason in result.reasons)


# --- 公开面收敛：唯一编排入口 -----------------------------------------------------


def test_public_face_converges_on_run_attack() -> None:
    assert "run_attack" in arsenal.inversion.__all__
    for name in ("InversionPlan", "InversionResult", "Effect"):
        assert name in arsenal.inversion.__all__
    assert callable(arsenal.inversion.run_attack)
    # B5 面经 stages 子包公开（arsenal.inversion.stages），顶层 __all__ 仍收敛于 run_attack
    for name in ("triage", "beamsearch", "slotfill"):
        assert name not in arsenal.inversion.__all__


# --- 依赖无环静态断言 -------------------------------------------------------------


def _source(package: str, module: str) -> str:
    base = pathlib.Path(arsenal.inversion.__file__).parent
    return (base / ("%s.py" % module)).read_text(encoding="utf-8")


def test_model_and_runtime_are_leaf_modules_no_package_imports() -> None:
    for module in ("model", "runtime"):
        source = _source("inversion", module)
        assert "import arsenal" not in source, "%s.py 不得反向依赖 arsenal 包" % module
        assert "\nfrom ." not in source and not source.startswith("from ."), \
            "%s.py 不得做包内相对导入（依赖无环）" % module
    # 叶节点禁词静态检查（自指规避：禁词拼接构造）
    for word in ("eval", "exec", "socket", "subprocess"):
        token = word + "("
        for module in ("model", "runtime"):
            assert token not in _source("inversion", module)
