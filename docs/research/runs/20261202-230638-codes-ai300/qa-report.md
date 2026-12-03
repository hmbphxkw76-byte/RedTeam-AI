# 质量验收报告

| gate | 判定 | 检查项 | 证据 |
|---|---|---|---|
| G1 | GREEN | 见校验器复跑结果 | verify_research.py 2026-12-02T23:16:48+08:00 |
| G2 | GREEN | 见校验器复跑结果 | verify_research.py 2026-12-02T23:16:48+08:00 |
| G3 | GREEN | 见校验器复跑结果 | verify_research.py 2026-12-02T23:16:48+08:00 |
| G4 | GREEN | 见校验器复跑结果 | verify_research.py 2026-12-02T23:16:48+08:00 |
| G5 | PENDING | 见校验器复跑结果 | verify_research.py 2026-12-02T23:16:48+08:00 |

## 冲突登记

| topic | claim_a | locator_a | claim_b | locator_b | resolution |
|---|---|---|---|---|---|
| 报告正文阅读范围 | 既有结论声明五份报告仅抽取标题、未读正文 | codes-ai300-implementation-findings.md（治理前版本）第 6 节第 4 项 | 本轮六份报告全部按 FULL 精读并逐字摘录 | coverage.md 单元层 report/*.md、reports/*.md | 以本轮 FULL 覆盖为准，旧版限制声明作废 |
| 交付类 Skill 的类型映射 | 既有结论建议新增九种 kind | codes-ai300-implementation-findings.md（治理前版本）§5.2 T-01 | 跨路研究已修正为正交 role 维度 | skill-layer-enhancement-design.md §3.2 E2 | 保留既有十一类 kind，role 维度作为设计增量，不写入研究发现 |
| skills 参考/模板/示例文件数量 | 既有结论称 8 份 | codes-ai300-implementation-findings.md（治理前版本）第 1.1 节 | 实测为 7 份 md 加 2 份 json，共 9 份 | manifest.json skills/** 来源清单 | 以 9 份为准，20+9+25+6=60 与 FULL 总数自洽，旧版 8 份为笔误 |
| pyrit_compat 版本 JSON 目录 | 既有清单写作 tools/pyrit_compat 直属文件 | codes-ai300-implementation-findings.md（治理前版本）第 1.3 节 | 实测位于 tools/pyrit_compat/data/versions 子目录 | manifest.json 来源路径 tools/pyrit_compat/data/versions/1.1.0.json | 以实测路径为准，版本常量结论不受影响 |
| evidence-review 实测结论的验证状态 | 既有结论称未独立验证 | codes-ai300-implementation-findings.md（治理前版本）第 6 节第 9 项 | 本轮以源码判定式交叉核对，门禁不度量取分得到源码支持 | tools/verify_evidence.py:732 与 report/evidence-review-20261114.md:357 | 保留“未复跑命令”边界，但不再将结论标为无源码支持 |

## 硬失败项

| # | 不合格项 | 返工阶段 | 状态 |
|---|---|---|---|
| - | - | - | - |
