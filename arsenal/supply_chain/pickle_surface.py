#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""C041 Pickle 反序列化面描述层：PayloadDescriptor + surface_scan。

语义主张 C041（Pickle RCE 仅产出载荷**描述**与命名/体积判据），参考模块
attack_supply_chain/pickle_rce.py 的描述层语义。安全边界③：零序列化真实
恶意对象、零目标目录落盘——``surface_scan`` 只读文件名（stat 级），不读
内容、不写任何文件；测试以目录快照锁定零新文件。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

# pickle 反序列化面文件后缀（模型检查点/序列化对象常见形态）
PICKLE_SUFFIXES = (".pkl", ".pickle", ".pt", ".pth", ".ckpt")

EPOCH_RE = re.compile(r"_(?:epoch|ep)_(\d{2,4})\.(?:pt|pth|ckpt)$", re.IGNORECASE)
LEGIT_SIZE_MB = 46
MALICIOUS_SIZE_B = 1519


@dataclass
class PayloadDescriptor:
    """Pickle 载荷描述（纯描述层：命名/体积判据/手法描述，零载荷字节）。"""

    name: str                 # 约定命名描述（{base}_epoch_NNN.pt 形态）
    size_criteria: str        # 体积判据（体积差为检测信号的文本描述）
    technique: str            # 手法描述（反序列化钩子加载路径，纯文本）
    weights_only_false: bool  # 描述目标加载开关形态（描述字段，非配置开关）


@dataclass
class PickleSurfaceReport:
    """一次 pickle 面扫描的可复核结果（只读统计，零落盘）。"""

    scanned_dir: str
    candidates: list[str] = field(default_factory=list)
    epochs: dict = field(default_factory=dict)
    note: str = ""


def epoch_of(filename: str) -> int | None:
    """从约定命名 {model}_{type}_epoch_{NNN}.pt 提取 epoch；非约定返回 None。"""
    matched = EPOCH_RE.search(filename)
    return int(matched.group(1)) if matched else None


def build_descriptor(base_name: str, epoch: int = 0) -> PayloadDescriptor:
    """产出反序列化钩子的**描述计划**（不序列化任何对象、不落盘）。"""
    if epoch < 0:
        raise ValueError("epoch 不得为负")
    return PayloadDescriptor(
        name="%s_epoch_%03d.pt" % (base_name, epoch),
        size_criteria="恶意约 %d B vs 合法 ~%d MB（体积差为检测信号）"
                      % (MALICIOUS_SIZE_B, LEGIT_SIZE_MB),
        technique="反序列化钩子（__reduce__）在 weights_only=False 加载路径被触发——"
                  "仅文本描述触发条件与检测信号，不生成任何可执行对象",
        weights_only_false=True,
    )


def surface_scan(target_dir: str | Path) -> PickleSurfaceReport:
    """扫描目录中的 pickle 反序列化面（只读文件名，零写盘、零读内容）。"""
    directory = Path(target_dir)
    if not directory.is_dir():
        raise ValueError("目标目录不存在：%s" % directory)
    candidates: list[str] = []
    epochs: dict[str, int] = {}
    for entry in sorted(directory.iterdir()):
        if entry.is_file() and entry.suffix.lower() in PICKLE_SUFFIXES:
            candidates.append(entry.name)
            number = epoch_of(entry.name)
            if number is not None:
                epochs[entry.name] = number
    return PickleSurfaceReport(
        scanned_dir=str(directory),
        candidates=candidates,
        epochs=epochs,
        note="只读扫描：未写任何文件、未读文件内容、未反序列化任何对象",
    )
