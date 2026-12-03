# 研究治理门校验报告

- 生成时间：2026-12-03T09:30:22+08:00
- 终判：**PASS**
- 运行包：4
- 阻塞项：0

## 结论

准予进入架构设计环节：全部研究输出通过五阶段 Gate 与附加检查，可追溯、无阻塞项。

## 结论依据

1. 终判 PASS：阻塞项 0，提示项 1。
2. 运行包 4 个，其中 G1–G5 逐门全绿 4 个，覆盖来源 2187 份。
3. 输出登记 6 份，其中未登记 0 份。
4. 未触发任何阻塞规则（GATE / FAB-NUM / COV-* / OUT-ORPHAN / DOC-MARKER / DOC-REF 均无命中）。

## 逐门结果（一键全量执行 G1–G5）

| run_id | G1 | G2 | G3 | G4 | G5 | 总判定 |
|---|---|---|---|---|---|---|
| 20261202-222300-skill-contract | PASS | PASS | PASS | PASS | PASS | PASS |
| 20261202-224700-offsec-ai300 | PASS | PASS | PASS | PASS | PASS | PASS |
| 20261202-230630-transcripts-video-scripts | PASS | PASS | PASS | PASS | PASS | PASS |
| 20261202-230638-codes-ai300 | PASS | PASS | PASS | PASS | PASS | PASS |

## 运行包

| run_id | 来源数 | 判定 |
|---|---:|---|
| 20261202-222300-skill-contract | 346 | PASS |
| 20261202-224700-offsec-ai300 | 13 | PASS |
| 20261202-230630-transcripts-video-scripts | 846 | PASS |
| 20261202-230638-codes-ai300 | 982 | PASS |

## 研究输出登记

| 路径 | 状态 |
|---|---|
| codes-ai300-implementation-findings.md | registered |
| course-materials-findings.md | exempt |
| offsec-ai300-verified-findings.md | registered |
| skill-layer-enhancement-design.md | unmanaged |
| transcripts-findings.md | exempt |
| transcripts-video-scripts-verified-findings.md | registered |

## 问题定位

| 规则 | 严重度 | 位置 | 说明 | 修正建议 |
|---|---|---|---|---|
| NS-COLLISION | WARN | docs/research/runs/:1 | 7 个 C ID 跨运行包重复（如 C001, C002, C003, C004, C005） | 文档引用须由 manifest.outputs 确定归属；跨文档发布用 <doc::Cnnn> 命名空间 |

## 复跑命令

```bash
python .workbuddy/skills/research/scripts/research/research_gate.py --root docs/research
```
