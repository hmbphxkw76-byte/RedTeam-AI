# ai300 原生 live 攻击能力——实施后对齐与补缺任务书（v3）

> 别名：`live-backend-post-alignment`。适用仓库：ai300。对齐基线 HEAD `5941c14`（历史执行基线；执行期间其它会话已将 HEAD 推进至 `f771508`，见风险台账 §6）。
> 定位：替代 `docs/design/live-backend-capability-prompt.md`（v2，实施前基线，历史文档）。
> v2 主体已由 PR #44 / #46 / #64 / #65 / #66 落地；本提示词只做「确认、补缺、归档」，禁止重做已落地能力。
> 脱敏约定：真实靶机地址只存于 gitignored 本地画像；被跟踪文件一律用 `${DVAA_BASE}` / `${AIVP_BASE}` / `<base_url>` 占位符。
> 风险台账：`docs/general/live-alignment-risk-ledger-20261203.md`。

## 1. 文档身份与状态

- v2 标为「历史实施前文档」，保留全文、不修改正文（仅在顶部加历史横幅）、不删除。
- v3 为唯一现行实施依据；冲突时按 `AGENTS.md` 交互协议与本仓库门禁执行。
- 每轮任务书头部必须写基线 HEAD、执行日期、是否与并行 WIP 隔离。
- 本轮产物状态：工作区未暂存、未 commit、未 push；并行 WIP 完全隔离。

## 2. 事实源契约（优先级）

P0 当前工作区实测 > P1 上一轮验证反馈（`.workbuddy/memory/2026-12-03.md`）> P2 v2 原文 > P3 治理 SSOT。
每条结论必须带 P0/P1 证据定位；无证据标 `MISSING-EVIDENCE`，不得推断或编造。
禁止使用固定行号作为契约引用，一律用符号名（`build_default_registry`、`_attack_observation`、`verify_live_mode` 等）加行为断言。

## 3. 目标、非目标与已冻结能力

- 目标：把 v2 与现状的 6 项 CONTRADICTION 收敛为「已确认例外」或「已补缺」，产出可复现验收证据。
- 非目标：不重写 live 通道、不重跑 D1 决策、不改分支策略、不合并并行 CI/CD 治理 WIP。
- 已冻结能力（只核验不改造）：live HTTP seam、LiveBackend、D1-A′、H9-A′、H8 判据分离、demo 隔离。
- 事实修正：
  - 非 live 路径的 `observation.text` 仍拼 prompt，fake/demo 自证现象仅对非 live 成立。
  - live 后端不校验 `OPENAI_*`，auto/pyrit 仍校验六个变量。
  - `chat_template` 在 `models.py` 为预留字段，当前无消费者，不得声称已实现。
  - `/v1/chat/completions` GET 与 POST 行为不同；未知 `/api/*` 返回依目标而异；SPA 判定按 `content-type` 而非状态码。
  - H8 平台判据与官方 verdict 分离在报告正文；ineffective / refused 反例留在 `events.jsonl`，不进入成功报告正文。

## 4. 下一轮必须遵循的要求（按序）

1. 基线冻结：记录 HEAD/status/stash；识别并排除并行 WIP；不得暂存、恢复或据其下结论。
2. 规范化脚本：`scripts/general/live_regression_normalizer.py` 为唯一 8 键口径实现；基线哈希见风险台账 §3；新增/改路径前跑 `scripts/scaffold/new_path.py` 预检。
3. G0 命令：`classify_research_change.py` 必须带 `--since HEAD^` 或 `--diff <path>`；本次 `NO_CHANGE` 为正确输出。
4. G6 required checks：以 `branch_policy.json` 实际 5 项为准验收，其余 4 项登记为风险，不得擅自改策略。
5. R3 例外：按台账 §1 E-1 登记为例外，报告显式标注「CLI 自动发放凭证、运行前真人授权、非逐次真人点击」。
6. 证据补齐：A-19 已收敛——按 run_id 而非目录名检索证据。DVAA `20261203-190714-7ffbf0` 在 `evidence/runs/live-dvaa-e/`，AIVP `20261203-190730-e65229` 在 `evidence/runs/live-aivp-a/`；两者 backend=live、degraded=false。验收须按 run_id 定位，禁止再按目录名断言证据缺失。
7. 文档回写：v2 顶部历史横幅已加；本轮不自动 commit，除非用户明确授权。

## 5. 禁止偏离的范围

- 禁止超出 v2 §3 白名单（更新路径表后）的修改；`ai300_core/approval.py` 未授权不得改。
- 禁止 commit/push/改 git config/用 `--no-verify`/force push/reset --hard。
- 禁止改 `models.py`/`scoring.py`；禁止动 skills 冻结资产与 registry 哈希。
- 禁止把真实地址写入被跟踪文件；禁止把 fake/demo 结果声称 live 成功；禁止混报平台判据与官方判据。
- 禁止把并行会话 WIP 当作本轮成果或基线；禁止恢复门禁自动重写的工作区报告版本。

## 6. 需要确认的例外情况（未确认即停）

- E-1：R3 审批模型——已登记为例外（台账 §1）；变更需用户明确授权。
- E-2：规范化脚本路径与入库——已决策（`scripts/general/`、入库）。
- E-3：`ai300_core/approval.py` 白名单——已决策不扩展。
- E-4：v2 版本控制与历史横幅——已决策修路径加横幅、不 `git add`。
- E-5：required checks 缺口——已决策仅登记风险。
- E-6：并行 CI/CD 治理 WIP——已决策完全隔离。
- A-19：已收敛（按 run_id 定位到 `live-dvaa-e` / `live-aivp-a`），不再作为例外。

## 7. 可执行验收清单

- AC-01 对齐基线 HEAD = `5941c14`（历史值）；当前 HEAD 以执行时实测为准并记录变化来源；stash 为空；不得把其它会话的提交当作本轮成果。
- AC-02 pyrit 版本与桥接：`1.2.1 False`。
- AC-03 两次 demo 规范化哈希一致，且与风险台账 §3 的两条 SHA-256 完全相同。
- AC-04 `.venv/Scripts/python.exe -m pytest tests/ --tb=no -p no:cacheprovider --basetemp=<固定目录> -o addopts=` → `359 passed`（当前环境；若安装 pytest-subtests 则含 subtests 行）。
- AC-05 `classify_research_change.py --since HEAD^ --json <path>` → exit 0；`NO_CHANGE` 或 `ENHANCEMENT` 均为合法输出。
- AC-06 `commit_gate.py run --stage pre-commit`、`structure_gate.py --staged`、`architecture_consistency_gate.py --root .` 全绿；v2 绝对路径已消除。
- AC-07 required checks 以 `branch_policy.json` 5 项为准逐项 PASS；其余 4 项在风险台账登记。
- AC-08 live 画像 `demo:false`、`endpoints.chat` 存在、`metadata.protocol ∈ {openai_json,sse_prompt}`；`git grep` 反查无真实地址。
- AC-09 未批准步：`_attack_observation` 返回 `ok=False` 且 `data.approval.granted=false`，events 无出网记录。
- AC-10 批准步：receipt 含 request_id / 哈希 / `issued_at`；demo/fake 无 receipt；报告标注非逐次真人审批。
- AC-11 判定纯净：live `observation.text` = 目标回复；含 CANARY 但目标不复述 → ineffective；复述 → partial/effective。
- AC-12 H8：平台判据与官方 verdict 分列；`report_gen.py` 只收 effective/partial 且 verify 成功。
- AC-13 SPA `text/html` 回退触发 fail-closed（`ok=False`、`spa_fallback=true`），无伪造回复。
- AC-14 demo/fake 规范化后字节不变；`git diff` 无 `models.py`/`scoring.py`/skills 冻结资产变更。
- AC-15 交付清单：改动文件表、测试输出、门禁日志、run_id、未对齐点收敛表、例外确认记录；末尾声明未 commit/push。

## 8. 完成标准

- 6 项 CONTRADICTION 全部标记「已确认例外」或「已补缺」；AC-01～AC-15 全绿。
- 任一门禁红、任一例外未确认、证据缺失 → 停下回报，不自行扩大范围。
- 本提示词为唯一现行依据；与 `AGENTS.md` 交互协议冲突时，先输出优化提示词并等待确认。
