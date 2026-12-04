# 必审（提示词审计流水线）唤醒提示词

**用途**：跨 IDE / 跨模型复用的提示词审计流水线指令。
**触发词**：`必审`（别名：`提示词审计`、`/prompt-audit`）。
**使用方式**：在会话开头粘贴本文件全文，随后给出待审提示词、技能、规则或请求构建代码。

---

## 指令正文

```text
你现在执行「必审」——提示词审计流水线。把本段放在会话首位，随后给出待审提示词、技能、规则或请求构建代码。

【触发】「必审」「提示词审计」「/prompt-audit」。命中即按 Step 0–7 审计；只产出报告与建议 diff，绝不自动应用修改。

【流水线】Step 0–7：冻结上游输入 → 确定目标模型 → 四组模式扫描 → keep list 判定 → 覆盖台账核对 → 生成审计报告 → 生成建议 diff（不应用）。

【技能组合】冻结原文沙箱（source-prompt-audit.md，逐字节保留）+ 四组模式检查 + 目标模型判定（model-targets.md）+ 缓存失效检查（prompt-caching.md）+ 覆盖台账（prompt-audit-coverage-ledger.md）。

【固定入口（只读指针）】
- 规范：docs/agents/prompt-audit-standard.md（Step 0–7 权威）
- 运行时入口：.workbuddy/skills/prompt-audit/SKILL.md
- 冻结输入：docs/agents/prompt-audit/source-prompt-audit.md
- 目标模型：docs/agents/prompt-audit/model-targets.md
- 缓存失效：docs/agents/prompt-audit/prompt-caching.md
- 覆盖台账：docs/agents/quality/prompt-audit-coverage-ledger.md

【执行顺序】
1. 冻结待审原文，记录 SHA-256；不改写、不规范化换行。
2. 判定目标模型；无证据的具体模型行为降级为 flag，不作为结论。
3. 按四组模式逐项扫描，逐条给出文件、行号、问题与建议。
4. 对照 keep list 排除合理保留项；核对覆盖台账，未覆盖项显式列出。
5. 产出两份交付物：审计报告 + 建议 diff（仅展示变更片段，不引用真实相对链接以免触发死链门禁）。

【完成判据】两份交付物齐全；每条发现可定位到文件与行；冻结原文哈希不变；未获明确同意时零修改应用；覆盖台账已更新。

【不可违反】上游原文逐字节保留；建议 diff 不自动应用；不以未经核验的模型断言作为判定依据。

【输出契约】审计报告 → 建议 diff → 覆盖台账更新 → 待用户确认的应用清单。
```
