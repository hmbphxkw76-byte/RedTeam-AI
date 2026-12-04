# spec-pipeline 通用过程证据契约

> **状态**：active（L1，现行）｜**主题**：G5–G9 过程证据的通用分类与落账要求
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/spec_pipeline_gate.py --root .`

## 1. 目的

`spec-implementation-pipeline.md` 不可变约束 4（形态 ≠ 效果）要求每个实例提供确定性证据，但证据的具体
形态此前只在 MVP 模板实例中成文（`mvp-template-coverage-ledger.md` 的证据七件套）。本契约把过程证据
抽象为**七类通用证据（E-1～E-7）**，使任意实例都能以同一口径落账；实例通过在
`spec_pipeline_policy.json` 中设置 `"evidence_contract": true` 启用机器校验（`EVID-CONTRACT` 检查），
未启用的实例不受影响。

## 2. 七类通用证据

| ID | 证据类 | 产生 Gate | 最低要求 | MVP 实例的落点（示例） |
|---|---|---|---|---|
| E-1 | 冻结证据 | G1 | `cmp` 与 SHA-256 双向验证的输出记录（源哈希 = 副本哈希） | verbatim 副本 + 哈希清单 |
| E-2 | 条款计数证据 | G1 | 机械抽取的条款 ID 清单及各类计数（以源文档为准） | 计数表（D20/F14/M19/BC14/B12） |
| E-3 | 实现证据 | G5 | 每个 ticket 的红→绿测试执行记录：命令、退出码、先红后绿顺序可复核 | 测试执行留痕 |
| E-4 | 评审证据 | G7 | 双轴两份报告原文（Standards 轴与 Spec 轴并列，不合并） | 两轴报告 |
| E-5 | 验证证据 | G8 | 源文档自带 A/B/C/D 阶段的真实命令执行记录（退出码 + 关键输出）与字段完整的 `validation_report` | 四阶段报告 |
| E-6 | 门禁证据 | G8 | 仓库门禁链（结构/路径/研究/对齐/分支）0 违规的运行结果 | 门禁报告 |
| E-7 | 对账证据 | G9 | 五联台账 + 对账等式复核 + 冻结副本哈希复核 | 五联映射表 |

通用要求：

1. 每类证据必须来自**真实执行**（命令、退出码留痕），纸面推演不构成证据（约束 4）；
2. 证据落点在实例台账中以 `E-n` 标注；启用 `evidence_contract` 的实例，台账全文必须出现
   E-1～E-7 全部七个 ID（`EVID-CONTRACT` 检查）；
3. 实例可以把一类证据映射到多个具体产物，但不得让一个具体产物冒充多类证据的语义；
4. 证据文件属派生证据（L3）或出库 `.reports/`，按 ADR-005 的入库边界处理；台账中的映射行
   是人工维护的 L1/L3 内容，不是证据本体。

## 3. 启用方式

实例登记时（`scripts/scaffold/new_spec_instance.py` 生成的草案含该字段，默认 `false`）：

```json
{
  "id": "<instance-id>",
  "evidence_contract": true,
  "...": "其余字段见 spec_pipeline_policy.json"
}
```

启用后 `spec_pipeline_gate.py` 对该实例追加 `EVID-CONTRACT` 检查；当前唯一实例
（`mvp-generation-prompt-template`）未启用，检查处于休眠状态，直至该实例按 spec-change 主动开启。

## 4. 与既有条款的关系

- 本契约是对不可变约束 4 与 H-07（缺少确定性证据）的**证据分类细化**，不新增 Gate、不改变 G0–G9；
- 台账列定义仍以 `spec-implementation-pipeline.md` §3 为准，E-n 是「证据产物」列的标注词表；
- 本契约由 `docs/agents/quality/spec-pipeline-coverage-ledger.md` 的校验方法覆盖引用关系，不重复校验数值。
