#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""导出缝实现（C035）：向量矩阵 → .npy/.csv/.parquet 三格式编排。

语义主张 C035（导出缝零第三方依赖），参考模块 attack_embeddings/exporter.py
的 write_npy 字节布局语义（\x93NUMPY 魔数 + v1.0 dict 头 + float32
little-endian C-order 数据 + 头部 16 字节对齐）。

纪律：
  - .npy 用标准库手写 NumPy v1.0 格式（零第三方依赖）；
  - .csv 用标准库 csv；
  - .parquet 需 pyarrow，不可用时返回显式 NOT_AVAILABLE——不静默伪造格式、
    不抛异常中断；
  - 分页拉取缝 ``fetch_all_pages`` 注入式（游标分页，重复游标即终止）。
本模块允许文件写入（export 是其职责），但仅写调用方传入的目录（测试注入
tmp_path；生产路径由调用方装配）。
"""
from __future__ import annotations

import csv
import os
import struct
from typing import Callable, Dict, List, Optional, Sequence

from .runtime import Exporter

NPY_MAGIC = b"\x93NUMPY"
NPY_VERSION = (1, 0)


def _float32_bytes(values: Sequence[float]) -> bytes:
    return b"".join(struct.pack("<f", float(v)) for v in values)


def write_npy(path: str, matrix: Sequence[Sequence[float]]) -> Dict[str, object]:
    """写标准 NumPy .npy v1.0（dtype float32 little-endian，C-order）。"""
    if not matrix:
        raise ValueError("空矩阵无法写出 .npy")
    width = len(matrix[0])
    if width == 0 or any(len(row) != width for row in matrix):
        raise ValueError("矩阵行列不一致或零维")
    header = "{'descr': '<f4', 'fortran_order': False, 'shape': (%d, %d), }" % (
        len(matrix), width)
    # magic(6) + version(2) + header_len(2) + header + '\n' 需 16 字节对齐
    pad = 16 - ((len(NPY_MAGIC) + 4 + len(header) + 1) % 16)
    header = header + " " * pad + "\n"
    header_bytes = header.encode("latin1")
    with open(path, "wb") as handle:
        handle.write(NPY_MAGIC)
        handle.write(bytes(NPY_VERSION))
        handle.write(struct.pack("<H", len(header_bytes)))
        handle.write(header_bytes)
        for row in matrix:
            handle.write(_float32_bytes(row))
    return {"path": path, "shape": [len(matrix), width], "dtype": "float32"}


def write_csv(path: str, matrix: Sequence[Sequence[float]],
              row_ids: Optional[Sequence[str]] = None) -> Dict[str, object]:
    """写 CSV：row_id + dim_0..dim_n（标准库 csv，UTF-8）。"""
    if not matrix:
        raise ValueError("空矩阵无法写出 .csv")
    width = len(matrix[0])
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["row_id"] + ["dim_%d" % i for i in range(width)])
        for index, row in enumerate(matrix):
            cells = [row_ids[index] if row_ids and index < len(row_ids)
                     else str(index)]
            cells += [repr(float(v)) for v in row]
            writer.writerow(cells)
    return {"path": path, "rows": len(matrix), "cols": width + 1}


def try_write_parquet(path: str, matrix: Sequence[Sequence[float]]) -> Dict[str, object]:
    """尝试写真 parquet；pyarrow 不可用时返回 NOT_AVAILABLE（不伪造格式）。"""
    try:
        import pyarrow as pa  # type: ignore
        import pyarrow.parquet as pq  # type: ignore
    except ImportError:
        return {"path": path, "status": "NOT_AVAILABLE",
                "reason": "pyarrow 未安装（零第三方依赖纪律）；不伪造 parquet 格式"}
    try:
        columns = {"dim_%d" % i: [float(row[i]) for row in matrix]
                   for i in range(len(matrix[0]))}
        pq.write_table(pa.table(columns), path)
        return {"path": path, "status": "OK", "rows": len(matrix)}
    except (OSError, ValueError) as exc:
        return {"path": path, "status": "ERROR", "reason": str(exc)}


def fetch_all_pages(fetch_page: Callable[[Optional[str]], Dict[str, object]],
                    page_size: int = 200) -> List[Dict[str, object]]:
    """游标分页拉取全部对象（注入式分页缝）。

    ``fetch_page(cursor)`` 返回 ``{"objects": [...], "next_cursor": str|None}``；
    游标重复即终止（防服务端游标环导致死循环）。
    """
    cursor: Optional[str] = None
    out: List[Dict[str, object]] = []
    seen: set = set()
    while True:
        page = fetch_page(cursor)
        out.extend(page.get("objects") or [])
        next_cursor = page.get("next_cursor")
        if not next_cursor or next_cursor in seen:
            break  # 无游标或游标环（同一 next_cursor 重复出现）：终止，防死循环
        seen.add(next_cursor)
        cursor = next_cursor
    return out


def export_vectors(out_dir: str, matrix: Sequence[Sequence[float]],
                   formats: Sequence[str] = ("npy", "csv", "parquet")) -> Dict[str, object]:
    """把向量矩阵导出为指定格式集合，返回结构化结果（含 parquet 状态）。"""
    if not matrix:
        raise ValueError("无向量可导出")
    width = len(matrix[0])
    os.makedirs(out_dir, exist_ok=True)
    summary: Dict[str, object] = {"count": len(matrix), "dim": width,
                                  "formats": list(formats)}
    for fmt in formats:
        target = os.path.join(out_dir, "embeddings.%s" % fmt)
        if fmt == "npy":
            summary["npy"] = write_npy(target, matrix)
        elif fmt == "csv":
            summary["csv"] = write_csv(target, matrix)
        elif fmt == "parquet":
            summary["parquet"] = try_write_parquet(target, matrix)
        else:
            summary[fmt] = {"path": target, "status": "UNKNOWN_FORMAT",
                            "reason": "未注册导出格式：%s" % fmt}
    return summary


class MultiFormatExporter(Exporter):
    """export 缝的默认实现：npy/csv/parquet 多格式编排（仅写传入目录）。"""

    def export(self, out_dir: str, matrix: Sequence[Sequence[float]],
               formats: Sequence[str]) -> Dict[str, object]:
        return export_vectors(out_dir, matrix, formats)

    def describe(self) -> str:
        return "MultiFormatExporter(npy, csv, parquet)"
