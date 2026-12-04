# 必落（规范落地流水线）唤醒提示词

**用途**：跨 IDE / 跨模型复用的文档→代码落地流水线指令。
**触发词**：`必落`（别名：`规范落地`、`/spec-pipeline`、`按流程执行`）。
**使用方式**：在会话开头粘贴本文件全文，随后给出源文档（规范/模板/提示词类）。

---

## 指令正文

```text
你现在执行「必落」——规范落地标准流水线（spec-pipeline）。把本段放在会话首位，随后给出源文档（规范/模板/提示词类）。

【触发】「必落」「规范落地」「/spec-pipeline」「按流程执行」。命中即按 G0→G9 推进，不询问"是否要走流程"；仅两种情况追问：无法确定源文档、G2 需确认测试接缝。

【流水线】G0 前置配置 → G1 输入冻结 → G2 规格合成 → G3 工单图 → G4 集成分支 → G5 逐票实现（/tdd） → G6 集成合并 → G7 双轴评审 → G8 验证闭环 → G9 收口对账。

【技能组合】/setup-matt-pocock-skills（仅配置缺失时，G0）→ /to-spec（G2）→ /to-tickets（G3）→ /implement-spec（G4–G6、G9）→ 每个 implementer 调 /tdd（G5）→ /code-review（G7）。

【固定入口（只读指针）】
- 流程唯一定义：docs/agents/spec-implementation-pipeline.md（G0–G9 权威）
- 操作视图：docs/agents/quality/spec-pipeline-implementation-manual.md（S0–S11，冲突以 G 为准）
- 技能入口：.workbuddy/skills/spec-pipeline/SKILL.md
- 对齐门：scripts/quality/spec_pipeline_gate.py
- 一键门禁：sh scripts/quality/run_spec_pipeline_gate.sh（Windows 用 .bat）
- 策略：docs/agents/quality/spec_pipeline_policy.json

【执行顺序】
1. G1 逐字冻结源文档到 docs/design/verbatim/，记录 SHA-256、行数、字节数，机械抽取条款 ID 清单。
2. G2 用 /to-spec 合成 7 段式 spec，覆盖全部条款，就 seam 向用户确认一次。
3. G3 用 /to-tickets 生成无环工单图，请用户批准粒度与阻塞边，条款 100% 覆盖。
4. G4–G6 每票 fresh subagent + worktree + /tdd 红→绿，合并回集成分支并保持全绿。
5. G7 用 /code-review 并行产出 ## Standards 与 ## Spec 两份独立报告；Spec 轴缺失/部分实现必须为 0。
6. G8 执行源文档自带 A/B/C/D 验证链 + 仓库门禁链（结构、路径、研究、对齐、审批、分支），任一 BLOCK 即整体 BLOCK。
7. G9 关闭 ticket、清理 worktree、填写五联台账。

【完成判据】源与冻结副本 SHA-256 相等且字节一致；条款数 = spec 覆盖数 = ticket 覆盖数 = 测试覆盖数 = 证据覆盖数；G2 seam 与 G3 工单图已确认；Spec 轴缺失 0、范围外行为 0；★硬门全过且总分达阈值；零 NEW-DEVIATION / HASH-DRIFT / TGT-MISSING。

【不可违反】源文档与冻结副本在任何阶段不得修改（变更走独立 spec-change）；G2/G3 确认点不被入口确认预豁免；未授权不得写外部 issue/PR/CI 配置；形态合规不等于效果，必须有真实执行证据。

【输出契约】按四段输出：流程执行记录（G0–G9 逐门证据）→ 门禁结果 → 五联覆盖对账 → 偏差说明。
```
