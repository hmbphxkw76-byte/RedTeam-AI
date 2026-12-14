# AR-02/AR-04 工作单批次覆盖对账台账（G9）

> **状态**：active（L2-P，流水线台账）｜**主题**：AR-02 转换网关 + AR-04 分层登记（必落 G4–G9，通道 D）
> **源锚点哈希（SHA-256 前 16 位）**：`skill-layer.md` eda23b7fac731bb5 ｜ `skills/README.md` ac719c83051172f2 ｜ `converter_gateway.py` 19e0b261f0b00b73
> **五联对账等式**：源条款 2 = spec 2 = ticket 2 = 测试覆盖 2 = 证据覆盖 2 ｜ `未覆盖` = 0 ｜ `NEW-DEVIATION`/`HASH-DRIFT`/`TGT-MISSING` = 0

| 条款 ID | 源文档定位 | spec 条目 | ticket | 实现/测试落点 | 证据产物 | Gate | 状态 |
|---|---|---|---|---|---|---|---|
| AR-02 | gaps AR-02 + skill-layer §7.4/§9.2 | US-1 / IMPL-1~3 | T1 | `arsenal/converter_gateway.py` + fake 后端接线 + report_gen 披露收窄 + 两 SKILL.md 更新 + `tests/gates/pyrit/test_converter_gateway.py` + `tests/test_converter_registration.py` | 提交 6cc4b45；3 次重跑 raw 逐字节一致、marker 命中保持、转换载荷 sha256 入证据 | L3 UNIT-TESTS + BOUNDARY-DIRECTIONS | 已覆盖-已验证 |
| AR-04 | gaps AR-04 + optimization-plan §2 | US-2 / IMPL-4~5 | T2 | `skills/README.md`（10 目录：2 executable + 8 capability-doc）+ `scripts/quality/skill_layer_gate.py` + `tests/gates/governance/test_skill_layer_gate.py` | 提交 b162d8d；机校验 PASS registered=10；磁盘↔登记双向零漏项 | skill-layer-gate + registry | 已覆盖-已验证 |

## 偏差与例外登记

- **DEV-S1（已闭环）**：rot13 期望值笔误（Pnael→Pnanel）在红阶段即修正，未进入提交。
- **DEV-S2（已闭环）**：初版 fake 后端对整条 prompt 与标记分别编码，base64 整串编码后标记子串失配 → marker 命中丢失、判定语义漂移；G8 复验发现后修正为"原文判定命中、转换仅作用于发送载荷并进入证据（sha256+声明）"，判定语义保持不变，3 次重跑一致。
- **DEV-S3（登记）**：P1-2-REG 解除范围限定为 fake 面确定性执行；PyRIT 面 §9.2 整条应用不变，live 面保持明文与 `converters declared but not applied` 披露，未扩大作用面。

## G7 双轴评审结论

- **Standards 轴**：converter 网关纯函数零 IO/零网络，未知转换器 fail-closed；测试落既有 `tests/gates/`+`tests/seams/`（新增 seam 数 0）；skills/README 登记 10 目录与磁盘双向一致。
- **Spec 轴**：逐条比对——rot13/base64 按声明顺序确定性、同输入 3 次重跑 verdict 一致、P1-2-REG 解除登记、分层覆盖 10/10、capability-doc 无可执行声明，全部命中；缺失 0、范围外行为 0。
- 修复轮次：1（DEV-S2 判定语义漂移）。

## G8 验证闭环

- 全量 pytest exit=0（进度 100% 全绿）；docs_registry/spec_pipeline/治理漂移门禁全绿；逐提交 commit-gate 0 拦截。
- 机校验：`python scripts/quality/skill_layer_gate.py --root .` → PASS registered=10；3 次重跑 raw 逐字节一致。
- 注：`templates/` 为模板目录，按 gate 设计排除，不参与技能分层登记。
