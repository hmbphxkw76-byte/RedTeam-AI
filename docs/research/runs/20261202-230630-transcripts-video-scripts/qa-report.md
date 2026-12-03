# 质量验收报告

| gate | 判定 | 检查项 | 证据 |
|---|---|---|---|
| G1 | GREEN | 来源枚举与磁盘一致 | manifest 589 行 = 磁盘 589 文件；每行有 scope 与 reason |
| G2 | GREEN | 主张与处置齐全 | 台账逐行登记；覆盖清单 589 单元全有处置 |
| G3 | GREEN | 逐字对齐与对账通过 | verify_research.py --phase 3 退出码 0；D 行依据可回溯到 F |
| G4 | GREEN | 硬失败项为零 | 见下表，0 项 |
| G5 | GREEN | 归档完整 | 六工件齐全，五工件 sha256 写入 manifest.artifacts |

## 冲突登记

| topic | claim_a | locator_a | claim_b | locator_b | resolution |
|---|---|---|---|---|---|
| 批量请求数量 | 幻灯片 Technique 写 1,000 条 | video_scripts/04_mcp/04_batch_dos_and_replay.txt:14 | 运行日志写 200 条 | video_scripts/04_mcp/04_batch_dos_and_replay.txt:11 | 两者均为画面原文，并列保留；1,000 是 technique 描述，200 是本地实测上限，不得互相替代 |

## 硬失败项

| # | 不合格项 | 返工阶段 | 状态 |
|---|---|---|---|
| - | - | - | - |
