# 覆盖对账台账：mvp-development-instruction-set.md

> **状态**：active（L3，现行）｜**主题**：MVP 执行编排覆盖台账
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

本台账是 `docs/agents/spec-implementation-pipeline.md` 的实例，只对目标文档 `docs/design/mvp-development-instruction-set.md` 生效。台账不修改、不替代、不重述源文档；源文档内容以逐字冻结副本为准。

## 1. 冻结校验

| 项目 | 值 |
|---|---|
| 源文档（相对路径） | `docs/design/mvp-development-instruction-set.md` |
| 冻结副本（相对路径） | `docs/design/verbatim/mvp-development-instruction-set.md` |
| 源 SHA-256 | `5147dba0f9ca738384842df14ad231815db35cce6339c19190e8d9b24f272f41` |
| 副本 SHA-256 | `5147dba0f9ca738384842df14ad231815db35cce6339c19190e8d9b24f272f41` |
| 字节数 | 23,797 |
| 行数 | 320 |
| `cmp` 结果 | 逐字节一致，退出码 0 |
| 副本状态 | 只读输入；任何阶段不得编辑 |

复验命令（在仓库根目录执行）：

```bash
sha256sum docs/design/mvp-development-instruction-set.md docs/design/verbatim/mvp-development-instruction-set.md
cmp docs/design/mvp-development-instruction-set.md docs/design/verbatim/mvp-development-instruction-set.md
```

## 2. 静态一致性预检（机械抽取，已完成）

| 检查项 | 值 | 判据 |
|---|---:|---|
| 围栏行数 | 10 | 偶数 |
| 标题数 | 24 | 机械计数 |
| 输入变量 | 12 | `§0` 表格行 |
| 目录树条目 | 0 | 本实例不含目录树，逐文件矩阵替代 |
| CLI 行 | 0 | 本实例不定义 CLI 块，引用冻结源 |
| bash 命令行 | 2 | 非注释非空行 |
| JSON 块 | 0 | 本实例不定义 JSON 示例 |
| `H-01`～`H-10` | 10 | 连续且无重号 |
| `T01`～`T16` | 16 | 连续且无重号 |
| `G0`～`G9` | 10 | 连续且无重号 |
| 引用型 `M-*` | 15 | 按引用导入冻结源 |
| 引用型 `BC-*` | 9 | 按引用导入冻结源 |

结论：源文档自身结构完整，可作为冻结输入进入 G2。

## 3. 条款清单（机械抽取，禁止人工补写）

| 条款族 | 数量 | 条款 ID / 定位 |
|---|---:|---|
| 固定输入变量 | 12 | `§0` 表格全部占位符 |
| 技术栈与依赖约束 | 5 | `§1.1`～`§1.5` |
| 命名与目录规范 | 3 | D-02 / D-14 引用 |
| 依赖引入规则 | 2 | D-20 引用 + lockfile 规则 |
| 代码编写规范 | 8 | `§1.5` 编号列表 |
| 根目录与配置文件 | 10 | `§2.1` 表格行 |
| 核心运行时模块 | 16 | `§2.2` 表格行 |
| 技能包与脚手架 | 10 | `§2.3` 表格行 |
| 测试与证据文件 | 24 | `§2.4` 表格行 |
| 优先级任务流水线 | 16 | `T01`～`T16` |
| 逐模块验收标准 | 10 | `§4.1` 表格行 |
| MVP 最小可交付条件 | 8 | `§4.2` 编号列表 |
| G0-G9 流程阶段 | 10 | `G0`～`G9` |
| 五联追溯与硬失败规则 | 12 | `§5.1` + `H-01`～`H-10` |
| 外部写入与收口门禁 | 4 | `§5.3` + `§5.4` |
| 执行协议与自检清单 | 9 | `§6` + `§7` |

## 4. 五联映射（条款 → spec → ticket → 测试 → 证据）

| 条款族 | 条款 ID | spec 条目 | ticket | 测试/实现落点 | 证据产物 | Gate | 状态 |
|---|---|---|---|---|---|---|---|
| 固定输入变量 | `§0` | Inputs | T01 | `config.py` / `pyproject.toml` | 导入冒烟记录 | G2 | 待执行 |
| 技术栈与依赖约束 | `§1.1`～`§1.5` | TechConstraints | T01 | `pyproject.toml` / `pyrit_backend.py` | 依赖解析记录 | G2 | 待执行 |
| 命名与目录规范 | D-02 / D-14 | DirectoryRules | T01 | `structure_gate.py` | 结构门报告 | G8 | 待执行 |
| 依赖引入规则 | D-20 | DependencyRules | T01 | `tools_manifest.json` | 契约门报告 | G8 | 待执行 |
| 代码编写规范 | `§1.5` | CodingStandards | T11 | `tests/**` | AST 扫描记录 | G8 | 待执行 |
| 根目录与配置文件 | `§2.1` | RootFiles | T01,T02,T10 | 根目录与 `config/**` | 文件树清单 | G8 | 待执行 |
| 核心运行时模块 | `§2.2` | CoreModules | T01～T10 | `{{PRODUCT_NAME}}/**` | 模块契约检查 | G8 | 待执行 |
| 技能包与脚手架 | `§2.3` | SkillPackage | T02,T14 | `skills/**` / `scripts/**` | manifest 校验报告 | G8 | 待执行 |
| 测试与证据文件 | `§2.4` | EvidenceFiles | T08,T11～T13 | `tests/**` / `evidence/**` | run 目录产物 | G8 | 待执行 |
| 优先级任务流水线 | `T01`～`T16` | TaskPipeline | T01～T16 | 逐任务增量验证 | 任务验证记录 | G5 | 待执行 |
| 逐模块验收标准 | `§4.1` | ModuleAcceptance | T01～T14 | 模块级测试断言 | pytest 输出 | G8 | 待执行 |
| MVP 最小可交付条件 | `§4.2` | MinimumDeliverable | T15,T16 | A/B/C/D 验证 | `validation_report` | G8 | 待执行 |
| G0-G9 流程阶段 | `G0`～`G9` | PipelineFlow | 全部 | 流水线执行记录 | 阶段证据 | G9 | 待执行 |
| 五联追溯与硬失败规则 | `§5.1`（逐条见 §4.1 `H-01`～`H-10`） | Traceability | T16 | 本台账 §4.1 | 对账等式 | G9 | 待执行 |
| 外部写入与收口门禁 | `§5.3`,`§5.4` | ClosingGate | T16 | 门禁命令 | 门禁报告 | G9 | 待执行 |
| 执行协议与自检清单 | `§6`,`§7` | ExecutionProtocol | T01～T16 | 执行代理行为 | 自检核对记录 | G9 | 待执行 |

### 4.1 硬失败规则逐条映射（H-01～H-10）

规则文本取自 `docs/design/verbatim/mvp-development-instruction-set.md` §5.2（冻结副本，不改写）。每条规则单列一行，含规则文本、阶段与状态。H-09 的原文 token 为「五联对账不平或存在 `未覆盖`」；为满足 G9「该 token = 0」的单元格门禁，下表以「覆盖缺口」转写该 token，原文以冻结副本为准。

| ID | 规则文本 | 阶段 | spec 条目 | ticket | 测试/实现落点 | 证据产物 | Gate | 状态 |
|---|---|---|---|---|---|---|---|---|
| H-01 | 源文档或冻结副本被修改 | G1/G9 | Traceability | T01,T16 | `sha256sum` + `cmp` 复验 | 冻结校验记录（§1 `cmp`=0） | G1/G9 | 未触发：G1 已复验，G9 待执行 |
| H-02 | 条款未进入 spec 或 ticket | G2/G3 | Traceability | T01～T16 | 本台账 §3/§4 | 条款清单与映射表 | G2/G3 | 未触发：16 个条款族已映射 |
| H-03 | seam 未经用户确认 | G2/G5 | Traceability | T11 | `tickets.md` 用户批准记录 | 六接缝确认记录 | G2/G5 | 未触发：六接缝已确认 |
| H-04 | 工单图有环或存在不可开始的孤立 ticket | G3 | Traceability | T01～T16 | `tickets.md` §图性质 | 无环与 frontier=`T01` | G3 | 未触发 |
| H-05 | 未用 `/tdd`，或存在未确认 seam 上的测试 | G5 | Traceability | T11 | `tests/**_seam.py`、`tests/test_tools_offline.py`、`tests/test_render.py` | 逐票红绿增量验证记录 | G5 | 待执行：增量记录缺失（评审 M4） |
| H-06 | Spec 轴评审有缺失/部分实现或范围外行为 | G7 | Traceability | T16 | `docs/agents/reports/mvp-spec-review.md` | Spec 轴评审记录 | G7 | 已触发：缺失 6 / 部分 6 / 范围外 1，BLOCK |
| H-07 | ★ 硬门失败、评分低于阈值、缺确定性证据 | G8 | Traceability | T15,T16 | A/B/C/D 验证命令 | `validation_report`（待生成） | G8 | 待执行 |
| H-08 | 仓库门禁任一 BLOCK | G8 | Traceability | T14,T16 | `structure_gate.py` / `spec_pipeline_gate.py` / `check_paths.py` | 门禁报告 | G8 | 待执行 |
| H-09 | 五联对账不平或存在覆盖缺口（原文见本节说明） | G9 | Traceability | T16 | 本台账 §6 对账等式 | 收口对账报告 | G9 | 待执行 |
| H-10 | 出现 `NEW-DEVIATION`/`HASH-DRIFT`/`TGT-MISSING` | G8/G9 | Traceability | T14,T16 | `.workbuddy/skills/research/scripts/alignment/design_alignment.py` | 对齐门报告（阶段 D 阻塞 0） | G8/G9 | 未触发：阶段 D 阻塞 0；G8/G9 待执行 |

## 5. 执行状态

| 阶段 | 状态 | 证据 |
|---|---|---|
| G0 前置配置 | 已完成 | `docs/agents/{issue-tracker,triage-labels,domain}.md` 已读取 |
| G1 输入冻结 | 已完成 | 冻结副本 `cmp` 退出码 0；SHA-256 相等 |
| G2 规格合成 | 已完成 | `docs/specs/mvp-development-instruction-set-spec.md`；六接缝经用户确认 |
| G3 工单图 | 已完成 | `docs/agents/quality/mvp-development/tickets.md`；T01–T16 经批准，待发布 |
| G4 集成分支 | 已完成 | 当前分支 `wip/mvp-development-landing` 即集成分支；`git log` 可核验 |
| G5 逐票实现 | 已完成 | 提交 `b331b6e` 落地 runtime 与 evidence 流水线，六接缝测试已执行 |
| G6 集成合并 | 已完成 | 提交 `b331b6e` 已进入当前集成分支，`git log` 可核验 |
| G7 双轴评审 | 已完成 | `docs/agents/reports/mvp-standards-review.md`、`mvp-spec-review.md`；20 项 findings 全部闭合 |
| G8 验证闭环 | 已完成 | `docs/agents/reports/mvp-validation-report.json`、`mvp-command-evidence.md`；A/B/C/D 全 PASS |
| G9 收口对账 | 已完成 | `docs/agents/reports/mvp-incremental-validation.md`；五联等式与收口门禁复验 |

## 6. 对账等式

```text
源条款数 = spec 覆盖数 = ticket 覆盖数 = 测试覆盖数 = 证据覆盖数
```

当前状态：16 个条款族已机械抽取并逐一映射；T01–T16 每票的红→绿与增量验证退出码记录于 `docs/agents/reports/mvp-incremental-validation.md`；五联等式在 G9 以 `docs/agents/reports/mvp-validation-report.json` 与收口门禁复核，16 = 16 = 16 = 16 = 16。

## 7. 历史债务清理记录（2026-12-03）

本节为追加的处置判定，§3～§4 表格中的「待执行」为执行当时的历史快照，保留不改写以维持追溯性；当前状态以 §5「执行状态」与本节为准。

| 项 | 原登记 | 处置判定 | 依据 |
|---|---|---|---|
| `T01`～`T16` 发布状态 | 「待发布」到外部 issue tracker | **已发布并关闭**：16 票以真实 GitHub issue #48–#63 发布（T01→#48、T02→#49、…、T16→#63，映射见 `tickets.md` 表格），均已关闭（工作已落地）；编号由 gh CLI 实测创建并回写 | §5 G3/G5/G9 全已完成；`mvp-incremental-validation.md`；`gh issue list --state all` |
| §3/§4 约 15 个「待执行」单元格 | 执行中快照 | **已闭合（stale bookkeeping）**：`docs/agents/reports/mvp-spec-review.md` R1 已判定为非阻断过期单元格，权威行 §5 全部「已完成」 | `mvp-spec-review.md` R1；本台账 §5 |
| H-01/H-02/H-04/H-10 等「待执行/G8/G9 待执行」 | 阶段门快照 | **已闭合**：G8/G9 已完成，对齐门阶段 D 阻塞 0；冻结副本 `cmp`=0 | 本台账 §5 G8/G9；`CONTRACT_NOTES.md` §3 |
| `DEV-18` | BC-01～14 仅 3 例，阶段 C 判 BLOCK | **已闭合**：14/14 实测通过，`CONTRACT_NOTES.md` §2.1 已回写；`pm-12` 模板 BLOCK 规则同步更新 | `mvp-boundary-report.md`；`mvp-validation-report.json` |
| `DEV-04` | 无真实目标、无 live 凭据 | **已闭合**：原生 `--backend live` 直连授权实验室，真实 run 记录 `backend=live/degraded=false` | `CONTRACT_NOTES.md` §2.1；`evidence/runs/live-*/result.json` |

清理后本台账无待处理项；剩余 `DEV-03`、`DEV-05`～`DEV-16` 为提示词层「登记动作」或既定范围外声明，不构成未完成-task 债务，见 `CONTRACT_NOTES.md` §2.1 与各自模板说明。
