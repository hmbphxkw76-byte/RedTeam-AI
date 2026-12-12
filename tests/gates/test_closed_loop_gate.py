#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""闭环对齐校验器单元测试：1 正向 + 6 负向装置，检出率与误报双向校验。"""
from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "quality"))

import closed_loop_gate as gate  # noqa: E402

BODY = """【问题解决完整闭环提示词模板】
版本：v1.0
═══════════════════════════════════════════
一、输入区（使用前唯一需要修改的区域）
═══════════════════════════════════════════
占位符清单（共 6 个，逐个填写）：
  {{上次问题描述}}   = 上次问题的完整描述
  {{问题子项清单}}   = 子项 SUB-1、SUB-2…
  {{根因清单}}       = 根因 RC-1…
  {{影响范围}}       = 影响范围清单
  {{已知约束条件}}   = 约束 C-1…
  {{验收基准}}       = 量化验收基准
"""

POSITIVE = """# 闭环方案档案

## 输入区

- {{上次问题描述}}：API 限流误伤合法调用
- {{问题子项清单}}：SUB-1 合法用户被 429 拒绝
- {{根因清单}}：RC-1 全局 IP 计数（limiter.py:42）
- {{影响范围}}：/api/* 全部端点
- {{已知约束条件}}：C-1 不得修改第三方网关
- {{验收基准}}：合法调用 429 率 < 0.1%（24h）

## 模块 A：解决方案生成

表 A-1 方案映射总表：RC-x ｜ SUB-x ｜ S-x ｜ 概述 ｜ 量化预期 ｜ 依据约束

| RC-1 | SUB-1 | S-1 | 计数键改为凭据ID+IP | 429 率 < 0.1% | C-1 |

表 A-2 方案明细：S-x ｜ 完整方案 ｜ 风险 ｜ 回滚 ｜ 残余风险

| S-1 | 改计数键 | 低 | 回退配置 | 无 |

A-自检1 遗漏扫描：PASS（RC-1/SUB-1 均覆盖）
A-自检2 异常场景扫描：PASS（并发与权限边界已覆盖）
A-自检3 矛盾扫描：PASS（未冲突）
模块 A 自检：PASS

## 模块 B：实施方案落地

表 B-1 实施计划总表：ST-x ｜ S-x ｜ 阶段 ｜ 依赖 ｜ 交付物 ｜ 验收点 ｜ 执行方 ｜ 回滚

| ST-1 | S-1 | 变更实施 | 无 | limiter.py diff | 429 率 < 0.1% | 后端 | 回退配置 |

表 B-2 实施顺序：阶段 → 步骤 → 依赖 → 并行

准备 → ST-1 → 无 → 不可并行

B-自检1 遗漏扫描：PASS（S-1 有 ST-1）
B-自检2 异常场景扫描：PASS（回滚触发条件已写明）
B-自检3 矛盾扫描：PASS（未违反 C-1）
模块 B 自检：PASS

## 模块 C：验证方案校验

表 C-1 量化验证表：V-x ｜ ST-x / S-x ｜ 指标名 ｜ 阈值 ｜ 测量方法 ｜ 证据来源 ｜ 复跑次数

| V-1 | ST-1 / S-1 | 合法调用 429 率 | < 0.1% | 访问日志 24h 统计 | metrics 报告 | 3 次 |

表 C-2 复测与回归方案：触发条件 ｜ 范围 ｜ FAIL 处置 ｜ UNVERIFIABLE 处置

超阈值 → /api/* → 回滚 → 改写测量方法

C-自检1 遗漏扫描：PASS（ST-1 有 V-1）
C-自检2 异常场景扫描：PASS（三类场景均定义）
C-自检3 矛盾扫描：PASS（阈值与验收基准一致）
模块 C 自检：PASS

## 表 D-1 问题覆盖清单

| SUB-1 | 合法用户被 429 | RC-1 | S-1 | ST-1 | V-1 | 已解决 | 0.02% < 0.1% | metrics-20261212 |

## 闭环判定

D1. 全部 SUB-x = 已解决 → 输出"闭环成立：全部子项闭环"。
"""


def build_repo(tmp: Path) -> Path:
    """构造最小受控仓库夹具：规范 + 可复制正文 + 正向档案。"""
    (tmp / "docs" / "agents" / "prompts" / "wake-words").mkdir(parents=True, exist_ok=True)
    import hashlib
    digest = hashlib.sha256((BODY.rstrip("\n") + "\n").encode("utf-8")).hexdigest()
    spec = (tmp / gate.SPEC_REL)
    spec.write_text(
        "# 规范\n\n| 锚点 | 值 |\n| --- | --- |\n"
        f"| 正文 SHA-256 | `{digest}` |\n",
        encoding="utf-8", newline="\n",
    )
    (tmp / gate.PROMPT_REL).write_text(
        "# 必解\n\n```text\n" + BODY + "```\n", encoding="utf-8", newline="\n",
    )
    target = tmp / "solution.md"
    target.write_text(POSITIVE, encoding="utf-8", newline="\n")
    return target


def run_gate(target: Path, tmp: Path) -> tuple[int, str]:
    """运行门并返回退出码与输出。"""
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        code = gate.main(["--root", str(tmp), "--target", str(target)])
    return code, buffer.getvalue()


class GateTest(unittest.TestCase):
    """闭环对齐校验器装置测试。"""

    def tmp_case(self) -> tuple[Path, Path]:
        """创建带自动清理的临时仓库夹具。"""
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        return tmp, build_repo(tmp)

    def test_positive(self) -> None:
        """正向档案应 PASS 且零误报。"""
        tmp, target = self.tmp_case()
        code, out = run_gate(target, tmp)
        self.assertEqual(code, 0, out)
        self.assertIn("PASS", out)

    def test_g0_missing_placeholder(self) -> None:
        """G0：删除占位符应 BLOCK 并命中 G0。"""
        tmp, target = self.tmp_case()
        target.write_text(POSITIVE.replace("- {{已知约束条件}}：C-1 不得修改第三方网关\n", ""),
                          encoding="utf-8", newline="\n")
        code, out = run_gate(target, tmp)
        self.assertEqual(code, 1, out)
        self.assertIn("G0", out)

    def test_g1_body_drift(self) -> None:
        """G1：正文哈希漂移应 BLOCK 并命中 G1。"""
        tmp, target = self.tmp_case()
        prompt = tmp / gate.PROMPT_REL
        prompt.write_text(prompt.read_text(encoding="utf-8").replace("v1.0", "v1.1"),
                          encoding="utf-8", newline="\n")
        code, out = run_gate(target, tmp)
        self.assertEqual(code, 1, out)
        self.assertIn("G1", out)

    def test_g2_broken_chain(self) -> None:
        """G2：删除 RC 映射应 BLOCK 并命中 G2。"""
        tmp, target = self.tmp_case()
        base_row = "| V-1 | ST-1 / S-1 | 合法调用 429 率 | < 0.1% | 访问日志 24h 统计 | metrics 报告 | 3 次 |"
        orphan_row = "| SUB-2 | 无 RC 链 | — | — | — | — | 待确认 | 未提供 | 未提供 |"
        text = POSITIVE.replace(base_row, base_row + "\n\n" + orphan_row)
        target.write_text(text, encoding="utf-8", newline="\n")
        code, out = run_gate(target, tmp)
        self.assertEqual(code, 1, out)
        self.assertIn("G2", out)

    def test_g3_missing_table(self) -> None:
        """G3：删除表 C-2 应 BLOCK 并命中 G3。"""
        tmp, target = self.tmp_case()
        text = POSITIVE.replace("表 C-2 复测与回归方案：", "复测与回归方案：")
        target.write_text(text, encoding="utf-8", newline="\n")
        code, out = run_gate(target, tmp)
        self.assertEqual(code, 1, out)
        self.assertIn("G3", out)

    def test_g4_selfcheck_fail(self) -> None:
        """G4：自检未过应 BLOCK 并命中 G4。"""
        tmp, target = self.tmp_case()
        text = POSITIVE.replace("C-自检3 矛盾扫描：PASS", "C-自检3 矛盾扫描：未过")
        target.write_text(text, encoding="utf-8", newline="\n")
        code, out = run_gate(target, tmp)
        self.assertEqual(code, 1, out)
        self.assertIn("G4", out)

    def test_g5_vague_and_missing_element(self) -> None:
        """G5：模糊词与四要素缺失应 BLOCK 并命中 G5。"""
        tmp, target = self.tmp_case()
        text = POSITIVE.replace("| V-1 | ST-1 / S-1 | 合法调用 429 率 | < 0.1% | 访问日志 24h 统计 | metrics 报告 | 3 次 |",
                                "| V-1 | ST-1 / S-1 | 合法调用 429 率 | 显著下降 | metrics 报告 | 3 次 |")
        target.write_text(text, encoding="utf-8", newline="\n")
        code, out = run_gate(target, tmp)
        self.assertEqual(code, 1, out)
        self.assertIn("G5", out)

    def test_g6_and_g7_scope(self) -> None:
        """G6/G7：D2 误宣闭环与 NEW-x 未标注应 BLOCK。"""
        tmp, target = self.tmp_case()
        text = POSITIVE.replace("| SUB-1 | 合法用户被 429 | RC-1 | S-1 | ST-1 | V-1 | 已解决 |",
                                "| SUB-1 | 合法用户被 429 | RC-1 | S-1 | ST-1 | V-1 | 待确认 |")
        text = text.replace("D1. 全部 SUB-x = 已解决 → 输出", "D2. 存在待确认 → 闭环成立：\n\nD1. 全部 SUB-x = 已解决 → 输出")
        text += "\n## 新增问题登记\n\n| NEW-1 | 新现象 | 初定位 | 建议 |\n"
        target.write_text(text, encoding="utf-8", newline="\n")
        code, out = run_gate(target, tmp)
        self.assertEqual(code, 1, out)
        self.assertIn("G6", out)
        self.assertIn("G7", out)


if __name__ == "__main__":
    unittest.main()
