# RedTeam-AI 治理框架 v3（蓝图留档）

> **状态**：active（L4，历史蓝图留档：2026-12-08 C3 确认后按 `docs/README.md` §8.2 迁入；规范内容已经 AGENTS.md v3.0（change-control 批次 B-2026-12-08）、GE-01 workflow 合并与 GE-05 L6 补齐落地）｜ **主题**：治理框架 v3 蓝图记录 ｜ **登记**：docs_registry.json ｜ 工作底稿已消费并受控化（2026-12-08 T7 批次：模板清单→`docs/agents/quality/inspection-templates.md`，自动化索引→`docs/agents/quality/automation_rules.json`）
> **不降级声明**：v3 相对 v2.1 门禁覆盖集合零删减；唯一覆盖集合变化为 GE-05 补齐显式化（EXAM-PATH-GUARD 入 L6 清单，属覆盖增强）；全部内嵌确认点保留。
> **三要素**：每节含执行标准、校验规则、责任边界。

## 1. L0 判定核心（每轮必经，精简不变）

- **执行标准**：交互协议 §2.1–2.4（指令润色/豁免/确认驱动/三载体持久化）语义逐字保持；七个唤醒词注册不变；产物分类三项测试（Destination/Lifecycle/Location）不变。
- **校验规则**：protocol_sync_check.py（三载体同步）+ agents_md_change_control_gate.py（变更门）+ docs_registry_gate.py（登记）。
- **责任边界**：AI 助手执行判定；用户独占 `确认`；变更三载体任一漂移即门禁失败。
- **GE-06**：时效性叙述（如 nondegradation §6 效率预期表）标注"历史快照"，机器可核状态以 policy JSON 与 CI 实况为准。

## 2. L1 路由索引

- **执行标准**：场景路由表 R1–R7 保持；**新增 R8**：攻击线检验节点（A1 技能准入 / A3 成功率度量 / A4 归证完整性）出证前加载对应模板（受控清单：`docs/agents/quality/inspection-templates.md`；自动化索引：`docs/agents/quality/automation_rules.json`）。能力域索引在 v2.1 §5 基础上新增三行（攻击技能准入/攻击效果度量/归证完整性），commit gate 行更新为"L6 含 EXAM-PATH-GUARD，16 条 legacy 检查"。
- **校验规则**：指针 ≤2 跳；未列入索引的 L1 文档以 docs/README.md §4 兜底（GE-02 后由 gate 机校验双向一致）。
- **责任边界**：索引不替代权威文档；capability-doc 分层技能（AR-04）不得在索引中声明可执行能力。

## 3. L2 指针区（结构不变）

`docs/agents/multi-agent-contract.md`（R5）、`interaction-protocol-examples.md`（R6）、`agents-md-change-control.md`（R7 必载）、`planning-artifacts-policy.md`（R3）。外置文档均为工程产物，同提交完成注册。

## 4. 核心流程（F0–F7 主链 + 四通道）

- **执行标准**：需求入口 Q1–Q4 四通道（requirement-intake §2）与 F0–F7 阶段定义（full-chain-pipeline §2）保持；三张交接凭证 C1/C2/C3 与 HF-01–06 硬失败规则不变。v3 优化点（不改变判定，只压缩执行）：
  | 阶段 | v3 优化 | 判定不变量 |
  |---|---|---|
  | F0 | GE-03 一键采集 f0-check.json（6 项清单与判定逐字节等价） | 6 项 PASS/BLOCK + 证据 |
  | G1 | GE-04 一键冻结封装（cmp+SHA-256+条款抽取；终判复用 spec_pipeline_gate） | cmp=0、哈希相等、计数一致 |
  | G2+G3 | seam 确认与工单图批准**合并为单次人工往返**（两个确认点保留、同批呈现、任一否决即整体回退） | G2/G3 判定语义不变 |
  | G7 | 双轴评审**单遍化**：Standards 轴与 Spec 轴并行、一次输出两份独立报告（独立计数、Spec 轴以冻结副本为唯一基准） | Spec 轴缺失=0、范围外=0、修复后复审 |
  | G8 | 仓库门禁链增量执行（`structure_gate --since`、commit-gate 暂存区间）；CI 侧保持全量 | 门禁规则集不变，命中面一致 |
  | F6/F7 | 不变 | 同清终验、偏差强制升级 |
- **校验规则**：HF-01–06 + 各 Gate BLOCK；覆盖集合 diff 空（Phase 6 验证）。
- **责任边界**：AI 助手执行与自验；用户承担 G2+G3 合并往返、design_guard approve、通道确认三类人工节点；门禁机器终判为唯一裁决。

## 5. 攻击线治理接入（新增章节）

- **执行标准**：四能力域 A1 载荷/技能生产、A2 执行与编排、A3 成功率与效果度量、A4 评估与归证（定义见交付物 #4 §R1）全部纳入治理接入层；技能 manifest `standards` 与 `atlas` 字段为必填（AR-01）；技能包分层 executable / capability-doc（AR-04）。
- **校验规则**：A1 准入（TPL-A1-SKILL-ADMISSION：skill_alignment_gate + LEGACY-ASSET-MANIFEST）、A3 度量（TPL-A3-SCORING：verdict 五级 + judge 单向 + 复现性 + live 三重门）、A4 归证（TPL-A4-EVIDENCE：七件套 + replay 逐字节 + preflight + 封存 + cleanup 闭环）；BOUNDARY-DIRECTIONS R1–R6 与 EXAM-PATH-GUARD R1–R4 红线不可豁免。
- **责任边界**：红队执行者出证、评估者复核、用户独占授权（engagements UNSIGNED 禁攻击）与 live 目标批准；研究阶段零 live 攻击。

## 6. 门禁覆盖集合（数值权威不变）

- **执行标准**：commit_gate_policy.json（L0×3+L1×9+L2×2+L3×1+L4×3+L5×3+L6×15 = 36 层规则 + legacy_checks 16 条含 EXAM-PATH-GUARD；skip 机制 allowed_rules 6 条 / max_skips 过渡 4 至 2026-12-31 回落 2）；branch_policy.json（5 必需检查、0 人工批准、线性历史、squash/rebase）；其余 5 个 policy JSON 数值权威地位不变（architecture_contracts AC-001~013、directory_policy FO-01~10+EX、spec_pipeline_policy、document_retirement_policy、docs_registry）。
- **校验规则**：governance_drift_check.py（三策略结构/三向对账/触发面覆盖）+ 覆盖集合 diff 登记：v2.1→v3 = `{+EXAM-PATH-GUARD 显式化}`，删减 ∅。
- **责任边界**：阈值调整须 PR 审核；`--no-verify` 与未登记跳过为禁止动作。

## 7. CI/CD 编排（GE-01）

- **执行标准**：workflow 由 12 个收敛为 10 个——`research-gate.yml`、`design-alignment.yml`、`spec-pipeline-gate.yml` 三个仅手动门删除，合并为单一 `governance-reports.yml`（参数化 job 选择，同命令生成报告）；阻塞面由 L6 LEGACY-RESEARCH / LEGACY-DESIGN-ALIGN / LEGACY-SPEC-PIPELINE 全量承接（承接登记见 nondegradation §3.1，本次无新增删减）。
- **校验规则**：合并前覆盖集合 diff 必须为空；合并后 governance-reports.yml 三 job 退出码语义与原 workflow 一致；Phase 6 实测复验。
- **责任边界**：CI 配置变更走 PR；reports workflow 手动触发由开发者执行。

## 8. 产物登记（GE-02 单点化）

- **执行标准**：最小登记集 = docs_registry.json 条目 + 文档状态头块（必做）；README §4 行仅当 `source_of_truth_for` 非空时登记，且由 docs_registry_gate 扩展机校验其与 registry 双向一致；AGENTS.md §5 行仅新增能力域时登记。
- **校验规则**：docs_registry_gate.py（扩展后）校验：未登记即失败 + §4 主题与 registry `source_of_truth_for` 不一致即失败。
- **责任边界**：登记自动化由 gate 承担，人工只维护 registry 单源。

## 9. 治理自我保护

不降级判定式（覆盖集合 ⊆ 且触发事件集合不缩小）；文档退役三档 + 月度只读扫描 + append-only 审计；必治回路（同类偏差 ≥2 次/迭代强制升级）；**新增**：季度复跑行业对标（交付物 #5 §8，ATLAS/OWASP 版本更新触发）与攻击链覆盖矩阵季度观察项并入必治。

## 10. 相对 v2.1 变更清单

GE-01（workflow 12→10）、GE-02（登记单点化 + gate 扩展）、GE-03/GE-04（F0/G1 脚本化，登记为 planned 规则）、GE-05（L6 清单补齐）、GE-06（叙述快照标注）、G2+G3 合并往返、G7 单遍化、G8 增量、§5 攻击线接入、R8 路由、AR-01~10 路线图（指针 → 交付物 #5）。语义不变量：全部确认点、全部 LEGACY-* 规则、三载体协议、五编号空间映射（D-6 裁决）、skill-layer 不拆分（D-2 裁决）。
