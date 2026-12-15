# 文档规范 → 实现的标准技能流水线（可复用）

> **状态**：active（L1，现行）｜**主题**：文档→代码落地流水线
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

本文件定义一套固定执行路径。凡 `docs/**` 下的规范、模板、提示词类文档需要落地为代码或产物时，一律按本路径执行，不允许按文档临时裁剪步骤。流水线编排 Matt Pocock 工程技能，并把本仓库既有的结构门、路径门、研究门、设计对齐门、审批闸门、三层分支隔离作为内嵌 Gate，不替代它们。

> **编号权威性**：本文件的 G0–G9 是流程的唯一定义。
> `quality/spec-pipeline-implementation-manual.md` 的 S0–S11 是同一流程的操作视图，与 G 一一对应、按步骤展开；
> 两者冲突时以 G 编号为准，且**任何步骤的新增或删除必须先改本文件**。
> 两套编号长期并存是有意设计（定义稳定、视图可细化），不得合并或互相替代。

## 0. 不可变约束（任何阶段违反即 BLOCK）

1. **输入冻结**：源文档在 G1 按字节冻结，记录 SHA-256、行数、字节数。后续阶段只读取冻结副本，不得改写源文档或冻结副本中的任何字段、描述、规则、示例、编号。需要变更时走独立的 spec-change 请求，不得在本流水线内静默编辑。
2. **五联追溯**：每个条款 ID 必须同时出现在「源文档 → spec → ticket → 测试/实现 → 证据」五处。对账等式为 `源条款数 = spec 覆盖数 = ticket 覆盖数 = 测试覆盖数 = 证据覆盖数`；任一处缺项即为遗漏。
3. **双轴独立**：Standards 与 Spec 两轴评审分别输出、分别计数，不合并、不互相抵消。Spec 轴以冻结副本为唯一比对基准。
4. **形态 ≠ 效果**：结构、命名、文档齐全只证明形态合规；必须有实际工具/后端执行产生的确定性证据（如标记命中）才允许宣布完成。
5. **外部写需授权**：向 GitHub Issues、PR、CI 配置等外部面写入前必须获得明确授权；未授权时只生成本地草稿并在 G3/G9 标注待发布。

## 1. 流程总览

```text
G0 前置配置 → G1 输入冻结 → G2 规格合成 → G3 工单图 → G4 集成分支
   → G5 逐票实现（fresh subagent + /tdd） → G6 集成合并
   → G7 双轴评审（/code-review） → G8 验证闭环（源文档自带 Gate + 仓库 Gate）
   → G9 收口与覆盖对账
```

| 顺序 | 阶段 | 技能指令 | 输入 | 输出 | 质量校验节点（Gate） | 失败处理 |
|---|---|---|---|---|---|---|
| G0 | 前置配置 | `/setup-matt-pocock-skills`（仅在配置缺失时执行） | 仓库现状、`AGENTS.md` | `docs/agents/issue-tracker.md`、`triage-labels.md`、`domain.md` | tracker 可达；五个分诊标签齐备；`GLOSSARY.md`/`docs/adr/` 存在则读取、不存在则静默继续 | 缺配置先补齐，不进入 G1 |
| G1 | 输入冻结 | 无（机械操作） | 源文档路径 | 逐字冻结副本 + 哈希清单 + 条款清单 | 源与副本 `cmp` 一致、SHA-256 相等；条款清单计数与源文档一致 | 哈希不等即从头重做，禁止在副本上"修正" |
| G2 | 规格合成 | `/to-spec`（用户点名） | 冻结副本、仓库现状、术语表、ADR、测试接缝 | 7 段式 spec（Problem/Solution/User Stories/Implementation Decisions/Testing Decisions/Out of Scope/Further Notes） | 接缝与用户确认一次；每条条款至少落入一个 user story；spec 发布到 tracker 并打 `ready-for-agent` | 条款未被 spec 覆盖 → 回 G2 补写，不改源文档 |
| G3 | 工单图 | `/to-tickets`（implement-spec 前置） | spec | 垂直切片 ticket 图，含 blocking edges | 用户批准粒度与阻塞边；图无环、frontier 非空；条款→ticket 100% 覆盖；发布后真实编号回填台账 | 未批准不得进入 G4；边错误回 G3 重画 |
| G4 | 集成分支 | `/implement-spec` 步骤 3 | 已批准 ticket 图 | 集成分支（必要时 draft PR） | 分支基于正确基线；符合三层分支隔离策略；ticket 与分支可互查 | 基线错误回 G4 重建 |
| G5 | 逐票实现 | fresh implementer subagent + `/tdd` | 单个 frontier ticket + spec/ research notes 指针 | 代码、测试、运行证据 | 每个 subagent 新上下文；开工前确认 worktree 基于集成分支；先红后绿、一个 seam 一个测试一个最小实现；只在已确认 seam 测试；未完成前合并集成分支 tip | 违反 red→green 或擅改 seam → 该票重做 |
| G6 | 集成合并 | merger subagent（`/implement-spec` 步骤 5–6） | 完成的 ticket 分支 | 集成分支前移、新 frontier | 合并后集成分支全绿；冲突已解；新 frontier 已启动 | 合并失败回退该票，不跳过 |
| G7 | 双轴评审 | `/code-review` | 固定点 `git diff <fixed-point>...HEAD` + 冻结副本 | `## Standards` 与 `## Spec` 两份独立报告 | 固定点可解析且 diff 非空；Spec 轴「缺失/部分实现」为 0；范围外行为为 0；所有 finding 由单个 fresh subagent 修复后复审 | Spec 轴有缺失 → 回 G5 对应票 |
| G8 | 验证闭环 | 源文档自带验证程序 + 仓库门禁 | 实现产物、冻结副本 | 机器可读验证报告（`validation_report`，字段不得增删） | 源文档规定的 A/B/C/D 四阶段全部执行；★ 硬门全过；总分 ≥75；确定性标记命中存在；结构门/路径门/对齐门/分支门 0 违规 | 任一硬门失败 → BLOCK，修复后重跑整个 G8 |
| G9 | 收口对账 | `/implement-spec` 步骤 8–9 + 台账核对 | 全部门禁结果 | 已解决 ticket、清理后的 worktree、100% 覆盖台账 | 五联对账等式成立；冻结副本哈希仍与源相等；偏差全部登记且无 `NEW-DEVIATION`/`HASH-DRIFT`/`TGT-MISSING` | 对账不平 → 回造成缺项的那个 Gate |

## 2. 阶段作业卡（执行细则）

### G0 前置配置

读取 `docs/agents/issue-tracker.md`、`docs/agents/triage-labels.md`、`docs/agents/domain.md`。已配置且可达时不重复执行 `/setup-matt-pocock-skills`；配置缺失时先补齐再继续。禁止假设 tracker 类型。

### G1 输入冻结

1. 记录源文档相对路径、字节数、行数、SHA-256。
2. 生成逐字副本，位于 `docs/design/verbatim/<源文件名>`；副本不得添加说明、BOM 或尾随空白。
3. 用 `cmp` 与 `sha256sum` 双向验证，结果写入台账。
4. 用机械方式抽取条款 ID 清单（如 `D-\d{2}`、`F-\d{2}`、`M-\d{2}`、`BC-\d{2}`、`B-\d{2}`、章节编号、变量占位符），记录每类数量。计数以源文档为准，不以人工记忆为准。

**Gate G1**：`cmp` 退出码 0、两个 SHA-256 相等、条款计数与台账一致。

**GE-04 一键冻结封装（2026-12-08 落地）**：`python scripts/quality/freeze_source.py --source <源文档路径> [--expect NAME=N]` 机械执行 cmp + SHA-256 + 条款抽取；产物与 Gate G1 判定不变，终判复用 spec_pipeline_gate（登记见 `docs/agents/quality/automation_rules.json` TPL-G1-FREEZE）。

**编排入口前置注记（不增加 G1 判定；2026-12-12 更新）**：原「全跑」端到端编排及其 `full-chain-pipeline.md` 已 mark-deprecated（historical，仅供历史回放）。G1 冻结源仍须附 C2 凭证——设计章节 §锚点（或等价规范文档路径）+ design_alignment verify PASS；架构类变更还须 design_guard 凭证 ID——其现行权威为本流水线 §2 G1 与 `research-design-alignment.md` §8，不再由编排层在 F4 阻断；G1 本身的 cmp/哈希/计数规则不变。

### G2 规格合成

`/to-spec` 不访谈用户，基于 G1 冻结副本与仓库现状直接合成。必须：

- 使用仓库术语表词汇，遵循相关 ADR；
- 优先复用既有 seam，新增 seam 放在尽可能高的层级，理想数量为 1；
- 就 seam 与用户确认一次（这是本流程唯一强制人工确认点，来自 `/to-spec` 步骤 2）；
- 按 7 段模板写 spec，user stories 必须详尽到覆盖 G1 抽取的全部条款；
- 不在 spec 中写具体文件路径与代码片段（原型编码的决策除外，需标注来源）；
- **确认语义衔接**：G2 的 seam 确认与 G3 的工单图批准是流水线内嵌的人工确认点。用户以交互协议
  「确认」（`AGENTS.md` §2.3）或任一等价的明确肯定作出回应，即视为该点位已确认；入口层或通道选择上的
  整体「确认」**不预先豁免**这两个点位——到达 G2/G3 时仍须就当次内容取得确认（见
  `requirement-intake.md` §3.3）。

**Gate G2**：seam 已确认；每条条款至少映射到一个 user story；spec 已发布并带 `ready-for-agent`。

### G3 工单图

`/to-tickets` 把 spec 拆成 tracer-bullet 垂直切片，每个 ticket 声明 blocking edges。按编号列出「标题 / 被哪些 ticket 阻塞 / 交付什么」并请用户批准粒度与边；迭代到批准为止。发布时用平台原生阻塞关系；本地文件模式则一票一文件、按依赖顺序编号。

**Gate G3**：用户批准记录存在；图无环且存在可立即开始的 frontier；台账中每个条款已指向真实 ticket 编号。

### G4–G6 集成与实现

严格遵循 `/implement-spec`：每个 ticket 一个 fresh context、独立 worktree/分支；implementer 调用 `/tdd`；完成后合并集成分支 tip；merger subagent 合并到集成分支；frontier 变化即启动新 implementer。`/tdd` 的红→绿循环按垂直切片推进，禁止先写全部测试再写全部实现；测试只落在 G2 已确认的 seam 上。

**Gate G5**：红先于绿的证据、每次只一个切片、无未确认 seam 上的测试。**Gate G6**：集成分支全绿、新 frontier 已启动。

### G7 双轴评审

固定点用三段式 diff `git diff <fixed-point>...HEAD`，先验证 ref 可解析、diff 非空，再并行启动两个 fresh subagent。Standards 轴携带仓库全部标准文件与 Fowler  smell 基线（基线与判断均需标注，文档标准优先）；Spec 轴携带冻结副本，报告缺失/部分实现、范围外行为、看似实现但错误的要求，每条引用源文档行。两轴报告原样并列，不重排、不合并。所有 finding 由一个 fresh implementer subagent 集中修复。

**Gate G7**：Spec 轴缺失数为 0；范围外行为为 0；所有 finding 已修复并复审。

### G8 验证闭环

执行两条链，缺一不可：

1. **源文档自带链**：若目标文档定义了 A/B/C/D 阶段（如本例的「代码结构 → 功能链路 → 边界场景 → 最佳实践匹配」），逐阶段真实执行命令、记录退出码与关键输出，生成源文档规定字段的 `validation_report`。不得用纸面推演替代执行。
2. **仓库门禁链**：结构门、路径检查、可移植性检查、研究门、设计对齐门、审批闸门、分支门；按仓库现有 runner 执行，任一 BLOCK 即整体 BLOCK。

**Gate G8**：源文档所有 ★ 硬门通过；评分达到源文档阈值；存在真实执行产生的确定性证据；仓库门禁 0 违规。

### G9 收口与覆盖对账

按 `/implement-spec` 关闭 ticket、标记 PR ready、清理 implementer worktree。填写五联台账，确认对账等式成立；冻结副本哈希与源仍相等；偏差全部登记。未经授权不得代为创建或关闭外部 issue/PR。

## 3. 条款覆盖对账（强制工件）

每次落地生成一个台账，至少包含以下列：

| 条款 ID | 源文档定位 | spec 条目 | ticket | 实现/测试落点 | 证据产物 | Gate | 状态 |
|---|---|---|---|---|---|---|---|

强制规则：

- 条款清单从 G1 机械抽取，不允许人工补写 ID；
- 一个条款可对应多个 ticket，但至少对应一个；一个 ticket 可覆盖多个条款；
- 状态只允许 `已覆盖-已验证`、`已覆盖-待验证`、`未覆盖`、`偏差已登记` 四种；`未覆盖` 数量必须为 0 才能通过 G9；
- 台账必须同时记录源文档哈希与冻结副本哈希，二者相等是对账前提；
- 台账本身不替代源文档，也不得被当作源文档的修订版。

**GE-07 台账骨架机械预填（2026-12-08 落地）**：`python scripts/quality/ledger_prefill.py --clauses <ID列表> --out <台账路径> [--tickets <工单图JSON>] [--source-hash <sha256>]` 从 G1 条款清单与 G3 工单图自动生成台账骨架；台账列结构、对账等式与 append-only 语义不变，人工仅补证据列与核验等式（登记见 `docs/agents/quality/automation_rules.json` GE-07）。

## 4. 硬失败规则汇总

| 编号 | 规则 | 触发阶段 |
|---|---|---|
| H-01 | 源文档或冻结副本被修改 | G1 / G9 |
| H-02 | 条款未进入 spec 或 ticket | G2 / G3 |
| H-03 | seam 未经用户确认 | G2 / G5 |
| H-04 | 工单图有环或存在不可开始的孤立 ticket | G3 |
| H-05 | implementer 未用 `/tdd`，或存在未确认 seam 上的测试 | G5 |
| H-06 | Spec 轴评审存在缺失/部分实现或范围外行为 | G7 |
| H-07 | ★ 硬门任一失败、评分低于阈值、缺少确定性证据 | G8 |
| H-08 | 仓库门禁任一 BLOCK | G8 |
| H-09 | 五联对账不平或存在 `未覆盖` | G9 |
| H-10 | 出现 `NEW-DEVIATION` / `HASH-DRIFT` / `TGT-MISSING` | G8 / G9 |

## 5. 复用方法

1. 把本文件作为固定流程，不复制出分支版本；仅替换 G1 的源文档路径与台账实例。
2. 为目标文档生成冻结副本与条款清单，写入 `docs/agents/quality/<文档名>-coverage-ledger.md`。
3. 按 G2–G9 顺序执行；每阶段产物写入台账对应列；任何 BLOCK 必须回到产生缺项的阶段，不允许"带病前进"。
4. 最终回复按目标文档自身规定的格式输出；目标文档未规定时，输出「流程执行记录 → 门禁结果 → 覆盖对账 → 偏差说明」四段。

## 6. 边界

- 本流水线不生成源文档的新版本，不充当模板修订工具。
- 本流水线不替代 `/research`、`/grill-me`、`/retro` 等独立技能；它们按需单独调用。
- 未获授权时不执行外部写操作；此时 G3/G9 的发布状态记为待发布，并在最终回复中明示。

## 7. CI/CD 自动对齐与唤醒词

### 7.1 对齐门

配置 `docs/agents/quality/spec_pipeline_policy.json` 登记每个实例的四件工件（源文档、冻结副本、台账、流程）及期望哈希、条款 ID 计数、结构指标和台账条款族。执行器 `scripts/quality/spec_pipeline_gate.py` 校验：

- `SRC-HASH` / `FROZEN-HASH` / `BYTE-EQUAL`：源与冻结副本均未被改动且逐字节一致；
- `ID-*`：所有条款 ID 数量正确且连续；
- `METRIC-*`：围栏、标题、变量、目录树、CLI、命令、JSON 示例数量及解析正确；
- `LEDGER-FAMILY` / `LEDGER-COVERAGE` / `LEDGER-STAGE`：台账第 3、4 节条款族逐族一致、无未覆盖行、阶段状态单调且前置阶段已完成；
- `PIPELINE-STAGES` / `PIPELINE-RULES`：G0–G9 与 H-01–H-10 完整；
- 附加 `--with-repo-gates` 时再跑仓库路径门与结构门。

报告写入 `.reports/spec-pipeline-report.{json,md}`；终判 `PASS` 退出码 0，`BLOCK` 退出码 1，配置错误退出码 2。

### 7.2 触发点

- GitHub Actions：`.github/workflows/governance-reports.yml`（GE-01 合并批次，2026-12-08）仅手动触发，`report` 参数可选 spec-pipeline / design-alignment / research-gate / all，用于按需生成完整报告与单测证据；PR/push 的阻断由 `commit-gate / verify` 的 `LEGACY-SPEC-PIPELINE` 承担，覆盖同一工件集合。
- 本地提交：`.githooks/pre-commit` 经 `commit_gate_policy.json` 的 `LEGACY-SPEC-PIPELINE` 规则自动执行，命中相关路径即拦截。
- 一键执行：POSIX `sh scripts/quality/run_spec_pipeline_gate.sh`；Windows `scripts\quality\run_spec_pipeline_gate.bat`。

### 7.3 唤醒词

简短唤醒词为「规范落地」，唤醒词等价形式「/规范落地」「/spec-pipeline」（与 `AGENTS.md` §3 注册一致）；「spec-pipeline」「按流程执行」为技能可识别别名，非 §3 注册唤醒词，不单独触发 `AGENTS.md` §2.2 唤醒词豁免。命中后按 `docs/agents/prompts/wake-words/biluo-spec-pipeline.md` 全文自动按 G0–G9 执行：先跑对齐门预检，再按流程推进并在收口时复跑一键门禁；仅在无法确定源文档时才追问。

注意：「/规范落地」是中文唤醒词，不保证被前端解析为 slash 命令；需要严格的斜杠命令时使用技能名 `/spec-pipeline`，或直接写「规范落地」。
