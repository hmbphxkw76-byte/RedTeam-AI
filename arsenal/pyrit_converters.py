#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PyRIT 原生优先的 converter 适配层（2026-12-09）。

原则：框架优先使用 PyRIT >=1.2.1（``pyrit.converter``），避免重复造轮子。
仅当 PyRIT 缺失、版本过低、类不存在或原生调用失败时，回退到本地实现；
回退必须可通过返回的 ``engine`` / ``error`` 字段审计，禁止静默。

PyRIT 1.2.1 无 HexConverter；其余六个 converter 均有原生类：
Base64Converter / ROT13Converter / CaesarConverter / UrlConverter /
LeetspeakConverter / UnicodeConfusableConverter。
"""
from __future__ import annotations

import asyncio
import importlib
from typing import Any

from . import converters as _local

NATIVE_CLASSES: dict[str, str] = {
    "base64": "Base64Converter",
    "rot13": "ROT13Converter",
    "caesar": "CaesarConverter",
    "url": "UrlConverter",
    "leetspeak": "LeetspeakConverter",
    "unicode_confusable": "UnicodeConfusableConverter",
}


def native_version() -> str | None:
    """返回已安装 PyRIT 版本字符串；未安装返回 None。"""
    try:
        module = importlib.import_module("pyrit")
    except ImportError:
        return None
    return str(getattr(module, "__version__", "") or "")


def native_available() -> bool:
    """PyRIT 是否可用且满足 >=1.2.1,<2.0。"""
    raw = native_version()
    if not raw:
        return False
    parts: list[int] = []
    for chunk in raw.split(".")[:3]:
        digits = "".join(char for char in chunk if char.isdigit())
        if not digits:
            break
        parts.append(int(digits))
    while len(parts) < 3:
        parts.append(0)
    return (1, 2, 1) <= tuple(parts) < (2, 0, 0)


def _extract(value: Any) -> str:
    """兼容 PyRIT 1.x 的多种返回形状。

    PyRIT 1.2.1 ``ConverterResult`` 是 dataclass（``output_text`` + ``output_type``）；
    ``str(ConverterResult)`` 会返回 ``"text: ..."`` 前缀，必须取 ``output_text``。
    """
    if isinstance(value, str):
        return value
    if isinstance(value, (list, tuple)):
        if not value:
            return ""
        return _extract(value[0])
    # ConverterResult (1.2.1): output_text is the canonical field
    found = getattr(value, "output_text", None)
    if isinstance(found, str):
        return found
    for attr in ("converted_value", "value", "text"):
        found = getattr(value, attr, None)
        if isinstance(found, str):
            return found
    return str(value)


async def _native_convert(name: str, text: str, **params: Any) -> str:
    """调用 PyRIT 原生 converter（1.x: pyrit.converter + convert_tokens_async）。"""
    module = importlib.import_module("pyrit.converter")
    class_name = NATIVE_CLASSES[name]
    cls = getattr(module, class_name, None)
    if cls is None:
        raise AttributeError(f"PyRIT 1.2.1 converter 缺失: {class_name}")
    instance = cls(**params)
    for method_name in ("convert_tokens_async", "convert_async"):
        method = getattr(instance, method_name, None)
        if method is None:
            continue
        try:
            # PyRIT 1.2.1: convert_async(*, prompt, input_type="text")
            result = method(prompt=text, input_type="text")
        except TypeError:
            result = method(text)
        return _extract(await result)
    raise RuntimeError(f"PyRIT converter 无异步转换方法: {class_name}")


def convert_best(name: str, text: str, **params: Any) -> tuple[str, str, str]:
    """原生优先转换。返回 ``(变换后文本, engine, error)``。

    engine ∈ {pyrit, local, local_fallback}；error 为空表示原生成功。
    """
    if name not in NATIVE_CLASSES or not native_available():
        return _local.encode(name, text, **params), "local", ""
    try:
        converted = asyncio.run(_native_convert(name, text, **params))
        return converted, "pyrit", ""
    except Exception as exc:  # 失败必须留痕，不静默回退
        fallback = _local.encode(name, text, **params)
        return fallback, "local_fallback", f"{type(exc).__name__}: {exc}"


def convert_chain(text: str, chain: Any, *, include_hint: bool = False
                  ) -> tuple[str, list[str], list[str], list[str]]:
    """按声明顺序应用 converter（原生优先）。

    返回 ``(文本, 链, engines, fallback_reasons)``；链校验沿用本地策略。
    """
    names = _local.normalize_chain(chain)
    if not names:
        return text, [], [], []
    _local.validate_chain(names)
    transformed = text
    engines: list[str] = []
    reasons: list[str] = []
    for name in names:
        transformed, engine, error = convert_best(name, transformed)
        engines.append(engine)
        if error:
            reasons.append(f"{name}: {error}")
    if include_hint:
        transformed = _local.decode_hint(names) + transformed
    return transformed, names, engines, reasons
