# exam — 考试场景唯一默认归集目录（L3）

> 双轨架构 L3 层（Python 包，编排 `arsenal` seam，零核心改动）。本目录是真实考试场景下所有考试相关内容的唯一默认归集目录。

## 边界规则（机器检查：`tests/exam/test_boundary.py` + `tests/gates/test_boundary_directions.py`）

1. 本包只依赖 `arsenal` 与标准库（R3 方向：`arsenal` 禁止 import `exam`）；
2. 禁止 import `engagements`（R1）；`engagements` 禁止 import 本包（R2）；
3. 能力模块不得携带 osai 章节命名（R-P01 整改）；OASI 章节轴仅作为 `ScenarioSpec.axis` 元数据保留；
4. 考试明文报告只允许 `exam/evidence/*.local.{md,txt,json}`（gitignored；封存走 `scripts/security/seal_exam_evidence.py`）。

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
