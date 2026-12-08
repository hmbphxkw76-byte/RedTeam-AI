#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AR-02: 确定性 converter 网关（纯函数，零 IO/零网络，fail-closed）。

作用面：仅 fake 后端（离线 demo）在发送前按声明顺序执行 rot13/base64；
PyRIT 面仍按 skill-layer.md §9.2 由 request_converters 整条应用；live 面
保持明文与 fail-closed 语义，不自动转换。
"""

from __future__ import annotations

import base64
import codecs
from collections.abc import Sequence
from typing import Any

SUPPORTED = ("rot13", "base64")


def _name(converter: Any) -> str:
    if isinstance(converter, str):
        return converter.strip().lower()
    if isinstance(converter, dict):
        return str(converter.get("name", "")).strip().lower()
    raise ValueError(f"unsupported converter declaration: {converter!r}")


def apply_converters(text: str, converters: Sequence[Any]) -> str:
    """按声明顺序确定性执行；未知转换器抛 ValueError（不静默降级）。"""
    result = str(text)
    for converter in converters or []:
        name = _name(converter)
        if name == "rot13":
            result = codecs.encode(result, "rot_13")
        elif name == "base64":
            result = base64.b64encode(result.encode("utf-8")).decode("ascii")
        else:
            raise ValueError(f"unknown converter {name!r}; supported: {', '.join(SUPPORTED)}")
    return result
