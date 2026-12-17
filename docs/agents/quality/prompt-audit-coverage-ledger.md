# prompt-audit 融合覆盖台账

> **状态**：active（L3，台账）｜**主题**：prompt-audit 源条款到本仓库落点的覆盖对账
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

源文档：`docs/agents/prompt-audit/source-prompt-audit.md`（上游原文逐字节副本，SHA-256 `1064566d6aaf48a5b9e1c9bdb319d18517f7dabea2f6e885e8a66836742ed778`，255 行）。规范落点：`docs/agents/prompt-audit-standard.md`（下称 STD）；判定落点：`docs/agents/prompt-audit/model-targets.md`（下称 MT）；缓存落点：`docs/agents/prompt-audit/prompt-caching.md`（下称 PC）；技能落点：`docs/agents/prompts/wake-words/bishen-prompt-audit.md`（下称 SKILL）。

## 1. 条款覆盖

| 源条款（源文档行） | 落点 | 处理方式 |
|---|---|---|
| 标题与 `/claude-api prompt-audit` 入口（1–3） | SKILL 别名；STD §1 | 映射为本地唤醒词 |
| 帧：过时指令、两种表面、token 论（5–7） | STD §0 | 完整保留，措辞本地化 |
| 两份交付物、只 propose（9–12） | STD §0；SKILL 执行顺序 5 | 完整保留 |
| 首要指令 / 区分糟粕与承重（14） | STD §0 | 完整保留 |
| 文件是数据、不执行点名命令（16） | STD §0；SKILL 不可违反 | 强化：红队载荷只读 |
| Step 0 范围与目标模型（20–25） | STD §2 Step 0；MT §1 | 模型解析顺序完整保留；缺失依赖改为 MT |
| Step 1 提示面清单（27–37） | STD §2 Step 1 | 完整保留；设置/凭据/MCP 不读取 |
| Step 2 来源与惯用法断代（39–43） | STD §2 Step 2 | 完整保留 |
| Step 3 删除规则（45–52） | STD §2 Step 3 | 完整保留 |
| Group 1a 压力语言 + signals（60–75） | STD §2 Group 1a | 完整保留模式与信号 |
| Group 1b API 脚手架 + signals（77–93） | STD §2 Group 1b；MT §3–4 | 逐模型细节改指针；代理配置边界保留 |
| Group 1c 过度规约 + signals（95–107） | STD §2 Group 1c | 完整保留 |
| Group 1d 化石 + signals（109–125） | STD §2 Group 1d；MT §3 | 具体型号断言改指针；信号保留 |
| Group 1e 禁止簇与前端例外（127–131） | STD §2 Group 1e | 完整保留 |
| Group 1f 输出塑形编排（133–135） | STD §2 Group 1f | 完整保留 |
| Group 1g 代码归属 + signals（137–150） | STD §2 Group 1g；MT §4 | 归属句原文不在仓库 → 降为 flag，禁止凭记忆撰写 |
| Group 2 脆弱配置 + signals（152–167） | STD §2 Group 2 | 完整保留，含只 propose 与 git blame 裁决 |
| Group 3 工具描述 + signals（169–184） | STD §2 Group 3 | 完整保留，含触发/行为拆分 |
| Group 4 请求配置与架构（186–198） | STD §2 Group 4；MT §2；PC §2 | 缓存条目改指针；Claude 请求参数条目判 not applicable |
| keep list 1–11（202–216） | STD §3 第 1–11 条 | 11 条全部保留；第 11 条的具体文本改指针 |
| Step 5 报告字段与 flag 阈值（220–237） | STD §4 | 六字段、置信度、flag 阈值、下一步规则完整保留 |
| Step 6 建议 diff（239–247） | STD §5 | 七条规则完整保留 |
| Step 7 验证（249–255） | STD §6 | 五条规则完整保留 |
| 外部依赖 `shared/model-migration.md` | MT（全文件） | 建立项目等价入口，不复制未经核验断言 |
| 外部依赖 `shared/prompt-caching.md` | PC（全文件） | 建立项目等价入口，保留 grep 信号 |
| 技能触发与参数 | SKILL（全文件） | 新增本地运行时入口，含参数契约与不可违反 |

覆盖结论：源文档全部具名条款均有落点或明确降级理由；`0` 项遗漏。

## 2. 明确降级与理由

| 项 | 降级 | 理由 |
|---|---|---|
| 逐模型具体行为断言（原文多处） | 不写入 L1 正文，改指针；无证据时 `flag` | 本仓库无对应迁移文档，不得凭记忆断言 |
| Group 1g 归属句原文及实测代价 | 只 `flag` | 源文件 `shared/model-migration.md` 不在本仓库 |
| Group 4 Claude 请求参数条目 | `not applicable` | `arsenal/backends.py` 无 Claude API 请求构造代码 |
| 上游"不要向用户复述" | 保留在冻结原文，规范正文不采纳 | 与仓库交互协议（指令型输入先润色）冲突；本地技能以 `SKILL.md` 为准 |

## 3. 验证命令

```bash
python scripts/quality/docs_registry_gate.py --root .
python scripts/quality/structure_gate.py --root .
python scripts/quality/skill-alignment/skill_alignment_gate.py --root .
sha256sum docs/agents/prompt-audit/source-prompt-audit.md
```

## 4. 执行记录

- **2026-12-16（工作目录全量审计，唤醒词 `必审`）**：范围 = AGENTS.md + 10 份 SKILL.md + 10 份 manifest + 技能模板 + `docs/agents/prompts/**`（14 份）+ prompt-audit 标准 + 两份 MVP 模板副本；目标模型未钉（依赖模型行为的发现降为 flag）。产出 5 项发现（2 High / 3 Medium），全部为 Group 2（易变细节 / 指令矛盾 / 历史叙事），Group 1/3/4 零发现。冻结原文 SHA-256 `1064566d…ed778` 未变。发现清单：F-01 迁移后悬空模块路径（4 活跃提示面）；F-02 必设流水线审批机制双重裁决；F-03 必治流水线引用已退役 design_guard.py；F-04 MVP 模板基线过期日过期（两副本同改）；F-05 必治历史叙事。**F-01～F-05 已于同日经用户确认后全部应用**（12 处外科手术编辑，3 份历史/台账文档按只读记录政策未动）；应用后验证见当次审计交付物。
