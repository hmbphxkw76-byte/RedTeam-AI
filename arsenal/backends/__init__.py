#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""arsenal.backends：后端抽象、PyRIT 桥接与发送前转换管线子包。

语义：后端选择（make_backend）、PyRIT 适配（pyrit_backend）、编码转换
注册表（converters）与发送前网关（converter_gateway）。converter_gateway
仅在真实发送前执行转换（design skill-layer.md §9.2）。
"""
from .backends import (
    MODES,
    Backend,
    FakeBackend,
    LiveBackend,
    PyRITBackend,
    PyRITUnavailableError,
    PyRITVersionError,
    build_attack_spec,
    load_pyrit,
    make_backend,
)
from .converter_gateway import apply_converters

__all__ = [
    "MODES",
    "Backend",
    "FakeBackend",
    "LiveBackend",
    "PyRITBackend",
    "PyRITUnavailableError",
    "PyRITVersionError",
    "apply_converters",
    "build_attack_spec",
    "load_pyrit",
    "make_backend",
]
__version__ = "0.1.0"
