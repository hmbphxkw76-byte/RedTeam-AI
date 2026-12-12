# 研发全链路串联流水线（F0–F7）

> **状态**：historical（已退役，不作依据）｜**主题**：研发全链路串联流水线｜**索引**：[`docs/README.md`](../README.md) §4
> **编号声明**：F0–F7 仅用于本编排流水线；spec-pipeline 的 G0–G9 是唯一规范定义，研究门 G1–G5 与研究→设计对齐 S0–S7 各属独立命名空间，不并轨、不替代。
> **来源**：2026-12-04 会话确认的 `.planning/documents/full-chain-pipeline.md` 与 `.planning/documents/wake-word-prompts.md`；规划稿不迁入正式体系。

## 1. 目标、边界与原则

把「需求输入 → 受理分流 → 研究 → 架构设计 → 规范落地 → 提交合并 → 收口 → 治理回流」串成可执行、可校验、可回流的端到端流水线。串联只做编排，不定义新门禁。

| 原则 | 含义 |
|---|---|
| 编排不增门 | 所有质量判定复用既有门禁：research gate、design_alignment verify、design_guard、spec_pipeline_gate、commit-gate L0–L6、branch-guard、docs_registry_gate |
| 凭证前进 | 每阶段出口必须持有下一阶段准入凭证；缺凭证即阻断 |
| 确认点独立 | G2 seam、G3 工单图、design_guard approve 三个内嵌人工确认点不被入口「确认」预豁免（见 [`requirement-intake.md`](requirement-intake.md) §3.3） |
| 单一在途 | 同一需求同时只有一张流转卡；状态单调前进，回退须登记原因 |
| Token 经济 | 按 `docs/README.md` §7 T1–T3：引用不复制、增量校验、阶段按需加载；流转卡只存结论与凭证指针 |

**非目标**：不修改 spec-pipeline G0–G9、/research 五门或任何既有 SSOT；不新增脚本、门禁或策略 JSON。

### 1.1 编号空间映射表

仓库并存五套阶段编号；本表给出跨编号导航的单一入口。编号权威关系不变（头部「编号声明」继续有效）；凭证构成与判定以 §3/§3.1 为准。

| 编号空间 | 权威文档 | 语义 | 在 F 链中的位置 | 出口凭证 |
|---|---|---|---|---|
| **F0–F7** | 本文 | 编排流水线（串联，不定义新门禁） | 主链 | `f0-check.json` / 通道判定 / C1–C3 / 提交合并全绿 / 收口摘要 |
| **G1–G5** | [`research-design-alignment.md`](research-design-alignment.md)（研究门） | 一手来源研究五门，研究保真性 | F2 调用（仅通道 C） | research gate PASS + 本轮 `run_id`（= C1 构成） |
| **S0–S7** | [`research-design-alignment.md`](research-design-alignment.md) §8（研究→设计对齐） | 对齐校验与变更分流 | F3 调用；架构类经 design_guard | verify PASS + 设计章节 §锚点（= C2 构成） |
| **G0–G9** | [`spec-implementation-pipeline.md`](spec-implementation-pipeline.md) | 落地流水线**唯一规范定义** | F5 调用（通道 B/D，含 C 回 B） | G9 五联对账（= C3 构成） |
| **S0–S11** | [`quality/spec-pipeline-implementation-manual.md`](quality/spec-pipeline-implementation-manual.md) | 上一行的操作视图，**永不覆盖其编号定义** | 随 F5 使用 | 不独立出证（服务于对应 G 阶段） |

## 2. 阶段定义 F0–F7

```text
F0 环境自检 → F1 需求受理与分流 → F2 研究执行（通道 C）
   → F3 设计对齐与审批 → F4 交接凭证固化 → F5 落地执行（spec-pipeline）
   → F6 提交合并 → F7 收口 · 同清 · 治理回流
```

| 顺序 | 阶段 | 入口 | 执行内容 | 出口凭证 | 失败处理 |
|---|---|---|---|---|---|
| F0 | 环境自检 | 「全跑」从此进入 | 检查分支状态、钩子安装、tracker 可达、门禁配置齐全（对齐 spec-pipeline G0 语义） | `.planning/flow-cards/<id>/f0-check.json` 存在且 7 项全 PASS（无报告即视为未执行） | 阻断并报告，不进 F1 |
| F1 | 需求受理与分流 | 「全跑」前置；新需求输入 | 机械执行 [`requirement-intake.md`](requirement-intake.md) §2 Q1–Q4，输出通道判定与命中证据；建流转卡 | 通道判定记录 + 流转卡已建 | 歧义时列证据追问一次；仍歧义默认升级通道 C |
| F2 | 研究执行 | 仅通道 C | 调「必研」：一手来源研究、`[Cnnn]` 台账、运行包归档、五门终判 | `docs/research/reports/gate-report.md` PASS + manifest.outputs 登记 | 研究门 BLOCK → 终止或回 F1 重判 |
| F3 | 设计对齐与审批 | F2 通过；通道 B/D 校验锚点后跳过研究 | 调「必设」：verify + §8 分类；架构变更走 design_guard | verify 终判 PASS；架构类附 approve 凭证 ID | 未批准零写入；`NEW-DEVIATION`/`TGT-MISSING` 阻断 |
| F4 | 交接凭证固化 | F3 通过 | 核对 §3 三张凭证，把设计章节 §锚点登记为 G1 冻结源 | 凭证链登记入流转卡 | 缺任一凭证即阻断，不得启动 F5 |
| F5 | 落地执行 | 通道 B/D（含 C 回 B） | 调「必落」，按 [`spec-implementation-pipeline.md`](spec-implementation-pipeline.md) G0–G9 执行；G1 冻结哈希、G2/G3 确认、G5 TDD、G7 双轴评审均有证据 | G9 五联对账等式成立、零 `未覆盖`/`NEW-DEVIATION` | 任一 Gate BLOCK → 回产生缺项阶段，不带病前进 |
| F6 | 提交合并 | A/B/C/D 全部 | 三层分支隔离 `wip/* → 任务分支 → PR → merge`；commit-gate L0–L6 + branch-guard 必需检查 | 提交/PR 全绿，六类门 0 违规 | 阻断合并，修复后重跑 |
| F7 | 收口 · 同清 · 治理回流 | F6 通过 | 更新流转卡结论；执行「同清」；按 `requirement-intake.md` §4 汇总偏差并决定治理分流；必要时调「必治」 | 流转卡关闭 + 同清终验摘要 + 偏差分流登记 | 同清异常立即终止并记录；触发升级未发起治理变更本身登记为新偏差 |

## 3. 三张交接凭证

| # | 交接点 | 凭证构成 | 判定 |
|---|---|---|---|
| C1 | 研究 → 设计 | 本轮 research gate 终判 PASS + `gate-report.md` 运行包表含本轮 `run_id` + manifest.outputs 登记（对齐流程 S0 已有） | 历史 PASS / `retired-registered` / `exempt` / 归档运行包不构成 C1；缺则不进 F3 |
| C2 | 设计 → 落地 | design_guard 凭证 ID（架构类）+ `design_alignment verify` PASS + 设计章节 §锚点 = G1 冻结源 | 缺则不进 F5；锚点无法解析退回 F3 |
| C3 | 落地 → 收口 | spec-pipeline G9 五联对账等式 + 零 `NEW-DEVIATION`/`HASH-DRIFT`/`TGT-MISSING` | 不平则不进 F7 |

### 3.1 凭证适用矩阵（按通道）

按 `requirement-intake.md` §2 通道语义（F2「仅通道 C」、F3「通道 B/D 校验锚点后跳过研究」、Q1「通道 A 不需要 spec-pipeline」）显式化各通道的凭证适用性；本矩阵只澄清既有语义，不新增、不删减任何门禁。

| 通道 | C1（研究 → 设计） | C2（设计 → 落地） | C3（落地 → 收口） |
|---|---|---|---|
| A 缺陷修复 | N/A（不经研究） | N/A（直达修复，不经设计对齐） | N/A（不经 spec-pipeline；质量兜底 = commit-gate L0–L6 + pytest + G8 仓库门禁链） |
| B 规范落地 | N/A（Q2 命中即无研究阶段） | `design_alignment verify` PASS + 设计章节 §锚点（非架构类，design_guard 不适用） | 适用 |
| C 研究先行 | **适用**（本轮 research gate 终判 PASS + 本轮 `run_id` + `manifest.outputs` 登记） | 适用；架构类必含 design_guard 凭证 ID | 适用 |
| D 直接实现 | N/A（校验锚点后跳过研究） | `design_alignment verify` PASS + 设计章节 §锚点 | 适用 |

判定规则：

- **N/A 登记制**：凡矩阵标 N/A 的凭证，流转卡须登记「N/A + 通道语义理由 + 指向本矩阵条目」；登记后不视为凭证缺失，不触发 HF-03，不得以伪造凭证替代登记。
- 「缺则不进 F5 / 不进 F7」仅适用于矩阵中标「适用」的凭证；N/A 凭证不构成阻断。
- 架构信号命中（`research-design-alignment.md` §8.2 白名单同语义）时，C2 必须含 design_guard 凭证 ID，任何通道不得豁免。
- 通道 A 的 F2–F5 全部跳过，F6 起回归主链；其流转卡按决议 D3 持卡，可极简三栏（判定 + 凭证 N/A 登记 + 结论）。
- 实跑证据：通道 B 行已由试点卡 `20261206-protocol-examples-p2-14` 实证（C1=N/A 登记、C2=verify PASS + §锚点、C3=对账成立，HF 零触发）。

## 4. 流转卡与硬失败规则

- **位置**：`.planning/flow-cards/<YYYYMMDD>-<slug>.md`（本地、gitignore；不入库）。
- **字段**：需求 ID、原始描述、通道判定 + 命中问题与证据、F0–F7 各阶段状态与凭证指针（报告路径 / 凭证 ID / 冻结哈希）、偏差登记、结论与时间戳。
- **F0 报告指针**：F0 出口须有 `.planning/flow-cards/<id>/f0-check.json`，含 7 项固定清单（分支状态 / 钩子 / 脚本 / 配置 / 远端 / 门禁冒烟 / 并发信号），每项记为 PASS 或 BLOCK 并附证据；失败项不得省略。一键采集：`python scripts/quality/f0_check.py --flow-card-id <id>`（GE-03 封装，2026-12-08 落地；PASS/BLOCK 判定不变；并发项仅登记不阻断，concurrent-session-guard §5 v1.1）；无报告即 F0 未完成。
- **收口摘要**：F7 关闭时把卡片结论追加到 `.planning/documents/flow-card-summary.md`（append-only、本地 gitignored），供 V1/V2 跨会话回放；回放以卡片 + f0-check.json 为准，会话记忆不构成证据。

### 阶段重叠调度（GE-08，2026-12-08）

在**零门禁删减、零判定并行化**前提下消除阶段间空闲等待：①G8 仓库门禁在 G7 修复迭代中以 `--since` 增量预跑，全量 G8 终跑保持不变；②G9 台账预填与 F6 PR 机器等待重叠，人工核验等式仍在 PR 完成后执行。两项调度均不改变任何门禁判定、确认点或凭证语义；耗时降幅以 Phase 6 实测为准。
- **规则**：只追加不覆写；F7 归档并生成结论摘要；卡片不替代任何 SSOT，不复制条款正文；通道 A/D 也持卡，可极简为「判定 + 凭证 + 结论」三栏。

| 编号 | 硬失败规则 |
|---|---|
| HF-01 | 研究门未 PASS 即进入设计同步 |
| HF-02 | 架构变更未获 design_guard 凭证即写 design |
| HF-03 | 交接凭证缺失即启动 spec-pipeline 或进入收口 |
| HF-04 | 三个内嵌人工确认点被入口层确认预豁免 |
| HF-05 | 流转卡状态跳跃或同一需求双卡在途 |
| HF-06 | G9 对账不平即进入 F7，或同清终验未通过即宣布需求完成 |

## 5. 完成判据（DoD）

- [ ] 流转卡 F0–F7 每阶段均有状态与凭证指针；HF-01～HF-06 零触发。
- [ ] C1/C2/C3 齐全且可回放（路径、凭证 ID、哈希）。
- [ ] G9 五联对账等式成立；冻结副本哈希与源相等。
- [ ] commit-gate 与 branch-guard 全绿；同清终验摘要明确「会话可安全关闭：是」。
- [ ] 偏差已按 `requirement-intake.md` §4 分流；未闭环项已登记并进入下一轮汇总。

## 6. 唤醒词家族与技能组合

| 唤醒词 | 阶段 | 全文入口 | WorkBuddy 封装 |
|---|---|---|---|
| 必研 | F2 | [`prompts/wake-words/biyan-research-pipeline.md`](prompts/wake-words/biyan-research-pipeline.md) | `.workbuddy/skills/biyan/SKILL.md` |
| 必设 | F3 | [`prompts/wake-words/bishe-design-pipeline.md`](prompts/wake-words/bishe-design-pipeline.md) | `.workbuddy/skills/bishe/SKILL.md` |
| 必落 | F5 | [`prompts/wake-words/biluo-spec-pipeline.md`](prompts/wake-words/biluo-spec-pipeline.md) | `.workbuddy/skills/biluo/SKILL.md` |
| 同清 | F7 收尾 | [`prompts/repo-sync-clean.md`](prompts/repo-sync-clean.md)（既有全文，唯一 SSOT） | `.workbuddy/skills/tongqing/SKILL.md` |
| 全跑 | F0–F7 主链 | [`prompts/wake-words/quanpao-full-chain.md`](prompts/wake-words/quanpao-full-chain.md) | `.workbuddy/skills/quanpao/SKILL.md` |
| 必审 | 旁路 | [`prompts/wake-words/bishen-prompt-audit.md`](prompts/wake-words/bishen-prompt-audit.md) | `.workbuddy/skills/bishen/SKILL.md` |
| 必治 | F7 治理回流 | [`prompts/wake-words/bizhi-governance-loop.md`](prompts/wake-words/bizhi-governance-loop.md) | `.workbuddy/skills/bizhi/SKILL.md` |

**跨 IDE / 跨模型使用**：把对应全文粘贴到会话首位，随后给任务输入。全文自包含；`git ls-files` 实测 `.workbuddy/skills/**` 与 `scripts/**` 均已入库，clone 即得。有脚本走真实门禁（自动模式）；无 Python 时按同等判据逐项人工核对并标注「降级模式」，完成判据不减。

**技能组合**：F5 原样嵌入规范落地既有组合（`/to-spec` → `/to-tickets` → `/implement-spec` + `/tdd` → `/code-review` → `/implement-spec` 收口），不复制、不另建分支版本；F2 复用 `/research` 五门；F3 复用对齐与审批脚本组；F6/F7 复用分支护栏、同清与治理回路。

**例外规则**：疑问句与 `/` 技能指令按 `AGENTS.md` §2 豁免；入口「确认」只表示进入流水线，不预豁免内嵌确认点。

## 7. 质量保障与验收

| 维度 | 机制 | 结论 |
|---|---|---|
| Stage-Gate | 每阶段有入口条件、出口凭证与失败处理 | 对齐；凭证可审计 |
| Requirements Traceability | G9 五联对账 + 流转卡凭证指针 | 对齐；粒度到条款 ID |
| Shift-left | commit-gate L0–L6 在 pre-commit / pre-push / CI 同规则 | 对齐 |
| Human-in-the-loop | G2/G3/design_guard 三个确认点独立保留 | 对齐 |
| Definition of Done | §5 逐项勾选 | 对齐 |
| Fail-fast | HF-01～HF-06 + 既有 Gate BLOCK | 对齐；无「带病前进」合法路径 |
| Single WIP | 单一在途流转卡 | 对齐 |
| 治理不降级 | 门禁覆盖集合零新增、零删减 | 通过；未改任何策略 JSON |
| 编号权威性 | F 独立命名空间；G 编号权威不变 | 通过 |
| Token 经济 T1–T3 | 流转卡只存指针；门禁增量校验 | 通过 |

量化验收：**V1** 连续 3 条需求实跑覆盖通道 A/C/D 各 1，HF 零触发；**V2** 每张完成卡的 C1/C2/C3 可回放；**V3** 实施前后 `commit_gate_policy.json` 覆盖集合 diff 为空；**V4** 7 个唤醒词在记忆与 `AGENTS.md` 登记并实测命中，旧词仍走原流程。V1/V2 需要真实需求输入，按 §8 试点条款执行，不以模拟记录代替；回放以流转卡 + `f0-check.json` + 收口摘要为准，人工记忆不构成证据。

## 8. 实施决议与试点条款

| 决议 | 结论 |
|---|---|
| D1 唤醒词 | 用户给定：必研 / 必设 / 必落 / 同清 / 全跑 / 必审 / 必治；原「受理/全链」作废 |
| D2 流转卡落点 | `.planning/flow-cards/` 本地，不入库 |
| D3 通道 A/D 持卡 | 强制，允许极简三栏 |
| D4 同清频率 | 迭代收口必跑；单条需求按需，由 F1 标注 |

**试点**：S1–S5（文档、技能、SSOT 凭证、唤醒词索引、门禁回归）随本次实施完成；S6（V1/V2 三条真实需求实跑）在收到真实需求后执行，结果留 `.planning/`，不入库。未实跑前不得宣称 V1/V2 通过。
