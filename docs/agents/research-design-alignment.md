# research → design 端到端对齐流程规范

## 1. 目的与适用范围

本规范定义 `/research` 技能产出的研究资料（[`docs/research/`](../research/)）到架构设计文档（[`docs/design/skill-layer.md`](../design/skill-layer.md)）的**标准化、可验证、可持续**同步流程。

目标：研究资料中的技术选型结论、需求边界、约束条件、核心技术方案、风险点、非功能指标等关键信息，必须逐项映射到 design 文档的对应章节；任何新增遗漏、章节丢失、内容退化都会在提交、合并与发布节点被自动阻断。

本规范与前序治理链路的关系：`/research` 五阶段 Gate（G1–G5）负责**研究保真性**；本流程负责**研究→设计的完整传递性**。两者是串联关系，研究治理门未通过时不得进入本流程。

## 2. 角色与职责

| 角色 | 职责 |
|---|---|
| 研究执行者 | 产出带 `[Cnnn]` 台账标记的研究文档；维护运行包与 manifest.outputs 登记 |
| 架构负责人 | 审核 `routing_rules.json` 的章节路由；确认设计章节是否充分表达研究结论；审批基线变更 |
| 工具（design_alignment.py） | 抽取条目、生成 registry、物化追溯矩阵、逐项校验、生成差异报告 |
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

- 前置：`research_gate.py` 终判 PASS；研究文档已在 manifest.outputs 登记或显式豁免。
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

研究资料变更后的分流、审批与 design 更新机制见 [`research-design-sync-workflow.md`](research-design-sync-workflow.md)：CI 只做分类与通知，所有更新均由开发者在本地经 `design_guard` 审批后执行。

## 6. 标准命令

```bash
# 一键同步 + 校验（研究变更后必跑）
sh scripts/alignment/run_design_alignment.sh
scripts\run_design_alignment.bat

# 仅校验（CI 与 pre-commit 使用，非破坏性）
python .workbuddy/skills/research/scripts/alignment/design_alignment.py verify --root .

# 严格校验（忽略基线，要求 100% 覆盖）
sh scripts/alignment/run_design_alignment.sh --strict

# 评审后重建基线
python .workbuddy/skills/research/scripts/alignment/design_alignment.py baseline --root .
```

## 7. 当前状态（2026-12-02）

当前状态：767 条研究主张全部物化到 design 第 20 章；193 条语义对齐（25.2%），574 条登记为存量对齐债（集中在 `§19.10/§18.5`、`§1.4/§18.2`、`§5.10/§6.10`、`§5.12/§6.12` 等章节）；基线有效期至 2027-03-01。首版中文切词噪声导致的误报已修正，详见 [校验规则说明 §7](../design/alignment/validation-rules.md)。存量债务的偿还清单见 [`alignment-debt.md`](../design/alignment/reports/alignment-debt.md)。
