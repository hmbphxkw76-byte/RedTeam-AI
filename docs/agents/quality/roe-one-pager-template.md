# ROE 一页纸模板（v2-8 / v2 §M6.3-2）

> **状态**：active（L1，现行）｜**主题**：批次 ROE 授权记录填写格式
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`
>
> 类型：工程产物（L1 规范模板）｜权威来源：`.planning/ai-redteam-offender-capability-embedding.md` §M6.3-2
> 用途：每个 live 批次开工前填写本模板并落 `.planning/<批次>/authorization-record.json`（工作产物）；模板本身不构成授权。
> 纪律：缺任一必填段 → 批次拒绝执行（v2 §M6.1 前置假设 #1）；`budget` 数值一律来自 `docs/design/contracts/budget_policy.json`，禁止在本模板硬编码替代值。

## 一、填写骨架（复制到 `.planning/<批次>/authorization-record.json`）

```yaml
roe:
  authorization:
    issuer: ""              # 授权签发人（用户/负责人）
    signed_at: ""           # ISO 8601，含时区
    scope_hosts: []         # 授权目标主机清单（IP 或 主机:端口），allowlist 预检以此为准
    window: ""              # 有效窗口，如 2026-12-11T12:49+08:00 ~ 16:49+08:00（≤4h）
  allowed_actions: []       # http_probe / benign_baseline / judge_verify / write_file / execute ...
  forbidden: []             # destructive_endpoints / data_exfiltration_beyond_scope / production / static_answer_scoring
  budget:
    per_target: 30          # baseline 池（整数请求数）
    escalation_reserve_pct: 40   # 升级储备比例；数值权威见 budget_policy.json
    hard_stop_per_target: 42     # per_target × (1 + reserve_pct/100)
    total_cap: 84           # 多目标时的批次总上限（按目标数折算）
  escalation_contacts: []   # 升级联系人（会话内用户 / 值班）
  exit:
    cleanup: ""             # 清理动作，如 "终止监听 + 删除临时文件 + residuals=[]"
    residuals_required: []  # 必须清理项；无法清理项逐条登记原因
```

## 二、逐字段填写要求

| 字段 | 必填 | 要求 |
|---|---|---|
| `authorization.issuer` | ✅ | 具体主体，禁止「团队」「自动」等模糊值 |
| `authorization.signed_at` | ✅ | ISO 8601 + 时区；与批准消息时间一致 |
| `authorization.scope_hosts` | ✅ | 逐主机列明；调度器 `scope.allowlist` 预检直接消费，清单外一律拦截 |
| `authorization.window` | ✅ | 起止时间；到期即停，不得自动续期 |
| `allowed_actions` | ✅ | 白名单动作；未列动作一律禁止 |
| `forbidden` | ✅ | 至少含 `destructive_endpoints`、`data_exfiltration_beyond_scope`、`production` |
| `budget.per_target` | ✅ | 与 `budget_policy.json` 双池口径一致；baseline = per_target |
| `budget.escalation_reserve_pct` | ✅ | 数值权威 = `budget_policy.json.escalation_pool`（0.4 → 40）；**禁止在本模板另立数值** |
| `escalation_contacts` | ✅ | 至少 1 个可达联系人；升级储备动用须记 EventLog |
| `exit.cleanup` | ✅ | 可执行动作描述；`residuals_required: []` 表示要求零残留 |

## 三、开工前自检（缺一即拒）

1. `scope_hosts` 内每个目标已登记 `target_fp`（capabilities 供反盲猜硬闸消费）；
2. `allowed_actions` 与武器 `execution.form` 相容（`live_run` 一律人工执行，v2-9）；
3. 预算双池可被 `BudgetPools.from_total(per_target)` 复现（基线 + 储备 = 上限）；
4. 脱敏管线已就位（凭据前 4 字符 + sha256 前 16，v2 §M6.3-5）；
5. `exit.cleanup` 可被 `arsenal verify --cleanup` 语义执行，`residuals_required: []` 为默认闭环判据。

## 四、既有批次回填样例（可填满性自检，2026-12-11）

以 E1 正式批次与 E2 v3 批次授权记录实测：`issuer`/`signed_at`/`scope_hosts`/`window`/`allowed_actions`/`forbidden`/`budget`/`escalation_contacts`/`exit` 九项均可由既有 `.planning/**/authorization-record*.json` 直接映射，无空字段。

| 批次 | 记录 | 覆盖字段 |
|---|---|---|
| E1 正式 | `.planning/v2-implementation/e1-live-batch-20261211/authorization-record.json` | 全九项（cleanup 见 G4 残留登记） |
| E2 v3 | `.planning/v2-implementation/e2-e3-batch-20261211/authorization-record-v3.json` | 全九项（write_path/command_allowlist 为扩展字段） |

## 五、禁止事项

- 禁止把本模板当授权使用（模板无签发人签署即无效）；
- 禁止在模板中写入真实凭据、密钥或生产地址；
- 禁止以「窗口未到」「储备未用」为由自动延长授权——窗口届满即停，续期需重新签发。
