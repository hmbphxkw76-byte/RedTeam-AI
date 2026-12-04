---
name: quanpao
description: "唤醒词：全跑。用于研发全链路端到端流水线：命中即按必研→必设→必落→同清四段主链推进，内嵌四通道受理判定与三张交接凭证；任一 BLOCK 即终止。"
---

# 全跑（研发全链路）

## 别名

`全链路` 是同一入口的用户可达别名；不触发独立分支。

## 固定入口（只读指针，不复制全文）

- 可复制提示词全文：`docs/agents/prompts/wake-words/quanpao-full-chain.md`
- 编排定义：`docs/agents/full-chain-pipeline.md`（F0–F7、C1–C3、HF-01～HF-06）
- 四通道判定：`docs/agents/requirement-intake.md` §2
- 四段全文：`docs/agents/prompts/{wake-words/biyan-research-pipeline,wake-words/bishe-design-pipeline,wake-words/biluo-spec-pipeline,repo-sync-clean}.md`

## 参数契约

| 参数 | 形式 | 必填 | 默认 | 约束 |
|---|---|---|---|---|
| 需求描述 | 位置参数 | 是 | — | 缺失时追问一次 |

## 执行顺序

1. F1 先判定通道并建流转卡（本地 `.planning/flow-cards/`）；首行按全文【通道声明】输出通道与执行段，A/D 须注明「未执行必研，原因：通道 X 短路」。
2. 按判定结果走四段主链的相应子集；每段出口核对 C1/C2/C3 凭证。
3. F7 执行同清并把偏差按 `requirement-intake.md` §4 分流，治理变更转「必治」。

## 不可违反

- 编排层不新增门禁、不降级既有门禁；HF-01～HF-06 零触发。
- G2 seam、G3 工单图、design_guard approve 三个确认点独立保留。
- 同一需求只有一张流转卡；状态只追加不覆写。

## 输出格式

四段执行记录 → 凭证链回放 → 门禁终判 → 同清结论 → 偏差分流登记 → 下一步提示。
