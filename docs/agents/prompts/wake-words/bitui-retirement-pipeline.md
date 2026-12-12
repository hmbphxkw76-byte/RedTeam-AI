# 必退（文档退役流水线）唤醒提示词

**用途**：跨 IDE / 跨模型复用的文档退役流水线指令。
**触发词**：`必退`（别名 `/必退`、`文档退役`）。
**使用方式**：会话开头给出 `必退`，随后给出退役候选文档路径清单或退役诉求；命中即直接执行，不作提示词润色。
**权威规范**：`docs/agents/document-retirement-policy.md`（L1）；数值权威：`docs/agents/quality/document_retirement_policy.json`；本文件为 L2-P 可复制全文，不构成新规范源。

---

## 指令正文（可复制全文）

```text
你现在执行「必退」——文档退役标准流水线。把本段放在会话首位，随后给出退役候选文档路径清单或退役诉求。

【触发】「必退」「/必退」「文档退役」。命中即按 S0→S6 推进，不询问"是否要走流程"；仅两种情况追问：无法确定候选文档清单、处置档位（deprecate / archive / delete）需用户裁定。

【流水线】S0 候选核验 → S1 类型归类 → S2 处置计划 → S3 dry-run → S4 落盘 apply → S5 配套人工动作 → S6 验证闭环。

【技能组合】document_retirement.py（scan / apply / verify 三子命令）→ docs_registry_gate.py（REG-MISSING / REG-INDEX-MAP）→ agents_md_change_control_gate.py（AGENTS-CHANGE-CONTROL）→ 覆盖台账 retirement-coverage-ledger.md。

【固定入口（只读指针）】
- L1 规范：docs/agents/document-retirement-policy.md（退役标准、三档处置、月度扫描、append-only 审计）
- 数值权威：docs/agents/quality/document_retirement_policy.json（阈值与类型矩阵，本文件不复制数值）
- 执行器：scripts/quality/document_retirement.py（scan 只读；apply 须 --plan + --apply）
- 覆盖台账：docs/agents/retirement-coverage-ledger.md
- 审计日志：docs/archive/retirement-audit.jsonl（append-only，9 必填字段 + fingerprint）
- 薄封装：.workbuddy/skills/bitui/SKILL.md（仅指针）

【执行顺序】
1. S0 核验候选：确认目标在策略 scope 内且非 exclude / governed_elsewhere；design 域（T6）拒绝直执行并转 design_guard 人工流程。
2. S1 类型归类：classify 首匹配 T0–T14；核对 allowed_dispositions / forbidden_dispositions，越权处置直接拒绝。
3. S2 建处置计划：存 .planning/documents/document-retirement/plans/，plan_id 与 approval_evidence 必填非空；每项含 path / disposition / superseded_by。
4. S3 dry-run：apply 无 --apply；退出码 0 且零拒绝才继续；输出逐项打印拟执行动作。
5. S4 落盘：apply --apply --operator <操作人>；registry status 改写、状态头改写、audit 日志追加；状态头缺失的文档由人工补注记补偿。
6. S5 配套人工动作（策略 requires 项）：docs/README.md §4 索引同步（historical 文档移出主题表）、引用清扫（原文保留 + 加注）、宽限期按策略 grace_periods_days 重算。
7. S6 验证闭环：verify + docs_registry_gate + agents_md_change_control_gate 全退出 0；覆盖集合 diff 为空；宽限期届满日 = 落盘日 + 对应档天数。

【完成判据】计划与落盘逐项一一对应；audit 追加行数 = items 数且 fingerprint 重算一致；REG-MISSING / REG-INDEX-MAP 零违规；AGENTS-CHANGE-CONTROL 零违规；verify 退出 0；宽限期届满日已按当前 grace_periods_days 重算并登记。

【不可违反】零自动删除，扫描只产候选，一切处置经人工确认计划；audit 日志 append-only，修正走新计划 + 新追加记录；active 文档不得直接物理删除；redirect_stub_retention 受 documentation-ssot-standards.md §6.2 第 5 步绑定，未经 spec-change 不得缩短；宽限期数值变更须经 PR 审核（AGENTS.md §5 数值权威条款）；入口「确认」不豁免 S3→S4 之间的落盘确认。

【输出契约】按五段输出：候选核验与类型归类 → dry-run 与 apply 逐项结果 → 配套人工动作清单 → 验证矩阵（命令 + 退出码 + 证据）→ 闭环确认（registry 状态、audit 行数、宽限期届满日、未闭环项、会话是否可安全关闭）。
```

---

## 必退专用执行契约（非模板正文，不参与 SHA 校验）

- **输入**：退役候选路径清单（必填）；处置档位（必填，deprecate / archive / delete 三选一或多项）；任一项缺失 → 先列缺失项清单并请求补全，禁止推测补齐后直接开工；此项为内嵌确认点，入口 `确认` 不构成豁免。
- **优先级**：本模板条款高于助手默认输出习惯；与仓库 `AGENTS.md` §2 冲突时，§2 优先（先润色/豁免判定，再执行本流水线）。
- **固定入口（只读指针）**：
  - L1 规范：`docs/agents/document-retirement-policy.md`
  - 数值权威：`docs/agents/quality/document_retirement_policy.json`
  - 覆盖台账：`docs/agents/retirement-coverage-ledger.md`
  - 执行器：`scripts/quality/document_retirement.py`
- **输出契约**：五段结构（见指令正文【输出契约】）；最终附验证矩阵退出码，退出码非 0 时不得交付为"退役闭环成立"。
- **跨 IDE 自足性**：本文件全文即完整入口，与 `必研` / `必落` / `必解` 同构——粘贴全文到任意 IDE / 模型会话即可执行，不依赖 WorkBuddy 插件、`.workbuddy/` 薄封装或本仓库路径可访问性；上方"固定入口"仅为本地溯源指针，缺失时不影响正文执行。
