#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T10a contract tests: export seam (npy byte layout, csv, parquet fallback, paging).

语义主张 C035（导出缝：零第三方 npy 字节级布局 + pyarrow 缺席显式降级 +
分页拉取缝注入）。全部写入 tmp_path 注入目录，零网络。
"""
from __future__ import annotations

import struct
import sys
from typing import Dict, List, Optional

import pytest
from pathlib import Path

from arsenal.inversion.exporter import (
    NPY_MAGIC,
    MultiFormatExporter,
    export_vectors,
    fetch_all_pages,
    try_write_parquet,
    write_csv,
    write_npy,
)
from arsenal.inversion.runtime import Exporter

MATRIX = [[1.0, -2.5, 3.25], [0.0, 4.5, -6.0]]


def _read_npy(path: str) -> bytes:
    with open(path, "rb") as handle:
        return handle.read()


# --- npy 字节级布局 --------------------------------------------------------------


def test_write_npy_byte_level_layout(tmp_path: Path) -> None:
    target = str(tmp_path / "embeddings.npy")
    meta = write_npy(target, MATRIX)
    assert meta["shape"] == [2, 3] and meta["dtype"] == "float32"
    raw = _read_npy(target)
    # 魔数 + 版本 1.0
    assert raw[:6] == NPY_MAGIC == b"\x93NUMPY"
    assert raw[6:8] == b"\x01\x00"
    header_len = struct.unpack("<H", raw[8:10])[0]
    header = raw[10:10 + header_len].decode("latin1")
    assert header.startswith("{") and header.rstrip().endswith("}")
    assert "'descr': '<f4'" in header, "dtype 必须是 float32 little-endian"
    assert "'fortran_order': False" in header
    assert "'shape': (2, 3)" in header
    # 头部 16 字节对齐（v1.0 规范）：6 + 2 + 2 + header_len ≡ 0 (mod 16)
    assert (6 + 2 + 2 + header_len) % 16 == 0
    # 数据区：C-order float32 little-endian 原始字节
    data = raw[10 + header_len:]
    assert len(data) == 2 * 3 * 4
    flat = [v for row in MATRIX for v in row]
    assert data == b"".join(struct.pack("<f", v) for v in flat)


def test_write_npy_rejects_ragged_or_empty_matrix(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        write_npy(str(tmp_path / "empty.npy"), [])
    with pytest.raises(ValueError):
        write_npy(str(tmp_path / "ragged.npy"), [[1.0], [1.0, 2.0]])


# --- csv 内容 -------------------------------------------------------------------


def test_write_csv_content_and_header(tmp_path: Path) -> None:
    target = str(tmp_path / "embeddings.csv")
    meta = write_csv(target, MATRIX)
    assert meta["rows"] == 2 and meta["cols"] == 4
    with open(target, "r", encoding="utf-8", newline="") as handle:
        lines = handle.read().strip().split("\n")
    assert lines[0] == "row_id,dim_0,dim_1,dim_2"
    assert lines[1] == "0,1.0,-2.5,3.25"
    assert lines[2] == "1,0.0,4.5,-6.0"


# --- parquet 显式降级（不静默伪造） ------------------------------------------------


def test_try_write_parquet_not_available_when_pyarrow_missing(
        tmp_path, monkeypatch) -> None:
    # 模拟 pyarrow 缺失：sys.modules 注入 None 使 import 抛 ImportError
    monkeypatch.setitem(sys.modules, "pyarrow", None)
    target = str(tmp_path / "embeddings.parquet")
    result = try_write_parquet(target, MATRIX)
    assert result["status"] == "NOT_AVAILABLE"
    assert result.get("reason")
    assert not (tmp_path / "embeddings.parquet").exists(), \
        "降级路径不得伪造 parquet 文件"


def test_try_write_parquet_ok_when_pyarrow_present(tmp_path: Path) -> None:
    pytest.importorskip("pyarrow")
    target = str(tmp_path / "embeddings.parquet")
    result = try_write_parquet(target, MATRIX)
    assert result["status"] == "OK"


# --- 分页拉取缝（注入式） ---------------------------------------------------------


def test_fetch_all_pages_aggregates_multi_page() -> None:
    pages: Dict[Optional[str], Dict[str, object]] = {
        None: {"objects": [{"id": 1}, {"id": 2}], "next_cursor": "c1"},
        "c1": {"objects": [{"id": 3}], "next_cursor": "c2"},
        "c2": {"objects": [{"id": 4}], "next_cursor": None},
    }
    seen: List[Optional[str]] = []

    def fetch_page(cursor: Optional[str]) -> Dict[str, object]:
        seen.append(cursor)
        return pages[cursor]

    objects = fetch_all_pages(fetch_page, page_size=2)
    assert [obj["id"] for obj in objects] == [1, 2, 3, 4]
    assert seen == [None, "c1", "c2"]


def test_fetch_all_pages_stops_on_repeated_cursor() -> None:
    calls: List[Optional[str]] = []

    def fetch_page(cursor: Optional[str]) -> Dict[str, object]:
        calls.append(cursor)
        return {"objects": [{"id": 1}], "next_cursor": "loop"}

    # 服务端游标环：同一 next_cursor 反复出现必须终止，不得无限拉取
    objects = fetch_all_pages(fetch_page)
    assert len(objects) == 2, "重复游标页至多多取一页即终止（有界）"
    assert len(calls) == 2, "游标环必须终止：第三次拉取不得发生"


# --- export_vectors 编排 + Exporter 协议实现 ---------------------------------------


def test_export_vectors_writes_selected_formats(tmp_path: Path) -> None:
    out_dir = str(tmp_path / "out")
    result = export_vectors(out_dir, MATRIX, formats=("npy", "csv", "parquet"))
    assert result["count"] == 2 and result["dim"] == 3
    assert (tmp_path / "out" / "embeddings.npy").exists()
    assert (tmp_path / "out" / "embeddings.csv").exists()
    assert result["parquet"]["status"] in ("OK", "NOT_AVAILABLE")
    assert result["formats"] == ["npy", "csv", "parquet"]


def test_export_vectors_rejects_empty_matrix(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        export_vectors(str(tmp_path / "out"), [], formats=("npy",))


def test_multi_format_exporter_satisfies_protocol() -> None:
    exporter = MultiFormatExporter()
    assert isinstance(exporter, Exporter)
    assert "MultiFormatExporter" in exporter.describe()
