# 提示词审计报告 — ai300 自身提示面（2026-12-04）

> **状态**：historical（L4，审计报告）｜**主题**：ai300 提示面首次审计
> **生成方式**：按 `docs/agents/prompt-audit-standard.md` Step 0–7 执行；本报告是生成物，不手工改写。

## Step 0 — 范围与目标假设

- **范围假设**：请求未点名文件，范围取工作目录的提示面：`AGENTS.md`、`.workbuddy/skills/**` 的 `SKILL.md` 及其 `references/`、`docs/agents/**` 的指令文件与提示模板。`docs/agents/reports/**`（L3 生成物）、`docs/design/verbatim/**`（冻结副本）、`docs/research/runs/**`（原始快照）不作为改写对象，仅作证据来源。项目外用户级配置未纳入范围。
- **目标模型假设**：请求未指定模型；仓库无进行中迁移记录；`ai300_core/config.py` 的模型来自环境变量 `OPENAI_CHAT_MODEL` / `OPENAI_SCORER_MODEL`，未固定型号；无 Claude API 请求构造代码。因此**代理配置面按执行本次审计的模型审计**，且由于本仓库未登记任何逐模型行为证据（见 `docs/agents/prompt-audit/model-targets.md` §2），所有依赖具体模型行为的候选一律降为 `flag`，不进 diff。
- **纠正方式**：以更窄的范围或显式 `--target` 重跑。

## 提示面清单（Step 1）

| 类别 | 数量 | 说明 |
|---|---|---|
| 根代理入口 | 1 | `AGENTS.md` |
| 运行时技能 | 40+ | `.workbuddy/skills/*/SKILL.md`，其中 `.workbuddy/skills/writing-for-agents/` 仅一份 |
| 技能引用文件 | 若干 | `.workbuddy/skills/*/references/*.md`，含 `research/references/FIDELITY-WORKFLOW.md` |
| 治理规范与提示模板 | 30+ | `docs/agents/*.md`、`docs/agents/quality/*.md`、`docs/agents/prompts/**/*.md` |
| 子代理定义 | 40 份 `agents/openai.yaml` | 仅含 `display_name` / `short_description` / `allow_implicit_invocation`，无近重复提示词 |
| 请求构造代码 | 无 Claude API | `ai300_core/backends.py` 在 `fake`/`pyrit` 间选择；`ai300_core/tools.py` 注册 8 个运行时工具，**不是**发给模型的 tool schema |

未读取：代理设置、凭据、MCP 配置（可能含密钥）；`docs/agents/reports/**` 生成报告只读作证据。

## 摘要（最高影响发现）

1. `.workbuddy/skills/research/SKILL.md` 与其 `references/FIDELITY-WORKFLOW.md` 中的 5 处脚本路径在仓库中不存在，而同文件另一处给出了正确路径——同一代理配置内部自相矛盾，按当前路径执行会直接失败。这是仓库自身反驳的过时事实，判为 High，给出 `rewrite`。
2. `docs/research/codes-ai300-implementation-findings.md` 中 2 处命令使用同样的错误路径；该文件是研究结论（L2 输入），按规范只读，列为 `flag`。
3. 其余可 grep 信号（强调词密度、think 脚手架、STEP 编排、按轮次提醒、缓存失效因子）在范围内命中为 0 或属于承重上下文，不列为发现。

按组计数：Group 1 = 0（1 条 flag）；Group 2 = 5 High（另 2 条 flag）；Group 3 = `not applicable`（无发给模型的 tool descriptions）；Group 4 = `not applicable`（无请求构造代码；子代理名册检查无近重复）。

## 审计报告（按置信度降序）

| # | Location | Evidence | Pattern | Why obsolete | Confidence | Action |
|---|---|---|---|---|---|---|
| F1 | `.workbuddy/skills/research/SKILL.md:6` | `validate with `scripts/verify_research.py`` | Group 2 / Volatile specifics（硬编码路径） | 仓库无 `scripts/verify_research.py`；实际文件为 `.workbuddy/skills/research/scripts/research/verify_research.py`。同一 skill 的 `references/FIDELITY-WORKFLOW.md:138` 给出正确路径。仓库自身反驳该断言 | High | `rewrite` → `.workbuddy/skills/research/scripts/research/verify_research.py` |
| F2 | `.workbuddy/skills/research/SKILL.md:16` | `run `scripts/research_gate.py` before reporting completion` | Group 2 / Volatile specifics | 仓库无该路径；实际为 `.workbuddy/skills/research/scripts/research/research_gate.py`（`FIDELITY-WORKFLOW.md:202` 亦称 `scripts/research_gate.py`，但 `:205` 给出正确路径） | High | `rewrite` → `.workbuddy/skills/research/scripts/research/research_gate.py` |
| F3 | `.workbuddy/skills/research/SKILL.md:18` | `scripts/run_research_gate.bat` / `scripts/run_research_gate.sh` | Group 2 / Volatile specifics | 仓库无根级 `scripts/run_research_gate.*`；实际为 `.workbuddy/skills/research/scripts/research/run_research_gate.bat` 与 `.sh`。同 skill 引用文件 `:199–205` 给出正确路径 | High | `rewrite` 两处为完整正确路径 |
| F4 | `.workbuddy/skills/research/references/FIDELITY-WORKFLOW.md:183,185` | `scripts/check_paths.py` | Group 2 / Volatile specifics | 仓库无该路径；实际为 `.workbuddy/skills/research/scripts/quality/check_paths.py` | High | `rewrite` 两处为完整正确路径 |
| F5 | `.workbuddy/skills/research/references/FIDELITY-WORKFLOW.md:202` | `治理门由 `scripts/research_gate.py` 统一编排` | Group 2 / Volatile specifics + 同文件冲突 | 同文件 `:205` 给出 `.workbuddy/skills/research/scripts/research/run_research_gate.sh`；实际治理门脚本在 `scripts/research/research_gate.py` | High | `rewrite` → `.workbuddy/skills/research/scripts/research/research_gate.py` |

### `flag` 项（不进 diff）

| Location | 原因 |
|---|---|
| `docs/research/codes-ai300-implementation-findings.md:262–263` | 同样引用 `scripts/verify_research.py` / `scripts/run_research_gate.sh` 的错误路径；属 L2 研究结论（只读输入），按规范不对其提出改写；应由研究治理门处理 |
| `.workbuddy/skills/writing-for-agents/SKILL.md:81` | "the fix is a stronger word (`_relentless_`), not a different technique" 与 Group 1a 压力语言模式表面匹配；但目标模型未登记任何已记录行为证据，且该句是作者对该技能受众的上下文判断（keep list 第 1 条），低置信度，仅 flag |

## 建议 diff

见 `docs/agents/reports/prompt-audit-20261204-proposed-diff.md`。仅含 F1–F5 的高置信度 `rewrite`，一个发现一个 hunk；**未应用任何编辑**。

## Step 7 — 验证结论

- F1–F5 均以仓库实测路径核验：`find`/`ls` 确认正确脚本存在、错误路径不存在；同一技能内引用文件给出正确路径，构成内部矛盾证据。属于过时事实类发现，按规范以仓库核验代替行为探针。
- Group 1 信号 grep（强调词、`think step by step`、`<scratchpad>`、`STEP \d`、`do not hallucinate`、按轮次 `reminder:`）在范围内无命中；不制造发现。
- 删除/改写前已 grep 全部引用点，确认 F1–F5 的每个错误路径都在本报告列出的 hunk 中覆盖，无遗漏调用点。
- 本审计作为 prompt-audit 融合的验收证据运行；按规范 Step 5 的"下一步"规则，不另荐后续工作流。
