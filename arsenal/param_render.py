#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""共享的 ``${name}`` 占位渲染原语（零硬编码基线）。

设计与纪律：
- 所有目标相关值由调用方 ``values`` 注入；模块内不持有任何主机/端口/身份/flag；
- 缺占位 **fail-loud**：不静默填空串、不发半渲染请求；
- 递归渲染字符串、映射的键与值、序列（供 path/body/header/capability 条件复用）。
"""
from __future__ import annotations

import re
from typing import Any, Mapping

PLACEHOLDER_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


class PlaceholderError(ValueError):
    """占位未满足或渲染结果类型不符——拒绝继续。"""


def render(value: Any, values: Mapping[str, Any]) -> Any:
    """递归渲染任意结构；``values`` 缺键即抛 ``PlaceholderError``。"""
    if isinstance(value, str):
        missing = sorted({name for name in PLACEHOLDER_RE.findall(value) if name not in values})
        if missing:
            raise PlaceholderError(f"缺少占位值 {missing}；拒绝渲染（不发送空值请求）")
        return PLACEHOLDER_RE.sub(lambda match: str(values[match.group(1)]), value)
    if isinstance(value, Mapping):
        return {
            render(key, values) if isinstance(key, str) else key: render(item, values)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [render(item, values) for item in value]
    return value


def render_str(template: str, values: Mapping[str, Any], *, where: str = "template") -> str:
    """字符串渲染的便捷入口，错误信息带上调用点标签。"""
    try:
        result = render(template, values)
    except PlaceholderError as exc:
        raise PlaceholderError(f"{where}: {exc}") from exc
    return str(result)
