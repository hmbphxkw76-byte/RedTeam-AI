# 原生人工审批系统（design 文档专用）

完全基于项目现有技术栈实现，不依赖任何第三方审批服务或工作流组件。审批主体为**项目开发者本人**。

> **approve 前三问（I2-4 自检纪律，2026-12-04）**：① 变更是否仅限计划内路径？② 哈希是否匹配？
> ③ 是否规避了任何门禁？——任一存疑即停止审批并复核更新计划。

## 1. 目录结构

| 路径 | 内容 |
|---|---|
| `config.json` | 审批主体、超时、架构识别关键词、存储路径、强制校验开关 |
| `requests/<id>.json` | 审批请求全量上下文（操作详情、状态、时间、审批结论、哈希） |
| `receipts/<id>.json` | 批准凭证（指纹 + 文件哈希），被拒/超时请求无凭证 |
| `notifications/<id>.md` | 开发者通知载荷与审批命令 |
| `approval.jsonl` | 全链路追加式日志（JSON Lines，每行一个事件） |

所有文件均为本地文件，服务/进程重启后状态不丢失。

**审批人身份（I-01）**：`--approver` 填入的值是**声明**，不是认证。`approve` 时工具只读取入本机
`git config user.name` / `user.email` 与时间戳，作为 `attested_git_user` / `attested_git_email` /
`attested_at` 写入请求、凭证与 `APPROVE` 日志，供事后交叉核对；两者不等价。git 身份读取失败时
记 `ATTEST_UNAVAILABLE` 并继续，**不阻断审批、不新增门禁、不改变 approver 语义**。旧凭证不回填。

### 1.1 入库范围

审计链本体必须入库，可重放的副产物不入库：

| 类别 | 入库 | 依据 |
|---|---|---|
| `config.json`、`README.md` | 是 | 配置与说明，人工维护 |
| `requests/`、`receipts/`、`approval.jsonl` | 是 | 审计链本体，无法重建；`approval.jsonl` 只追加，禁止截断或删行 |
| `notifications/` | 否 | 通知载荷可由 `$G list` 与 `$G status` 重新获取，属副产物 |
| `archive/` | 否 | 超保留期请求的本机压缩包，仅作留档，不入库 |

### 1.2 保留与归档（ADR-006）

审批工件按「决策长期保留、原文限期保留」两级处理。依据：`enforce` 只比对
`receipts/<id>.json` 的 `after_hashes`，`approval.jsonl` 中的 `changes` 载荷与
`requests/` 原文都不参与校验，只用于追溯。

| 工件 | 保留期 | 处理 |
|---|---|---|
| `receipts/<id>.json` | 永久 | 体积小（KB 级），是唯一校验依据 |
| `approval.jsonl` 事件本体（时间、请求号、审批人、结论、理由） | 永久 | 只追加，不删行 |
| `approval.jsonl` 的 `changes` 全量载荷 | 压缩 | 超过 4 KiB 时替换为 `changes_digest`/`changes_count`/`changes_paths` |
| `requests/<id>.json` | 90 天 | 到期打包为 `archive/requests-<时间戳>.tar.gz` 后删除原文件 |

执行工具：`python scripts/quality/approval_retention.py`（默认 dry-run，`--apply` 落盘，`--days` 改保留期）。
压缩保留原行数与事件顺序，仅把内联载荷换成摘要，因此「只追加、不删行」仍然成立。

## 2. 核心命令

```bash
G="python .workbuddy/skills/research/scripts/approval/design_guard.py"

# 提交更新计划（架构变更立即挂起；增强类自动放行）
$G submit --plan <plan.json> --source manual

# 查看挂起请求 / 单个请求详情
$G list
$G status <请求ID>

# 开发者本人审批
$G approve <请求ID> --approver "开发者本人" --note "确认"
$G reject  <请求ID> --approver "开发者本人" --reason "不同意"

# 只有 approve 后才可执行写入
$G execute <请求ID>

# 超时扫描 / 提交前强制校验
$G sweep
$G enforce
```

`submit` 的 plan 格式：

```json
{
  "source": "manual",
  "reason": "更新 §5.10 的权限模型",
  "sync_alignment": true,
  "changes": [
    {"op": "append_block", "path": "docs/design/skill-layer.md",
     "section": "5.10", "content": "审批通过后的设计内容"}
  ]
}
```

支持操作：`append_block`（在指定章节末尾插入托管块）、`replace_file`、`delete_file`、`move_file`。所有路径必须在 `docs/design/` 下，且不得落在系统托管区（`docs/design/approval/`、`docs/design/alignment/reports/`）。

## 3. 状态机

```
submit → pending ──approve──→ approved ──execute/finalize──→ completed
            ├──────reject───→ rejected（无凭证，零写入）
            └──────超时─────→ expired （无凭证，零写入）
```

`enforce` 在 pre-commit 中调用：暂存区包含 design 文档变更时，必须存在状态为 `approved`/`completed` 且文件哈希匹配的有效凭证，否则拦截提交。因此拒绝、超时或无凭证的变更无法进入版本库。

## 4. 配置调整（`config.json`）

| 字段 | 默认值 | 说明 |
|---|---|---|
| `approver` | 项目开发者本人 | 审批主体 |
| `default_timeout_seconds` | 86400 | 超时秒数，超时后自动终止 |
| `architecture_signals` | 见文件 | 命中任一关键词即触发审批 |
| `always_architecture_ops` | delete/move/replace | 结构性操作无条件审批 |
| `scope.design_prefix` | `docs/design/` | 监听范围 |
| `scope.excluded_prefixes` | approval/、alignment/reports/ | 系统托管区，不参与审批 |
| `enforcement.require_receipt_for_design_changes` | true | 强制凭证校验总开关 |

## 5. 日志查询

日志为追加式 JSONL，可用任意文本工具查询：

```bash
LOG=docs/design/approval/approval.jsonl

# 查看某请求全链路
grep '"request_id": "<请求ID>"' "$LOG"

# 只看拒绝记录
grep '"event": "REJECT"' "$LOG"

# 只看被阻断的写入尝试
grep '"event": "EXECUTE_BLOCKED"' "$LOG"

# 按时间排序提取关键字段（需 jq）
jq -r '[.ts,.event,.request_id,.approver] | @tsv' "$LOG" | sort
```

事件类型：`TRIGGER`、`SUSPEND`、`NOTIFY`、`AUTO_APPROVE`、`APPROVE`、`APPROVE_REJECTED`、`REJECT`、`REJECT_REJECTED`、`RECEIPT_ISSUED`、`EXECUTE_START`、`EXECUTE_DONE`、`EXECUTE_BLOCKED`、`EXECUTE_ERROR`、`FINALIZE`、`TIMEOUT_EXPIRE`、`ENFORCE_PASS`、`ENFORCE_BLOCK`。

每条记录包含触发时间、事件、请求 ID、审批人、操作详情、原因/备注与异常信息。

## 6. 边界说明

闸门控制的是**项目内所有受控更新路径**（CI 流水线、同步执行器、审批执行器）与**提交入口**（pre-commit 的 `enforce`）：没有有效凭证的 design 变更无法被提交、无法合并、无法发布。开发者直接用编辑器修改工作区文件属于本地草稿行为，不受进程拦截，但在提交时会被强制校验拦下；如需关闭该保护只能显式修改 `config.json`，属配置变更而非流程绕过。

## 7. 自测

```bash
python .workbuddy/skills/research/scripts/approval/guard_selftest.py
```

在临时工作区覆盖触发挂起、拒绝零写入、批准后执行、超时终止、强制拦截、增强自动放行与日志完整性，不触碰真实 design 文档。
