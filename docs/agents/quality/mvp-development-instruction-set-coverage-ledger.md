# 覆盖对账台账：mvp-development-instruction-set.md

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
| 五联追溯与硬失败规则 | `§5.1` + `H-01`～`H-10` | Traceability | T16 | 本台账 | 对账等式 | G9 | 待执行 |
| 外部写入与收口门禁 | `§5.3`,`§5.4` | ClosingGate | T16 | 门禁命令 | 门禁报告 | G9 | 待执行 |
| 执行协议与自检清单 | `§6`,`§7` | ExecutionProtocol | T01～T16 | 执行代理行为 | 自检核对记录 | G9 | 待执行 |

## 5. 执行状态

| 阶段 | 状态 | 证据 |
|---|---|---|
| G0 前置配置 | 已完成 | `docs/agents/{issue-tracker,triage-labels,domain}.md` 已读取 |
| G1 输入冻结 | 已完成 | 冻结副本 `cmp` 退出码 0；SHA-256 相等 |
| G2 规格合成 | 已完成 | `docs/specs/mvp-development-instruction-set-spec.md`；六接缝经用户确认 |
| G3 工单图 | 已完成 | `docs/agents/quality/mvp-development-instruction-set-tickets.md`；T01–T16 经批准，待发布 |
| G4 集成分支 | 待执行 | 待创建集成分支 |
| G5 逐票实现 | 待执行 | 待逐票 TDD 实现 |
| G6 集成合并 | 待执行 | 待合并集成分支 |
| G7 双轴评审 | 待执行 | 待双轴评审 |
| G8 验证闭环 | 待执行 | 待 A/B/C/D 验证与仓库门禁 |
| G9 收口对账 | 待执行 | 待五联对账与收口门禁 |

## 6. 对账等式

```text
源条款数 = spec 覆盖数 = ticket 覆盖数 = 测试覆盖数 = 证据覆盖数
```

当前状态：16 个条款族已机械抽取并逐一映射；等式在 G9 收口时以实际产物复核。
