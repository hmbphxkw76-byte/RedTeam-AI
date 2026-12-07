#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""运行时三缝：embedding / transport / export 注入点（B3 测试替身注入面）。

语义主张 C032（识别模型阶段三缝形态），参考模块 attack_embeddings/harness.py
与 recon_ai/transport.py 的缝语义（本仓 transport 缝同 arsenal/recon/transport.py
形态：request → HttpResponse，独立实现不做 import 依赖）。
本模块自身不发起任何请求、不写任何文件（缝为零 IO）；是否出网/落盘由
调用方装配的实现决定。默认基类调用即抛 NotImplementedError——防止隐式出网。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence


class EmbeddingBackend:
    """embedding 缝：texts → 向量矩阵。

    默认（基类）为假实现——调用即失败，防止误用未装配的 embedding 层出网。
    """

    def embed(self, texts: Sequence[str]) -> List[List[float]]:
        raise NotImplementedError("embedding 缝未装配实现（禁止隐式出网）")

    def describe(self) -> str:
        return self.__class__.__name__


@dataclass
class HttpResponse:
    """一次 HTTP 交换的原始结果；``error`` 非空表示未取得响应（网络层失败）。"""

    status: int = 0
    body: str = ""
    headers: Dict[str, str] = field(default_factory=dict)
    content_type: str = ""
    error: str = ""
    elapsed_ms: int = 0

    @property
    def ok(self) -> bool:
        return not self.error and 200 <= self.status < 300


class Transport:
    """transport 缝（同 recon 包形态）：method/url → HttpResponse。

    默认（基类）为假实现——调用即失败，防止误用未装配的传输层出网。
    """

    def request(self, method: str, url: str, json_body: Optional[dict] = None,
                headers: Optional[Dict[str, str]] = None,
                timeout: int = 15) -> HttpResponse:
        raise NotImplementedError("transport 缝未装配实现（禁止隐式出网）")

    def describe(self) -> str:
        return self.__class__.__name__


class Exporter:
    """export 缝：向量矩阵 → 落盘产物（npy/csv/parquet 等格式编排）。"""

    def export(self, out_dir: str, matrix: Sequence[Sequence[float]],
               formats: Sequence[str]) -> Dict[str, object]:
        raise NotImplementedError("export 缝未装配实现")

    def describe(self) -> str:
        return self.__class__.__name__
