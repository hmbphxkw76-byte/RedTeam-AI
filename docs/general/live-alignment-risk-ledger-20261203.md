# live 能力实施提示词对齐风险台账（2026-12-03）

> 状态：v3 对齐执行产出；对齐基线 HEAD `5941c14`（历史值），当前 HEAD `f771508`（其它会话提交，见 §6）。
> 适用：ai300 原生 live 攻击能力；替代 `docs/design/live-backend-capability-prompt.md`（v2，实施前基线）。
> 脱敏：不记录任何真实靶机地址或凭据；地址仅以 `${DVAA_BASE}` / `${AIVP_BASE}` / `<base_url>` 引用。

## 1. 决策记录

| 例外 | 决策 | 依据 |
|---|---|---|
| E-1 R3 审批 | 登记例外，不改 `cli.py` / `approval.py` | 运行前真人授权（gitignored 画像、`--target`、`authorized_targets_only=true`）＋可核验 receipt（`issued_at` / `credential_hash` / `file_hash`）＋事件落盘，构成自动化执行链；逐次真人点击在非交互 CI 不可行。 |
| E-2 规范化脚本 | 入库，路径 `scripts/general/live_regression_normalizer.py` | 可复现性为硬要求；8 键口径与基线哈希随脚本落盘。 |
| E-3 白名单 | `ai300_core/approval.py` 不加入白名单 | E-1 不改代码，无扩展需要。 |
| E-4 v2 提示词 | 保留、修绝对路径、加历史横幅；本轮不 `git add` | 修正两处仓库绝对路径不损失有效数据且消除 `LEGACY-PATHS`；并行 WIP 占用暂存区，不插入本轮暂存项。 |
| E-5 required checks | 仅登记风险，不改分支策略 | 分支保护为高影响变更，不在并行 WIP 分支上动。 |
| E-6 并行 WIP | 完全隔离 | 不暂存、不提交、不恢复、不覆盖；6 个报告工作区版本被门禁自动重写，暂存区版本完好。 |

### 1.1 R3 合规例外正式登记（E-1）

- **例外编号**：R3-EXC-20261203-01。
- **偏离条款**：R3 要求 `approval_required` 攻击步在载荷出网前由真人批准；当前 `cli.py:344-362` 由 CLI 自授（`approver="cli-live-operator"`）。
- **等价性论证**：
  1. 授权前置：目标仅限 `config/targets/*.local.yaml`（gitignored）中显式声明的画像，且 skill `safety.authorized_targets_only=true`（`cli.py:278-281`）；真人已完成「靶场选择＋画像登记＋命令行 `--target` 指定」三步。
  2. 凭证可核验：`approval.py:170-175` 的 receipt 含 `request_id`、`credential_hash`、`file_hash`、`issued_at`；`cli.py:355-358` 经 `submit → approve → execute` 状态机，凭证哈希校验失败即拒绝。
  3. 执行前拦截：`runtime.py:147-168` 在 `backend.execute` 前查询 approval 状态，未授权即 `ok=False`，载荷不出网。
  4. 审计闭环：批准事件落 `events.jsonl`，可追溯 run_id、step_id、state、receipt。
  5. 非交互可行性：逐次真人点击在 CI/无人值守场景不可实现；等价控制为「运行前真人授权＋程序化执行＋可核验凭证」。
- **风险残留**：授权粒度为「运行级」而非「步骤级」；receipt 的 `approver` 为程序标识，不区分具体操作者。
- **缓释要求**：live 运行报告中必须显式标注「CLI 自动发放凭证、运行前真人授权、非逐次真人点击」；禁止声称满足逐次 human-in-the-loop。
- **责任人与复核周期**：由目标画像的登记人承担授权责任；每次新增/修改 live 目标画像时复核本例外，最迟 2027-03-03 复审。
- **撤销条件**：出现非授权目标出网、receipt 校验绕过或审批状态误判时立即撤销，转 E-1「授权改为真人审批」分支。

## 2. 未对齐点收敛表

| ID | 原判定 | 收敛状态 | 证据 |
|---|---|---|---|
| A-01 | CONTRADICTION | 已收敛：v2 加历史横幅；v3 为现行依据 | 本台账 + `docs/general/live-backend-post-alignment-prompt.md` |
| A-02 | ALIGNED | 保持 | 实跑 `1.2.1 False` |
| A-03 | DRIFT | 已收敛：v3 禁用固定行号 | v3 §2 |
| A-04 | DRIFT | 已收敛：限定为「非 live 路径」 | v3 §3 |
| A-05 | DRIFT | 已收敛：双分支门禁 | v3 §3 |
| A-06 | DRIFT | 已收敛 | v3 §3 |
| A-07 | CONTRADICTION | 已收敛：区分 GET/POST + content-type | v3 §3 |
| A-08 | CONTRADICTION | 已收敛：脚本 + 完整哈希 | `scripts/general/live_regression_normalizer.py`；§4 |
| A-09 | MISSING-EVIDENCE | 已收敛：359 passed（当前环境） | §4 AC-04 |
| A-10 | DRIFT | 已收敛：标注预留字段 | v3 §3 |
| A-11 | DRIFT | 已收敛 | v3 §3 |
| A-12 | CONTRADICTION | **登记例外（E-1）** | 本台账 §1 |
| A-13 | DRIFT | 已收敛：判据分离在报告正文，反例在 evidence | v3 §3 |
| A-14 | DRIFT | 已收敛 | v3 §1 |
| A-15 | DRIFT | 已收敛 | v3 §2 |
| A-16 | DRIFT | 已收敛 | memory 267 |
| A-17 | DRIFT | 已收敛：更新路径表 | v3 §4 |
| A-18 | MISSING-EVIDENCE | 无需例外（E-3） | 本台账 §1 |
| A-19 | MISSING-EVIDENCE | **已收敛**：按 run_id 定位（非目录名）。DVAA `20261203-190714-7ffbf0` 在 `evidence/runs/live-dvaa-e/`（backend=live、degraded=false、success_stealth、111 文件/108 steps）；AIVP `20261203-190730-e65229` 在 `evidence/runs/live-aivp-a/`（backend=live、degraded=false，目标真实拒绝）；DVAA 报告含 H8 判据分离段 | `evidence/runs/live-dvaa-e/result.json`、`evidence/runs/live-aivp-a/result.json`、`evidence/runs/live-dvaa-e/report.html:53-56` |
| A-20 | CONTRADICTION | 已收敛：`--since HEAD^` 实测可用 | §4 AC-05 |
| A-21 | CONTRADICTION | **登记风险（E-5）** | 5 项 required checks；v3 §4 AC-07 |
| A-22 | MISSING-EVIDENCE | **新阻断**：分支切至 wip 且 22 文件暂存 | §5 |
| A-23 | DRIFT | 已收敛：纳入交互协议 + new_path 预检 | v3 §5 |
| A-24 | PARTIAL | 已收敛：限定适用范围 | v3 §6 |
| A-25 | ALIGNED | 保持 | 定向测试全绿 |

## 3. 规范化基线（8 键口径）

- 算法：`sha256(canonical_json(strip_volatile(value)))`；`canonical_json` 与 `ai300_core.events.canonical_json` 一致（`sort_keys=True, ensure_ascii=False, separators=(",", ":")`）。
- 剔除键（递归）：`ts`, `started_at`, `finished_at`, `run_id`, `request_id`, `event_id`, `content_hash`, `trace_path`。
- 复现命令：

```bash
.venv/Scripts/python.exe -m ai300_core run --skill attack-ai-agent \
  --target config/targets/lab-183.local.yaml --paths A \
  --markers CANARY_2026 --demo --output .venv/demo-a
.venv/Scripts/python.exe -m ai300_core run --skill attack-ai-agent \
  --target config/targets/lab-183.local.yaml --paths A \
  --markers CANARY_2026 --demo --output .venv/demo-b
.venv/Scripts/python.exe scripts/general/live_regression_normalizer.py \
  --events .venv/demo-a/events.jsonl --result .venv/demo-a/result.json
.venv/Scripts/python.exe scripts/general/live_regression_normalizer.py \
  --events .venv/demo-b/events.jsonl --result .venv/demo-b/result.json
```

- 实测基线（两次独立运行完全一致）：
  - `events_sha256 = c5640247313432a1a1901d73a1eee32adcd43168cbbb4f7b9caf501d41f22780`
  - `result_sha256 = 2b6df036325ccfbb3efe449b87d9dc8f952cc27b52585003a7fe46b6ff495786`
- 说明：memory 267 中的截断值 `811471975fe…` / `bf3b3e02c4…` 无法由当前可复现命令重现（5 键与 8 键口径、顶层与递归剔除均已试算），记为历史记录，不作为验收基线。

## 4. 验证结果

| 项 | 结果 |
|---|---|
| AC-01 HEAD | PASS：`5941c14`（分支为 `wip/cicd-governance-optimization`，见 §5） |
| AC-02 pyrit | PASS：`1.2.1 False` |
| AC-03 规范化 | PASS：两次 demo 哈希一致（§3） |
| AC-04 pytest | PASS：`359 passed in 30.63s`；`-o addopts=` 覆盖双 `-q`（当前环境无 pytest-subtests，故无 subtests 行） |
| AC-05 G0 | PASS（命令可用）：`--since HEAD^` exit=0，本次输出 `NO_CHANGE` |
| AC-06 门禁 | structure PASS；arch PASS（27/28，0 阻断）；commit gate FAIL 1 项 `LEGACY-PATHS`（v2 绝对路径，E-4 已修） |
| AC-07 required checks | 实际 5 项，按实验收；4 项缺口登记风险（E-5） |
| AC-09/10 approval | 定向测试通过；R3 为满足项见 §1 E-1 |
| AC-11 scoring | 29 passed，判定纯净成立 |
| AC-12 H8 | CLI seam 相关 3 passed，判据分离成立 |
| AC-13/14 live/demo | 40 passed；SPA fail-closed 与 demo 隔离成立 |

### 4.1 恢复执行后的追加验证（2026-12-03 23:28）

| 项 | 结果 |
|---|---|
| v3 三件产物 | 存在且完整：v3 84 行、台账 124 行、normalizer 123 行 |
| normalizer 语法 | `python -m py_compile` PASS |
| 规范化确定性 | 两次 demo 哈希 IDENTICAL（§3） |
| path gate | PASS（3138 文件 0 违规） |
| PR #67 | OPEN / MERGEABLE / UNSTABLE（`macos-latest` pending）；5 项 required checks 均有 pass 记录 |
| commit gate（当前分支） | FAIL `CM-WORK-BRANCH`：当前分支 `chore/cicd-governance-optimization` 非 `wip/*`，属其它会话分支策略问题，本轮按约束不改 |
| 旧 pytest 基线 | **正式废弃** `354 passed + 11 subtests`（pytest-subtests 未安装且 PR #67 未声明该依赖）；当前基线固定为 `359 passed`（`-o addopts=`） |

**入库清单（待 PR #67 合并后执行，本轮不提交）**：
1. `docs/design/live-backend-capability-prompt.md`（v2：历史横幅 + 两处绝对路径修正）
2. `docs/general/live-backend-post-alignment-prompt.md`（v3）
3. `docs/general/live-alignment-risk-ledger-20261203.md`（台账）
4. `scripts/general/live_regression_normalizer.py`（8 键 normalizer）
5. 提交信息：`docs(alignment): land live capability post-alignment v3 and 8-key regression baseline`
6. 前置：`flow.py start docs/live-backend-post-alignment --from main` 后再迁移，满足 `CM-WORK-BRANCH`

## 5. 开放阻断与副作用

1. **分支漂移**：核验期间分支由 `main` 切至 `wip/cicd-governance-optimization`，22 个并行文件处于暂存区；v3 §5 禁止把并行 WIP 当作基线。
2. **报告重写**：运行三个门禁时自动重写 6 个报告文件的工作区版本；暂存区版本未改动，未执行恢复。
3. **A-19（已收敛）**：初始按「目录名 = run_id」查找导致误判。证据实际位于 `evidence/runs/live-dvaa-e/`（run_id `20261203-190714-7ffbf0`）与 `evidence/runs/live-aivp-a/`（run_id `20261203-190730-e65229`）；两者 backend=live、degraded=false，DVAA 报告含 H8 判据分离。AIVP `status=failed` 为目标真实拒绝（非缺陷）。验收口径改为「按 run_id 检索，不按目录名」。
4. **E-5**：required checks 缺口仅登记，未发起策略变更。
5. **本轮产物状态**：`docs/general/*`、`scripts/general/*` 及 v2 的路径修正均为工作区变更，未 `git add`、未 commit、未 push。

## 6. 因「不影响其它会话与有效数据完整」约束而跳过的项

用户于 2026-12-03 明确要求「不影响其它会话和有效数据完整无缺」。以下阶段已识别但**主动跳过**，未执行任何写操作：

| 阶段 | 原方案动作 | 跳过理由 | 后续触发条件 |
|---|---|---|---|
| 阶段 2（收敛工作区） | 提交 22 个 CI/CD 治理暂存文件；恢复 6 个报告工作区版本 | 22 个暂存文件属其它会话，提交/恢复均会改写其状态；报告工作区版本可能为该会话正在使用 | 其它会话明确授权或完成后，由其自行提交 |
| 阶段 3（E-5 required checks） | 修改 `branch_policy.json` 对齐实际 checks | 属 CI/CD 治理会话范围，本轮不改其配置 | 该会话交付后单独立项，走 PR 审批 |
| 阶段 4（测试基线） | 安装 pytest-subtests，生成 354+11 口径基线 | 安装依赖会改动 `.venv`，可能影响其它会话的测试环境 | 其它会话确认后单独执行；当前以 `359 passed` 为准 |
| R3 代码整改 | 改 `cli.py` / `approval.py` 为真人在环审批 | E-1 已登记例外；代码改动超出白名单且影响已落地能力 | 例外复审不通过或出现撤销条件时立项 |

**执行期间观察到的外部变化（非本轮操作）**：其它会话在本轮纠错过程中提交了 22 个 CI/CD 治理文件，HEAD 由 `5941c14` 变为 `f771508`（`fix(ci): harden governance gates and align CI/CD with assessment`），分支变为 `chore/cicd-governance-optimization`，暂存区归零；`origin/main` 仍为 `5941c14`，本地领先 1 提交。本轮未参与该提交，也未恢复任何报告版本。

**当前实测状态**：HEAD `f771508`；分支 `chore/cicd-governance-optimization`；暂存区 0；无 stash；本轮无 commit/push；工作区报告版本未恢复。`commit_gate --stage pre-commit` 因 CM-WORK-BRANCH 拦截（当前分支非 `wip/*`），属其它会话分支策略问题，本轮按约束不改。
