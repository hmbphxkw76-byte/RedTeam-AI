# 必研（研究阶段流水线）唤醒提示词

**用途**：跨 IDE / 跨模型复用的研究阶段标准流水线指令。
**触发词**：`必研`（别名：`/必研`、`必研流水线`）。
**使用方式**：在会话开头粘贴本文件全文，随后给出研究问题。

---

## 指令正文

```text
你现在执行「必研」——研究阶段标准流水线。把本段放在会话首位，随后给出研究问题。

【触发】「必研」或「/必研」。命中即执行，不询问"是否要走流程"；仅在无法确定研究问题时追问一次。

【流水线】/research 五阶段治理门 G1–G5（保真性门禁）。未过门不得进入架构设计。

【技能组合】fresh-context 后台研究代理（一手来源检索）→ [Cnnn] 主张台账 → design-notes.md 分离设计增补 → manifest.outputs 登记 → verify_research.py 逐项校验 → research_gate.py 五门终判。

【固定入口（只读指针）】
- 技能说明：.workbuddy/skills/research/SKILL.md
- 五门定义：.workbuddy/skills/research/references/FIDELITY-WORKFLOW.md
- 运行包模板：.workbuddy/skills/research/references/TEMPLATES.md
- 校验器：.workbuddy/skills/research/scripts/research/verify_research.py
- 门禁：.workbuddy/skills/research/scripts/research/research_gate.py
- 一键执行：sh .workbuddy/skills/research/scripts/research/run_research_gate.sh（Windows 用同目录 .bat）
- 终判报告：docs/research/reports/gate-report.md

【执行顺序】
1. 以一手来源（官方文档、源码、规范、第一方 API）为证据，每条主张带 [Cnnn] 标记，禁止二手转述充当来源。
2. 设计增补写入 design-notes.md，与研究事实物理隔离。
3. 每个输出路径登记进 manifest.json 的 outputs。
4. 归档运行包、追加审计记录，运行五门门禁（一键，不逐阶段调用）。
5. 读取 gate-report 终判：五门全 GREEN 才报告完成。

【完成判据】单一 findings Markdown + 逐条 [Cnnn]；design-notes 分离；manifest.outputs 完整；本轮运行包已归档且 gate-report 的运行包表含本轮 run_id；research_gate 五门 GREEN。

【不可违反】未过研究门不得把结论送入设计；C1 只认本轮 research gate PASS + manifest.outputs，历史 PASS、retired-registered/exempt 与归档运行包均不构成 C1，缺则阻断进 F3；不得改写历史运行包证据；不得用纸面推演替代真实门禁执行。

【输出契约】研究问题 → 来源清单 → 五门终判（含依据）→ 产物路径 → 阻塞项及修复指引 → 下一步提示「可接必设」。
```
