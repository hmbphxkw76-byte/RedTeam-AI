# 保真研究工作流（Fidelity Workflow）

本文件是 `research` 技能的强制过程规范。每次研究都按五个阶段推进，每阶段以一个 **Gate**（二元闸门）收口；任一 Gate 为 RED，研究不得进入下一阶段，更不得进入架构设计。

## 三个锚点词

- **Provenance（溯源）**：每一条输出都能指回一个具体来源片段：来源 ID + 定位符 + 逐字摘录。
- **Ledger（台账）**：承载溯源关系的唯一表格；研究成果里的每个主张标记都指向台账中的一行。
- **Gate（闸门）**：可机器判定的通过/不通过状态；用 `GREEN` / `RED` 表示，不用“基本完成”。

## 工件与目录约定

每次研究建立一个运行包，目录名 `docs/research/runs/<run-id>/`，`run-id` 格式为 `YYYYMMDD-HHMMSS-<slug>`。运行包内固定六个工件：

| 工件 | 作用 |
|---|---|
| `manifest.json` | 来源清单（ID、路径、sha256、阅读范围、理由）+ 各 Gate 状态 |
| `ledger.md` | 主张台账，F/D/U 三类主张逐条登记 |
| `coverage.md` | 覆盖清单，来源单元与关键项逐项核对 |
| `findings.md` | 研究输出，每段断言后带 `[Cnnn]` 标记 |
| `design-notes.md` | 设计增量（X 类），与研究发现物理分离 |
| `qa-report.md` | 五 Gate 结论、硬失败项、返工记录 |

追加式审计日志 `docs/research/audit.jsonl` 记录每次运行的 run-id、时间、产物哈希与最终判定。

## 五阶段总览

| 阶段 | 名称 | Gate | 通过条件一句话 |
|---|---|---|---|
| 1 | 研究前准备 | G1 | 来源枚举数量与磁盘一致，每个来源有范围与理由 |
| 2 | 资料研读与信息提取 | G2 | 每条主张有台账行，每个来源单元有处置 |
| 3 | 内容交叉校验 | G3 | 引文逐字对齐、覆盖清单对账、无孤儿主张 |
| 4 | 输出审核 | G4 | 硬失败项为零，QA 报告全绿 |
| 5 | 结果归档 | G5 | 六工件齐全、哈希登记、校验器可复跑 |

---

## 阶段 1：研究前准备

**输入**：用户问题与来源根目录。

**步骤**
1. 建立 run-id 与运行包目录，写入 `manifest.json` 的运行元数据。
2. 递归枚举来源根目录下全部文件，逐一登记 `id`、`path`、`sha256`、`scope`、`reason`。
   - `scope=FULL`：逐行精读并摘录。
   - `scope=STRUCTURAL`：只读结构、公共接口、常量、契约与断言。
   - `scope=METADATA`：只登记类型与用途。
3. 依据来源自身结构建立 `coverage.md` 骨架：每个文件至少一个单元；文档类按标题层级展开，代码类按公开接口/契约展开，转录类按页展开。
4. 将与问题无关但仍枚举到的来源标为 `scope=METADATA` 并写明理由，保持枚举总数与磁盘一致。

**完成判据**：`manifest.json` 的行数等于来源根目录文件数；每行都有 `scope` 与非空 `reason`；`coverage.md` 的每个单元都指向一个已登记来源。

**Gate G1**：`verify_research.py --phase 1` 通过。
**返工触发**：来源漏登、哈希缺失、单元无来源 → 回到步骤 2 重新枚举。

---

## 阶段 2：资料研读与信息提取

**输入**：已通过 G1 的运行包。

**步骤**
1. 按 `manifest.json` 的 `scope` 研读每个来源，按来源自身粒度推进，不按记忆推进。
2. 每得到一条主张，立即写一行台账，四种类型择一：
   - `F` 原文事实：必须有来源 ID、定位符、逐字摘录。
   - `D` 推导结论：必须给出推导依据（所依赖的 F 行 ID）与一句话推导过程。
   - `U` 不确定项：必须写明不确定原因与解除条件，不得进入结论。
   - `X` 设计增量：**不写入本研究台账**，只写入 `design-notes.md`，并注明所依据的 F 行。
3. 在同一来源单元内，把承载性信息逐项提取进覆盖清单：命名实体、数值参数、显式约束、明确结论。
4. 对每个覆盖单元给出处置：`covered` / `not-applicable`（附理由）/ `unresolved`。

**完成判据**：`coverage.md` 中每个单元都有处置；`covered` 单元至少关联一个台账行；台账中每条 F 行的摘录都能在定位符处找到。

**Gate G2**：`verify_research.py --phase 2` 通过。
**返工触发**：主张无台账行、摘录与定位不符、单元无处置 → 回到步骤 2 补读。

---

## 阶段 3：内容交叉校验

**输入**：已通过 G2 的台账与覆盖清单。

**步骤**
1. 运行 `verify_research.py --phase 3`，校验来源哈希、摘录逐字匹配、台账 ID 唯一、覆盖清单对账。
2. 同源内与跨源间比对同一主题的主张，分类为 `一致` / `冲突` / `重复`。冲突项在 `qa-report.md` 中登记双方定位符与取舍理由，不得静默择一。
3. 检查推导链：每条 D 行必须能沿依据 ID 回溯到 F 行；断链即降级为 U。
4. 完整性复查：把 `coverage.md` 与来源结构逐项对照；声称“全覆盖/全量”时，未决项必须为零。
5. 检查 X 类内容是否混入 `findings.md`；如有，移到 `design-notes.md`。

**完成判据**：校验器第三阶段的全部检查项通过；冲突表每条都有双定位符；覆盖清单中 `unresolved` 为零或全部转化为 U 并退出结论。

**Gate G3**：`verify_research.py --phase 3` 通过且冲突表完整。
**返工触发**：摘录不匹配、推导断链、覆盖未决项非零、X 混入发现 → 回到阶段 2 或 3 对应步骤。

---

## 阶段 4：输出审核

**输入**：已通过 G3 的运行包。

**步骤**
1. 由台账生成 `findings.md`：每条断言以 `[Cnnn]` 结尾，标记指向台账行。
2. 审核标记闭环：文中每个标记都能解析；台账每行至少被引用一次；不存在指向不存在行的标记。
3. 逐条做“去掉摘录还站得住吗”的检验：若去掉原文摘录后主张仍成立，说明该主张超出来源，降级或移入设计增量。
4. 应用硬失败规则（下表），把不合格项写进 `qa-report.md`。
5. 在 `qa-report.md` 记录五 Gate 状态、审计者（agent 名）与时间戳。

**硬失败规则（任一命中即 G4=RED）**

| # | 不合格项 | 返工阶段 |
|---|---|---|
| 1 | 断言无台账标记或标记无法解析 | 阶段 4 |
| 2 | F 行摘录与定位符不逐字匹配 | 阶段 2 |
| 3 | 来源单元无处置或覆盖清单未对账 | 阶段 2 |
| 4 | 关键项（参数/约束/结论）未关联台账行 | 阶段 2 |
| 5 | D 行无推导依据或依据断链 | 阶段 3 |
| 6 | X 类内容出现在 `findings.md` | 阶段 4 |
| 7 | manifest 哈希与磁盘不符 | 阶段 1 |
| 8 | U 类内容被写成结论 | 阶段 4 |
| 9 | 声称全覆盖但 `unresolved` 非零 | 阶段 3 |
| 10 | 冲突项缺任一定位符 | 阶段 3 |

**完成判据**：硬失败项为零；`qa-report.md` 五个 Gate 全为 `GREEN`。

**Gate G4**：`verify_research.py --phase 4` 通过。
**返工触发**：命中任一硬失败规则 → 按表指定阶段返工，重跑其后所有 Gate。

---

## 阶段 5：结果归档

**输入**：已通过 G4 的运行包。

**步骤**
1. 冻结六工件，计算除 `manifest.json` 外五个工件的 sha256，写入 `manifest.json` 的 `artifacts` 字段；`manifest.json` 自身哈希写入审计日志（自引用无法成立）。
2. 把 `findings.md` 复制到仓库既有笔记位置；审计运行包保留在 `docs/research/runs/<run-id>/`。
3. 在 `docs/research/audit.jsonl` 追加一行：run-id、时间、来源数、主张数、最终判定、产物哈希。
4. 记录复跑命令：`python .workbuddy/skills/research/scripts/research/verify_research.py --bundle docs/research/runs/<run-id>`。

**完成判据**：六工件齐全且均有哈希；审计日志追加成功；校验器对归档包复跑仍为 `GREEN`。

**Gate G5**：`verify_research.py --phase 5` 通过。
**返工触发**：工件缺失、哈希不符、复跑非绿 → 回到阶段 4。

---

## 原文对齐规则

1. **先有摘录，后有断言**：台账行先写 `excerpt`，再写 `claim`；无法摘录的内容不能成为 F 行。
2. **定位符格式**：`相对路径:行号` 或 `相对路径:起始-结束` 或 `相对路径#标题`；摘录必须是该范围内的连续文本（空白折叠后匹配）。
3. **来源类型标注**：每条输出必须标明 `[课程依据]` / `[讲义·外部补充]` / `[设计扩展]` 之一。转录 ASR 吞词造成的字面零命中判为“弱依据”，不得判为“无依据”后否定机制。
4. **设计增量隔离**：X 类内容只能出现在 `design-notes.md`，且每条必须引用至少一个 F 行 ID；研究发现文件不包含 X 类内容。
5. **禁止补白**：来源未提供的数值、阈值、版本号，按 U 类登记，不得填入具体值。

## 完整性校验机制

覆盖清单采用两层核对，逐项打勾而非凭印象：

- **单元层**：来源根目录下每个文件、每个文档章节、每个代码公开接口、每页转录各一行。
- **关键项层**：单元内的数值参数、显式约束、明确结论各一行，并关联台账行 ID。

对账等式：`单元总数 = covered + not-applicable + unresolved`，`关键项总数 = 已关联台账行数 + 未关联数`。校验器按等式核对，等式不成立即 RED。`not-applicable` 必须写理由，`unresolved` 必须写解除条件。

## 可追溯与审计

- 每次运行有唯一 run-id；来源与产物均记 sha256；审计日志追加不覆盖。
- 校验器支持对任意归档包复跑，输出人读报告与 `--json` 结果，退出码 `0=通过 / 1=不通过 / 2=用法错误`。
- 架构设计环节只接受带 `GREEN` 审计记录的研究输出；无审计记录的输出视为未通过研究。

## 与架构设计的交接

研究输出进入架构设计前，必须同时具备：G1–G5 全绿的 `qa-report.md`、可对账的 `coverage.md`、逐条可溯源的 `findings.md`、物理分离的 `design-notes.md`。架构设计文档引用研究发现时保留 `[Cnnn]` 标记，使设计条款可反向追溯到原始资料。

## 仓库本地路径约束（强制）

本项目为独立仓库。任何代码、配置、脚本、研究文档均不得引用仓库外路径：
- Windows 盘符绝对路径
- POSIX 本地用户目录绝对路径
- 跨项目代码托管目录或外部课程仓库标记
- 回溯越过仓库根的上级路径
- `manifest.source_root` 指向仓库外

具体禁用模式由 `.workbuddy/skills/research/scripts/quality/check_paths.py` 的规则定义给出；文档不复述字面样例，避免自身成为违规源。

执行 `.workbuddy/skills/research/scripts/quality/check_paths.py --root .`，退出码 `1` 即阻断。被研究对象的路径（如
`C:\Windows\System32`、`/etc/passwd`）作为文档内容允许；原始资料快照目录
`**/sources/**` 与 `**/derived/**` 只统计不阻断。

**攻击上下文豁免**：攻击载荷与目标系统路径不受本约束。豁免必须可审计：
- 文件级：头部 30 行内声明 `@path-guard-allow: attack-context`；
- 行级：该行含 `@attack-path`；
- 目录级：路径段命中 `attack_` / `attack-` / `payloads` / `exploits` / `c2` / `malware`。

豁免数量写入 `path-check.json` 的 `exemptions` 字段。`manifest.source_root`
**不可豁免**——它决定项目能否跨机复现，与内容是否为攻击代码无关。普通文件
中的外部路径仍一律拦截。

该检查已接入 GitHub Actions、pre-commit 与一键脚本，**先于**五阶段 Gate 执行。

## CI/CD 自动化治理

治理门由 `.workbuddy/skills/research/scripts/research/research_gate.py` 统一编排。日常直接运行自动化脚本即可，无需推送：

- Windows：`& .\.workbuddy\skills\research\scripts\research\run_research_gate.bat`
- Git Bash / POSIX：`sh .workbuddy/skills/research/scripts/research/run_research_gate.sh`

脚本自动定位仓库根目录、**一次性逐包执行 G1–G5 全部五道门**，随后运行附加检查，生成报告并打印结论，退出码即门禁结果。报告含“逐门结果”矩阵（每个运行包的 G1…G5 与总判定），无需分次调用 `verify_research.py --phase`。推送触发仅作为远端审计的补充：

| 触发点 | 配置 | 动作 |
|---|---|---|
| 推送 / PR 到 `docs/research/**` 或 research 技能目录 | `.github/workflows/research-gate.yml` | 运行治理门，上传报告，非零退出阻断 CI |
| 本地提交 | `.githooks/pre-commit`（`core.hooksPath=.githooks`） | 暂存区含研究输出时自动运行治理门，失败拦截提交 |
| 研究代理完成前 | `SKILL.md` 步骤 5 | 代理自跑治理门，未通过不得报告完成 |

编排器链路：发现运行包与输出 → 逐包跑 G1–G5 → 附加反编造与完整性检查 → 生成报告 → 非零退出阻断 → CI 注释定位。

附加机器检查（超出五阶段）：
- `FAB-NUM`：正文数值若未出现在所引来源片段中，判为疑似编造。
- `COV-SOURCE` / `COV-FULL` / `COV-ITEM`：来源必须在覆盖清单记账，FULL 来源必须有 `covered` 单元与关键项。
- `OUT-ORPHAN`：`docs/research/**` 下命名含 findings/research 的文档必须在 `manifest.outputs` 登记或在 `legacy_exemptions.json` 豁免，否则拦截。
- `DOC-REF`：`[Cnnn]` 必须解析到登记该文档的**那个运行包**台账；跨包 ID 视为误配。多包共用文档时须在多个 manifest 的 `outputs` 中登记。
- `NS-COLLISION`（WARN）：不同运行包的台账可能各自使用 `C001…`；引用归属由 `manifest.outputs` 决定，跨文档发布时用 `<doc_stem>::Cnnn` 命名空间隔离。

结果反馈：
- `docs/research/reports/gate-report.md`：人读报告，含终判、**结论**（准予/禁止进入架构设计）、**结论依据**（阻塞项与提示项数量、运行包与来源数、输出登记与未登记数、触发规则列表）、运行包、输出登记状态、逐条问题（规则/严重度/文件:行/说明/修正建议）与复跑命令。
- `docs/research/reports/gate-report.json`：机器可读结果，供 CI 与审计系统消费。
- GitHub Actions 环境下自动输出 `::error file=...,line=...::` 注释，直接标注到 PR 对应行。
- 退出码 `0=PASS / 1=BLOCKED / 2=用法错误`；CI 上传报告为 artifact，问题可追溯、可修正、可复跑。
- 空目录防护：未发现任何运行包或研究输出时触发 `GATE-EMPTY` 并 BLOCKED，不允许以“零检查项”得出 PASS。

历史输出通过 `docs/research/legacy_exemptions.json` 显式豁免，仅豁免“补建运行包”要求，不豁免内容忠实性；复用其结论进入架构设计时必须新开运行包重新核验。
