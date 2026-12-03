# 研究变更驱动的 design 自动同步工作流

## 1. 目的与触发条件

本工作流解决 `/research` 技能更新资料后，design 文档如何**自动、分流、可审计**地同步的问题。

- **触发**：`docs/research/**` 发生 push 或 pull request；CI 自动计算自基线提交以来的 unified diff。
- **分流**：由 `classify_research_change.py` 识别变更类型，输出可审计的分类报告。
- **架构调整/变更**：必须经**项目开发者本人**审批，使用项目自研的 `design_guard.py` 状态机；审批请求创建后更新操作立即挂起，未收到本人 `approve` 指令前绝不执行 design 更新。`reject` 或超时直接终止流程且不写入任何文档。
- **功能增强/补充**：无需人工干预，流水线自动完成 design 更新。
- **保障**：只改托管区块与章节末尾的托管增量块，原有标题结构与文字格式不变；自动写变更日志并通知负责人。

## 2. 变更类型识别规则

分类器解析 diff 中 `docs/research/**` 的新增行（+）与删除行（-），提取 `[Cnnn]` 标记，按以下**白名单式**规则判定（命中任一条即要求审批）：

| 信号组 | 典型关键词 | 判定 |
|---|---|---|
| `structure` | 架构调整/变更/重构、新增/删除模块、模块划分、分层调整、职责边界/调整/变更、新增/删除层或组件 | 架构变更 |
| `contract` | 接口/协议/契约变更或调整、不兼容变更、数据模型、字段删除/重命名/类型变更、schema 变更 | 架构变更 |
| `trust_boundary` | 信任边界、权限模型/边界、安全边界、隔离策略/域、认证/授权模型、信任关系、治理层、RACI | 架构变更 |
| `decision_model` | 判定模型/逻辑/规则、状态机、门禁调整/变更、新增/删除门禁、提交门禁、结果分级、三态 | 架构变更 |
| `replacement` | 不再支持、废弃、移除、下线、取代、替换为、改为、deprecated、replaced by | 架构变更 |
| 删除既有研究依据 | diff 中存在 `-` 行且带 `[Cnnn]` | 架构变更（需确认是否改变架构结论） |
| `ENHANCEMENT` | 补充、细化、增加、扩展、新增字段、示例、证据、参数、阈值、指标、说明、支持、覆盖、修正、优化 | 功能增强（仅在无架构信号时） |

判定优先级：`NO_CHANGE` → `ARCHITECTURE_CHANGE`（架构信号或删除）→ `ENHANCEMENT`。每条命中信号都记录关键词、条目 ID 与变更文本，报告见 `reports/change-classification.md`。

> 设计取舍：宁可多审不可漏审。架构关键词采用白名单，纯事实补充即使含"证据/参数"也不会触发审批；删除既有主张一律视为需确认。

## 3. 流水线阶段

```
research 变更 push/PR
        ↓
[classify] 生成分类报告 → decision
        ↓
   ┌────┴─────────────────────────┐
ENHANCEMENT                 ARCHITECTURE_CHANGE
   ↓                             ↓
[auto-sync job]            [architecture-suspend job]
  无需人工                   design_guard submit → 立即挂起
   ↓                             ↓
[apply_design_sync]        项目内通知开发者本人
   ↓                             ↓
[commit + push design]     本人 approve / reject
   ↓                             ↓
[生成 issue 通知]          approve → execute 才写入 design
                          reject → 终止、零写入、拒绝日志
```

PR 事件只运行分类与报告，不在 PR 中自动回写，避免 fork 权限问题；自动回写发生在变更 push 到目标分支时。审批全程不依赖任何第三方审批服务或工作流组件，状态、凭证与日志均为项目内本地文件。

## 4. 同步执行器行为（`apply_design_sync.py`）

1. **审批闸门**：写入前先调用 `design_guard.py submit` 创建审批请求；架构变更未提供 `--approved-by` → 立即 BLOCK，退出码 1，不写 design；增强类自动放行。完成后用 `finalize` 登记最终凭证。
2. **同步**：运行 `design_alignment.py sync` 更新 `registry.json` 与第 20 章托管追溯矩阵。
3. **增量落笔**：按分类报告中的条目，在目标章节末尾插入受控块：
   ```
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

## 5. 原生审批配置

全部配置在 `docs/design/approval/config.json`，不依赖外部审批系统：

- `approver`：审批主体，默认"项目开发者本人"；
- `default_timeout_seconds`：审批超时，默认 86400 秒（24 小时），可调整；
- `architecture_signals`：架构变更关键词白名单，命中即 100% 触发审批；
- `always_architecture_ops`：`delete_file` / `move_file` / `replace_file` 无条件视为架构变更；
- `storage`：请求、凭证、通知与追加式日志的本地路径；
- `enforcement.require_receipt_for_design_changes`：强制凭证校验开关，默认开启。

状态持久化在 `docs/design/approval/requests/*.json`，进程重启后不丢失；`signatures` 与凭证绑定，内容变化即失效。通知由项目内文件 `docs/design/approval/notifications/*.md` 与 CLI 输出触达开发者，CI 另建 Issue 提醒。

## 6. 通知与负责人

`owners.json` 维护三类角色：

| 字段 | 用途 |
|---|---|
| `architecture_reviewers` | 架构变更审批人（项目开发者本人） |
| `notify` | 同步完成后通知对象 |
| `email` | 可选邮件列表（当前为空） |

CI 在同步后创建 Issue，标题含 `[design-sync]`，正文为 `sync-notification.md` 的内容（决策、审批人、条目数、目标章节、校验结果、日志路径）。本地执行时同样的内容写入 `reports/sync-notification.md`。

## 7. 本地命令

```bash
# 1) 识别变更类型（基于 git diff）
python .workbuddy/skills/research/scripts/alignment/classify_research_change.py --since HEAD^

# 2) 功能增强：自动更新
python .workbuddy/skills/research/scripts/alignment/apply_design_sync.py \
  --classification docs/design/alignment/reports/change-classification.json \
  --commit "$(git rev-parse --short HEAD)"

# 3) 架构变更：CI 提交请求后本地等待开发者本人确认
G=python .workbuddy/skills/research/scripts/approval/design_guard.py
$G list                                  # 查看挂起请求与通知文件
$G status <请求ID>                        # 查看上下文、超时与状态
$G approve <请求ID> --approver "开发者本人" --note "确认架构调整"
$G reject <请求ID> --approver "开发者本人" --reason "不同意"
$G execute <请求ID>                       # 仅 approve 后才真正写入 design

# 4) 若需在本地重放完整同步（架构类需先 approve 得到请求 ID）
python .workbuddy/skills/research/scripts/alignment/apply_design_sync.py \
  --classification docs/design/alignment/reports/change-classification.json \
  --guard-request <已批准请求ID> --commit "$(git rev-parse --short HEAD)"

# 5) 提交前强制校验 / 演练
$G enforce --root .
python .workbuddy/skills/research/scripts/alignment/apply_design_sync.py \
  --classification docs/design/alignment/reports/change-classification.json --dry-run
```

## 8. 验证记录

| 场景 | 期望 | 实测 |
|---|---|---|
| 增强 diff（补充 RAG 参数） | `ENHANCEMENT`，无需审批，自动写入目标章节 | PASS，1 条增量写入 §5.17 |
| 架构 diff（新增治理层/职责边界） | `ARCHITECTURE_CHANGE`，需审批 | PASS，命中 structure + trust_boundary |
| 架构 diff 无审批执行 | BLOCK，不写 design | PASS，退出码 1 |
| 架构 diff 带 `--approved-by` 执行 | PASS，日志记录审批人 | PASS |
| 删除既有 `[Cnnn]` 行 | 视为架构变更需审批 | PASS |
| 更新前后标题结构签名 | 不变 | PASS（40095e866f5d4736） |
| 更新后对齐校验 | PASS | PASS |
| 清理测试状态后默认门 | PASS | 767 条、阻塞 0 |

原生审批闸门自测（`python .workbuddy/skills/research/scripts/approval/guard_selftest.py`，临时工作区执行，不触碰真实 design）：

| 场景 | 实测 |
|---|---|
| 架构变更触发并挂起、挂起期间零写入 | PASS |
| 拒绝分支：零文档变更、状态 rejected、拒绝日志 | PASS |
| 批准分支：execute 写入、状态 completed、凭证登记 | PASS |
| 超时：自动 expired、execute 被阻断 | PASS |
| 无凭证 design 变更被 enforce 阻断 | PASS |
| 增强类自动放行并执行 | PASS |
| 全链路日志 11 类必需事件齐全 | PASS（23 条） |

## 9. 与其他门的关系

```
研究治理门 research-gate（G1–G5）
        → 对齐门 design-alignment（verify）
        → 本工作流 research-to-design-sync（分流 + 更新 + 审批 + 通知）
        → 提交/合并/发布
```

三类工作流分别位于 `.github/workflows/`：
- `research-gate.yml`：研究保真性
- `design-alignment.yml`：研究→设计一致性（提交/合并/发布阻断）
- `research-to-design-sync.yml`：本工作流的自动分流与更新
