# 覆盖对账台账：ci-cd-governance-assessment-20261203.md

> **状态**：active（L3，现行）｜**主题**：coverage-ledger
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

本台账是 `docs/agents/spec-implementation-pipeline.md` 的实例，只对目标文档 `docs/agents/reports/ci-cd-governance-assessment-20261203.md` 生效。台账不修改、不替代、不重述源文档；源文档内容以逐字冻结副本为准。本实例停在 **G1（输入冻结）**，G2 及之后阶段需用户另行授权。

## 1. 冻结校验

| 项目 | 值 |
|---|---|
| 源文档（相对路径） | `docs/agents/reports/ci-cd-governance-assessment-20261203.md` |
| 冻结副本（相对路径） | `docs/agents/quality/ci-cd-governance-assessment-20261203-frozen.md` |
| 源 SHA-256 | `da7c0d5791ab1fabe1455edea48ddd205e544d810a03e63d3c2c23c95ec595e4` |
| 副本 SHA-256 | `da7c0d5791ab1fabe1455edea48ddd205e544d810a03e63d3c2c23c95ec595e4` |
| 字节数 | 28,413 |
| 行数 | 287 |
| `cmp` 结果 | 逐字节一致，退出码 0 |
| 副本状态 | 只读输入；任何阶段不得编辑 |

复验命令（在仓库根目录执行）：

```bash
sha256sum docs/agents/reports/ci-cd-governance-assessment-20261203.md docs/agents/quality/ci-cd-governance-assessment-20261203-frozen.md
cmp docs/agents/reports/ci-cd-governance-assessment-20261203.md docs/agents/quality/ci-cd-governance-assessment-20261203-frozen.md
```

## 2. 静态一致性预检（已完成）

| 检查项 | 结果 | 判据 |
|---|---|---|
| 代码围栏配对 | 通过 | 三反引号围栏出现 2 次，为偶数 |
| 章节标题数 | 27 | 以 `#` 起始的行机械计数 |
| `H-01`～`H-04` 连续且无重号 | 通过 | 抽取到 4 个唯一 ID |
| `B-01`～`B-12` 连续且无重号 | 通过 | 抽取到 12 个唯一 ID |
| `A-01`～`A-10` 连续且无重号 | 通过 | 抽取到 10 个唯一 ID |
| 仓库外绝对路径 | 0 处 | 路径门 `check_paths.py` 覆盖 |

结论：源文档自身结构完整，已完成 G1 冻结，可进入 G2 但**未获授权，不推进**。

## 3. 条款清单（机械抽取，禁止人工补写）

| 条款族 | 数量 | ID / 定位 | 主要落点章节 |
|---|---:|---|---|
| 高风险问题（H-01～H-04） | 4 | `H-01`～`H-04` | `§6.3` |
| 待优化项（B-01～B-12） | 12 | `B-01`～`B-12` | `§6.2` |
| 保留项（A-01～A-10） | 10 | `A-01`～`A-10` | `§6.1` |

## 4. 五联映射（条款 → spec → ticket → 测试 → 证据）

`spec` 列使用 `/to-spec` 模板的固定章节名；`ticket` 列使用 `Tnn` 占位，G3 发布工单后必须替换为真实编号。验证方式列指向本仓库既有门禁或评估报告自带命令。

| 条款族 | spec 章节 | 计划 ticket（G3 回填真实 ID） | 验证方式 | Gate |
|---|---|---|---|---|
| 高风险问题（4） | Implementation Decisions | T01 | `pytest` + `commit_gate.py` + `architecture_consistency_gate.py` 实跑 | G2/G8 |
| 待优化项（12） | Implementation Decisions | T02–T04 | 门禁命令退出码 + 文档口径比对 | G2/G8 |
| 保留项（10） | Further Notes | T05 | 既有门禁全绿证据（`§9` 命令备查） | G8 |

对账等式：`3 个条款族 = spec 覆盖 3 = ticket 覆盖 3（T01–T05 分组）= 验证方式 3 = Gate 归属 3`。等式不成立即 H-09 BLOCK。

## 5. 执行状态

| 阶段 | 状态 | 说明 |
|---|---|---|
| G0 前置配置 | 已完成 | 流水线与门禁配置读取，工作区基线已登记 |
| G1 输入冻结 | 已完成 | 逐字副本 + 哈希 + `cmp` + 静态预检全部通过 |
| G2 规格合成 | 待执行 | 需用户确认测试接缝与 spec 粒度 |
| G3 工单图 | 待执行 | 需用户批准粒度与阻塞边 |
| G4 集成分支 | 待执行 | 受三层分支隔离策略约束 |
| G5 逐票实现 | 待执行 | 未获授权 |
| G6 集成合并 | 待执行 | 未获授权 |
| G7 双轴评审 | 待执行 | 未获授权 |
| G8 验证闭环 | 待执行 | 未获授权 |
| G9 收口对账 | 待执行 | 五联对账等式 + 冻结哈希复验 |

G2 之后的阶段会生成 spec、发布工单并改动实现，属于独立授权范围；在未获明确授权前不推进，也不把待执行阶段标记为已完成。

## 6. 阶段边界说明

- 本实例的源文档是**评估报告**，条款 ID 全部为问题/保留项编号，不含实现代码。
- G1 只保证「输入未被篡改」；它不足以证明任何问题已修复，修复证据由各条款对应的门禁与提交记录承担。
- 源文档若需变更，必须走独立 spec-change 流程并同步更新 `spec_pipeline_policy.json` 的 `expected_sha256` 与本台账第 1 节。
