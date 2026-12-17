# CI/CD 测试基线规范

> **状态**：active ｜ **权威级别**：L1（规范性正文）｜ **登记**：`docs/agents/quality/docs_registry.json`
> **来源**：2026-12-17 必解效率优化（v3.0 方案 D 步骤 5 转正）｜ **机器校验**：`scripts/quality/ci_test_baseline_gate.py`
> **配套**：pytest 配置 SSOT 在 `pyproject.toml` `[tool.pytest.ini_options]`（markers / timeout）

## 1. 目的与效力

本规范定义仓库 CI/CD 与本地回归的**唯一 canonical 测试命令**、用例分层策略与基线合规的机器校验机制。规范优先于个人习惯与 workflow 内联注释；任何偏离须经 §5 变更程序并同步三处（本规范、`pyproject.toml`、对应 workflow）。

背景：2026-12-17 全量回归 44m7s（1886 用例）压在 CI 关键路径，且此前无任何分层与基线约束。优化后全量 ≤10 min（并行 + 进程内化），日常回归 ≤3 min（分层）。

## 2. Canonical 命令表（CI 与本地共用）

| # | 消费点 | canonical 命令 | 用途 |
|---|---|---|---|
| C1 | `.github/workflows/release.yml`（发布前 smoke） | `python -m pytest -n auto --dist=loadfile` | 发布门禁：全量并行 |
| C2 | `.github/workflows/governance-reports.yml`（规范流水线回归） | `python -m pytest -m "not slow"` | 日常回归：排除 slow |
| C3 | `.github/workflows/skill-alignment-gate.yml`（技能对齐） | `python -m pytest tests/skill-alignment -q` | 路径子集（保持既有范围） |
| C4 | 本地开发者 | `python -m pytest -m "not slow"`（日常）/ `python -m pytest`（提交前全量） | 与 CI 同源配置 |

约束：
- **禁止**在 workflow 中手写与 canonical 表不一致的 pytest 调用（含额外 flag、改 testpaths、改 marker 表达式）——由 `ci_test_baseline_gate.py` 校验 ① 强制。
- 并行参数（`-n auto --dist=loadfile`）只出现在 C1；C2/C3 不并行（负载已分层）。
- pytest 配置（markers、timeout=300）以 `pyproject.toml` 为唯一来源，workflow 不得用 `-p no:randomly` 之类方式绕过。

## 3. 用例分层（markers）

| marker | 语义 | 收录范围 |
|---|---|---|
| `slow` | CLI/集成/进程语义类慢用例（真实进程成本不可消除） | `tests/gates/pyrit/test_pyrit_bridge_e2e.py`（全文件，进程级预检 + 真实 e2e）；`tests/seams/test_backend_seam.py`、`tests/seams/test_pyrit_adapter.py`（`-c` 新鲜进程探针函数）；`tests/integration/*`（全链路 DAG） |
| `integration` | 全链路集成测试（orchestrator 五 Agent 链路） | `tests/integration/test_chain_*.py`（与 slow 并存） |

分层规则：
- 新增 subprocess / 真实进程 / 全链路用例**必须**打 `slow`（进程内化改造后剩余的真实进程成本）。
- 日常回归（C2）以 `-m "not slow"` 排除；发布前（C1）全量执行。
- 进程内化改造（调用 `arsenal.core.cli.main(argv)` 或脚本 `main(argv)`）后不再需要 `slow` 的用例，移除标记并按 §5 记录。

## 4. 固化机制（三层）

1. **配置 SSOT**：markers / timeout / loop scope 收敛 `pyproject.toml` `[tool.pytest.ini_options]`。
2. **规范 SSOT**：本文档 + registry 登记（`docs_registry.json`）+ `docs/README.md` §4 主题表。
3. **机器校验门**：`scripts/quality/ci_test_baseline_gate.py` 六项校验，挂入 `.github/workflows/gates.yml` 常驻 job `ci-test-baseline`（**不加入分支保护 required checks**——遵守 gates.yml 分支保护零变更约束）。

校验项（任何一项失败即 exit 1）：
- **G1** 全部 workflow 的 pytest 调用与 §2 canonical 表一致；
- **G2** `pyproject.toml` markers 与 §3 表一致；
- **G3** 本文档已登记（registry + `docs/README.md` §4）且 `docs_registry_gate.py` PASS；
- **G4** `requirements.txt` 与 `config/requirements.constraints` 均声明 pytest-xdist / pytest-timeout；
- **G5** 本文档存在；
- **G6** 校验器自身可执行（自检）。

## 5. 变更程序

基线变更（改 canonical 命令、增删 marker、改分层）须：① 本规范正文修订并升版本注记；② 同步 `pyproject.toml`；③ 同步受影响 workflow；④ 运行 `ci_test_baseline_gate.py --root .` 确认六项全 PASS；⑤ 同提交更新 registry 与 §4 表。工作产物（方案、对比稿）仅存 `.planning/`，不得直接修改 `docs/**`。
