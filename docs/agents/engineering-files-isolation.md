# 工程文件隔离边界与晋升通道

> **状态**：active（L1，现行）｜**主题**：三分类隔离边界规则与晋升通道细则
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`
> **来源**：AGENTS.md §4 增补段（三分类 + 晋升通道）；2026-12-15 治理四项偏差修正批次。

## 1. 三分类定义

| 类别 | 定义 | 存储位置 | 生命周期 |
| --- | --- | --- | --- |
| **工作产物** | 价值随会话或决策耗尽的过程性文件（working papers、中间产物、非受控文件） | `.planning/`（gitignored、永不提交、永不注册） | 一次性 |
| **工程产物** | 需要长期维护、版本控制与门禁校验的规范性文件或交付物 | `docs/**`、policy JSON、根契约，受控位置并注册 `docs_registry.json` | 长期 |
| **运营数据** | 靶机实测证据与运行记录 | `evidence/**`、`engagements/**`、`*.local.yaml` | 按既有契约管理 |

**互斥规则**：三类产物禁止混用。工作产物不得进入受控位置（SSOT 污染）；工程产物不得存在于 `.planning/`；运营数据不属工作/工程产物二分体系。

### 1.1 `.workbuddy/` 子分类

`.workbuddy/` 下的文件统一归入**工作产物**类别，不入库、不受门禁约束、可随时删除。具体子类：

| 子目录 | 子类 | 理由 | 晋升触发 |
| --- | --- | --- | --- |
| `.workbuddy/skills/*/SKILL.md` | Working × Source（薄指针） | 平台发现入口，非交付物 | 内容晋升到 `docs/agents/skills/` 后留薄指针，不晋升本身 |
| `.workbuddy/memory/*.md` | Working × Source（日志） | 过程记录，会话耗尽即弃 | 不晋升；长期价值内容蒸馏到 `docs/` 或 `.workbuddy/memory/MEMORY.md` |
| `.workbuddy/templates/**` | Working × Source（模板） | 构建工具，可被工程文档复用 | 被 ≥2 份工程文档引用时触发晋升到 `docs/agents/templates/` 或 `scripts/templates/` |

**判定原则**：`.workbuddy/` 下任何文件默认视为 Working；仅当三项测试重分类得 engineering 且触发条件满足时，才走 §3 晋升通道迁移到受控位置。晋升后 `.workbuddy/` 源文件同提交删除（或留薄指针，如 `attack-ai-agent` 实例）。

### 1.2 `.reports/` 与 `evidence/` 分类

| 目录 | 轴 1 生命周期 | 轴 2 性质 | git 状态 | 治理规则 |
| --- | --- | --- | --- | --- |
| `.reports/` | Working | Generated | gitignored，不入库 | 门禁本地输出区，可随时删除，重跑再生；不晋升、不注册 |
| `evidence/` | 运营数据 | Deliverable（部分） | 结构入库（`.gitkeep`），`.local.*` gitignored | 靶机实测证据，按既有脱敏契约管理；不属工作/工程二分体系 |
| `engagements/` | Engineering | Deliverable | 入库，受版本控制 | 交付证据记录，受控位置 |

**判定原则**：`.reports/` 属 Generated 产物，与 `.planning/` 同属"非受控"侧但语义不同（planning = 过程性工作文件，generated = 可重跑的门禁输出），无需迁移。`evidence/` 与 `engagements/` 属运营数据/交付证据，按既有契约管理，不走工作/工程二分体系。

## 2. 分类测试（三项必须全部一致）

1. **Destination**：是否晋升进入 SSOT / 受控体系？是 = engineering；否 = working。
2. **Lifecycle**：交付后是否需要长期维护 + 版本控制 + 门禁执行？是 = engineering；否 = working。
3. **Location**：`docs/**` 且有注册条目 = engineering；`.planning/**` 且被 gitignore = working。

**冲突规则**：三项不一致时，以 destination + lifecycle 覆盖 location；在文件头标记 `> STATUS: migration pending`，并通过对应治理通道闭环。

## 3. 晋升通道

### 3.1 触发条件（满足任一）

1. 被 ≥2 份工程文档引用
2. 维护期 >30 天
3. 用户显式要求

### 3.2 实施步骤（六步）

1. **晋升申请**：含目标路径与注册字段（`path`/`role`/`authority`/`status`/`source_of_truth_for`）
2. **三项测试重分类**：须得 engineering
3. **合规审查**：SEC-SECRETS / 靶机脱敏 / 内容核对
4. **迁移写入受控位置**：同提交注册 `docs_registry.json` 与 `docs/README.md` §4
5. **源文件删除**：`.planning` 源文件同提交删除
6. **验证**：docs_registry 门 PASS、无重复 SSOT、gitignore 差集为空

### 3.3 晋升申请表模板

```markdown
# 晋升申请：<文件名>

- **源路径**：`.planning/<path>`
- **目标路径**：`docs/<path>`
- **触发条件**：①被 ≥2 份工程文档引用 / ②维护期 >30 天 / ③用户显式要求
- **注册字段**：
  - path: `docs/<path>`
  - role: L1
  - authority: authority
  - status: active
  - source_of_truth_for: <主题>
- **合规审查**：SEC-SECRETS ✓ / 靶机脱敏 ✓ / 内容核对 ✓
- **验证**：docs_registry 门 PASS / 无重复 SSOT / gitignore 差集为空
```

### 3.4 首个实例

`attack-ai-agent` 技能于 2026-12-15 按本通道晋升：源 `.workbuddy/skills/attack-ai-agent/SKILL.md` → 权威层 `docs/agents/skills/attack-ai-agent.md`，用户级留薄指针 `~/.workbuddy/skills/attack-ai-agent/SKILL.md`。

### 3.5 `.workbuddy/templates/` 晋升触发与步骤

**触发条件**（满足任一）：
1. 被 ≥2 份工程文档（`docs/**`）引用该模板路径
2. 模板维护期 >30 天且被 ≥1 份工程文档引用
3. 用户显式要求晋升

**判定流程**：

```bash
# 1. 检查引用计数
grep -rn "\.workbuddy/templates/" --include="*.md" docs/ | wc -l
# 输出 ≥2 → 触发条件 1 满足

# 2. 检查维护期
git log --diff-filter=A --format="%ad" -- .workbuddy/templates/<file> | tail -1
# 与当前日期差 >30 天 → 触发条件 2 满足
```

**晋升步骤（六步）**：

| 步骤 | 操作 | 验证 |
| --- | --- | --- |
| 1. 晋升申请 | 在 `.planning/` 写晋升申请，含目标路径与注册字段 | 申请文件存在 |
| 2. 三项测试重分类 | 确认 destination=engineering、lifecycle=engineering、location 迁移后=engineering | 三项一致 |
| 3. 合规审查 | SEC-SECRETS（无密钥）/ 靶机脱敏（无目标 IP）/ 内容核对（模板完整） | 三项通过 |
| 4. 迁移写入 | `cp .workbuddy/templates/<file> docs/agents/templates/<file>`；同提交注册 `docs_registry.json` + `docs/README.md` §4 | 注册条目存在 |
| 5. 源文件处理 | `.workbuddy/templates/<file>` 删除或留薄指针（如需平台发现） | git status 无残留 |
| 6. 验证 | `docs_registry_gate.py` PASS / 无重复 SSOT / `gitignore_guard.py` PASS | 退出码 0 |

**目标路径规则**：
- 文档模板 → `docs/agents/templates/<name>.md`
- 脚本模板 → `scripts/templates/<name>.<ext>`
- 配置模板 → `config/templates/<name>.<ext>`

## 4. 机器边界

- 隔离由约定 + gitignore 双重保证
- `scripts/quality/structure_gate.py` 检查工程文件越界（已跟踪文件位于 `.workbuddy/` 即 BLOCK）
- `scripts/quality/gitignore_guard.py` 检查 ignored-but-tracked
- `scripts/quality/agents_isolation_gate.py` 汇总三项检查（越界/污染/隔离真实性/晋升合规）
