# 覆盖对账台账：mvp-generation-prompt-template.md

> **状态**：active（L3，现行）｜**主题**：MVP 生成规范覆盖台账
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

本台账是 `docs/agents/spec-implementation-pipeline.md` 的实例，只对目标文档 `docs/design/mvp-generation-prompt-template.md` 生效。台账不修改、不替代、不重述源文档；源文档内容以逐字冻结副本为准。

## 1. 冻结校验

| 项目 | 值 |
|---|---|
| 源文档（相对路径） | `docs/design/mvp-generation-prompt-template.md` |
| 冻结副本（相对路径） | `docs/design/verbatim/mvp-generation-prompt-template.md` |
| 源 SHA-256 | `57a0c2af92c48bcfc97f7a243272cd1e6dd1e0e4c6dea73dee7cba84eeed272f` |
| 副本 SHA-256 | `57a0c2af92c48bcfc97f7a243272cd1e6dd1e0e4c6dea73dee7cba84eeed272f` |
| 字节数 | 50,403 |
| 行数 | 496（末行无换行符） |
| `cmp` 结果 | 逐字节一致，退出码 0 |
| 副本状态 | 只读输入；任何阶段不得编辑 |

复验命令（在仓库根目录执行）：

```bash
sha256sum docs/design/mvp-generation-prompt-template.md docs/design/verbatim/mvp-generation-prompt-template.md
cmp docs/design/mvp-generation-prompt-template.md docs/design/verbatim/mvp-generation-prompt-template.md
```

## 2. 静态一致性预检（已完成）

| 检查项 | 结果 | 判据 |
|---|---|---|
| 代码围栏配对 | 通过 | 三反引号围栏出现 14 次，为偶数 |
| JSON 示例可解析 | 通过 | 1 个 `json` 代码块，`json.loads` 成功 |
| 章节标题数 | 23 | 机械计数 |
| 输入变量（`§0`） | 12 | `{{...}}` 表格行数机械计数 |
| `D-01`～`D-20` 连续且无重号 | 通过 | 抽取到 20 个唯一 ID |
| `F-01`～`F-14` 连续且无重号 | 通过 | 抽取到 14 个唯一 ID |
| `M-01`～`M-19` 连续且无重号 | 通过 | 抽取到 19 个唯一 ID |
| `BC-01`～`BC-14` 连续且无重号 | 通过 | 抽取到 14 个唯一 ID |
| `B-01`～`B-12` 连续且无重号 | 通过 | 抽取到 12 个唯一 ID |
| `§3.1` 目录树条目 | 51 | 以代码块内 `├──` / `└──` 行计数 |
| `§3.2` CLI 契约行 | 8 | `text` 代码块内非空行 |
| `§6.B` 必执行命令 | 7 | `bash` 代码块内非注释非空行 |

结论：源文档自身结构完整，可作为冻结输入进入 G2。

## 3. 条款清单（机械抽取，禁止人工补写）

| 条款族 | 数量 | ID / 定位 | 主要落点章节 |
|---|---:|---|---|
| 输入变量 | 12 | `§0` 表格全部占位符 | `§0` |
| 角色与边界 | 4 | 授权边界、P1–P8、四层职责、关键判据 | `§1` |
| 设计硬约束 | 20 | `D-01`～`D-20` | `§2` |
| 范围辨析与偏差 | 5 | 七字段提案、双投影 profile、13 件产物、767 条基线、非 MVP 范围 | `§2` |
| 落库要求 | 1 | D-01～D-20 落点标注 | `§2` 末 |
| 目录结构 | 51 条路径 | `§3.1` 目录树 | `§3.1` |
| 核心模块契约 | 13 行 | `§3.2` 模块表 + CLI 契约 | `§3.2` |
| Skill 契约 | 8 条 | `§3.3` manifest 示例 + 约束 | `§3.3` |
| 配置规则 | 5 条 | `§3.4` 配置表 + 规则 | `§3.4` |
| 证据七件套 | 7 类 | `§3.5` 表 + 附加规则 + 8 行语义映射 | `§3.5` |
| 设计契约新增产物 | 9 类 | `§3.6` 表 + 哈希职责 + 侦察/campaign 规则 | `§3.6` |
| 输出产物要求 | 6 项 | `§4` 编号列表 | `§4` |
| 反伪实现禁令 | 14 | `F-01`～`F-14` | `§5.1` |
| 量化指标 | 19 | `M-01`～`M-19`，其中 ★ 硬门 11 项（`M-01/02/05/06/07/08/11/12/14/18/19`） | `§5.2` |
| 测试用例最低集 | 6 个文件 | `§5.3` 逐条断言 | `§5.3` |
| 验证四阶段 | 4 | `§6` A/B/C/D，其中 A 六步、B 七命令九断言、C 14 场景、D 四步 | `§6` |
| 最终回复格式 | 5 项 | `§7` 列表 + `validation_report` 固定字段 JSON | `§7` |
| 模板自检 | 4 项 | `§8` 复选框 | `§8` |

## 4. 五联映射（条款 → spec → ticket → 测试 → 证据）

`spec` 列使用 `/to-spec` 模板的固定章节名；`ticket` 列使用 `T01`… 作为占位，G3 发布工单后必须替换为真实编号，禁止保留占位符进入 G9。验证方式列指向源文档自带的验证阶段或仓库门禁。

| 条款族 | spec 章节 | 计划 ticket（G3 回填真实 ID） | 验证方式 | Gate |
|---|---|---|---|---|
| 输入变量（12） | Implementation Decisions | T01 | `§6.A` 导入冒烟 + 配置逐键一致断言 | G2/G8 |
| 角色与边界（4） | Problem Statement / Solution / Out of Scope | T01 | `§6.B` 授权模式断言 + `demo` 默认检查 | G2/G8 |
| `D-01`～`D-20`（20） | Implementation Decisions | T01–T09 | `§6.D` 落点映射表 + 设计对齐门 | G2/G3/G8 |
| 范围辨析与偏差（5） | Further Notes / Out of Scope | T09 | `CONTRACT_NOTES.md.deviations` 状态核对 | G2/G8 |
| 落库要求（1） | Testing Decisions | T09 | `CONTRACT_NOTES.md` 逐条落点 | G8 |
| 目录结构（51 路径） | Implementation Decisions | T01 | `§6.A` M-01 100% + 结构门 | G5/G8 |
| 模块契约（13 行 + CLI） | Implementation Decisions | T02–T07 | AST/导入检查 + `§6.B` 七命令 | G5/G8 |
| Skill 契约（8 条） | Implementation Decisions | T02 | manifest 解析 + `validate_skill_contract.py` | G5/G8 |
| 配置规则（5 条） | Implementation Decisions | T01 | 逐键深合并断言 + 路径门 | G5/G8 |
| 证据七件套（7 类） | Testing Decisions | T06–T08 | `§6.B` M-06/M-13/M-18 | G5/G8 |
| 设计契约产物（9 类） | Implementation Decisions | T08 | `§6.B` M-19 + schema 校验 | G5/G8 |
| 输出产物要求（6 项） | Solution / User Stories | T10 | `§7` 回复格式核对 | G7/G9 |
| `F-01`～`F-14`（14） | Testing Decisions | T02–T10 | AST + 源码扫描 + `§6.A/B/C` | G5/G8 |
| `M-01`～`M-19`（19） | Testing Decisions | T10 | `§5.2` 评分与 ★ 硬门 | G8 |
| 测试用例（6 文件） | Testing Decisions | T02–T08 | `pytest` 实际执行 ≥25 用例 | G5/G8 |
| 验证四阶段（A/B/C/D） | Testing Decisions | T10 | `§6` 真实命令 + 退出码留痕 | G8 |
| 最终回复（5 项） | Solution | T10 | `§7` 字段逐项比对 | G7/G9 |
| 模板自检（4 项） | Further Notes | T10 | `§8` 复选框核对 | G9 |

对账等式：`18 个条款族 = spec 覆盖 18 = ticket 覆盖 18（T01–T10 分组）= 验证方式 18 = Gate 归属 18`。发布工单后以真实编号重算，等式不成立即 H-09 BLOCK。

## 5. 执行状态

| 阶段 | 状态 | 说明 |
|---|---|---|
| G0 前置配置 | 已完成 | tracker、标签、领域文档约定均已读取，仓库已配置 |
| G1 输入冻结 | 已完成 | 逐字副本 + 哈希 + 静态预检全部通过 |
| G2 规格合成 | 待执行 | 需先确认测试接缝；按 `/to-spec` 合成并发布 spec |
| G3 工单图 | 待执行 | 需用户批准粒度与阻塞边；发布后回填真实 ticket ID |
| G4 集成分支 | 待执行 | 受三层分支隔离策略约束 |
| G5 逐票实现 | 待执行 | 每票 fresh subagent + `/tdd` |
| G6 集成合并 | 待执行 | merger subagent + frontier 调度 |
| G7 双轴评审 | 待执行 | `/code-review`，两轴独立输出 |
| G8 验证闭环 | 待执行 | 目标文档 `§6` A/B/C/D + 仓库门禁 |
| G9 收口对账 | 待执行 | 五联对账等式 + 冻结哈希复验 |

G2 之后的阶段涉及发布 spec/ticket 与生成完整 MVP 代码包，属于目标文档自身的执行内容；未获明确授权前不代为向外部 tracker 写入，也不把待执行阶段标记为已通过。

## 6. 100% 落地的保证机制

1. **不变量**：冻结副本哈希不变，任何条款变更必须走独立 spec-change，不能就地改模板。
2. **完备性**：条款清单由机械抽取产生，台账逐族覆盖，缺失即 H-02/H-09 BLOCK。
3. **正确性**：`/tdd` 保证每个切片先有失败测试；Spec 轴评审以冻结副本为唯一基准，缺失与范围外行为必须归零。
4. **真实性**：源文档 `§6.B` 要求真实执行命令并记录退出码与输出，`§6` 阶段 B 必须有确定性标记命中，防止"形态全绿但无效果"。
5. **可追溯性**：五联台账把每条要求连到实现、测试、证据和 Gate，最终 `validation_report` 字段严格按源文档 `§7` 输出，不得增删。

## 7. 自动对齐

- 配置：`docs/agents/quality/spec_pipeline_policy.json`（工件路径、期望哈希、条款计数、结构指标、条款族映射）。
- 执行：`python scripts/quality/spec_pipeline_gate.py --root . --with-repo-gates`，或一键 `sh scripts/quality/run_spec_pipeline_gate.sh` / `scripts\quality\run_spec_pipeline_gate.bat`。
- 自动触发：GitHub Actions `spec-pipeline-gate.yml`（push / PR / release / 手动）与本地 `commit_gate_policy.json` 的 `LEGACY-SPEC-PIPELINE`。
- 唤醒词：「规范落地」（等价 `/规范落地`、`/spec-pipeline`），由 `.workbuddy/skills/spec-pipeline/SKILL.md` 按 G0–G9 自动执行。
- 报告：`docs/agents/reports/spec-pipeline-report.{json,md}`；`PASS` 退出码 0，`BLOCK` 退出码 1。
