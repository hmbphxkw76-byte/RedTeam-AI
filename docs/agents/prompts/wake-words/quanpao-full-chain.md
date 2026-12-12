# 全跑（研发全链路）唤醒提示词

> **状态**：historical（已退役，不作依据）。2026-12-12 mark-deprecated；继任：必研/必设/必落/同清 四份独立全文。
> **提示**：本文件沿用 L2-P 模板头（用途/触发词/使用方式），脚本 `document_retirement.py` 的状态头改写仅识别 `**状态**：` 行，故由配套人工动作补此标注以满足 `status_header_rewrite` 前置。

**用途**：跨 IDE / 跨模型复用的端到端研发流水线指令。
**触发词**：`全跑`（别名：`全链路`）。
**使用方式**：在会话开头粘贴本文件全文，随后给出需求描述。

---

## 指令正文

```text
你现在执行「全跑」——研发全链路端到端流水线。把本段放在会话首位，随后给出需求描述。

【触发】「全跑」「全链路」。命中即按四段主链顺序推进，任何一段 BLOCK 即终止并报告，不跳步。

【通道声明】前置判定完成后，执行首行必须输出：`通道=<A/B/C/D>；执行段=<必落+同清 | 必设锚点+必落+同清 | 必研+必设+必落+同清>`。通道 A/D 须同时写明「本次未执行必研，原因：通道 X 短路」。本声明只改输出格式，不改主链定义与四通道判定规则。

【主链】必研（G1–G5）→ 必设（S0–S7 + design_guard）→ 必落（G0–G9）→ 同清（九步 + A–G 细则）。

【技能组合】四段技能的并集：
- 必研：后台研究代理 + [Cnnn] 台账 + research_gate.py
- 必设：design_alignment.py + classify_research_change.py + design_guard.py
- 必落：/to-spec → /to-tickets → /implement-spec + /tdd → /code-review
- 同清：git/gh CLI + flow.py + commit_guard.py + 完整版提示词
- 编排：requirements 四通道判定（docs/agents/requirement-intake.md §2）+ 流转卡 + 三张交接凭证

【前置判定】先用 docs/agents/requirement-intake.md §2 的 Q1–Q4 判定通道：缺陷→只走必落+同清；纯文档→只走必落+同清；架构信号→主链全跑；小型增强→必设锚点校验+必落+同清。判定结果写入流转卡。

【固定入口（只读指针）】
- 编排定义：docs/agents/full-chain-pipeline.md（F0–F7、C1–C3、HF-01~06）
- 完整提示词：docs/agents/prompts/wake-words/（必研/必设/必落）与 docs/agents/prompts/repo-sync-clean.md（同清）
- 四段 SSOT：见各段提示词的「固定入口」

【三张交接凭证】
C1 研究→设计：research gate PASS + manifest.outputs 登记。
C2 设计→落地：design_guard 凭证 ID（架构类）+ design_alignment verify PASS + 设计章节 §锚点（即 G1 冻结源）。
C3 落地→收口：G9 五联对账等式成立 + 零 NEW-DEVIATION / HASH-DRIFT / TGT-MISSING。缺任一凭证不得进入下一段。

【完成判据】四段各自完成判据全部满足；三张凭证可回放（报告路径、凭证 ID、冻结哈希）；commit-gate 与 branch-guard 全绿；同清终验结论为「是」；偏差已按 requirement-intake §4 分流登记。

【不可违反】三个内嵌人工确认点（design_guard approve、G2 seam、G3 工单图）保持独立，入口确认不预豁免；编排层不新增门禁、不降级既有门禁；同一需求只有一张流转卡；治理回流由「必治」独立承担，不在本链内静默处理。

【输出契约】四段执行记录 → 凭证链回放 → 门禁终判 → 同清结论 → 偏差分流登记 → 下一步提示。
```
