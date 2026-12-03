# 研究运行包模板

复制本文件中的模板到 `docs/research/runs/<run-id>/`。列名与 JSON 键名是校验器契约，保持不变；内容可替换。

## 1. manifest.json

```json
{
  "run_id": "20261202-220000-example",
  "question": "研究问题原文",
  "created_at": "2026-12-02T22:00:00+08:00",
  "agent": "researcher-<name>",
  "source_root": "reference-corpus",
  "sources": [
    {
      "id": "S001",
      "path": "相对于 source_root 的路径",
      "sha256": "64 位十六进制",
      "scope": "FULL",
      "reason": "纳入理由：与问题直接相关"
    }
  ],
  "gates": {
    "G1": "PENDING",
    "G2": "PENDING",
    "G3": "PENDING",
    "G4": "PENDING",
    "G5": "PENDING"
  },
  "artifacts": {}
}
```

`scope` 取值固定为 `FULL` / `STRUCTURAL` / `METADATA`。`gates` 状态为 `PENDING` / `GREEN` / `RED`。

## 2. ledger.md

```markdown
# 主张台账

| id | type | source | locator | claim | excerpt | basis |
|---|---|---|---|---|---|---|
| C001 | F | S001 | skills/attack-rag/SKILL.md:8 | 必填元信息含 scoring_unit | `scoring_unit: AI向量机` | - |
| C002 | D | S001 | skills/attack-rag/SKILL.md:8 | 计分单元由交付视图声明 | - | 由 C001 推导：字段名为 scoring_unit |
| C003 | U | - | - | 具体阈值未在来源中出现 | - | 来源未给出，需补充原始讲义确认 |
```

列契约：
- `id`：`C` + 三位数字，全表唯一。
- `type`：`F` 原文事实 / `D` 推导结论 / `U` 不确定项。设计增量 `X` 不进本表。
- `source`：manifest 中的来源 ID；`U` 可写 `-`。
- `locator`：`路径:行` / `路径:起-止` / `路径#标题`；`U` 可写 `-`。
- `claim`：一句话断言，不使用“可能/大概”等模糊词。
- `excerpt`：`F` 必填逐字摘录；`D`/`U` 写 `-`。
- `basis`：`D` 必填所依赖的 F 行 ID 与推导说明；`U` 必填不确定原因与解除条件；`F` 写 `-`。

单元格内如需竖线，写成 `\|`。

## 3. coverage.md

```markdown
# 覆盖清单

## 单元层

| unit | source | disposition | claim_ids | note |
|---|---|---|---|---|
| skills/attack-rag/SKILL.md#frontmatter | S001 | covered | C001,C002 | - |
| skills/attack-rag/SKILL.md#质量门 | S001 | covered | C004 | - |
| tools/collect_evidence.py#emit | S002 | not-applicable | - | 与问题无关，仅登记 |

## 关键项层

| item | source | claim_ids | note |
|---|---|---|---|
| scoring_unit 取值集合 | S001 | C001 | - |
| 三件套固定节标题 | S002 | C004 | - |
```

`disposition` 取值固定为 `covered` / `not-applicable` / `unresolved`。`covered` 行必须填 `claim_ids`；`not-applicable` 与 `unresolved` 必须在 `note` 写理由。

## 4. findings.md

```markdown
# 研究发现

## 结论

交付视图在 frontmatter 声明计分单元 [C001]；该字段属于交付层而非运行时 Skill spec [C002]。

## 待确认

具体阈值未在来源中出现，需补充原始讲义确认 [C003]。
```

写作规则：每条断言独占一行并以 `[Cnnn]` 结尾；标记必须在 ledger.md 中存在；ledger.md 每行至少被引用一次。标题、空行与表格行不视为断言。

## 5. design-notes.md

```markdown
# 设计增量

| id | source_facts | claim | rationale | target |
|---|---|---|---|---|
| X001 | C001,C002 | 在 §6.16 增加交付视图小节 | 弥合运行时 spec 与 SKILL.md 的断层 | §6.16 |
```

每行 `source_facts` 至少引用一个 F 行 ID；`rationale` 说明为何是设计决策而非来源事实；`target` 为拟落地的架构章节。

## 6. qa-report.md

```markdown
# 质量验收报告

| gate | 判定 | 检查项 | 证据 |
|---|---|---|---|
| G1 | GREEN | 来源枚举完整 | manifest 10 行 = 磁盘 10 文件 |
| G2 | GREEN | 主张与处置齐全 | 台账 12 行；覆盖 8 单元全有处置 |
| G3 | GREEN | 逐字对齐与对账通过 | verify_research.py --phase 3 退出码 0 |
| G4 | GREEN | 硬失败项为零 | 见下表，0 项 |
| G5 | PENDING | 归档完整 | - |

## 冲突登记

| topic | claim_a | locator_a | claim_b | locator_b | resolution |
|---|---|---|---|---|---|
| - | - | - | - | - | - |

## 硬失败项

| # | 不合格项 | 返工阶段 | 状态 |
|---|---|---|---|
| - | - | - | - |
```

`判定` 取值固定为 `GREEN` / `RED` / `PENDING`。只有五个 Gate 全为 `GREEN`，研究输出才可进入架构设计。
