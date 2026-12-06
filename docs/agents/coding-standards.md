# 编码规范（Coding Standards）

> **状态**：active（L1，现行）｜**主题**：编码规范叙述权威
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`
> **来源**：2026-12-06 审查清单 P2 #10 处置（编码规范 SSOT 缺口）；数值权威与本文分工见 §1.1。
> **加载时机**：`AGENTS.md` §1.3 R4 能力域（编码规范）；G7 双轴评审 Standards 轴应载入本文。

## 1. 目的与权威划分

本文是仓库编码规范的**单一叙述入口**：新功能开发者与评审者从这里获得「代码该怎么写」的完整口径，不再依赖散落文件的临时拼接。

### 1.1 权威划分（叙述 vs 数值）

| 权威 | 载体 | 内容 |
|---|---|---|
| **叙述权威** | 本文件 | 规范内容、适用范围、禁止动作、口径解释 |
| **数值权威** | `docs/agents/quality/commit_gate_policy.json` | 行宽上限、注解覆盖率阈值、UNIT-TESTS 触发范围等机器判定值 |
| **数值权威** | `.editorconfig` | 字符集、行尾、缩进、文件末尾换行等编辑器强制格式 |
| **数值权威** | `docs/agents/quality/architecture_contracts.json` | 深层模块边界与结构契约的机器可读声明 |

冲突裁决：叙述与数值不一致时，**以数值文件为准**，并按偏差→治理回路（`requirement-intake.md` §4）登记；机器判定一律由 commit-gate L0–L6 执行，本文不替代门禁判定，仅解释口径。

## 2. Python 代码规范

| 维度 | 规范 | 数值权威落点 |
|---|---|---|
| 行宽 | 单行 ≤ 120 字符 | `commit_gate_policy.json` `max_line_length`（PY-STYLE） |
| 缩进 | 4 空格，禁 Tab | `.editorconfig` `indent_size = 4` |
| 类型注解 | 新增函数参数与返回值必须注解（`self`/`cls` 可省略）；注解覆盖率门槛由门禁执行 | `commit_gate_policy.json`（PY-ANNOTATIONS / PY-TYPE-OPTIONAL） |
| 语法 | `python -m py_compile` 可编译；禁止已知坏味道新增 | PY-SYNTAX |
| 依赖纪律 | **只依赖标准库**、**惰性导入**、**不感知 PyRIT**（核心模块契约，见 D-15） | `architecture_contracts.json` |
| 字符串 | 代码/配置/路径中的语法引号用 ASCII 直引号；自然语言内容按语言习惯 | 口径规范 |

依赖纪律说明：`arsenal/` 核心模块保持标准库-only 与惰性导入是架构硬约束（`docs/design/skill-layer.md` 承载），适配层（`arsenal/pyrit_backend.py` 等）按 `docs/design/` 设计文档的边界隔离第三方依赖。

## 3. 文档与格式规范

| 维度 | 规范 | 载体 |
|---|---|---|
| 字符集与行尾 | UTF-8 / LF / 文件末尾单一换行 / 去行尾空白 | `.editorconfig` |
| 缩进分文件类型 | md/yml/yaml/json/jsonl 与 sh 用 2 空格；Makefile 用 Tab | `.editorconfig` |
| Markdown 围栏 | 全仓 fenced code block 开闭平衡（MD-FENCE 门禁全仓执行） | `commit_gate_policy.json` |
| 文档治理 | 新文档入受控位置须同批完成 registry 登记；退役走三级处置 | `docs/agents/document-retirement-policy.md` |

## 4. 架构契约

模块边界、接口契约与结构白名单的机器可读声明见 `docs/agents/quality/architecture_contracts.json`；结构门禁（structure-gate）在 CI 强制执行。违反架构契约的代码不因本文未逐条复述而豁免——契约文件本身即为规范。

## 5. 与评审和门禁的关系

- commit-gate L1 层（PY-SYNTAX / PY-STYLE / PY-ANNOTATIONS / PY-TYPE-OPTIONAL）按数值权威自动执行；本文提供口径解释，不改变判定。
- G7 双轴评审的 Standards 轴应载入本文 + §1.1 数值权威文件；Fowler smell 基线由 code-review skill 自带。
- 阈值调整（如行宽、注解覆盖率）属机器策略变更：必须经 PR 审核（`branch-management.md` §9），并在 `commit_gate_policy.json` 的 `change_note` 登记依据。

## 6. 禁止动作

- 未经 PR 审核与 `change_note` 登记修改任何数值权威阈值。
- 以「临时绕过」为由跳过 commit-gate 或结构门禁的判定；`--no-verify` 与未授权 skip 一律禁止（见 `docs/agents/quality/commit-gate.md`）。
- 在 `arsenal/` 核心模块引入标准库之外的依赖或顶层第三方导入（惰性导入边界除外）。
- 绕过 `.editorconfig` 提交格式不一致的文件（TEXT-* 门禁拦截）。
