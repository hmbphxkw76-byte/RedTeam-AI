# 架构文档校验标准

> **状态**：active（L1，现行）｜**主题**：架构文档校验标准
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

## 1. 判定语义与退出码

| 状态 | 含义 | 是否阻断 |
|---|---|---|
| `PASS` | 规则满足，证据齐备 | 否 |
| `FAIL` | 存在确定性偏差 | 是 |
| `DEFERRED` | 已登记但未落地/外部实现，附理由 | 否 |
| `WARN` | 存量债务或提示项，须在审计中说明 | 否 |
| `SKIP` | 经 `COMMIT_GATE_SKIP` 审计跳过 | 否 |

门禁退出码统一为：`0` 通过；`1` 存在阻断项；`2` 配置、参数或输入格式错误。配置错误不得被解释为通过。

## 2. 规则目录

### 2.1 提交门禁 L0–L5（既有规则，架构文档同样适用）

| 规则 | 类别 | 判定方法 | 证据 |
|---|---|---|---|
| `SCOPE-LIMITS` | 变更范围 | 文件数、行数、字节、二进制与分支路径作用域 | `commit-gate-report.json` |
| `TEXT-TRAILING` / `TEXT-CONFLICT` / `TEXT-EOF` | 格式 | 行尾空格、冲突标记、文件末尾换行 | 同上 |
| `MD-FENCE` | 格式 | Markdown 围栏计数成对 | 同上 |
| `JSON-PARSE` / `YAML-BASIC` / `SH-SYNTAX` / `PY-SYNTAX` | 语法 | 标准库解析 | 同上 |
| `PY-ANNOTATIONS` / `PY-TYPE-OPTIONAL` | 类型 | AST 注解覆盖率 ≥60%；mypy 可选 | 同上 |
| `UNIT-TESTS` | 测试 | `python -m pytest` | 单测输出 |
| `SEC-SECRETS` / `SEC-DANGEROUS` / `SEC-BINARY` | 安全 | 明文密钥、危险调用、二进制扩展名 | 同上 |
| `CM-HOOKS` / `CM-WORK-BRANCH` / `CM-FORMAT` | 提交规范 | hooksPath、`wip/*`、Conventional Commits | 同上 |

### 2.2 提交门禁 L6 治理门（按路径触发）

| 规则 | 触发路径 | 判定方法 | 失败含义 |
|---|---|---|---|
| `LEGACY-PATHS` | 全部 | 禁止外部绝对路径与跨项目引用 | 可复现性受损 |
| `LEGACY-PORTABILITY` | 全部 | 平台绑定配置检查 | 跨平台行为不一致 |
| `LEGACY-RESEARCH` | `docs/research/**` 等 | 运行包工件与来源哈希 | 研究证据不完整 |
| `LEGACY-STRUCTURE` | 全部 | 目录/命名/层级规范 | 结构漂移 |
| `LEGACY-DESIGN-ALIGN` | `docs/design/**` 等 | 研究—设计语义覆盖 | 设计未承接研究结论 |
| `LEGACY-DESIGN-GUARD` | `docs/design/**` | 有效审批凭证与文件哈希 | 未审批设计变更 |
| `LEGACY-SPEC-PIPELINE` | 规范源/冻结副本/台账 | 哈希、编号、指标、阶段 | 规范实例漂移 |
| `LEGACY-ARCH-CONSISTENCY` | 设计文档/治理契约/治理工作流 | 架构一致性门 | 设计—落地偏差 |
| `LEGACY-DOCS-REGISTRY` | `docs/**` 与根契约文档 | 文档登记表一致性（`docs_registry_gate.py`） | 存在未登记文档、双 SSOT 或非法状态 |

### 2.3 文档登记门（新增）

`docs_registry_gate.py` 校验 `docs/agents/quality/docs_registry.json` 与文件系统的一致性，规则见
`docs/agents/documentation-ssot-standards.md`：

| 规则 | 语义 |
|---|---|
| `REG-SCHEMA` | 登记表可解析，含 `version` / `documents` / `generated_globs` / `exempt_globs` |
| `REG-ENTRY` | 每条含 `path`/`role`/`authority`/`status`/`owner`，`status` 与 `authority` 取值合法，无重复登记 |
| `REG-MISSING` | 已登记路径必须存在 |
| `REG-UNREGISTERED` | `docs/**.md` 必须被登记、命中 `generated_globs` 或被豁免 |
| `REG-DUAL-SSOT` | 两个 `active` 文档不得声明同一 `source_of_truth_for` |
| `REG-REDIRECT` | `redirect` 存根保留 ≤12 行正文，且指向存在且存在的目标文档 |
| `REG-INDEX` | 恰好一个 `role=index` 文档，且为 `docs/README.md` |

退出码：`0` 通过、`1` 存在阻断项、`2` 登记表缺失或结构错误。

### 2.4 架构一致性门（新增）

契约规则 `AC-*`：

- `phase=landed`：工件必须存在，且 `markers` 中每个字符串必须在工件文本中命中；否则 `FAIL`。
- `phase=planned|external`：必须提供 `rationale`，检查结果为 `DEFERRED`，不计入阻断。
- 契约必须声明 `best_practice`；落地契约引用的实践 ID 必须已登记。

不变量规则 `INV-*`：

| 类型 | 语义 |
|---|---|
| `json_equals` | 点号路径取值与期望值严格相等 |
| `json_nonempty` | 字段非 `null`、非空串、非空数组/对象 |
| `file_pair_markers` | 成对标记存在且开始标记在结束标记之前 |
| `workflow_jobs` | `branch_policy.json` 的每项必需检查都能在 `.github/workflows/*.yml` 找到同名作业 |
| `workflow_contains` | 指定工作流包含全部必需声明（如 `schedule:`、路径过滤、`issues: write`） |
| `policy_has_item` | 指定数组中存在给定 `id` |
| `jsonl_schema` | 台账每行可解析且字段完整 |

实践规则：

- `BP-REF`：落地契约不得引用未登记实践。
- `BP-COVERAGE`：每项已登记实践至少被一个落地契约覆盖。

## 3. 报告与告警格式

机读报告：`docs/agents/reports/architecture-consistency-report.json`；文本报告：同目录 `.md`。字段包含 `generated_at`、`policy`、`verdict`、`counts`、`checks`，其中 `counts` 含 `total/pass/fail/deferred`。

告警台账：`docs/agents/reports/architecture-drift-alerts.jsonl`，每行字段为 `id`、`ts`、`severity`、`status`、`rule`、`detail`、`owner`、`sla_days`、`fingerprint`。按 `SHA256(rule|detail)[:12]` 去重；状态流转与关闭判据见 `docs/agents/architecture-document-governance.md` §6.3。

## 4. 最佳实践判据

| ID | 原则 | 机器可验证证据 | 人工复核项 |
|---|---|---|---|
| `BP-01` | 单一事实来源 | `INV-SSOT-001`、`AC-008` 冻结副本哈希 | 规范正文是否只在一处维护 |
| `BP-02` | 可重复审计 | `AC-007`、门禁退出码与报告 | 报告是否可独立重跑复现 |
| `BP-03` | 全链路可追溯 | `AC-003`、`AC-010` | 追溯矩阵是否覆盖新增条款 |
| `BP-04` | 变更审批与最小权限 | `AC-001`、`AC-002`、`AC-011` | 审批主体与 CODEOWNERS 是否一致 |
| `BP-05` | 门禁左移不可绕过 | `AC-004`、`AC-005`、`AC-009`、`INV-CI-001` | 远端保护是否与本地规则一致 |
| `BP-06` | 异常闭环 | `AC-006`、`INV-AUDIT-001` | 告警是否在 SLA 内关闭 |

## 5. 负向测试矩阵

| 变异 | 期望命中 | 期望退出码 | 覆盖用例 |
|---|---|---|---|
| 删除契约工件 | `AC-MISSING`（`FAIL`） | 1 | `test_missing_artifact_blocks` |
| 抹除契约标记 | 对应 `AC-*`（`FAIL`） | 1 | `test_missing_marker_blocks` |
| 修改 `design_doc` 指向别的文档 | `INV-SSOT-001`（`FAIL`） | 1 | `test_json_equals_invariant` |
| 删除工作流 `schedule:` | `INV-CI-002`（`FAIL`） | 1 | 契约标记检查 |
| 注销 `LEGACY-ARCH-CONSISTENCY` | `INV-CI-003`（`FAIL`） | 1 | `policy_has_item` 类型 |
| 清空告警台账 | `INV-AUDIT-001`（`FAIL`） | 1 | `jsonl_schema` 类型 |
| 移除某实践的全部落地契约 | `BP-COVERAGE`（`FAIL`） | 1 | `test_best_practice_coverage_gap` |
| 契约注册表缺字段 | 配置错误 | 2 | `test_load_policy_rejects_missing_key` |
| 同一偏差重复出现 | 不新增重复告警 | 0/1 | `test_alert_dedup_and_closure` |
| 已关闭告警再次出现 | 重新开告警 | 1 | `test_alert_dedup_and_closure` |

## 6. 执行命令

```bash
python scripts/quality/architecture_consistency_gate.py --root .
python scripts/quality/architecture_consistency_gate.py --root . --alerts docs/agents/reports/architecture-drift-alerts.jsonl
python -m unittest tests.test_architecture_consistency_gate -v
python scripts/quality/commit_gate.py run --range origin/main..HEAD
```

## 7. 规则变更要求

新增或修改契约、不变量、实践时，必须同步更新本标准的规则目录与负向测试矩阵，并新增对应单测；不得删除或弱化既有阻断规则。若确需降频或移除检查，须按 `docs/agents/quality/governance-nondegradation-flow.md` 证明承接关系。
