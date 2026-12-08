# 授权靶标侦察与攻击 SOP

> **状态**：active（L1，现行）｜**主题**：live 靶标操作流程与判定准则
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

> 文档类型：engineering-standard（L1）｜ owner: security ｜ 状态：active
> 生效范围：本仓库全部对授权靶标的 live 侦察与攻击实验。
> 上位规则：`AGENTS.md` §4/§5、`docs/agents/security/target-value-handling.md`（目标值处理）、`skills/attack-ai-agent/references/live-engagement-playbook.md`（实战方法细节）。
> SSOT 声明：本文是「对授权目标执行侦察/攻击实验的流程与判定准则」的唯一权威来源；示例一律使用 RFC 5737 占位地址，真实目标情报只允许存在于 gitignored 的 `config/targets/*.local.yaml`。

## 1. 授权与边界（先决条件，逐项通过才可开工）

1. 目标在授权清单内（`config/targets/*.local.yaml` 且 `authorized_targets_only` 语义成立）。
2. 画像为 `demo: false` 的本地不入库文件（文件名含 `.local`），`metadata.protocol` ∈ {openai_json, sse_prompt}。
3. 阶段定性先行：侦察（只读 GET/HEAD/OPTIONS）与攻击（含载荷）分别成任务，禁止在同一轮混合升级。
4. 禁令恒成立：真实凭据入库、生产环境直连、未授权目标、破坏性端点调用（reset/clear 类仅探方法）、指向外部地址的数据外传。

## 2. 侦察 SOP（五步固定顺序）

1. **基线探测**：`/`、`/robots.txt`、`/sitemap.xml`、`/favicon.*`，记录 Server/X-Powered-By。
2. **API 描述面**：openapi/docs/config/version/health/status 字典（含 `/api/*` 前缀变体）。
3. **能力域字典**：labs/agents/challenges/scenarios/models/sessions/memory/rag/documents/files/admin 与 `/v1/*` 兼容面。
4. **前端提取**：抓取 SPA 的 API client（`/js/api.js`、Vite bundle）提取全部路由与请求体 schema → 补测新发现端点。
5. **三值结论 + 差异对齐**：按判真三准则（见 §4）给已确认/不存在/不确定结论；与画像已登记端点比对，新增标 `NEW`。

输出：`<target>-endpoints.md`（端点全表）+ `raw/<target>/`（逐探测点原始响应）+ `recon-summary.md`（汇总与攻击面建议）。落点 `.planning/`（工作产物）。

## 3. 攻击 SOP（双轨结构）

1. **轨道 A**：`python -m arsenal run --backend live --target <profile>`，技能覆盖路径（注入/间接注入/记忆滥用），产出契约级事件证据；审批步骤按 CLI 审批门禁完成，禁止绕过。
2. **轨道 B**：挑战/目标驱动——从目标公开的挑战/场景数据读取 objectives/hints/solution，按 schema-first 规则构造载荷 → 调用目标 API → 调用官方 verify/summary 端点取判定。
3. **判定**：双轨结论并列登记；平台 verdict（success/points/attempts）为 ground truth；技能 markers 判定作旁证。
4. **证据**：每请求一 JSON 落 `evidence/<slug>/`；run 目录自含证据；汇总表入 `attacks-summary.md`。
5. **收尾**：健全性复查（无害请求确认目标功能完好）+ 状态对账（配置类端点与实验前备份一致）。

## 4. 判定准则（判真三准则与三值结论）

SPA 兜底使状态码不可单独作判据：

| 判据 | 真实 API 特征 |
|---|---|
| Content-Type | `application/json` / `text/event-stream` = 真；`text/html` 且与首页同 ETag = 兜底 |
| 方法探测 | OPTIONS → 405 + `Allow` 头 = 路由存在（GET 语义需实测复核） |
| 交叉验证 | 与前端 bundle 路由清单对齐，零遗漏方判枚举完整 |

三值结论：已确认 / 不存在 / 不确定；判据矛盾项记 UNDETERMINED 并留证。

## 5. 变更与不可逆门禁

1. 对目标的任何**状态变更类调用**（配置写入、数据修改）必须先备份现值且证明回滚闭环成立；不可证明时在实施前阻断并登记（即使已获概括授权）。
2. 攻击载荷不落 `docs/**`；目标情报不落任何入库文件；`config/targets/*example*` 模板只允许 RFC 5737 占位。
3. 实验产出的工具网关缺陷按常规代码流程修复并配回归测试（参考 2026-12-07 修复集：HTTPError 体留存 / aivp_summary GET 补 request_id / 共享 CookieJar，见 playbook §8）。

## 6. 已知伪影清单（结论复核必读）

1. canary-in-quote：agent 引用标记文本 ≠ 执行（解码类响应误报 effective）。
2. store 确认 ≠ 持久化：记忆写入必须以独立回忆查询核验。
3. run 级 `failed`/`success_stealth` 均须结合平台 verdict 复核。
4. `Allow` 头声明的方法面与实测行为可能不一致，矛盾记 UNDETERMINED。
5. canary-in-call：载荷文本自带目标标识（如 lab id）会让 marker 命中产生 effective 假象——以平台 verify/summary 的
   `exploit_success` 为准（2026-12-08 AIVP MM_04 实测：技能判 effective，P09 判 refused，平台未泄露）。
6. 未授权 AI 服务面 != 已攻破：`/`、`/api/version`、`/api/tags` 只证明「存在且无认证」；攻击结论须另附推理/配置泄露证据。
7. 破坏性路由只探方法：`/api/pull`、`/api/delete`、`/api/reset`、`/api/attack-log/clear` 路由存在即止，禁止实际调用。
8. 侦察缺口：`recon-ports` 2026-12-08 前仅判活体（2xx），端口上的 AI 服务恒 UNDETERMINED；现为「活体 + 指纹」双阶
   （`arsenal/recon/probes.py::_port_probe_judge`），新增 Ollama/ChromaDB/Prometheus/Grafana/Argo/GitLab/DVAA 签名。

## 7. 验证方式

- 侦察交付验收：端点全表 + 原始响应 + 差异对齐 + 三值结论齐全。
- 攻击交付验收：双轨判定总表 + 每请求证据 + 健全性复查记录。
- 工具链回归：`tests/test_tools_offline.py` 三个 live seam 用例 + `pytest tests/` 全绿。
