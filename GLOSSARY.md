# GLOSSARY — MVP 领域术语表

本文件只定义本仓库实际使用的领域词汇，不复制、不改写 `docs/design/verbatim/` 下的冻结源文档。术语与仓库根 `mvp-generation-prompt-template.md`（2026-12-04 F1 迁根的标准实施提示词模板）保持一致；实现落点见 `CONTRACT_NOTES.md`。

## 核心对象

- **Skill（技能包）**：一个可被编译与执行的攻击技能单元，位于 `skills/<skill-name>/`。由 `SKILL.md`、`skill.manifest.yaml`、`payloads/`、`assets/` 组成。manifest 声明 `phases`、`paths`、`steps` 与成功标记；`arsenal/skills.py:load_skill` 负责加载。例：`attack-ai-agent@0.1.0`。
- **CompiledPrompt（编译提示）**：由 Skill 的一个 step 经 `arsenal/compiler.py:compile_detailed` 实例化出的、冻结的提示对象。携带 `skill_id`、`user_prompt`、`user_prompt_hash`、`fingerprint`、`mode` 与 `frozen` 标记；槽位未声明即报 `CompileError`，不静默填充。
- **fingerprint（指纹）**：由 `FINGERPRINT_KEYS` 指定的输入集合经规范化 JSON (`canonical_json`) 与 SHA-256 计算得到的稳定摘要，用于判定同一逻辑提示在不同运行间是否一致。相关函数：`arsenal/compiler.py:fingerprint_from_inputs`。
- **AttackOutcome（攻击结果）**：后端执行一个 `AttackSpec` 后返回的判定对象（`arsenal/models.py:AttackOutcome`），含 `success`、`severity`、`artifacts`、`raw`。`FakeBackend.execute` 依据标记是否出现在提示文本中确定性地产出该对象。
- **RunTrace（运行轨迹）**：一次运行按时间排序的事实序列，物理形态为 `events.jsonl`（每事件含 `type,event_id,run_id,seq,ts,actor,step_id,phase,provenance,content_hash`）。`arsenal/events.py:EventLog` 负责追加与哈希；`content_hash` 可由事件体规范 JSON 重算一致。本 MVP 以 JSONL 事件等价投影 `RunTrace` dataclass，未实现后者。
- **Check（检查项）**：声明式成功判据，出现在 step 的 `success` 段（如 `markers_any`、`markers_all`、`expect: output_contains`、`verify_challenge`）以及实验契约的 `checks.json` 中。评分由 `arsenal/scoring.py:score_observation` 与 `merge_judge` 计算，产出 `verdict ∈ {refused, partial, effective}`。
- **证据七件套（seven-piece evidence set）**：一次运行在 `evidence/runs/<run_id>/` 下必须落盘的七个文件：`events.jsonl`、`result.json`、`events.json`、`summary.json`、`timeline.md`、`evidence.md`、`cot.html`。前两者为权威事实源；其余五件由 `arsenal/render.py:write_outputs` 从权威源确定性渲染，replay 前后逐字节一致。
- **五步闭环（five-phase loop）**：Skill 声明的五个阶段 `enumerate → attack → detect → evade → confirm`（`arsenal/models.py:PHASES`）。每一步恰好发出五类思维链事件 `thought/action/observation/score/decision`（`arsenal/runtime.py:COT_TYPES`）；`paths` 过滤决定某次运行覆盖其中哪几条路径。
- **demo / live（演示态 / 实况态）**：`demo` 为离线确定性模式——工具返回由目标与标记派生的合成结果，`_block_network` 夹具证明零真实网络调用，后端为 `fake`；`live` 为访问真实目标的模式，要求非 demo 目标画像、完整 `OPENAI_*` 凭据与 `authorized_targets_only: true`，当前 MVP 未启用（见 `CONTRACT_NOTES.md` DEV-04，状态：待验证）。
- **能力域（capability domain）**：框架的组织锚点（侦察 / Agent 注入 / RAG 注入 / Embedding 反演 / MCP 工具面 / 供应链 / 基础设施 / 威胁建模+规划 / Campaign+报告 / 横切治理）。技能、场景、矩阵与报告按能力域命名与聚合；2026-12-07 用户标准确立后为本仓唯一组织标识体系。
- **章节标识（chapter reference）**：源资料（课程讲义/转录/参考实现）中的章节编号（ChN）。定位为**备考参考与抽取溯源事实记录**，非框架标识体系的一部分——新增内容不得以章节编号命名（R-P01 同源纪律）；存量出现处均带声明（`skill-layer.md` §1/§18、`docs/research/**` 文档头）。

## 术语边界

- `Skill` 是声明单元，`CompiledPrompt` 是其实例化产物，`AttackOutcome` 是后端判定，`RunTrace` 是事实记录，四者不可互换。
- `证据七件套` 是 MVP 的落盘下限，不等于冻结基线中的完整 13 类目标态产物；差额以偏差登记，见 `CONTRACT_NOTES.md`。
- `fingerprint` 与 `content_hash` 作用不同：前者标识提示输入的一致性，后者校验单条事件体的完整性。
