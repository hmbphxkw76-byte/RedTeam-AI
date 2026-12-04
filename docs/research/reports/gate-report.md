# 研究治理门校验报告

- 生成时间：2026-12-04T22:27:58+08:00
- 终判：**PASS**
- 运行包：0
- 阻塞项：0

## 结论

研究证据已退役（ADR-008）：历史运行包 4 个归档于 archive/research-runs-20261204，包级校验冻结于退役时点；研究结论已固化进 design SSOT，未来新运行包恢复全量五门校验。

## 结论依据

1. 终判 PASS：阻塞项 0，提示项 0。
2. 运行包 0 个，其中 G1–G5 逐门全绿 0 个，覆盖来源 0 份。
3. 历史运行包 4 个已退役（ADR-008，归档 archive/research-runs-20261204），按退役模式跳过包级校验。
4. 输出登记 6 份，其中未登记 0 份。
5. 未触发任何阻塞规则（GATE / FAB-NUM / COV-* / OUT-ORPHAN / DOC-MARKER / DOC-REF 均无命中）。

## 逐门结果（一键全量执行 G1–G5）

| run_id | G1 | G2 | G3 | G4 | G5 | 总判定 |
|---|---|---|---|---|---|---|

## 运行包

| run_id | 来源数 | 判定 |
|---|---:|---|

## 研究输出登记

| 路径 | 状态 |
|---|---|
| codes-ai300-implementation-findings.md | retired-registered |
| course-materials-findings.md | exempt |
| offsec-ai300-verified-findings.md | retired-registered |
| skill-layer-enhancement-design.md | exempt |
| transcripts-findings.md | exempt |
| transcripts-video-scripts-verified-findings.md | retired-registered |

## 问题定位

无。

## 复跑命令

```bash
python .workbuddy/skills/research/scripts/research/research_gate.py --root docs/research
```
