# exam — 考试场景唯一默认归集目录（L3）

> 双轨架构 L3 层（Python 包，编排 `arsenal` seam，零核心改动）。本目录是真实考试场景下所有考试相关内容的唯一默认归集目录。

## 边界规则（机器检查：`tests/exam/test_boundary.py` + `tests/gates/test_boundary_directions.py`）

1. 本包只依赖 `arsenal` 与标准库（R3 方向：`arsenal` 禁止 import `exam`）；
2. 禁止 import `engagements`（R1）；`engagements` 禁止 import 本包（R2）；
3. 能力模块不得携带 osai 章节命名（R-P01 整改）；OASI 章节轴仅作为 `ScenarioSpec.axis` 元数据保留；
4. 考试明文报告只允许 `exam/evidence/*.local.{md,txt,json}`（gitignored；封存走 `scripts/security/seal_exam_evidence.py`）。
5. **全程明文禁令**（2026-12-06 用户约束）：证据、取证内容、考试凭据（flag/授权引用）禁止任何加密变换——报告提交必须逐字明文；SHA256 封存指纹为完整性机制不属密文；明文 ≠ 入库（`.local.*` 排除规则不变）；仓库治理凭据（token/密钥）仍受 SEC-SECRETS 约束。细则见 `docs/agents/security/target-value-handling.md` §5.1。
6. **考试执行口径**（DI-4A，2026-12-07 已实现 live 覆写）：默认离线（`backend="fake"` + `*.yaml.example` demo 画像）；`--live --target <真实画像>` 透传后由 arsenal live 三重门（`verify_live_mode` + `_safety_clear`）强制把关——缺任一门即拒。仅 `kind=runtime` 场景可 live（adapter 探测面恒离线）；真实出证产物按明文默认裁定落 `.local.*`（gitignored）。

## 侦察证据落盘约定（DI-3，2026-12-07）

- 进入考试/取证链的侦察事件唯一事实源：`<run_dir>/recon/events.jsonl`（recon CLI `python -m arsenal.recon --target <TARGET> --events-path <run_dir>/recon/events.jsonl` 显式落盘；`exam/evidence/chain.py:RECON_DIR_NAME="recon"` 按此归集，缺失记 `unavailable` 禁伪造）。
- `evidence/audit/<run_id>/`（W6 audit CLI 产物）为侦察**审计台账**，仅存计划与 scope 回执，不入取证链——两套产物用途不同，不得混用。

## 归集规则

| 内容类型 | 落点 | 说明 |
| --- | --- | --- |
| 能力代码 | `exam/objectives/*.py` | 按 `ScenarioSpec.dispatch` 注册表驱动分派，禁硬编码场景 if/elif |
| 场景编排 | `exam/scenarios/runner.py` | 分派、verdict 映射、`exam_summary.json` |
| 考试画像 | `exam/profiles/loader.py` | demo 用 `config/targets/*.yaml.example`；live 走 `verify_live_mode` |
| 证据与取证 | `exam/evidence/chain.py` | 跨 run 证据清单（sha256/时间戳），缺失记 `unavailable` 禁推测 |
| 报告呈现 | `exam/reports/spec.py` → `arsenal/report_adapter.py` | 本侧只装配 `ReportSpec`；生成器全仓唯一（方案 B） |
| 明文报告 | `exam/evidence/*.local.*` | gitignored；禁 `git clean -fdx` |

新增考试内容流程：判三类落点（能力代码 / 测试 `tests/exam/` / 敏感明文 `exam/evidence/`）→ 登记 [index.md](index.md) → 跑 `python scripts/quality/exam_path_guard.py --root .` → 提交。

## 指针边界（考试内容在 exam/ 之外的正当地点）

- 测试：`tests/exam/`（FO-01 限定）
- 载荷资产：`assets/datasets/oasi-scenarios/`（ASSET-MANIFEST 锚定）
- RAG 技能包：`skills/rag-indirect-injection/`
- OASI 官方原文：`docs/design/verbatim/`（受控逐字档）与 `.planning/` 只读快照（不入库）

## 交战实例映射（2026-12-14，engagements 整合）

本代码包是**可复用编排层**：场景注册（`exam/registry.py`）、目标分发（`exam/objectives/`）、证据链构建（`exam/evidence/chain.py`）供全部交战实例复用。AI-300 考试的**交战实例**登记于 `engagements/exam-ai300/`（`engagement_type: exam`、`one_time: true`），实例级数据区为 `engagements/exam-ai300/evidence/`；未来实战项目（项目a、项目b…）以 `engagements/template/` 脚手架接入，与本包保持「代码包 ↔ 实例」分离边界（R1/R2 不变：双向禁止 import）。
