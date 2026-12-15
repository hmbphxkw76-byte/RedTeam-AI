# 测试规范（Testing Standards）

> **状态**：active（L1，现行）｜**主题**：测试分层、命名、覆盖判据与验证协议
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`
> **来源**：2026-12-06 审查清单 P2 #11 处置（测试规范 SSOT 缺口 + G8 默认验证协议）；数值权威分工见 §1.1。
> **加载时机**：`AGENTS.md` §1.3 R4 能力域（测试验证）；spec-pipeline G5/G8 执行前应载入本文。

## 1. 目的与权威划分

本文是仓库测试规范的**单一叙述入口**：回答「测试怎么分层、怎么命名、测到什么程度算完成、源文档没有自带验证程序时按什么协议验证」。

### 1.1 权威划分

| 权威 | 载体 | 内容 |
|---|---|---|
| **叙述权威** | 本文件 | 分层、命名、覆盖判据、默认验证协议、禁止动作 |
| **数值权威** | `docs/agents/quality/commit_gate_policy.json` | UNIT-TESTS 触发路径范围、skip 上限与过期机制 |

冲突裁决：以数值文件为准，偏差按 `requirement-intake.md` §4 登记；机器判定由 commit-gate 执行，本文不替代判定。

## 2. 分层与命名

### 2.1 目录分层（`tests/` 九包）

| 包 | 职责 | 典型对象 |
|---|---|---|
| `tests/gates/` | 门禁脚本自测（正负双向断言：规则命中与放行都要测） | `scripts/quality/*_gate.py` |
| `tests/seams/` | 接缝行为测试（只落在已确认 seam 上，见 §5） | spec-pipeline G2 确认的接缝 |
| `tests/contracts/` | 契约测试（manifest、lock、结构契约） | `skills/**/skill.manifest.yaml` 等 |
| `tests/docs/` | 文档一致性校验 | registry、索引、指针 |
| `tests/scenarios/`、`tests/payload-registry/`、`tests/release/`、`tests/scaffold/`、`tests/skill-alignment/` | 对应能力域单测 | 各域脚本与数据 |

### 2.2 命名约定

- 测试文件：`test_<对象>.py`（pytest 递归发现）；同包内以被测对象命名，不按时间或序号命名。
- 测试函数：`test_<行为>_<条件>_<预期>()` 三段式；fixture 放同包 `conftest.py`。
- 门禁自测必须含**负向用例**（规则应拦而拦住的输入）与**正向用例**（应放行的输入），双向断言缺一不可。

## 3. 覆盖判据

- **门禁脚本**：新增/修改 `scripts/quality/` 门禁逻辑时，同提交必须在 `tests/gates/` 补正负双向用例；无对应用例的门禁改动不得合并。
- **核心模块**：`arsenal/` 公共函数改动须有行为级断言；契约文件（manifest/lock/policy JSON）改动须有解析级断言。
- **基线**：当前 45 个测试文件（9 包 + 根目录 7 文件）为既有基线；删除或跳过既有用例须在 PR 描述说明理由并登记。
- **完成口径**：`python -m pytest -q` 全绿 + 新增逻辑有用例覆盖 + 门禁套件 0 拦截（见 §4）。

## 4. G8 默认验证协议（源文档未自带验证程序时）

spec-pipeline G8 要求「源文档自带的 A/B/C/D 验证阶段」；当源文档**未定义**验证程序时（常见于 L1 规范/示例类文档），按以下**默认四段式协议**执行——正式化 2026-12-06 试点卡 `20261206-protocol-examples-p2-14` 实证路径：

| 段 | 内容 | 产出 |
|---|---|---|
| ① 流程执行记录 | 各阶段实际执行的过程与产物指针 | 流转卡阶段状态表 |
| ② 仓库门禁链 | `docs_registry_gate` / `structure_gate`（CI 同口径 `--since`）/ `spec_pipeline_gate` / `architecture_consistency_gate` / `commit-gate L0–L6` 逐项退出码 | 门禁输出摘要 |
| ③ 覆盖对账 | 五联对账等式（条款=spec=ticket=落点=证据）成立；`未覆盖`=0 | 覆盖台账 |
| ④ 偏差说明 | 全部偏差逐条登记（不伪造凭证、不带病前进） | 偏差登记 |

判定：四段齐全且门禁链 0 BLOCK 即 G8 默认协议 PASS；源文档此后定义了自带验证程序时，以源文档程序为准（本文协议仅兜底）。

## 5. TDD 约束（spec-pipeline G5）

- 红→绿顺序：先写失败测试，再写最小实现；禁止先写全部测试再写全部实现。
- 测试只落在 G2 已确认的 seam 上；未确认接缝上的测试一律重做。
- 每个 ticket 独立 fresh context；合并集成分支前该票必须绿。

## 6. 禁止动作

- 跳过失败用例提交（`--deselect`/`-k` 绕过失败项）；`pytest` 全绿是合并前置条件。
- 在未经确认的 seam 上放置测试。
- 删除或注释既有断言来「修复」失败；真实缺陷走通道 A 修复。
- 修改 UNIT-TESTS 触发范围等数值权威而不走 PR 审核。
