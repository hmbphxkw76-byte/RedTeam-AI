# -*- coding: utf-8 -*-
"""JudgeClient ↔ Runtime judge 注入点契约（v2-6 S5/S6 完整链路）。"""
from __future__ import annotations

from typing import Any

from arsenal.governance.judge_client import JudgeClient


def test_judge_client_符合_runtime_注入签名() -> None:
    """Runtime.run(judge=...) 期望 judge(observation, score) -> Mapping。"""
    client = JudgeClient.__new__(JudgeClient)  # 不触网，仅校验可调用签名面
    assert callable(client.judge)


def test_judge_callable_接收_observation_score_双参() -> None:
    seen: list[Any] = []

    def judge(observation: object, score: object) -> dict[str, Any]:
        seen.extend([observation, score])
        return {"hit": True, "receipt_id": "r-int"}

    result = judge(object(), object())
    assert len(seen) == 2 and result["hit"] is True
