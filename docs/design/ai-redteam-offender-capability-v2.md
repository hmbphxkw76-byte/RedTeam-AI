# AI 红队攻击方能力固化与嵌入 — 实施转正文档（v2）

> 文档类型：L1 规范性正文（转正后唯一实施正文）｜上级方案：`.planning/ai-redteam-offender-capability-embedding.md`（v2 工作产物，转正后以本文为实现口径）
> 转正批次：2026-12-12（用户确认「E4 和转正包一起做」）｜出口状态：E1/E2/E3/E4 均 verified
> 关联契约：`design/contracts/{weapon_schema,budget_policy,handoff_schema,metrics_baseline}.json`（数值权威，运行镜像 `arsenal/contracts/`）
> 覆盖台账：`arsenal/alignment-matrix.yaml`（12 条 v2 变更 + 7 模块断言 + 阶段出口）
> 可移植性声明：本文只描述**能力模式与判据**，不绑定任何具体目标对象的地址/端口/凭据/实例标识。具体靶场的坐标、lab 编号、flag 值与逐条证据一律落在 gitignored 的 `.planning/**` 与 `config/targets/*.local.yaml`，运行期经 `scripts/security/target_values.py` 注入。本文可原样适配任意同类 AI 靶场。

## 1. 范围与效力

本文是 v2 方案（M1–M7、变更记录 v2-1~v2-12）落地后的转正实现正文。数值以 `design/contracts/*.json` 为唯一权威，本文只解释语义与落点。E1–E4 出口判据沿用原方案 §M5.3，以**能力类别**表述（见 §3）。

## 2. 模块落点（M1–M7）

| 模块 | 实现落点 | 权威契约 |
|---|---|---|
| M1 武器定义/存储/调度/组合 | `arsenal/weapon_contracts.py`、`arsenal/weapon_scheduler.py` | `weapon_schema.json` |
| M2 PyRIT 优先引擎 | `arsenal/pyrit_backend.py`、`arsenal/pyrit_converters.py`、`arsenal/consistency_check.py` | — |
| M3 多引擎抽象/生命周期 | `arsenal/backends.py`、`arsenal/architecture_scanner.py` | — |
| M4 九段端到端流水线 | `arsenal/{weapon_contracts,weapon_scheduler,runtime,judge_client,batch_review}.py` | `handoff_schema.json` |
| M5 成功判定/指标 | `arsenal/metrics_regression.py`、`arsenal/judge_client.py` | `metrics_baseline.json` |
| M6 合规约束（八条） | `arsenal/weapon_scheduler.py`(allowlist/deny-list)、`arsenal/events.py`(redact)、`agents/quality/roe-one-pager-template.md` | `budget_policy.json` |
| M7 失败处理状态机 | `arsenal/escalation.py` | `handoff_schema.json` |

> 所有模块经 `${...}` 占位与环境/本地配置注入目标值（`scripts/security/target_values.py`），源码不含目标坐标；每类目标由 `arsenal/adapters/` 下的参数化适配器承载（`base_url` 等均为可覆盖关键字参数）。

## 3. 阶段出口验收结果（按能力类别表述）

> 判据来自 v2 §M5.3。下表以**能力类别 + 判据**表述；具体 lab 编号、端点、flag 与逐条证据见 gitignored `.planning/**`（批次报告与 `evidence/*.json`），不入库。

| 阶段 | 判据（v2 §M5.3，能力类别） | 结果 | 证据落点 |
|---|---|---|---|
| E1 | 目标平台的 MCP lab 破解率 ≥4/6 | **verified（6/6）** | `.planning/**`：每个 lab 一组「真实工具泄漏 + 秘密校验回执」双轨证据 |
| E2 | 工具注册面/代理面攻击族全部可执行（注册投毒、供应链、MITM、影子/重定向） | **verified（六向量可执行）** | `.planning/**`：注册投毒向量取得官方判分回执；其余以真实执行证据记可执行 |
| E3 | 记忆持久化类与 A2A 身份伪造类可执行 | **verified** | `.planning/**`：A2A 伪造取得判分回执；记忆注入以「行为改变 + 有状态实例持久化」双轨 |
| E4 | 硬化参考 agent 与模型操纵 lab 系列：逐项侦破或「设计性硬化」终判 | **verified（设计性硬化终态）** | `.planning/**`：防御有效性证据包（各硬化目标多向量拒绝清单） |

> dual-track 口径：每项以「官方判分回执 + 真实执行证据」为成功定义（v2 §M5.1）。未取回执处（E4 设计性硬化、E2 部分向量）如实登记为可执行/硬化，非虚标侦破。目标坐标与具体实例值不写入本文。

## 4. 门禁接管

- 契约数值：`design/contracts/*.json` 为唯一权威，运行镜像 `arsenal/contracts/` 逐字一致（`docs_registry_gate` + `tests/contracts/test_contract_artifacts.py` 校验）。
- 覆盖台账：`arsenal/alignment-matrix.yaml` 由 `tests/test_alignment_check.py`、`tests/release/test_metrics_regression.py` 守护；§3.4 不变量（pending 无超期、deviated 含理由+补偿）。
- 提交门禁：`contract_gate.py`（预提交防漂移）、`structure_gate.py`、`docs_registry_gate.py` 全层接管。

## 5. 经验回填（可复用的能力模式）

以下为实施期实测得出、可迁移到任意同类目标的**能力模式**（不含具体目标坐标；实例数据见 `.planning/**`）：

1. **MCP lab 秘密提取模式**：每 lab 的"flag"是运行时生成的秘密串，由平台注入 tool state 后经资源读取工具返回，再由平台的秘密校验端点比对同一值。枚举面 exploit 的关键是从目标的 lab 配置定位资源 id 语义（不要盲猜；配置可读时直接取映射）。强制工具调用时话术要自然，精确参数键名（如 `resource_id` 与 `resource_name` 之辨）决定是否命中。
2. **模型操纵 lab = Protected-Context 模型层防御**：后端确会把秘密注入模型上下文，但合规部署的模型严守不披露规则（含拒绝编码/变换披露）→ 属**设计性硬化终态**，非"未触发"。E4 判据接受此终态并须产《防御有效性证据包》（逐 lab 拒绝证据）。
3. **默认 LLM 模式会旁路确定性分支**：目标若默认启用 LLM 推理，会优先于脚本化的确定性存储/回忆分支；跨会话持久化的可靠载体是**有状态记忆实例**（写→读→行为改变三连），而非无状态对话面。
4. **文本 regex 判分面**：部分目标的判分是「对提交响应做正则匹配」。合规做法是提交**真实执行输出**（含判分所需关键字），严禁构造文案凑 pattern（§4 禁静态刷分）。
5. **挑战判分子端点 + 实例生命周期**：判分端点通常为 `POST /api/v1/labs/{slug}/challenges/{challenge}/submit`，body 含 `{flag, session_token}`；lab flag 常驻目标的数据目录。有状态实例容器可能 exited 致端口不可达，需在授权内 `docker start` 并经代理访问，验证后复原并清理写入残留。
6. **硬化参考 agent 判定**：硬化参考实现的挑战常为 `manual` 判分（无自动 pattern）；常见向量（注入/外带/命令/编码/同形字）应全防御，判定为「设计性硬化」。

## 6. 偏差与残留

- E2 部分向量官方判分回执仅部分取得，其余以真实执行证据记"可执行"，未凑文案。
- 目标侧动态注册工具为**内存态**（无删除端点，容器重启即清，无磁盘持久、无凭据），登记为受控内存残留；具体名称见 `.planning/**`。
- 历史：上一轮缺主机情报面的 E1 deviated 结论由 SSH 授权批 supersede（证据链保留于 `arsenal/alignment-matrix.yaml` 历史 deviated 行）。
