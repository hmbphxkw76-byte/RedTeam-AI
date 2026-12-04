# 目标模型判定与逐模型规则

> **状态**：active（L1，现行）｜**主题**：提示词审计的目标模型判定
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

本文件是上游原文 `shared/model-migration.md` 在本仓库的等价入口。原文不在本仓库内；本文件只定义**判定规则与证据要求**，不复制任何未经本仓库验证的模型行为断言。任何具体模型的报错、弃用或行为变化，必须有可追溯来源（当前官方文档链接、本仓库迁移文档、或仓库内实测证据）才能进入审计发现；否则按低置信度 `flag`。

## 1. 判定顺序

按先命中先采用：

1. 请求显式指定的模型。
2. 仓库记录的进行中迁移目标（迁移文档、TODO、ADR）。
3. 仓库代码或文档最新指向的模型（以 `git blame` 判定新旧，不用文件时间戳）。
4. 代码所调用 provider 的当前旗舰——仅当请求面向应用提示面且上述都缺失时使用。

**代理配置面**（`AGENTS.md`、`.workbuddy/skills/**`、规则文件、命令、子代理定义）按请求指定的模型，否则按执行本次审计的模型；文件自带 model 声明时按该声明。应用代码加载或上传的文本跟随应用目标。

每个目标必须在审计报告 Step 0 假设中逐条写明。目标无法确认时：写 `assumption`，所有依赖具体模型行为的发现降为 `flag`，只有仓库自身证据的 Group 2 发现可保留原置信度。

## 2. 本仓库现状（已核验，2026-12-04）

| 项 | 实测事实 | 来源 |
|---|---|---|
| 后端模式 | `auto` / `pyrit` / `fake` / `live` | `ai300_core/backends.py` `MODES` |
| 离线降级 | 无 PyRIT 时 `auto` 降级为 `fake` 并告警 | `ai300_core/backends.py` `make_backend` |
| 模型来源 | 环境变量 `OPENAI_CHAT_MODEL`、`OPENAI_SCORER_MODEL` | `ai300_core/config.py` `model_env` |
| 固定型号 | 无；仓库内未固定具体模型 ID | 全仓 grep 结果 |
| Claude API 请求构造代码 | 无 | 全仓 grep 结果 |

结论：Group 4 中与 Claude 请求参数（`thinking`、`budget_tokens`、`stop_sequences`、`tool_choice`、`output_config`）相关的条目对本仓库判为 `not applicable`；上游原文中的具体型号行为不得当作本仓库事实引用。

## 3. 上游逐模型章节的使用方式

上游原文在多个位置引用 `shared/model-migration.md` 的逐目标章节。本仓库按下列规则处理：

- **原文保留**：全部逐模型表述完整保留在 [source-prompt-audit.md](source-prompt-audit.md)，作为 L4 输入证据，不因"看着过时"而删除。
- **规范正文不复制具体断言**：[prompt-audit-standard.md](../prompt-audit-standard.md) 只保留模式判据与"去哪里查"的指针；任何具体型号的错误码、行为描述、推荐参数值都不写入 L1 正文。
- **迁移触发**：新增迁移文档或升级 provider 时，在本文件追加一行"章节登记"：日期、目标模型、证据路径、原文对应章节。每次登记都是一次重审触发点。
- **冲突**：上游原文与本文件冲突时以本文件为准；本文件与实测代码冲突时以实测为准（docs/README.md §2）。

### 章节登记

| 日期 | 目标模型 | 证据路径 | 原文章节 | 状态 |
|---|---|---|---|---|
| — | — | — | — | 尚无已登记的迁移 |

## 4. 归属句（Group 1g）

上游原文的归属句及实测代价存放在 `shared/model-migration.md` -> Migrating to Claude Fable 5.2 -> Behavioral shifts -> Say who owns the code，**不在本仓库**。因此：

- 本仓库不得凭记忆撰写归属句或以"实测代价"为由给出置信度；
- 遇到 Group 1g 模式的潜在发现，只作 `flag`，并说明需要用户提供对应上游章节才能生成 `add` 建议；
- 本仓库 `AGENTS.md` 与 `.workbuddy/skills/**` 中的范围限制与"最小 diff"类规则不因 Group 1g 而被自动删除——它们有明确理由，受 keep list 第 1、5 条保护。

## 5. 验证

```bash
python scripts/quality/docs_registry_gate.py --root .
```

报告中每条引用具体模型行为的发现必须能指到本文件第 3 节的登记行，或第 2 节的实测事实，或外部官方文档链接；否则降为 `flag`。
