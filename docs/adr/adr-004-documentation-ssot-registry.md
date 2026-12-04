# ADR-004: 文档体系采用「入口 + 登记表 + 门禁」三层结构

> **状态**：active（L1，现行）｜**主题**：决策：文档单一事实来源的落地机制
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

- 状态：Accepted
- 日期：2026-12-04
- 相关：`docs/README.md`、`docs/agents/documentation-ssot-standards.md`、`docs/agents/quality/docs_registry.json`

## 上下文

`docs/` 曾同时存在多套并行权威：同一主题有多份正文、`research/` 的提案与 `design/` 的规范难以区分
（`research/skill-layer-enhancement-design.md` 与 `design/skill-layer.md`）、`design/verbatim/` 与源文档
逐字节相同却无人解释原因。当时的共性不是"缺文档"，而是**没有任何一处告诉读者哪份算数**：所有约束都在
脚本里（哈希门、审批闸、对齐矩阵），散文层面没有对应的权威声明。

仅靠"写一份规范说清楚"无效——历史上已经写过，仍然漂移。原因是规范本身不在校验回路里。

## 决策

文档体系由三部分组成，缺一不可：

1. **入口**（`docs/README.md`）：定义权威层级 L0–L4、冲突裁决顺序、目录职责、主题→SSOT 映射。
   只做导航与裁决，不承载细则。
2. **登记表**（`docs/agents/quality/docs_registry.json`）：机器可读的唯一元数据来源，逐份声明
   `path / role / authority / status / owner / source_of_truth_for`。**未登记即无效**。
3. **门禁**（`scripts/quality/docs_registry_gate.py`）：把前两者与文件系统三者对账，含 9 条规则，
   接入提交门禁 `LEGACY-DOCS-REGISTRY`。

关键取舍：

- 权威性由 `authority` 字段而非文件名或目录决定；`status` 决定能否作为依据（`proposal`/`historical` 不可）。
- 同一主题只允许一个 `active` 文档声明 `source_of_truth_for`，重复即 `REG-DUAL-SSOT` 阻断。
- 索引与登记表**双向**校验：索引行必须指向已登记的活动文档，活动 SSOT 必须能从索引到达。
  单向校验会留下"新规范建好了但没人找得到"的缺口。
- 存根（`redirect`）保留而非直接删除，因为存在不可改写引用方：`docs/design/**`（须审批）、
  `docs/design/approval/requests/*.json`（证据快照）、`.workbuddy/memory/**`（追加日志）。

## 后果

- 正向：任一事实只有一个可指认的权威出处；新增文档若未登记或未被索引收录，提交即失败。
  状态头由登记表元数据派生，文档内声明与机器登记不会各说各话。
- 代价：新增文档多两道手续（登记 + 索引入口）；`docs/agents/prompts/**`、`docs/design/**`、
  `docs/research/**` 因"提示词需可整段复制"与"受哈希/审批约束"被显式豁免状态头，豁免清单必须随
  约束变化同步维护。
- 已知边界：登记表不校验文档**内容**是否过期（语义判断无法机械完成）。过期检测仍依赖季度审计，
  但过期文档至少能被标注状态并阻断"被当作依据引用"。

## 替代方案

| 方案 | 否决理由 |
|---|---|
| 只写规范、不加门禁 | 历史上已试过，规范自身漂移且无人执行 |
| 只靠目录结构表达权威（如 `design/` 即权威） | 目录语义与文件职责不总一致；`design/` 内同时存在 SSOT、冻结副本、派生报告 |
| 用通配符覆盖生成物（`*-report.md`） | 通配即后门：任何人写一份同名文件即可绕过登记 |
