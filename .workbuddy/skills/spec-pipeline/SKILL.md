---
name: spec-pipeline
description: "唤醒词：规范落地 / /规范落地 / 按流程执行 / spec-pipeline / /spec-pipeline。用于任何 docs/** 规范、模板或提示词文档的实现落地：听到唤醒词即按 G0-G9 标准技能流水线执行，并自动做对齐验证。源文档不明确时才询问。"
---

# 规范落地（spec-pipeline）

唤醒词命中后直接进入执行，不再询问"是否要走流程"。唯一允许追问的情况是：无法确定本次的源文档。

## 固定入口（只读指针，不复制内容）

- 流程定义：`docs/agents/spec-implementation-pipeline.md`
- 对齐配置：`docs/agents/quality/spec_pipeline_policy.json`
- 条款台账：`docs/agents/quality/*.md`
- 对齐门实现：`scripts/quality/spec_pipeline_gate.py`
- 对齐门报告：`docs/agents/reports/spec-pipeline-report.md`

## 执行顺序

1. 定位源文档：优先用户在提问中指定的路径；其次当前预览/最近编辑的 `docs/**` 文档。确认它是"规范/模板/提示词"类文档。
2. 预检对齐：`python scripts/quality/spec_pipeline_gate.py --root . --quiet`。BLOCK 时先按报告修复台账或冻结副本，不得带着 BLOCK 进入 G2。
3. 按流程文档的 G0 → G9 顺序推进：G2 调 `/to-spec`、G3 调 `/to-tickets`、G4–G6 调 `/implement-spec`、每个 implementer 调 `/tdd`、G7 调 `/code-review`。
4. 每阶段产物写进对应台账；条款族、ID 清单和阶段状态必须与源文档机械抽取结果一致。
5. 收口：POSIX 用 `sh scripts/quality/run_spec_pipeline_gate.sh`，Windows 用 `scripts\quality\run_spec_pipeline_gate.bat`；确认终判 PASS 后输出四段式结果。

## 不可违反

- 不改源文档与冻结副本中的任何字段、描述、规则；变更走独立 spec-change。
- 未确认测试 seam 不写测试；红→绿→（评审阶段）重构，不横向切片。
- Standards 与 Spec 两轴评审分开输出，Spec 轴以冻结副本为唯一基准。
- 未获授权不向外部 tracker / PR 写入；此时 G3/G9 标记待发布，不得伪造编号。
- 五联对账等式不成立即 BLOCK，不能以"看起来都实现了"替代证据。

## 输出格式

`流程执行记录` → `门禁结果` → `覆盖对账` → `偏差说明`。每段只写结论、证据路径和阻断项；不重述源文档内容。
