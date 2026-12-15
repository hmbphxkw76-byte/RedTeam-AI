# AI 红队攻击线优化、实施、验证闭环方案（留档）

> **状态**：active（L4，实施方案留档：2026-12-08 C3 确认后按 `docs/README.md` §8.2 迁入；实施进度以 AR/GE 各项验收为准，L4 不作规范依据）｜ **主题**：攻击线优化实施蓝图记录（含 Phase 6 修订附录 GE-07/GE-08） ｜ **登记**：docs_registry.json ｜ 验证：`.planning/verification-report.md`（工作底稿）
> **结构**：差距分析 → 优化项清单 → 更新后流程设计 → 分阶段实施路径 → 角色与资源 → 验证指标与测试方法 → 风险控制与合规边界 → 可持续迭代机制。
> **口径回灌（2026-12-09，v3 复查销号）**：§1 差距分析标注的「已解决」项系代码级实证后修订（AR-01/02/03/04/05/07）；原快照可通过 git history 追溯。AR-08 范围裁决（§7，2026-12-08 用户确认）为有效业务决策，**原样保留**，不因回灌改动。现行口径锚点：同目录 `post-optimization-review.md`。

## 1. 现状差距分析

> **销号状态（2026-12-09 v3 复查回灌）**：下列差距中，evade 面 converters（AR-02）、system prompt 映射（AR-03 映射层）、供应链 exam 场景（AR-07）、manifest 映射（AR-01）、跨 run 聚合（AR-05 实现层）、技能分层（AR-04）均已落地。**当前真实残留**为：credential/lateral/LLM10（AR-08 范围裁决，§7 原样保留）、多轮策略可用性（AR-06，flag）、verdict 与 PyRIT scorer 对齐（AR-09，flag）、AR-03 载荷层与 AR-05 报表消费层待核。完整销号表见同目录 `post-optimization-review.md` 与工作底稿 `.planning/phase-r-verification-20261209.md` §2。

- **覆盖缺口（历史基线，部分已解决）**：evade 面语义未执行（AR-02 ✅ 已解决：fake 面确定性转换网关）；system prompt 泄漏（AR-03 映射层 ✅）；credential/lateral/LLM10 未实现（AR-08 需范围裁决，§7）；供应链能力未接入 exam（AR-07 ✅）；多轮策略（AR-06 flag）。
- **度量缺口（历史基线，部分已解决）**：manifest 标准映射空置（AR-01 ✅）；跨 run 成功率聚合（AR-05 实现层 ✅，消费层待核）；verdict 与 PyRIT scorer 口径（AR-09 flag）。
- **治理缺口（历史基线，已解决）**：8/10 技能包无机器契约（AR-04 ✅ 分层登记）；模板四强制缺 standards/atlas 必填（AR-01 ✅ 受控 TPL-A1 已声明必填）。
- **效率缺口**（治理线，承接 OE）：3 个手动报告 workflow 重复维护；文档三处手工登记；F0/G1 手工步骤；G7 双轴两遍、G2/G3 两次往返、G8 全量重跑——固定开销 ≈75 min/需求（详见 `.planning/time-baseline.md`）。

## 2. 优化项清单

### AR-*（攻击线）

| # | 优先级 | 动作 | 落地通道 | 验收标准 |
|---|---|---|---|---|
| AR-01 | P0 | 两个已 manifest 技能填充 ATLAS 映射；架构模板 standards+atlas 列必填 | 必落（文档+模板变更） | manifest 映射可解析且编号与 ATLAS 一致；gate 绿 |
| AR-02 | P0 | apply_converters 确定性转换网关（rot13/base64 在 fake 面确定性复现，零 socket） | 必落 G0–G9 | 同输入重跑 3 次 verdict 一致；aia-04/05 规避语义可验证；P1-2-REG 解除登记 |
| AR-03 | P0 | system prompt 泄漏探测步骤 + 新载荷入冻结 registry | 必落 G0–G9 | exam dispatch 通过；payload sha256 入 manifest；demo 面验证 |
| AR-04 | P1 | 技能包分层登记 executable/capability-doc（skills/ 分层 README） | 必落（文档） | 10 包全部标注；capability-doc 无可执行声明 |
| AR-05 | P1 | 成功率聚合报表（attack-family × verdict 分布 + 趋势，复用 campaign/grade.py） | 必落 G0–G9 | 聚合数与 run 目录对账一致 |
| AR-06 | P1 | PyRIT 桥接面 crescendo/tap 可用性验证；不可用则 ladder 标注 unimplemented | 必落（测试工单） | 验证报告或标注落地 |
| AR-07 | P1 | supply-chain exam 场景（registry 追加机制） | 必落 G0–G9 | 场景 dispatch 通过并出 exam_summary |
| AR-08 | P2 | credential/lateral/LLM10 范围裁决：登记范围外或立项 | 用户裁决 | 裁决记录登记（宁缺勿误） |
| AR-09 | P1 | verdict 与 PyRIT scorer 双口径一致性检查 | 必落（测试工单） | 一致性检查绿或差异登记 |
| AR-10 | flag | campaign 执行面维持描述层，待 Q5 裁决 | 维持现状 | 不提前实装 |

### GE-*（治理线，承接 Phase 2 待删清单）

GE-01 三手动 workflow 合并（覆盖 diff=∅ 前置）；GE-02 登记单点化 + gate 扩展；GE-03 F0 一键采集；GE-04 G1 一键冻结；GE-05 L6 清单补齐；GE-06 叙述快照标注。定义见交付物 #1 §10 / #2 §4。

## 3. 更新后的流程设计（四能力域）

- **A1 更新**：技能准入链 = 架构模板（standards/atlas 必填）→ 冻结注册 → 分层标注 → skill_alignment_gate + ASSET-MANIFEST 双门（TPL-A1）。
- **A2 更新**：执行链新增 converters 网关缝（确定性、零网络、fail-closed）；evade 阶段从"声明"变"可验证执行"；多轮策略实装状态显式标注。
- **A3 更新**：度量链新增聚合层：run → verdict 五级 → attack-family 聚合 → 跨 run 趋势；undetermined 单列；双口径（本仓 verdict vs PyRIT score）。
- **A4 更新**：归证链不变（已最强）；新增 AR-05 报表以七件套为唯一数据源。
- **治理框架**：L0/L1/L2 结构与全部确认点保留；G2+G3 合并往返、G7 单遍化、G8 增量、GE-03/04 脚本化（详见交付物 #1 §4）。

## 4. 分阶段实施路径

- **阶段 1（快赢，1–2 迭代）**：GE-05、AR-01、AR-03、GE-03、GE-04——全部不动编排结构，收益立现（atlas 映射 + LLM07 覆盖 + 手工环节脚本化）。
- **阶段 2（结构性，2–3 迭代）**：GE-01（先 diff 后删 3 文件）、GE-02（gate 扩展）、AR-02（converters 网关）、AR-04（分层）。
- **阶段 3（能力增强，按需）**：AR-05/06/07/09；AR-08 裁决；AR-10 维持。
- 每阶段完成判据：对应 AR/GE 验收标准全过 + 全量门禁绿 + 覆盖集合 diff 登记。

## 5. 所需角色与资源

- AI 助手：实施与自验（含 spec-pipeline 执行）；用户：G2+G3 合并往返确认、design_guard 凭证（如触及 skill-layer 语义）、AR-08 裁决、授权目标签署（live 才需要）；CI/GitHub：现有资源零新增（AR-06 复用 pyrit>=1.2.1）。

## 6. 验证指标与测试方法（Phase 6 执行）

1. **治理三项**：通道 D 固定开销实测 ≤52.5 min（基线 75 min，降幅 ≥30%；静态预估 ≈43 min）；覆盖集合 diff = ∅（GE-05 为 +1 显式化）；P0 门禁依赖抽查 ≥5 条有对应控制点。
2. **攻击线指标**：AR-01 映射解析一致；AR-02 复现性（3 次重跑 verdict 一致）+ evade 语义执行；AR-03 dispatch 通过 + 哈希登记；AR-05 聚合对账一致；AR-06/09 验证报告。
3. **测试方法**：既有 pytest 分包（gates/seams/contracts/skill-alignment/scenarios/boundary/docs）+ 新用例仅落 G2 核准接缝；CI required 5 检查绿为合并前置；离线 demo 全绿为出证前置。
4. **回退规则**：任一验证不过回产生缺项阶段修复重验，禁止带病前进（HF 规则同源）。

## 7. 风险控制与合规边界

### AR-08 范围裁决（2026-12-08，用户确认批次）

| 攻击面 | 裁决 | 理由 | 复评触发 |
|---|---|---|---|
| Credential Access / Lateral Movement | **登记范围外** | 需真实凭据与跨主机权限，超出离线 demo 与已签署靶标边界 | 季度对标出现新一手案例且有签署授权靶标 |
| LLM10 Unbounded Consumption | **登记范围外** | 资源消耗测试需生产级配额与成本授权，当前无授权面 | 出现可复现离线度量口径并由用户立项 |

裁决依据：宁缺勿误——不声明未实现能力；如后续立项，走 B3 链（研究门 → design_guard → spec-pipeline），不得直接实装。

- **授权边界**：engagements UNSIGNED 零攻击零探测；研究/验证阶段仅离线 fake 后端 + *.yaml.example；live 仅限已签署授权目标且过 verify_live_mode 三重门。
- **数据边界**：靶机实测值脱敏 + @target-value-observed 放行审计；考试明文禁令（SHA256 封存不属密文）；SEC-SECRETS 全量；.local.* 不入库。
- **隔离红线**：BOUNDARY-DIRECTIONS R1–R6（arsenal/scenarios/engagements 方向与客户隔离）；EXAM-PATH-GUARD R1–R4 归集。
- **治理红线**：不删 LEGACY-* 规则与确认点；新增检验走覆盖集合不变式；确认前产物停留 .planning/。
- **技术风险**：AR-02 网关须保持 demo 确定性（禁引入随机性）；AR-06 桥接失败降级路径已由 backends.py fail-loud 语义兜底。

## 8. 可持续迭代机制

- **季度对标**：复跑 R2（ATLAS/OWASP/PyRIT 版本更新触发），输出差距增量并更新 AR 清单（并入必治季度观察项）。
- **覆盖矩阵巡检**：kill chain 覆盖矩阵随技能包变更刷新；新缺口按 requirement-intake §4 强制升级（同类 ≥2 次/迭代必发起治理变更）。
- **偏差并轨**：AR-DEVIATION 进入月度对齐偿付台账口径；攻击线流程演进走 B3 链（研究门→design_guard→spec-pipeline）。
- **版本锚定**：本方案与交付物 #1–#3 经 C3 确认后按通道晋升受控并登记 docs_registry；后续演进以 registry 记录版本链。

## 9. 执行标准 / 校验规则 / 责任边界（v3 验收三要素）

| 要素 | 内容 |
|---|---|
| 执行标准 | 实施项状态须与同目录 `post-optimization-review.md` 销号口径一致；AR-08 裁决（§7）为已确认决策、变更须重新裁决；任何新能力先过设计评估（exam live 扩展按 P0b） |
| 校验规则 | 覆盖集合不变式（diff 无删减）；耗时实测 ≥30%；AR-* 逐条验收标准；新增用例仅落 G2 已核准接缝；不降级复核通过 |
| 责任边界 | AI 助手实施与自验；用户 C2/C3 确认与 AR-08 裁决；design_guard 凭证在涉及架构语义时由用户提供；本报告为 L4 留档（不作规范依据），现行口径锚点为同目录 `post-optimization-review.md` |
