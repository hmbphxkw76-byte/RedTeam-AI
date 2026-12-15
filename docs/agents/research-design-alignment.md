# research → design 端到端对齐流程规范

> **状态**：active（L1 规范性）｜**主题**：研究→设计对齐与变更分流｜**取代**：`research-design-sync-workflow.md`（已并入本文 §8）
> **索引**：`docs/README.md` §4；**校验**：`python scripts/quality/docs_registry_gate.py --root .`

## 1. 目的与适用范围

本规范定义 `/research` 技能产出的研究资料（[`docs/research/`](../research/)）到架构设计文档（[`docs/design/skill-layer.md`](../design/skill-layer.md)）的**标准化、可验证、可持续**同步流程。

目标：研究资料中的技术选型结论、需求边界、约束条件、核心技术方案、风险点、非功能指标等关键信息，必须逐项映射到 design 文档的对应章节；任何新增遗漏、章节丢失、内容退化都会在提交、合并与发布节点被自动阻断。

本规范与前序治理链路的关系：`/research` 五阶段 Gate（G1–G5）负责**研究保真性**；本流程负责**研究→设计的完整传递性**。两者是串联关系，研究治理门未通过时不得进入本流程。

## 2. 角色与职责

| 角色 | 职责 |
|---|---|
| 研究执行者 | 产出带 `[Cnnn]` 台账标记的研究文档；维护运行包与 manifest.outputs 登记 |
| 架构负责人 | 审核 `routing_rules.json` 的章节路由；确认设计章节是否充分表达研究结论；审批基线变更 |
| 工具（原 design_alignment.py，已随 PR #367 退役） | 抽取条目、生成 registry、物化追溯矩阵、逐项校验、生成差异报告（职责由 arch gate AC-003 承接） |
| CI 门 | 在提交/合并/发布节点执行非破坏性 `verify`，非零退出即阻断 |

## 3. 输入与输出契约

### 3.1 输入

1. `docs/research/*.md`：顶层研究成果（排除 `runs/`、`reports/`）。当前基线为 6 份文档、767 条 `[Cnnn]` 主张。
2. `docs/research/reports/gate-report.md`：研究治理门终判与输出登记状态。
3. `docs/design/skill-layer.md`：目标架构设计文档，章节编号形如 `§1.4`、`§5.10`。
4. `docs/design/alignment/routing_rules.json`：章节路由规则。
5. `docs/design/alignment/policy.json`：阈值、阻断规则与基线策略。

### 3.2 输出（均为可提交产物）

| 产物 | 作用 |
|---|---|
| `docs/design/alignment/registry.json` | 全量条目台账：来源位置、类别、证据词、目标章节、状态与签名 |
| `docs/design/skill-layer.md` 的 `RESEARCH-ALIGNMENT` 托管区块 | 逐项映射矩阵（第 20 章），设计文档内可审计的追溯载体 |
| `docs/design/alignment/baseline.json` | 存量对齐债基线；新增偏差与已对齐条目退化均阻断 |
| `docs/design/alignment/reports/alignment-report.{html,md,json}` | 可视化差异报告、文本报告与机读报告 |
| `docs/design/alignment/reports/alignment-debt.md` | 按目标章节聚合的偿还清单 |
| `docs/design/alignment/reports/ci-comment.md` | CI 作业摘要 |

## 4. 七阶段流程

### S0 — 研究输入冻结

- 前置：研究治理门终判 PASS（原 `research_gate.py` 已随 PR #367 退役，覆盖校验由 commit-gate L6 的 LEGACY-RESEARCH 规则承担）；研究文档已在 manifest.outputs 登记或显式豁免。
- 判定：未通过则停止，不进入架构设计。
- 说明：`skill-layer-enhancement-design.md` 当前为 `unmanaged`，校验器给出 `DOC-UNREGISTERED` 提示，不阻断；架构负责人应在下次运行包中登记。

### S1 — 条目抽取

- 解析 `docs/research/*.md` 中全部 `[Cnnn]` 标记；每个标记在其所在行形成一个对齐项，ID 为 `<文档名>::Cnnn`。
- 跳过围栏代码块，取距离最近的标题作为研究章节上下文。
- 每条自动归类为：风险点、约束条件、非功能指标、需求边界、技术选型、核心技术方案、证据事实。
- 提取证据词：反引号标识符、大写缩写、带单位数值、英文术语、中文双字词组。

### S2 — 章节路由

按 `routing_rules.json` 的优先级顺序首条命中生效：

1. 主张行自带 `§章节` 引用（作者显式映射）；
2. 研究小标题自带 `§章节` 引用；
3. Codes 研究的内嵌台账→章节映射表；
4. Codes 主题路由；
5. 增强设计 E1–E11 标题声明的章节；
6. 课程/讲义/转录主题路由；
7. 文档级默认章节。

目标章节在设计文档中不存在时（例如增强设计提出的 `§6.16`、`§16.4`），回退到最长存在的父章节，并标记 `TGT-INEXACT` 提示。人工可通过 `registry.json` 的 `targets` + `rationale` 覆盖自动路由。

### S3 — 映射物化

- 生成/更新 `registry.json`（保留人工填写的 `targets` / `decision` / `reviewer` / `rationale`）。
- 重新渲染设计文档第 20 章托管区块：覆盖汇总、767 行逐项映射、状态定义。
- 区块由 `RESEARCH-ALIGNMENT:START/END` 标记托管，**禁止手工编辑**；人工修正走 registry。

### S4 — 逐项校验

`verify` 执行结构校验与语义校验，详见 [校验规则说明](../design/alignment/validation-rules.md)。语义判定基于目标章节正文的证据词加权命中率（阈值 0.6，最低权重 3）。状态：

- `ALIGNED`：目标章节存在且证据充分；
- `DEVIATION`：目标章节存在但证据不足，需补设计内容；
- `TGT-MISSING`：目标章节无法解析，直接阻断。

### S5 — 基线与创新增偏差处置

- 存量偏差写入 `baseline.json`，每条记录签名、状态、原因码、责任人、整改方向。
- 新增偏差（签名不在基线）、已对齐条目退化、基线到期均为阻断项。
- 严格模式 `run --strict` 忽略基线，要求 100% 语义覆盖；发布是否启用严格模式由 `policy.json` 的 `release_uses_strict` 决定，当前为 false。
- 豁免只允许改变基线条目的原因与整改计划，不得删除条目来规避校验；删除研究条目会触发 `REG-MISSING`。

### S6 — CI/CD 集成

| 节点 | 触发 | 命令 | 失败后果 |
|---|---|---|---|
| 本地提交 | 暂存区含 `docs/research/`、`docs/design/`、对齐工具或配置 | `commit-gate` 的 `LEGACY-DESIGN-ALIGN` 调用 `verify --root .` | 提交被 pre-commit 拦截 |
| Push / PR | 路径过滤器命中 | CI 必需检查 `commit-gate / verify` 调用同一脚本 | Job 失败，分支保护阻止合并 |
| 定时/手动 | 每周定时或 `workflow_dispatch` | `architecture-governance.yml` 重跑并对齐验证 | 生成报告与告警 Issue，不自动写仓库 |

配置见 [CI/CD 配置示例](../design/alignment/ci-cd-examples.md)。

### S7 — 变更与偿还循环

1. 研究侧新增/修订：先过 `/research` 治理门 → 运行 `run`（同步 + 校验）→ 审阅新增映射与偏差 → 提交 registry、design 文档、报告。
2. 设计侧补强章节：在目标章节补充研究结论 → 运行 `run` → `ALIGNED` 数量上升，条目自动退出基线偏差集合。
3. 路由不当：修改 `routing_rules.json` → 运行 `run` → 确认状态变化（`NEW-COVERAGE-LOSS`/`NEW-DEVIATION` 会阻断，需同步更新基线并附评审说明）。
4. 基线更新只允许由架构负责人在评审后执行 `baseline` 命令，并随提交说明原因。

## 5. 完成判据（Definition of Done）

- [ ] 研究治理门 PASS，研究输出已登记。
- [ ] `registry.json` 条目数 = 研究文档中 `[Cnnn]` 去重标记数（当前 767）。
- [ ] 设计文档第 20 章包含全部条目，无孤儿行、无状态陈旧行。
- [ ] `verify` 终判 PASS，阻塞项 0。
- [ ] 差异报告（HTML）已生成并随提交归档；新增偏差均已在目标章节落地或经评审写入基线。
- [ ] CI 的必需检查 `commit-gate / verify` 为通过状态（含 `LEGACY-DESIGN-ALIGN`）。

研究资料变更后的分流、审批与 design 更新机制见本文 §8：CI 只做分类与通知，所有更新均由开发者在本地经原生审批系统（`docs/design/approval/`，原 `design_guard.py` 已随 PR #367 退役）审批后执行。

## 6. 标准命令

> **工具退役说明（2026-12-15）**：原一键同步与校验工具（`design_alignment.py`、
> `run_design_alignment.sh/.bat`）随 PR #367（`aa05260`）退役 `.workbuddy/skills/research/`
> 目录一并删除，原命令全部失效。对齐校验职责由 `architecture_consistency_gate.py`
> 的 AC-003 规则与 commit-gate 的 L6 路径门禁在 CI 与本地提交链路承接；本节历史命令
> 仅作流程口径记录，不可再执行。

```bash
# 以下命令已随 PR #367 退役，仅保留流程口径：
# sh scripts/alignment/run_design_alignment.sh          # 一键同步 + 校验
# python .workbuddy/skills/research/scripts/alignment/design_alignment.py verify --root .
# python .workbuddy/skills/research/scripts/alignment/design_alignment.py baseline --root .
```

## 7. 当前状态（2026-12-02）

当前状态：767 条研究主张全部物化到 design 第 20 章；193 条语义对齐（25.2%），574 条登记为存量对齐债（集中在 `§19.10/§18.5`、`§1.4/§18.2`、`§5.10/§6.10`、`§5.12/§6.12` 等章节）；基线有效期至 2027-03-01。首版中文切词噪声导致的误报已修正，详见 [校验规则说明 §7](../design/alignment/validation-rules.md)。存量债务的偿还清单见 [`alignment-debt.md`](../design/alignment/reports/alignment-debt.md)。

**偿还节奏（R-06，2026-12-04 起）**：`policy.json` 的 `paydown_cadence` 登记量化承诺——每自然月净偿还 ≥60 条（DEVIATION 转入 ALIGNED），执行情况由 `python scripts/quality/alignment_paydown_forecast.py` 输出到期缺口预测（report-only；落后节奏时按 `requirement-intake.md` §4 治理演进回路升级处置）。**新增设计内容应优先落入已对齐章节**，避免进入 §19.10/§18.5 等存量债务章节推高基线暴露面。

## 8. 变更驱动的自动同步（原 `research-design-sync-workflow.md`）

本节回答 S0–S7 之外的另一半问题：`docs/research/**` 被更新后，谁决定要不要动 design、要不要审批、
写到哪里。原文已并入本节，原文件转为重定向存根。

### 8.1 触发与分流

> **工作流退役说明（2026-12-15）**：原触发本节的 `research-to-design-sync.yml`
> workflow 已随 PR #367（`aa05260`）删除——其 classify 步骤引用的
> `classify_research_change.py` 已退役，链路全断。本节保留分流与审批规则作为
> 流程口径；`docs/research/**` 变更的覆盖校验由 commit-gate L6（LEGACY-RESEARCH）
> 与 directory gate 承接。

- **触发**：`docs/research/**` 发生 push 或 pull request；CI 计算自基线提交以来的 unified diff。
- **分流**：`classify_research_change.py` 识别变更类型，输出可审计的分类报告。
- **架构调整/变更**：必须经**项目开发者本人**审批（`design_guard.py` 状态机）；请求创建后写入操作立即挂起，
  未收到 `approve` 前绝不执行 design 更新；`reject` 或超时终止流程且不写入任何文档。
- **功能增强/补充**：无需人工干预，流水线自动完成更新。
- **保障**：只改托管区块与章节末尾的托管增量块，原有标题结构与文字格式不变；自动写变更日志并通知负责人。

### 8.2 变更类型识别规则

分类器解析 diff 中 `docs/research/**` 的新增行（+）与删除行（-），提取 `[Cnnn]` 标记，按**白名单**判定
（命中任一条即要求审批）：

| 信号组 | 典型关键词 | 判定 |
|---|---|---|
| `structure` | 架构调整/变更/重构、新增/删除模块、模块划分、分层调整、职责边界/调整/变更、新增/删除层或组件 | 架构变更 |
| `contract` | 接口/协议/契约变更或调整、不兼容变更、数据模型、字段删除/重命名/类型变更、schema 变更 | 架构变更 |
| `trust_boundary` | 信任边界、权限模型/边界、安全边界、隔离策略/域、认证/授权模型、信任关系、治理层、RACI | 架构变更 |
| `decision_model` | 判定模型/逻辑/规则、状态机、门禁调整/变更、新增/删除门禁、提交门禁、结果分级、三态 | 架构变更 |
| `replacement` | 不再支持、废弃、移除、下线、取代、替换为、改为、deprecated、replaced by | 架构变更 |
| 删除既有研究依据 | diff 中存在 `-` 行且带 `[Cnnn]` | 架构变更（需确认是否改变架构结论） |
| `ENHANCEMENT` | 补充、细化、增加、扩展、新增字段、示例、证据、参数、阈值、指标、说明、支持、覆盖、修正、优化 | 功能增强（仅在无架构信号时） |

判定优先级：`NO_CHANGE` → `ARCHITECTURE_CHANGE`（架构信号或删除）→ `ENHANCEMENT`。每条命中信号记录关键词、
条目 ID 与变更文本，报告见 `design/alignment/reports/change-classification.md`。

> 设计取舍：宁可多审不可漏审。架构关键词采用白名单，纯事实补充即使含"证据/参数"也不会触发审批；
> 删除既有主张一律视为需确认。

### 8.3 流水线阶段

```text
research 变更 push
        ↓
[classify] 生成分类报告 → decision
        ↓
[notify] 创建 Issue，提示本地处理
        ↓
本地：design_guard submit → approve / reject → execute（仅 approve 后写入 design）
        ↓
[pre-commit / CI] LEGACY-DESIGN-ALIGN + LEGACY-DESIGN-GUARD 校验
```

CI 只分类与通知，不在 PR 或 push 中自动回写，也不创建审批请求；所有设计写入均由开发者在本地完成。
审批不依赖第三方服务，状态、凭证与日志均为项目内本地文件。

### 8.4 同步执行器行为（`apply_design_sync.py`）

1. **审批闸门**：写入前先调用 `design_guard.py submit` 创建审批请求；架构变更未提供 `--approved-by`
   → 立即 BLOCK，退出码 1，不写 design；增强类自动放行。完成后用 `finalize` 登记最终凭证。
2. **同步**：运行 `design_alignment.py sync` 更新 `registry.json` 与第 20 章托管追溯矩阵。
3. **增量落笔**：按分类报告中的条目，在目标章节末尾插入受控块：

   ```text
   <!-- RESEARCH-INCREMENT:START id=<doc>::Cnnn commit=<sha> -->
   > 研究增量自动同步；来源 ...；决策 ...；审批 ...
   - <研究主张摘要> [Cnnn]
   <!-- RESEARCH-INCREMENT:END -->
   ```

   按条目 ID 幂等，默认单次最多 50 条（`--max-items`）。
4. **刷新与复核**：重新 sync 刷新追溯矩阵状态；再次 `verify` 确认无阻塞项。
5. **结构保护**：更新前后计算"非托管区块的 Markdown 标题序列"签名；签名变化即中止并记为阻断。
6. **日志与通知**：追加 `reports/change-log.md`，生成 `reports/sync-notification.md` 与 `sync-result.json`。

**格式保持**：原有段落、标题、表格、代码块均不改写；所有自动内容都在明确标记的托管区块内，可被识别与清理。

### 8.5 原生审批配置

全部配置在 `docs/design/approval/config.json`，不依赖外部审批系统：

- `approver`：审批主体，默认"项目开发者本人"；
- `default_timeout_seconds`：审批超时，默认 86400 秒（24 小时）；
- `architecture_signals`：架构变更关键词白名单，命中即 100% 触发审批；
- `always_architecture_ops`：`delete_file` / `move_file` / `replace_file` 无条件视为架构变更；
- `storage`：请求、凭证、通知与追加式日志的本地路径；
- `enforcement.require_receipt_for_design_changes`：强制凭证校验开关，默认开启。

状态持久化在 `docs/design/approval/requests/*.json`，进程重启后不丢失；`signatures` 与凭证绑定，内容变化即失效。
通知由 `docs/design/approval/notifications/*.md` 与 CLI 输出触达开发者，CI 另建 Issue 提醒。

### 8.6 通知与负责人

`owners.json` 维护三类角色：

| 字段 | 用途 |
|---|---|
| `architecture_reviewers` | 架构变更审批人（项目开发者本人） |
| `notify` | 同步完成后通知对象 |
| `email` | 可选邮件列表（当前为空） |

CI 在同步后创建 Issue，标题含 `[design-sync]`，正文为 `sync-notification.md` 的内容（决策、审批人、条目数、
目标章节、校验结果、日志路径）。本地执行时同样的内容写入 `reports/sync-notification.md`。

### 8.7 本地命令

```bash
# 1) 识别变更类型（基于 git diff）
python .workbuddy/skills/research/scripts/alignment/classify_research_change.py --since HEAD^

# 2) 功能增强：自动更新
python .workbuddy/skills/research/scripts/alignment/apply_design_sync.py \
  --classification docs/design/alignment/reports/change-classification.json \
  --commit "$(git rev-parse --short HEAD)"

# 3) 架构变更：提交请求后本地等待开发者本人确认
G=python .workbuddy/skills/research/scripts/approval/design_guard.py
$G list                                  # 查看挂起请求与通知文件
$G status <请求ID>                        # 查看上下文、超时与状态
$G approve <请求ID> --approver "开发者本人" --note "确认架构调整"
$G reject <请求ID> --approver "开发者本人" --reason "不同意"
$G execute <请求ID>                       # 仅 approve 后才真正写入 design

# 4) 本地重放完整同步（架构类需先 approve 得到请求 ID）
python .workbuddy/skills/research/scripts/alignment/apply_design_sync.py \
  --classification docs/design/alignment/reports/change-classification.json \
  --guard-request <已批准请求ID> --commit "$(git rev-parse --short HEAD)"

# 5) 提交前强制校验 / 演练
$G enforce --root .
python .workbuddy/skills/research/scripts/alignment/apply_design_sync.py \
  --classification docs/design/alignment/reports/change-classification.json --dry-run
```

### 8.8 验证记录

| 场景 | 期望 | 实测 |
|---|---|---|
| 增强 diff（补充 RAG 参数） | `ENHANCEMENT`，无需审批，自动写入目标章节 | PASS，1 条增量写入 §5.17 |
| 架构 diff（新增治理层/职责边界） | `ARCHITECTURE_CHANGE`，需审批 | PASS，命中 structure + trust_boundary |
| 架构 diff 无审批执行 | BLOCK，不写 design | PASS，退出码 1 |
| 架构 diff 带 `--approved-by` 执行 | PASS，日志记录审批人 | PASS |
| 删除既有 `[Cnnn]` 行 | 视为架构变更需审批 | PASS |
| 更新前后标题结构签名 | 不变 | PASS（40095e866f5d4736） |
| 更新后对齐校验 | PASS | PASS |
| 清理测试状态后默认门 | PASS | PASS，767 条、阻塞 0 |

原生审批闸门自测（`python .workbuddy/skills/research/scripts/approval/guard_selftest.py`，临时工作区执行，
不触碰真实 design）：

| 场景 | 实测 |
|---|---|
| 架构变更触发并挂起、挂起期间零写入 | PASS |
| 拒绝分支：零文档变更、状态 rejected、拒绝日志 | PASS |
| 批准分支：execute 写入、状态 completed、凭证登记 | PASS |
| 超时：自动 expired、execute 被阻断 | PASS |
| 无凭证 design 变更被 enforce 阻断 | PASS |
| 增强类自动放行并执行 | PASS |
| 全链路日志 11 类必需事件齐全 | PASS（23 条） |

### 8.9 与其他门的关系

```text
研究治理门 research-gate（G1–G5）
        → 对齐门 design-alignment（verify）
        → 本流程 §8 变更分流 + 更新 + 审批 + 通知
        → 提交/合并/发布
```

相关工作流位于 `.github/workflows/`：

- `governance-reports.yml`（GE-01 合并批次）：research-gate 与 design-alignment 两个手动报告作业并入其中（原 `research-gate.yml`、`design-alignment.yml` 已删除，命令 1:1 保留，参数化触发）
- `research-to-design-sync.yml`：本文 §8 的分流与通知（push 触发）
- `commit-gate.yml`：PR/push 强制判定，含上述两门的 L6 校验
- `architecture-governance.yml`：定时审计与偏差告警

### 8.10 研究 → 落地凭证链（C1–C3）

> **权威落点**：C1–C3 的凭证构成、判定与按通道适用矩阵原唯一权威为 `full-chain-pipeline.md` §3（含 §3.1），该文已于 2026-12-12 mark-deprecated（historical），仅供历史回放；现行凭证判据以本流水线 §8（C2）+ `biyan`（C1）+ `spec-implementation-pipeline.md` G9（C3）为准。本节自 2026-12-06 起不再重复凭证表，仅保留研究侧特有约束（P2 #13 去重裁定）。

- **研究侧特有约束**：C1 必须是**本轮** research gate 终判 PASS，`gate-report.md` 运行包表含本轮 `run_id` 且 `manifest.outputs` 登记（S0 手续已有）；历史 PASS / `retired-registered` / `exempt` / 归档运行包不构成 C1。
- **登记格式**：凭证只登记路径、凭证 ID 与哈希，不复制条款正文；判定以各既有门禁的机器终判为准。
- 通道适用性（何时 N/A、何时阻断）原见 `full-chain-pipeline.md` §3.1（historical，2026-12-12 退役，供历史回放）；现行以各段独立流水线 SSOT 与本流水线 §8 分流为准；本节与该历史矩阵冲突时以现行 SSOT 为准。
