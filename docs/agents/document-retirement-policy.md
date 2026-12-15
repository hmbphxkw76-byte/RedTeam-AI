# 文档退役规则

> **状态**：active（L1，现行）｜**主题**：文档退役规则
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/document_retirement.py verify --root .`

## 1. 定位与权威来源

- 本文件解释退役体系的结构与流程；**全部量化阈值、类型判定矩阵与处置前置条件以
  `docs/agents/quality/document_retirement_policy.json` 为唯一权威来源**（机器可读策略优先，
  见 `docs/README.md` §2 裁决顺序）。本文档不复制数值，避免双源漂移。
- 定位：[documentation-ssot-standards.md](documentation-ssot-standards.md) §6.2 退役协议的
  **量化自动化层**——回答"何时退、退哪些、谁批准、留什么证"；同时填补 ADR-004 已知边界
  （登记表不校验内容过期，过期检测依赖季度审计）。
- 对齐基线：ADR-004（登记表门禁）、ADR-005（生成物入库边界）、ADR-006（审批工件两级保留）、
  ADR-008（归档先于删除）；政策与 ADR 冲突时以 ADR 为准。

## 2. 判定维度（信号）

| 维度 | 信号来源 | 机械可判定性 |
|---|---|---|
| ⏰ 最后更新时间 | `git log -1`（无 git 时回退 mtime） | 是 |
| 🔁 被取代状态 | registry `status` + `superseded_by` | 是 |
| 📅 废弃/下线时长 | 审计日志处置记录时间戳 / 策略 `decommission_registry`（人工登记） | 部分 |
| 🔗 引用频次 | 当前入链来源文件计数（正文路径引用，按类别分组；排除自引用） | 是 |
| 🧾 行号引用 | `file.md:144` 类引用计数（未清零的报告一律不可处置，ADR-005） | 是 |

机械不可判定的维度标记 `unknown(需人工裁定)` 并**一律不触发候选**——宁缺勿误；
人工信号经策略 JSON 的 `decommission_registry` 与处置计划的 `special_case_evidence` 进入。

## 3. 类型矩阵概览

数值与完整匹配规则见策略 JSON `types`；结构如下（顺序即优先级，首匹配生效）：

| 类型 | 覆盖 | 允许处置 | 禁止处置 |
|---|---|---|---|
| T0 常青根契约/导航/术语表 | AGENTS.md、README.md、GLOSSARY.md、docs/README.md、evidence/scenarios/README.md | —（仅随独立 ADR 整体重构） | 全部 |
| T0b 豁免组 | 根级 MVP 模板（L1 SSOT）、prompt-audit 冻结原文 | —（随源同批处置） | 独立处置 |
| T1 ADR | docs/adr/ | 废弃、归档 | 清理（永久） |
| T2 治理规范/标准/手册 | docs/agents/ | 废弃 → 归档 → 清理 | — |
| T3 提示词/技能模板 | docs/agents/prompts/、skills/templates/ | 归档 → 清理 | 废弃 |
| T4 覆盖台账/验证清单 | CONTRACT_NOTES.md 等 5 份 | 废弃 → 归档 | 清理（永久） |
| T5 生成的对齐/评审报告 | alignment/reports/、research/reports/ | 废弃 → 归档 → 清理（180 天宽限） | 基准版本清理 |
| T6 技术设计（design 域） | docs/design/ 正文 | 废弃 → 归档 → 清理（须 design_guard） | 绕过审批 |
| T7 研究发现/研究设计 | docs/research/*.md | 废弃（校验结论冻结） | 清理、归档（路径绑定） |
| T8/T9 审批工件、研究运行包 | approval/**、runs/** | 由 ADR-005/006/008 治理 | 本体系不受理 |
| T10 技能文档 | skills/ | 归档 → 清理 | 废弃 |
| TA 归档副本 | docs/archive/** | 清理（宽限期 + 锚点核验后） | 废弃、归档 |
| T11–T14 会议纪要/发布/需求/运维（预置） | 未来目录 | 按策略 JSON 处置链 | — |

## 4. 三级处置（§6.2 退役协议的实例化）

1. **标记废弃** = registry `status: historical` + `superseded_by` + 状态头改写 + §4 索引同步 +
   引用清扫。低风险可逆，批次确认即可。
2. **归档存储** = 移入 `docs/archive/<category>/<原相对路径>` + 原路径 redirect 存根
   （≤12 行，`REG-REDIRECT` 门禁校验）+ 登记簿 `docs/archive/archive-registry.md` 追加行 + registry
   拆分为 redirect/historical 双条目。前置：废弃宽限期届满（特殊批次须 `special_case_evidence`）。
3. **即时清理** = `git rm` 物理删除。前置（全部满足）：存根/归档宽限期届满、零引用复核、
   归档锚点存在（`docs-archive` 副本或 `git-tag`）、**逐项人工确认**、提交信息含核验命令与结果。
   恢复：git 历史（不做历史重写）+ 审计日志 `blob_sha_before`。

执行入口：`python scripts/quality/document_retirement.py apply --plan <确认计划> --apply`
（缺 `--apply` 为 dry-run 预览；计划须含 `plan_id` 与 `approval_evidence`）。脚本强制：
豁免组/外部治理域拒绝、design 域（T6）拒绝直执行并转 `design_guard` 人工流程、
无确认计划拒绝执行（退出码非 0）。

## 5. 自动触发与人工审核

- **月度只读扫描**：`.github/workflows/document-retirement-scan.yml`（每月 1 日 + 手动）运行
  `scan`（纯只读，报告出库 `.reports/` 不入库）并开/追加 `doc-retirement` 候选 issue。
  权限最小化：`contents: read` + 告警作业专属 `issues: write`；**零自动删除**。
- **人工审核链**：候选 issue → 用户裁定（即时清理逐项 / 归档与废弃批次）→ 计划 JSON
  （存 `.planning/documents/document-retirement/plans/`，审计引用）→ `apply --apply` → PR +
  commit gate → 审计闭环。
- **既有节奏集成**：扫描报告作为季度全量审计（ssot-standards §10）的机械输入；发布前存根
  清点复用其第 6.2 第 5 步；每两周 `docs/general/` 清理不受影响。

## 6. 审计追溯

- 日志：`docs/archive/retirement-audit.jsonl`，**追加式只增不改**（ADR-005 追加式分类 +
  ADR-006「行数与顺序不变」不变式），首次处置时创建。
- 记录 9 要素：`ts`、`operator`、`doc_path`、`disposition`、`rule_id`、`approval_evidence`、
  `commit_sha`（处置基线 HEAD）、`recovery`（git 历史 + 锚点）、`blob_sha_before`（处置前内容
  SHA-256），另附 `fingerprint`（`rule_id|doc_path|disposition` 的 SHA-256 前 12 位，供去重与
  回归识别）。
- `verify` 子命令校验：策略结构、日志逐行 JSON/必填字段/时间序/指纹、登记簿行指向。

## 7. 门禁接线

提交门禁 `LEGACY-DOC-RETIREMENT`（when：`docs/archive/**`、政策 JSON、执行脚本、本文档）
运行 `verify --quiet`，阻断：审计日志被改写/缺要素/时间倒序/指纹不符、归档登记簿指向缺失、
归档文件未登记。修正不通过改写历史日志完成——一律走新的处置计划与新的追加记录。
