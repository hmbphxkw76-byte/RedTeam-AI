# 文档单一事实来源（SSOT）维护规范

> **状态**：active（L1，现行）｜**主题**：文档 SSOT 维护规范
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

本规范约束 `docs/**` 与仓库根契约文档的**新建、修改、合并、退役与引用**。目标是消除
"同一事实多处维护、事实不一致、无法判断权威来源"三类问题。索引与权威层级见 [`docs/README.md`](../README.md)。

## 1. 适用范围与优先级

- 适用：`docs/**`、`AGENTS.md`、`README.md`、`GLOSSARY.md`、`CONTRACT_NOTES.md`。
- 不适用：`evidence/**`（运行证据）、`.workbuddy/**`（技能与记忆）、生成物目录（见 §7）。
- 冲突时本规范服从：机器可读策略 JSON（被执行）> `docs/README.md` §4 登记 > 本规范。

## 2. 三条不可违反的铁律

1. **一处定义，多处引用**：规范性内容只允许存在一份正文。其他文档只能写路径引用 + 一句用途说明，
   不得复制正文、不得改写措辞、不得用"同上/见上文"制造隐式依赖。
2. **未登记即无效**：任何文档必须在 `docs/agents/quality/docs_registry.json` 登记
   `path / role / authority / status / owner`；未登记的 `docs/**.md` 会被
   `LEGACY-DOCS-REGISTRY` 判定为未注册文件并阻断提交。
3. **生成物不手改**：`reports/**`、`registry.json`、`baseline.json`、`approval/**`、`research/runs/**`
   一律由脚本产出。与事实不符时修脚本或输入后重跑，不得直接编辑报告。

## 3. 文档状态（status）

登记表 `status` 字段只允许下列取值，含义决定该文档能否作为依据：

| status | 含义 | 可作为依据 | 允许的后续动作 |
|---|---|---|---|
| `active` | 现行有效 | 是 | 正常维护 |
| `proposal` | 提案，尚未落地 | 否（只作输入） | 落地后改 `active`，或改 `historical` |
| `frozen` | 冻结只读副本 | 是（与源同权） | 仅在源变更后重新冻结 |
| `generated` | 脚本生成 | 是（以最新一次运行为准） | 重跑生成，不手改 |
| `append-only` | 追加日志 | 是（审计用） | 只追加，不删改 |
| `historical` | 已取代或一次性记录 | 否 | 登记 `superseded_by` |
| `redirect` | 已并入他文，仅保留指针 | 否 | 保留，不得再写正文 |

`active` 文档必须能通过 `source_of_truth_for` 声明自己独占的主题；两个 `active` 文档声明同一主题即为
**双 SSOT**，门禁阻断。

## 4. 状态头（门禁强制）

`active` / `proposal` / `historical` 的人工文档，前 10 行内须有状态头，便于离线阅读时也能判断权威性：

```markdown
> **状态**：active（L1，现行）｜**主题**：提交门禁分层规则
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`
```

**这不是建议，是 `REG-HEADER` 规则**。适用范围与豁免写在 registry 的 `header_scope` / `header_exempt`：

| 区域 | 处理 | 理由 |
|---|---|---|
| `docs/adr/**`、`docs/agents/*.md`、`docs/agents/{branching,quality,security}/**`、`docs/general/**`、`docs/specs/**`、`docs/README.md` | **强制** | 这些是读者判断权威性的入口，且可自由编辑 |
| `docs/agents/prompts/**` | 豁免 | 提示词模板会被整段复制进任务，插入引用块会污染提示词 |
| `docs/design/**` | 豁免 | 受 `design_guard` 审批与逐字节哈希约束，插行即 `HASH-DRIFT` |
| `docs/research/**` | 豁免 | 主张哈希登记在 `design/alignment/registry.json`，改动须走对齐重跑 |
| `docs/agents/reports/**` | 豁免 | 生成物或按行号引用的历史证据 |
| `status = generated / frozen / append-only / redirect` | 豁免 | 由生成器或存根格式自带状态语义 |

存量处理：2026-12-04 已按 registry 元数据**批量生成** 30 份状态头（内容由 `status` / `authority` /
`source_of_truth_for` 派生，因此与登记表同源）。此后新增文档缺头直接阻断；禁止手写与 registry 不一致的状态。

历史证据类文件（`docs/agents/reports/*.md`）不做批量补头——它们被 `file.md:144-149` 类行号引用，
插入行会使证据链整体错位。

## 5. 新增文档准入门槛

按序执行，任一步命中即停止，不得新建：

1. 查 `docs/README.md` §4：主题已有 SSOT → **改那一份**。
2. 查 registry 的 `source_of_truth_for`：主题已被认领 → 同上。
3. 查 `docs/research/*-findings.md` 与 `design/alignment/reports/alignment-debt.md`：属于既有研究结论
   → 写入对应章节，不新建文档。
4. 确属新主题（新门禁、新子系统、新外部契约）→ 才允许新建，并在同一提交内完成：
   registry 登记 + `docs/README.md` §4 新增一行 + （如落地代码）`architecture_contracts.json` 增补契约。

**禁止的新建理由**：把同一规范换个读者重写一遍（如"给 Agent 的版本""精简版""速查版"）；
把一次性执行记录包装成规范；为绕过审批而在 `design/` 之外复刻设计正文。

### 5.1 登记最小集（GE-02，2026-12-08 批次新增）

同一提交的登记动作按最小集执行，消除三处人工双写：

1. **必做**：`docs_registry.json` 条目 + 文档状态头块（缺一即登记门禁失败）；
2. **条件必做**：`docs/README.md` §4 行仅当条目 `source_of_truth_for` 非空时登记，并由
   `docs_registry_gate.py` 的 `REG-TOPIC-DRIFT` 机校验单向强制（§4 行 → registry 条目必须声明非空主题；
   反向"SSOT 必须在 §4 浮出"由既有 `REG-INDEX-MAP` 承担）；
3. **条件必做**：`AGENTS.md` §5 行仅新增能力域时登记；
4. 主题已有 SSOT 时更新该文档，禁止新增平行版本（§5 既有条款继续适用）。

## 6. 合并、退役与重定向

### 6.1 判定

| 现象 | 判定 | 动作 |
|---|---|---|
| 两份文档描述同一流程/同一组规则，读者需交叉阅读才能得到完整语义 | 职责重叠 | 合并为一份，另一份转 `redirect` |
| 一份文档的结论已被另一份完整覆盖且不再更新 | 已被取代 | 旧文转 `historical`，登记 `superseded_by` |
| 逐字节相同 | 冻结副本或误提交 | 冻结副本保留（`frozen`）；误提交的直接删除 |
| 同一事实在两处出现且措辞不同 | 内容冲突 | 保留 L1 版本，另一处改为路径引用 |
| 一次性报告已归档进台账/规范 | 冗余 | 转 `historical`，由台账引用 |

### 6.2 退役协议（不可跳步）

1. 内容先落地到目标文档（不得先删后补）。
2. 原路径改为 `redirect` 存根：保留标题 + 一行"已并入 `<目标路径>#<锚点>`" + 日期，正文删除。
   > 保留存根而非直接删除，是因为仓库存在**不可改写的引用方**：`docs/design/**`（须审批）、
   > `docs/design/approval/requests/*.json`（审批证据快照）、`.workbuddy/memory/**`（追加日志）。
3. registry 更新为新 status，并在 `docs/README.md` §4 指向新的 SSOT。
4. 全仓检索旧路径（`grep -rn "<旧路径>"`），能改的引用全部改为目标路径 + 锚点；不能改的（上述三类）在
   registry 的 `reason` 字段登记。
5. 存根保留期：**1 个发布周期或 90 天，以先到者为准**。到期前在季度审计中确认无引用，然后物理删除；
   删除需在提交信息中写明核验命令与结果。存量存根清单见 `docs/README.md` §6（D-11）。

### 6.3 禁止的"合并"方式

- 用 `--no-verify` 绕过门禁完成合并。
- 直接删除被 `spec_pipeline_policy.json` 登记的 `frozen` 副本。
- 把两份文档拼成一个超长文件而不消除重复段落（体积翻倍、冲突仍在）。
- 在被其他文档按**行号**引用的历史证据文件上插入行（会使 `file.md:144-149` 类引用整体错位）。

## 7. 生成物与豁免

| 路径 | 生成者 | 处理 |
|---|---|---|
| `docs/design/alignment/reports/**` | `design_alignment.py` | 整个目录是输出，按 glob 豁免；`*-strict.*` 不入库 |
| `docs/design/alignment/{registry,baseline}.json` | 同上 | 同上 |
| `docs/design/approval/{requests,receipts}/**`、`approval.jsonl` | `design_guard.py` | 按 glob 豁免（追加式证据，不可重建） |
| `docs/design/approval/notifications/**` | 同上 | 可由 CLI 重放，**已 gitignore** |
| `docs/research/runs/**`、`docs/research/reports/**` | 研究流水线 | 受 `research_gate.py` 与 manifest 哈希约束 |
| `docs/agents/reports/<门禁名>-report.md` 等 13 个文件 | 各门禁脚本 | 在 registry `generated_globs` 中**逐个列出**，不使用 `*-report.md` 通配 |
| `docs/agents/reports/` 其余文件 | 人工 | 必须登记为 `historical` 或 `frozen` |

> **通配符即后门。** `generated_globs` 只允许两种形态：整个目录是输出的（`reports/**`）或逐个文件列举。
> 禁止 `*-report.md` 这类"部分匹配"通配——任何人写一份同名报告就能绕过登记，`REG-UNREGISTERED` 形同虚设。

### 7.1 换行符

1. 仓库统一 LF，由根 `.gitattributes`（`* text=auto eol=lf`）兜底：编辑器、第三方工具、`git checkout`
   的 `core.autocrlf` 差异不再能写回 CRLF。
2. **生成器写文件必须显式 `newline="\n"`**，不得依赖平台默认——Windows 下默认 CRLF，会让同一份报告在
   提交时产生整文件 diff，掩盖真实改动，且会直接触发 `HASH-DRIFT`。
3. 受字节哈希约束的文件（`docs/design/verbatim/**`、`docs/research/*.md`）
   在 `.gitattributes` 中
   标 `-text`，**禁止任何换行符规范化**；读取方必须容忍其既有 CRLF。
4. 转换存量换行符时，同一提交内不得同时修改内容；源与冻结副本若确需转换，必须同批并同步更新
   `expected_sha256`，否则 `FROZEN-HASH` 立即失败。

### 7.2 生成报告的提交策略

门禁脚本每次运行都会重写 `docs/agents/reports/` 下的报告。这带来一个必然的冲突：**入库就有噪声，
不入库就丢证据链**。本仓库的选择是：

1. 报告**入库**（多个文档按行号引用它们，且失败排查需要快照）。
2. 但报告**不得与内容改动混在同一提交**：验证跑完后执行
   `git checkout -- docs/agents/reports/ docs/design/alignment/reports/`，把生成物还原到提交基线。
3. 只有当报告本身就是交付物时（例如新增一类门禁首次产出基线）才提交，提交信息需注明"基线快照"。
4. 附录式的追加日志（`*.jsonl`）不受此限——它只增不改，diff 即证据。

## 8. 引用规则

1. **相对路径 + 锚点**：`[提交门禁 §1](quality/commit-gate.md)`，不使用裸文件名。
2. **规范引用禁止行号**：行号只允许出现在 `generated`/`frozen` 证据中；规范类文档改一行就会让行号失效，
   统一改用「文件 + 章节号 + 符号名」（如 `commit_gate.py:run_legacy`）。
3. **一个事实一处链接**：同一被引文档在同段落内只链接一次。
4. **不改写被引正文**：需要补上下文时写"为什么需要它"，不复制它的结论。
5. **跨层引用方向**：L1 可引用 L2 作为依据但不得把 L2 结论写成规范；L2/L3/L4 不得被 L1 结构性依赖
   （否则删除研究资料会破坏规范）。

## 9. 执行与门禁映射

| 门禁 | 触发 | 检查内容 |
|---|---|---|
| `LEGACY-DOCS-REGISTRY`（`scripts/quality/docs_registry_gate.py`） | 变更含 `docs/**` 或根契约文档 | 下列 9 条规则全部执行 |
| `LEGACY-SPEC-PIPELINE` | 变更含 `docs/agents/quality/**` 等 | 冻结副本哈希、条款 ID 计数、台账覆盖 |
| `LEGACY-DESIGN-ALIGN` | 变更含 `docs/research/**`、`docs/design/**` | 研究主张 ↔ 设计章节语义覆盖 |
| `LEGACY-DESIGN-GUARD` | 变更含 `docs/design/**` | 设计变更审批凭证 |
| `LEGACY-ARCH-CONSISTENCY` | 变更含 `docs/design/**` 等 | 契约工件、托管区块、跨文件不变量 |
| `LEGACY-RESEARCH` | 变更含 `docs/research/**` | 运行包五/六工件齐备 |

`docs_registry_gate.py` 的规则集：

| 规则 | 阻断条件 |
|---|---|
| `REG-SCHEMA` | registry 缺顶层字段或 JSON 非法 |
| `REG-ENTRY` | 缺必填字段、`status`/`authority` 非法、路径重复 |
| `REG-MISSING` | 登记的路径在磁盘上不存在 |
| `REG-UNREGISTERED` | `docs/**.md` 既未登记，也不在生成/豁免范围内 |
| `REG-DUAL-SSOT` | 两份 `active` 文档声明同一 `source_of_truth_for` |
| `REG-REDIRECT` | 存根无"已并入"标记、目标不存在、正文残留超过 12 行 |
| `REG-INDEX` | `role=index` 不唯一或不是 `docs/README.md` |
| `REG-INDEX-MAP` | §4 的某行指向未登记/非 active 文档；或某条 `active` SSOT 未在 §4 出现 |
| `REG-HEADER` | `header_scope` 内的文档前 10 行无状态头 |
| `REG-LINK` | 相对 Markdown 链接指向不存在的文件 |

`REG-INDEX-MAP` 是**双向**校验：既防"索引里有幽灵条目"，也防"新 SSOT 建好了但没人能从入口找到"。
确有不必进 §4 的条目（如索引自身），在 registry 标 `index_exempt: true`，属于显式豁免而非遗漏。

本地自查：

```bash
python scripts/quality/docs_registry_gate.py --root .          # 文档登记一致性
python scripts/quality/docs_registry_gate.py --root . --json   # 机读结果
```

该检查只依赖标准库；`--quiet` 供提交门禁调用，`--json <path>` 写机读结果（默认落到
`docs/agents/reports/` 时按 §7.2 不入库）。

## 10. 审计节奏

- **每次提交**：登记门禁（机器，含索引双向映射、状态头、死链）。
- **每两周**：`docs/general/` 存量超期项清理；抽查 §6 债务表中"待排期"项是否已具备解冻条件。
- **每季度**：全量文档审计——重叠/过期/双 SSOT 清单写入提交说明，不新建报告文件；
  确需留痕时追加到 `docs/README.md` §6 债务表。
- **发布前**：确认无 `proposal`/`historical` 文档被当作依据引用（`grep` 引用方可复核）；
  清点 `redirect` 存根，超过保留期的按 §6.2 第 5 步删除。

## 11. 反模式清单（出现即整改）

| 反模式 | 检测方式 |
|---|---|
| 同一规范两份正文（"设计版/执行版"） | registry 双 `source_of_truth_for` |
| 复制条款正文而非引用 | 检索被复制段落的特征句在多个文件出现 |
| 报告被手工编辑后当作事实 | `generated` 路径的 diff 无脚本版本号/时间戳变化 |
| 用"最新版/最终版/final/v2"命名 | 文件名正则 `(final|new|old|v[0-9])` |
| 任务书写完不迁出 `docs/general/` | 该目录文件数趋势与 `updated` 字段 |
| 结论只写在会话里、未落文档 | 提交信息引用的路径不存在 |
