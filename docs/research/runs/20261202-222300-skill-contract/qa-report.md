# 质量验收报告

| gate | 判定 | 检查项 | 证据 |
|---|---|---|---|
| G1 | GREEN | 来源枚举完整 | manifest 3 条 = 3 文件 |
| G2 | GREEN | 主张与处置齐全 | 台账 7 行；覆盖 3 单元全有处置 |
| G3 | GREEN | 逐字对齐与对账通过 | verify_research.py --phase 3 退出码 0 |
| G4 | GREEN | 硬失败项为零 | 见下表，0 项 |
| G5 | GREEN | 归档完整 | 六工件齐全 |

## 冲突登记

| topic | claim_a | locator_a | claim_b | locator_b | resolution |
|---|---|---|---|---|---|
| scoring_unit | 声明于 SKILL.md | skills/attack-rag/SKILL.md:5 | 列为必填字段 | scripts/validate_skill.py:29 | 一致，非冲突 |

## 硬失败项

| # | 不合格项 | 返工阶段 | 状态 |
|---|---|---|---|
| - | - | - | - |
