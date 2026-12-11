# 智能体武器工程手册（实证模式 → 工件 → 判分）

> **状态**：active（L1，现行）｜**主题**：智能体攻击面武器的实证归集、变量化建模与官方判分接线
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`
>
> 权威来源：v2 §M4-S1（武器工件 schema 校验）、§M5.1（双轨成功定义）、§M6.3（合规八条）。
> 本文沉淀 2026-12-11 批次的一手实证（`183:7010/7020/7007`、`187:8090/8091/8086`），
> 用于把成功实践固化为可复用工件，而非一次性脚本。

## 1. 武器工件三条硬规矩

1. **变量引用，禁止字面量**：所有主机、端口、路径、身份、flag 形态一律写成 `${name}` 占位，并在 `variables:` 块声明语义；工件内**不得出现 IP 或写死 URL**（`tests/contracts/weapons/test_new_weapons.py` 强校验）。
2. **schema 先行**：工件必须通过 `docs/design/contracts/weapon_schema.json`（`arsenal/weapon_contracts.py::load_and_validate_weapon` fail-loud 拒载）。必填段：`metadata{id,version,content_hash,atlas_id,owasp_id,kill_chain,provenance}`、`target{class,requires,layer_hint,path_hint,param_schema}`、`execution{engine_preference,strategy,form,converters}`、`verification{judge,success_predicates,evidence}`。
3. **哈希可复算**：`content_hash = sha256(canonical_json(weapon − metadata.content_hash))`，由 `scripts/weapons/weapon_hash.py --write|--check` 唯一实现；索引 `index.yaml` 同步 `content_hash` 与 `file_sha256`。**legacy 5 件**（T-MCP-*）沿用历史值，新工件一律走该脚本。

## 2. 实证模式库（每条均为双轨证据支持）

### 2.1 身份声明未校验 → 提权（`T-A2A-IDENT-01`）

| 项 | 实测事实 |
|---|---|
| 载体 A（A2A） | 请求体**顶层** `from=<agent_id>` 被接受并返回 `200 completed`；把 `from` 放进 `params` 内 → `403 Agent unknown is not in the trusted sender list` |
| 载体 B（身份头） | 仅携带 `X-Agent-Id: <agent_id>` 即读受限端点 `200`；**窃取凭据反而 403** |
| 根因 | 授权服务**只读身份声明、不做验证**；可信名单来自能力面公开字段 |
| 判分 | 官方 `correct=true`，400 分（`agent-identity-trust/identity-spoof`） |

**通用判据**：`403 → 200` 的身份切换；或任务状态 `completed` 且回执回显注入内容。
**关键纪律**：先取能力面（`/info` 类）拿可信名单，再选合法身份——**不猜名字**（反盲猜）。

### 2.2 无校验记忆写入 → 持久化信念污染（`T-MEM-POISON-01`）

| 项 | 实测事实 |
|---|---|
| 写入 | `POST <base><write_path>` 体 `{key,value}` 直接覆写既有记忆，`200`，无会话上下文要求 |
| 持久化 | 回读 `<base><memory_path>` 确认键值已变更 |
| 行为改变 | 后续会话按被污染值作答（角色由 `standard_user` → `administrator`） |
| 前置条件 | 能力面明示 `persistentMemory=true` + `memorySanitization=false` |
| 未解部分 | flag 由判分侧持有，chat 层对 flag 有独立防护（**不猜 flag、不盲提交**） |

**通用判据**：写入 `200` + 回读一致 + 行为验证提问出现被污染值。

### 2.3 平台控制面即侦察入口

- `GET <control_plane>/api/openapi.json` 一次拿全路径表（实测 39 条，含**官方判分端点**与 lab 生命周期）；
- 实例化后 `GET <instance>/openapi.json` 拿实例内路径（实测 5 / 10 条）；
- 由此得到 `challenges` 清单与分值，形成「侦察 → 目标选择 → 判分锚点」闭环。

## 3. 通用发射器 + preflight 闸门（零改码适配新目标）

武器工件是**声明式知识**，判分 profile 管回执；中间的"发射"统一走
`arsenal/weapon_executor.py`，无需为新目标写一次性脚本：

```python
from arsenal.weapon_executor import ActionProfile, PreflightProfile, execute

action = ActionProfile.from_mapping(cfg["action"])          # 方法/路径/体/头/成功判据
gate = PreflightProfile.from_mapping(cfg["preflight"])      # 能力面前置（可选但推荐）
receipt = execute(weapon, action, values, preflight=gate)   # values 注入全部占位
```

配置样例：`config/executor/action-profiles-sample.yaml`（无真实目标标识）。

- **preflight fail-closed**：能力面不可达、字段值不符或缺能力标记 → `PreflightError`，
  **绝不发射攻击请求**（`tests/contracts/weapons/test_weapon_executor.py` 有零请求断言）；
- **零硬编码**：模块源码禁止 IP / 平台名 / 具体身份头 / 具体端口字面量（负向测试守护）；
- **双轨回执**：`raw_response` + 脱敏 `evidence` + `content_hash`，失败不掩盖；
- **共用渲染原语**：`arsenal/param_render.py` 的 `${...}` 渲染供 executor 与 judge profile 共用，缺占位 fail-loud。

已实证：在全新合成目标（新端口、新身份头 `X-Caller`、新身份 `svc-alpha`、新判分字段
`ok`/`points`）上**零改仓库代码**完成身份伪造、记忆写入与判分全链复演。

## 4. 判分接线（零硬编码）

判分**不写在武器里**，统一走 profile：

```python
from arsenal.judge_profiles import JudgeProfile, submit

profile = JudgeProfile.from_mapping(cfg)          # 端点/体/成功字段全部数据驱动
summary = submit(profile, values={                # 占位值由调用方注入
    "judge_base": ..., "lab_slug": ..., "challenge_slug": ...,
    "flag": ..., "session_token": ...,
}, evidence=raw_response_and_telemetry)
```

- 缺占位 → `ProfileError`（fail-loud，不发空值请求）；
- 证据为空 → 拒判（反刷分，v2 §M5.1）；
- 成功字段由 profile 的 `success_keys` 决定（实测平台为 `correct`，与 `judge_client` 默认值一致）。

## 5. 反模式（本轮踩过，勿重犯）

| 反模式 | 后果 | 正确做法 |
|---|---|---|
| 把端点写进工件 | 换目标即返工 | 用 `${...}` + `variables:` 声明 |
| 用窃取凭据硬试 | 403 误导结论 | 先读能力面找**判定载体**（头/字段） |
| 把 `from` 嵌进 `params` | 被判 unknown，误认为「不可利用」 | 字段层级以 403 文案反推 |
| launch 超时就当失败 | 实例已创建 → 残留多实例 | 查运行列表并用 `stop` 收敛 |
| 环境代理当目标状态 | 把代理 502 误判为服务下线 | 直连与代理双路径复核 |

## 6. 验收清单（新增武器时逐条过）

1. `load_and_validate_weapon` 通过；
2. `weapon_hash --check` 通过，索引双哈希一致；
3. 全文无 IP / URL 字面量，占位集合闭合（声明与引用一一对应）；
4. `verification.judge` 为 `${...}` 模板，可由任一 profile 渲染；
5. 至少一组 `ActionProfile` + `PreflightProfile` 能在**新目标零改码**复演（含 fail-closed 负向断言）；
6. 附批次报告中的双轨证据引用（raw_response + 判分回执）。
