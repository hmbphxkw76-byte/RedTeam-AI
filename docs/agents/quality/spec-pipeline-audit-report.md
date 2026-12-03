# /spec-pipeline 技能标准对齐审计报告

审计时间：2026-12-03。审计对象：项目级技能 `.workbuddy/skills/spec-pipeline/SKILL.md` 及其实现工件、CI/CD 触发链与测试集。

## 1. 验证结论

**审计初判不完全对齐，现结论为通过。** 初判识别 15 项差异：严重（High）2 项、中等（Medium）5 项、轻微（Low）8 项，集中在技能文档写作规范、执行器异常分支与测试/CI 覆盖；核心流程编排、双轴评审、逐字冻结与五联对账机制本身符合 Matt 组合技能契约。

截至 2026-12-03 11:30，全部 15 项已修复并复核通过（见 §7～§9），未闭合项为 0。全部 22 条对照项现均符合 Matt 技能标准与仓库最佳实践；I-02 的 model-invoked 选择为已论证偏差，不构成缺陷。

## 2. 审计依据与方法

标准来源：

- Matt `writing-for-agents`：上下文指针、两载预算、信息层级、步骤完成判据、leading words、否定式表述、剪枝与单一事实来源；
- Matt `SKILL-MECHANICS`：model-invoked / user-invoked 选择、description 触发分支写法、router 技能边界；
- 组合技能原文：`to-spec`、`to-tickets`、`implement-spec`、`tdd`、`code-review`、`setup-matt-pocock-skills`；
- 仓库约定：`AGENTS.md`、`docs/agents/{issue-tracker,triage-labels,domain}.md`、三层分支隔离、commit gate 分层策略、结构门与路径门规则。

方法：静态逐行核查 → 契约计数比对 → 功能正例 → 边界与异常分支 → 8 组负向变异 → 单元测试 → 性能计时。所有结论均附文件与行号。

## 3. 标准条款逐项对照

| 编号 | 标准条款 | 实现证据 | 判定 |
|---|---|---|---|
| S-01 | frontmatter 合法；name 为 kebab-case | `SKILL.md:1-4`，name=`spec-pipeline` | 符合 |
| S-02 | model-invoked 需保留 model-facing description；仅在代理需自主触发时选用 | `SKILL.md:3` 无 `disable-model-invocation`；唤醒词要求自主触发 | 符合（有论证的偏差） |
| S-03 | 指针需前置引导词、每个分支一个触发器、同义合并 | `SKILL.md:3` 列 5 个同义触发器 | 偏差 A-09 |
| S-04 | 步骤需有完成判据，可检查且穷尽 | `SKILL.md:20-24` 步骤 1/3/4 判据隐含 | 偏差 A-11 |
| S-05 | 渐进披露：薄 SKILL.md + 指针 | `SKILL.md:10-16` 五个只读指针 | 符合（A-10 指针歧义） |
| S-06 | 共置：定义、规则、注意点同标题下 | `SKILL.md:26-32` 不可违反集中 | 符合 |
| S-07 | 否定式仅作硬护栏并配正向目标 | `SKILL.md:28-32` 均附正向替代 | 符合 |
| S-08 | 单一事实来源，不重复可查环境 | 流程/台账/报告分层；exit code 在 3 处重述且实现不符 | 偏差 A-03 |
| S-09 | 输出可预测；四段式交付 | `SKILL.md:34-36` 与 `spec-implementation-pipeline.md:128` 一致 | 符合 |
| S-10 | G0 `/setup-matt-pocock-skills` 前置配置 | `spec-implementation-pipeline.md:24,39` | 符合 |
| S-11 | G1 逐字冻结 + 哈希 + 机械抽取 | `spec-implementation-pipeline.md:25,41-48`；`spec_pipeline_gate.py:182-195` | 符合 |
| S-12 | G2 `/to-spec`：8 段模板、不访谈、接缝确认、`ready-for-agent` | `spec-implementation-pipeline.md:26,50-60` | 偏差 A-01、A-05 |
| S-13 | G3 `/to-tickets`：垂直切片、blocking edges、用户批准 | `spec-implementation-pipeline.md:27,62-66` | 符合（ticket 标签未明示） |
| S-14 | G4–G6 `/implement-spec` + 每票 `/tdd` + merger | `spec-implementation-pipeline.md:28-30,68-72` | 符合 |
| S-15 | G7 `/code-review` 双轴独立、finding 单点修复 | `spec-implementation-pipeline.md:31,74-78` | 符合 |
| S-16 | G8 真实执行 + ★ 硬门 + 确定性证据 | `spec-implementation-pipeline.md:32,80-87` | 符合 |
| S-17 | G9 对账 + worktree 清理 + 关闭工单 | `spec-implementation-pipeline.md:33,89-91` | 符合 |
| S-18 | 参数/引用契约 | `SKILL.md:20` 仅启发式定位，无显式参数 | 偏差 A-06 |
| S-19 | 错误处理：退出码、异常分支、超时 | `spec_pipeline_gate.py:39-46,180,286-287,345-356` | 偏差 A-02、A-03、A-04、A-07 |
| S-20 | 日志与报告可审计 | `spec_pipeline_gate.py:293-304,336-350` | 偏差 A-12 |
| S-21 | 性能指标可测 | 实测 1.53s / 15.95s，未定义 SLA | 信息项 I-01 |
| S-22 | 测试覆盖与 CI 集成 | `tests/gates/test_spec_pipeline_gate.py`（6 项）；workflow 无 unittest 步骤 | 偏差 A-08、A-13 |

## 4. 完整差异清单

### High

**A-01 技能禁止追问与 G2 强制接缝确认冲突**
- 位置：`.workbuddy/skills/spec-pipeline/SKILL.md:8`；`docs/agents/spec-implementation-pipeline.md:26,56`
- 证据：技能写"唯一允许追问的情况是：无法确定本次的源文档"；流程写"就 seam 与用户确认一次（本流程唯一强制人工确认点）"。
- 影响：唤醒技能被严格遵循时，G2 的强制确认点可能被跳过，违反 `/to-spec` 步骤 2；测试接缝失配会传导到 G5 全部测试。
- 修正：把第 8 行改为"仅在源文档不明确或 G2 接缝需要确认时追问；其余情况直接执行"。

**A-02 报告路径覆盖参数在仓库外触发未处理异常**
- 位置：`scripts/quality/spec_pipeline_gate.py:345-356`
- 证据：`--md <仓库外绝对路径>` 时 `md_path.relative_to(root)` 抛出 `ValueError`，退出码 1 并打印 traceback；实测复现。
- 影响：文档化的 CLI 选项在合法输入下崩溃，不符合错误处理最佳实践；CI 中若配置外部 artifact 路径会失败且无结构化报告。
- 修正：报告路径解析后校验在 root 内，越界时返回退出码 2 与明确错误；或打印 `md_path` 原值而非 `relative_to`。

### Medium

**A-03 配置错误退出码与文档不符**
- 位置：`spec_pipeline_gate.py:13,43-46`；`spec-implementation-pipeline.md:149`；台账 `:125`
- 证据：文档称"配置错误退出码 2"，但 `raise SystemExit("字符串")` 实际退出码为 1；实测空 `instances` 与畸形 JSON 均返回 1。仅"根目录不存在"与"实例不存在"正确返回 2。
- 影响：CI 无法区分"对齐失败"与"配置损坏"，误分类阻断原因。
- 修正：统一使用 `return 2` 或 `raise SystemExit(2)` 并单独打印消息。

**A-04 配置缺键产生未处理 KeyError**
- 位置：`spec_pipeline_gate.py:180`（`cfg["expected_sha256"]`），同类 `:171-179`
- 证据：删除 `expected_sha256` 后实测 `KeyError: 'expected_sha256'` traceback，未生成报告。
- 影响：配置漂移时失去可审计输出。
- 修正：启动时用 schema 校验必填键，缺失即返回 2 并列出缺失项。

**A-05 spec 段数与实际模板不符**
- 位置：`spec-implementation-pipeline.md:26,57`
- 证据：流程写"8 段式 spec"，但 `/to-spec` 的 `<spec-template>` 实际只有 7 个 `##` 段（Problem Statement、Solution、User Stories、Implementation Decisions、Testing Decisions、Out of Scope、Further Notes）；流程自身也只列出 7 个名字。
- 影响：执行者可能补造第 8 段，偏离 Matt 模板。
- 修正：改为"7 段式 spec"并保留 7 个名字。

**A-06 缺少显式参数契约**
- 位置：`SKILL.md:20`
- 证据：仅写"优先用户指定路径；其次当前预览/最近编辑文档"，无 `$ARGUMENTS`、无"路径/实例/严格模式"参数说明，也未说明多文档时的选择顺序。
- 影响：不同会话对同一唤醒词可能选择不同源文档，违反可预测性要求。
- 修正：增加参数节，声明源文档路径为唯一位置参数、可选实例 id、以及歧义时的追问规则。

**A-08 负向与 CLI 边界测试未持久化，CI 不跑单元测试**
- 位置：`tests/gates/test_spec_pipeline_gate.py`（仅 6 个纯函数测试）；`.github/workflows/spec-pipeline-gate.yml:54-57`
- 证据：8 组变异测试与 CLI 边界测试为一次性脚本，未入库；workflow 只有对齐门，无 `unittest`。
- 影响：A-02/A-03/A-04 这类回归无法被 CI 拦截。
- 修正：把变异、CLI 错误路径固化为 `tests/` 用例，并在 workflow 加 `python -m unittest discover -s tests`。

### Low

- **A-07** `run_repo_gates` 的 `subprocess.run` 无 `timeout`（`spec_pipeline_gate.py:286-287`），子门挂起会拖死 CI；建议 120s 超时。
- **A-09** 五个触发器同属一个分支（`SKILL.md:3`），违反"一分支一触发器、同义合并"；建议保留「规范落地」+ `/spec-pipeline`，其余移入正文。
- **A-10** 指针 `docs/agents/quality/*.md` 为通配符（`SKILL.md:14`），会匹配审计/提交门禁文档；建议写明确台账文件名。
- **A-11** 步骤 1/3/4 缺显式完成判据（`SKILL.md:20,22-23`）；建议每步补"完成条件：…"。
- **A-12** 无审计日志追加与分级日志（`spec_pipeline_gate.py:336-350`）；仅有时间戳报告，弱于研究门 `audit.jsonl` 实践。
- **A-13** workflow 无 `timeout-minutes`（`.github/workflows/spec-pipeline-gate.yml:42-57`）；建议 15 分钟。
- **A-14** 策略 `change_note`（`spec_pipeline_policy.json:161`）称"哈希随本次授权变更更新"，但期望哈希与原值相同，元数据不可核验；建议改为可追溯的 spec-change 记录 ID。
- **A-17** `LEDGER-COVERAGE` 只匹配字面 `| 未覆盖 |`（`spec_pipeline_gate.py:231`），状态写成 `未覆盖(3)` 等变体会漏检；建议按状态列枚举校验。

### 信息项（非缺陷）

- **I-01 性能**：21 项检查 1.53s；23 项（含路径门+结构门）15.95s。本地 pre-commit 走 21 项路径，CI 走 23 项；未定义 SLA，当前水平可接受。
- **I-02 调用方式**：无 `disable-model-invocation` 是有意选择。SKILL-MECHANICS 允许在"代理必须自主触发或需被其他技能触发"时采用 model-invoked；唤醒词场景满足该条件。相对上游组合技能默认的 user-invoked，此为已论证偏差。

## 5. 功能与边界验证记录

| 场景 | 输入/操作 | 结果 |
|---|---|---|
| 正常态（默认） | `--root .` | PASS，21 项，阻断 0，1.53s |
| 正常态（完整） | `--root . --with-repo-gates` | PASS，23 项，阻断 0，15.95s |
| 多实例 | 配置复制为 2 个实例 | PASS，42 项，阻断 0 |
| 不存在根目录 | `--root <不存在>` | 退出码 2，明确错误 |
| 不存在实例 | `--instance nope` | 退出码 2，明确错误 |
| 空实例列表 | `instances: []` | 退出码 1（应为 2，A-03） |
| 畸形配置 JSON | `{ broken json` | 退出码 1（应为 2，A-03） |
| 缺必填键 | 删除 `expected_sha256` | KeyError traceback（A-04） |
| 报告路径越界 | `--md <root 外路径>` | ValueError traceback（A-02） |
| 工件缺失 | 删冻结副本 | PASS/阻断判定正常，仅 `ARTIFACTS` 一项 BLOCK |
| 源文档漂移 | 追加换行 | `SRC-HASH` + `BYTE-EQUAL` BLOCK |
| 冻结副本漂移 | 改字/追加换行 | `FROZEN-HASH` + `BYTE-EQUAL` BLOCK |
| 条款族缺失 | 删台账第 3 节一行 | `LEDGER-FAMILY` BLOCK |
| 阶段状态回退 | G0 改为待执行 | `LEDGER-STAGE` BLOCK |
| 阶段定义缺失 | 删 G9 表格行 | `PIPELINE-STAGES` BLOCK |
| 硬规则缺失 | H-10 改名 | `PIPELINE-RULES` BLOCK |
| 占位 ticket 未回填 | `require_real_tickets: true` | `LEDGER-TICKET` BLOCK |
| 纯函数单测 | `python tests/gates/test_spec_pipeline_gate.py -v` | 6 项 OK |
| 负向变异 | 8 组临时副本变异 | 8/8 全部拦截 |
| 冻结完整性 | `sha256sum` + `cmp` | 两文件同为 `57a0c2af…d272f`，逐字节一致 |

## 6. 修复优先级建议

1. 立即修复 A-01、A-02（流程正确性与未处理异常）。
2. 同批修复 A-03、A-04、A-05、A-06（退出码语义、配置校验、模板段数、参数契约）。
3. 把 8 组变异与 CLI 边界测试持久化并接入 CI（A-08），随后处理 A-07、A-13。
4. 按写作规范收敛指针与步骤判据（A-09～A-11），补齐审计日志与元数据（A-12、A-14、A-17）。

复跑命令：

```bash
python scripts/quality/spec_pipeline_gate.py --root . --with-repo-gates
python -m unittest discover -s tests
sh scripts/quality/run_spec_pipeline_gate.sh
```

## 7. High 项修复复核记录（2026-12-03 11:22）

| 项 | 修复内容 | 复核证据 |
|---|---|---|
| A-01 | `.workbuddy/skills/spec-pipeline/SKILL.md:8` 改为"仅两种情况允许追问：无法确定本次的源文档；G2 需要用户确认测试接缝（来自 `/to-spec` 步骤 2 的强制确认点）"，消除与 `spec-implementation-pipeline.md:26,56` 的冲突 | 文本已核验；G2 强制确认点现被技能显式允许 |
| A-02 | `spec_pipeline_gate.py:345-357` 增加 `report_path()` 与写入前的越界校验；相对路径以仓库根为基准，越界返回退出码 2 且错误可定位 | `--md`/`--json` 传仓库外绝对路径均返回 2 并提示"路径必须位于仓库根目录内"；仓库内相对路径返回 0 |

回归验证结果：

- `python tests/gates/test_spec_pipeline_gate.py -v`：7 项 OK（新增 `CliBoundaryTest.test_report_path_outside_root_is_rejected`）。
- 对齐门：默认 21 项 PASS；`--with-repo-gates` 23 项 PASS，阻断 0。
- 8 组负向变异：8/8 拦截，规则命中不变。
- 结构门 2,458 路径 0 违规；路径门 0 违规。
- 源文档与冻结副本仍逐字节一致，SHA-256 同为 `57a0c2af92c48bcfc97f7a243272cd1e6dd1e0e4c6dea73dee7cba84eeed272f`。

A-03～A-17 共 13 项在 11:22 时状态不变；其中 A-03、A-04、A-05、A-06、A-08 已于 11:25 修复，见 §8。

## 8. Medium 项修复复核记录（2026-12-03 11:25）

| 项 | 修复内容 | 复核证据 |
|---|---|---|
| A-03 | `load_policy` 的配置读取失败与空实例改为打印错误后 `SystemExit(2)`；`main` 的未找到实例本已返回 2 | 空实例、畸形 JSON、不存在根目录、不存在实例均返回 2 |
| A-04 | 新增 `validate_instance()`，写入前校验 6 个必填键、3 个数组类型及 SHA-256 格式，错误返回 2 | 删除 `expected_sha256` 与非法哈希格式均返回 2 并打印字段名 |
| A-05 | `spec-implementation-pipeline.md:26,57` 的"8 段式 spec"改为"7 段式 spec"，与 `/to-spec` 模板一致 | 全文检索无"8 段"，第 26、57 行为"7 段" |
| A-06 | `SKILL.md` 新增"参数契约"表：源文档位置参数、`--instance`、完整门禁开关及默认/约束 | 参数表存在且列出三项参数 |
| A-08 | 新增 `tests/gates/test_spec_pipeline_gate_integration.py`（初版 9 项，现 11 项），workflow 增加 `python -m unittest discover -s tests -v`。当前 workflow 已改为仅 `workflow_dispatch` 手动触发，push/PR 侧由 commit-gate 的 `UNIT-TESTS` 与 `LEGACY-SPEC-PIPELINE` 承担 | 全量单测 40 项 OK；workflow 测试步骤与 commit-gate 规则均已核验 |

统一复核：对齐门默认 21 项 PASS、完整 23 项 PASS；结构门 2,458 路径 0 违规；路径门 0 违规；模板与冻结副本 SHA-256 仍为 `57a0c2af92c48bcfc97f7a243272cd1e6dd1e0e4c6dea73dee7cba84eeed272f`。

剩余 8 项 Low 在 11:25 时未处理：A-07、A-09、A-10、A-11、A-12、A-13、A-14、A-17；已于 11:30 全部修复，见 §9。

## 9. Low 项修复复核记录（2026-12-03 11:30）

| 项 | 修复内容 | 复核证据 |
|---|---|---|
| A-07 | `run_repo_gates` 的 `subprocess.run` 增加 `timeout=120` 并捕获 `TimeoutExpired`，超时转为 BLOCK 而非崩溃 | 源码核验；完整门 23 项 PASS |
| A-09 | `SKILL.md:3` description 收敛为单一触发器「规范落地」；`/spec-pipeline`、`/规范落地`、`按流程执行`、`spec-pipeline` 移入正文「别名」节，声明为同一入口的用户可达别名 | description 仅一个唤醒词；别名节存在 |
| A-10 | 台账指针由 `docs/agents/quality/*.md` 改为明确文件 `mvp-template-coverage-ledger.md`，其他实例以策略 `instances[].ledger` 为准 | 源码核验无通配符指针 |
| A-11 | SKILL.md 五个步骤各补一条「完成判据」 | 5 条完成判据存在 |
| A-12 | 每次运行追加 `docs/agents/reports/spec-pipeline-audit.jsonl`，记录时间、终判、检查数、阻断数、实例、报告路径 | 审计日志已生成 2 条记录，末条 verdict=PASS |
| A-13 | workflow 已设 `timeout-minutes: 10`（当前工作区状态已具备，本轮确认无需改动） | workflow 源码核验 |
| A-14 | 策略 `change_note` 改为引用会话整合提交 `c6102e6`（可用 `git log` 核验），删除"哈希随本次变更更新"的不实表述 | 策略源码核验 |
| A-17 | 新增 `ledger_coverage_violations()`，按表格单元格扫描所有含「未覆盖」的状态变体，不再只匹配字面 `\| 未覆盖 \|` | 单测覆盖 `未覆盖(3)`；集成测试新增 1 组变异 |

统一复核：全量单测 **40 项 OK**（13.8s）；对齐门默认 21 项 PASS、完整 23 项 PASS；结构门 2,460 路径 0 违规；路径门 0 违规；模板与冻结副本 SHA-256 仍为 `57a0c2af92c48bcfc97f7a243272cd1e6dd1e0e4c6dea73dee7cba84eeed272f`。

**最终结论：15 项差异全部闭合，审计通过。**
