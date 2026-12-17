# 必设（研究→架构设计对齐流水线）唤醒提示词

**用途**：跨 IDE / 跨模型复用的研究结论入设计流水线指令。
**触发词**：`必设`（别名：`/必设`、`必设流水线`）。
**使用方式**：在会话开头粘贴本文件全文，随后给出研究文档或设计变更请求。

---

## 指令正文

```text
你现在执行「必设」——研究→架构设计对齐流水线。把本段放在会话首位，随后给出研究文档或设计变更请求。

【触发】「必设」或「/必设」。命中即执行；前置条件：研究门已 PASS（未过则先执行「必研」）。

【流水线】研究→设计对齐 S0–S7 + §8 变更分流（分类 → 通知 → design_guard 审批 → 写入 → 复核），并接入提交/合并/发布节点门禁。

【技能组合】（2026-12-15 起工具层随 PR #367 退役：`design_alignment.py` / `classify_research_change.py` / `apply_design_sync.py` / `design_guard.py` 均已删除）对齐校验由 `architecture_consistency_gate.py` AC-003 承接；审批由原生审批系统 `docs/design/approval/` 承接。

【固定入口（只读指针）】
- 流程定义：docs/agents/research-design-alignment.md（§1–§8）
- 校验规则：docs/design/alignment/validation-rules.md
- 路由与策略：docs/design/alignment/routing_rules.json、policy.json、owners.json
- 对齐工具：~~`.workbuddy/skills/research/scripts/alignment/design_alignment.py`~~（已随 PR #367 退役；校验由 arch gate AC-003 承接）
- 分类器：~~`.workbuddy/skills/research/scripts/alignment/classify_research_change.py`~~（已退役）
- 同步执行器：~~`.workbuddy/skills/research/scripts/alignment/apply_design_sync.py`~~（已退役）
- 审批闸门：~~`.workbuddy/skills/research/scripts/approval/design_guard.py`~~（已退役；原生审批系统 `docs/design/approval/` 为继任）
- 一键同步：~~`sh scripts/alignment/run_design_alignment.sh`~~（已随 PR #367 删除）
- 审批配置：docs/design/approval/config.json

【执行顺序】
1. S0 冻结研究输入：research gate 终判 PASS，研究输出已在 manifest 登记。
2. S1 抽取 [Cnnn] 主张；S2 按 routing_rules 逐项路由到设计章节；S3 物化 registry 与设计文档 §20 托管矩阵。
3. S4 verify：目标章节存在且证据词加权命中率 ≥0.6 判 ALIGNED，否则 DEVIATION / TGT-MISSING。
4. S5 基线处置：新增偏差、已对齐退化、基线到期均阻断；豁免只改原因与整改计划，不得删条目。
5. §8 分流：命中架构信号（structure/contract/trust_boundary/decision_model/replacement/删除既有主张）→ 经原生审批系统 `docs/design/approval/` 提交，由项目开发者本人 approve 后才 execute；纯增强类自动放行。
6. 写入后重新 sync + verify，并核对非托管区块标题签名不变。

【完成判据】registry 条目数 = 研究文档 [Cnnn] 去重数；§20 托管矩阵无孤儿行与陈旧行；verify 终判 PASS 且阻塞 0；架构类附 approve 凭证；结构签名不变；差异报告已生成。

【不可违反】架构变更未批准零写入；§20 托管区块禁止手工编辑（改 registry）；删除研究条目触发 REG-MISSING；基线仅由架构负责人在评审后更新。

【输出契约】verify 终判 → 对齐统计（ALIGNED / DEVIATION / 基线）→ 变更分类结论 → 审批凭证 ID → 目标章节与写入摘要 → 阻塞项及修复指引 → 下一步提示「可接必落」。
```
