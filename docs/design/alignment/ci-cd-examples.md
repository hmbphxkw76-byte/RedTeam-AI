# CI/CD 配置示例与落地说明

本目录给出已在本仓库启用的三处集成点：本地 pre-commit、GitHub Actions（push/PR/release）与一键脚本。所有节点统一执行 `design_alignment.py verify --root .`，该命令**不改写工作区**；非零退出即阻断。

## 1. 本地提交门：`.githooks/pre-commit`

已执行 `git config core.hooksPath .githooks` 启用。核心逻辑：

```sh
if git diff --cached --name-only | grep -Eq '^(docs/research/|docs/design/|\.workbuddy/skills/research/scripts/design_alignment\.py|docs/design/alignment/)'; then
  python .workbuddy/skills/research/scripts/alignment/design_alignment.py verify --root .
  status=$?
  if [ "$status" -ne 0 ]; then
    echo "[design-alignment] 拦截提交：报告见 docs/design/alignment/reports/alignment-report.html"
    exit "$status"
  fi
fi
```

为什么用 `verify` 而不是 `run`：钩子在文件暂存后运行；若钩子改写工作区，改动不会自动进入本次提交，会造成 CI 与本地不一致。`verify` 强制开发者先运行 `run` 并一并暂存 registry、design 文档与报告。

新克隆环境启用方式：

```bash
git config core.hooksPath .githooks
```

## 2. GitHub Actions：`.github/workflows/design-alignment.yml`

触发节点：

- `push`：命中 `docs/research/**`、`docs/design/**`、对齐工具/配置/工作流路径；
- `pull_request`：同上路径；
- `release`: `types: [published]`。

关键步骤：

```yaml
- uses: actions/checkout@v4
- uses: actions/setup-python@v5
  with:
    python-version: '3.13'

- name: Verify research → design alignment
  run: python .workbuddy/skills/research/scripts/alignment/design_alignment.py verify --root .

- name: Upload alignment reports
  if: always()
  uses: actions/upload-artifact@v4
  with:
    name: design-alignment-reports
    path: docs/design/alignment/reports/*.{html,md,json}
```

`verify` 失败 → job 失败 → 合并与发布被阻断。报告即使在失败时也会上传，便于定位差异。

**分支保护配置**：仓库 Settings → Branches → Branch protection rules → 目标分支 → Require status checks to pass before merging → 勾选 `Verify research → design alignment` / `design-alignment`。发布流程应将本工作流设为前置检查或 required check。

## 3. 一键脚本

```bash
# POSIX / Git Bash：同步 + 校验
sh scripts/alignment/run_design_alignment.sh

# Windows CMD
scripts\run_design_alignment.bat

# 严格模式（忽略基线，要求 100% 语义覆盖）
sh scripts/alignment/run_design_alignment.sh --strict
```

脚本自动定位仓库根目录，无需手动传参。两者均已实测通过。

## 4. 与既有 `research-gate` 的串联

```
研究产出 → research_gate (G1–G5, 反编造, 覆盖对账)
        → research→design 对齐门 (本流程)
        → 提交 / 合并 / 发布
```

研究治理门的报告 `docs/research/reports/gate-report.md` 被对齐门读取，用于 `DOC-UNREGISTERED` 提示；研究输出未登记不会静默通过。

## 5. 基线策略与严格模式

- 默认模式：已登记存量偏差不阻断；新增偏差、已对齐条目退化、基线到期均阻断。
- 严格模式：`--strict` 忽略基线，要求全部条目语义对齐。适合阶段性质量冲刺或人工验收，不作为当前发布门槛。
- 基线到期：2027-03-01。到期后必须偿还债务并重建基线，否则 `BASELINE-EXPIRED` 阻断全部变更。
- 发布是否启用严格模式由 `policy.json` 的 `strict_mode.release_uses_strict` 控制，当前为 `false`；如需开启，应在发布工作流中使用 `run --strict` 并同步更新本文件。

## 6. 常见失败与处置

| 现象 | 原因 | 处置 |
|---|---|---|
| `HASH-DRIFT` | 改了研究文档但未同步 | 运行 `run`，提交 registry 与 design 文档 |
| `ANN-STALE` | design 第 20 章状态未随校验更新 | 运行 `run` |
| `TGT-MISSING` | 路由目标章节不存在 | 修改 `routing_rules.json` 或在 registry 指定 `targets` 并写 `rationale` |
| `NEW-DEVIATION` | 新研究结论未体现在目标章节 | 在目标章节补设计内容；确需延后则经评审写入基线 |
| `NEW-COVERAGE-LOSS` | 原本对齐的章节内容被删改 | 恢复内容或评审后更新基线 |
| `DOC-UNREGISTERED` | 研究输出未在运行包登记 | 补 manifest.outputs 或 legacy_exemptions.json |

## 7. 研究变更驱动的自动更新流水线

新增 `.github/workflows/research-to-design-sync.yml`，在 `docs/research/**` 发生 push/PR 时触发：

1. `classify` job 调用 `classify_research_change.py --since <base>`，输出 `ENHANCEMENT` / `ARCHITECTURE_CHANGE` / `NO_CHANGE`；
2. `enhancement-sync` job（仅 push，无需人工）调用 `apply_design_sync.py` 自动同步、提交并创建通知 Issue；
3. `architecture-suspend` job（仅 push）调用 `design_guard.py submit` 创建审批请求并立即挂起，**不写入 design**；开发者本人在本地 `approve` 后才执行更新，`reject` 或超时直接终止；
4. 执行器保证结构签名不变、变更日志与通知自动生成；pre-commit 的 `design_guard.py enforce` 对无有效凭证的 design 变更强制拦截。

审批人与通知对象配置在 `docs/design/alignment/owners.json`；完整规则与验证记录见 [`research-design-sync-workflow.md`](../../agents/research-design-sync-workflow.md)。

## 8. 复用清单

在新仓库复用本流程时，需要复制：

1. `.workbuddy/skills/research/scripts/alignment/design_alignment.py`
2. `docs/design/alignment/{routing_rules.json,policy.json}`
3. `.github/workflows/design-alignment.yml`、`.github/workflows/research-to-design-sync.yml`、`.githooks/pre-commit`、`scripts/alignment/run_design_alignment.{sh,bat}`
4. `classify_research_change.py`、`apply_design_sync.py` 与 `owners.json`
5. 在目标仓库运行 `python design_alignment.py sync --root <repo>` 初始化 registry 与托管区块，再评审生成 `baseline.json`。
