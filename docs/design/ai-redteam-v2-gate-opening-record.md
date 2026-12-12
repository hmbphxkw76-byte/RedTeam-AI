# 门禁开启记录：AI 红队 offender 能力体系 v2 转正（2026-12-12）

> 类型：L3 派生记录（转正证据，非规范）。依据：实施提示词 §3.3「转正动作单列 ticket，不得与其他变更混杂」+ §7「门禁开启记录」。

## 1. 转正范围

| 项 | 内容 |
|---|---|
| 转正项 | v2 实施正文 + 提示词模板最终版 + 四契约（已于 2026-12-11 首批转正） |
| 转正 ticket | #317（契约层转正，CLOSED）；本批转正动作随 e123-reverify 批次 PR 单列提交 |
| 出口状态 | E1/E2/E3/E4 均 verified（见 `design/ai-redteam-offender-capability-v2.md` §3） |

## 2. 门禁接管清单

| 门禁 | 作用 | 绑定产物 | 状态 |
|---|---|---|---|
| `scripts/quality/contract_gate.py` | 四契约存在 + weapon schema 校验，防转正前漂移 | `arsenal/contracts/*.json` | 已启用（pre-commit） |
| `scripts/quality/docs_registry_gate.py` | 登记一致性 + SSE 头 + §4 索引双向映射 | 本批两文档 + `docs/README.md` §4 | 已启用 |
| `scripts/quality/structure_gate.py` | 目录/文件命名、边界 | `docs/design/*.md`、`docs/agents/prompts/*.md` | 已启用 |
| `tests/contracts/test_contract_artifacts.py` | 运行镜像与 design 逐字一致 | `arsenal/contracts` ↔ `design/contracts` | 已启用 |
| `tests/test_alignment_check.py` | 覆盖台账不变量 | `arsenal/alignment-matrix.yaml` | 已启用 |
| `tests/release/test_metrics_regression.py` | 指标基线劣化门禁 | `metrics_baseline.json` | 已启用 |

## 3. 开启验证（本批实跑）

- `contract_gate.py`：四契约存在，weapon schema 校验 PASS。
- `docs_registry_gate.py`：新增 2 条登记 + §4 两行，REG-HEADER/REG-INDEX-MAP/REG-TOPIC-DRIFT 0 违规（见批次报告）。
- `structure_gate.py`：`docs/design/ai-redteam-offender-capability-v2.md`、`docs/agents/prompts/ai-redteam-v2-implementation-final.md` kebab-case PASS。
- 全量 `pytest -q` 全绿。

## 4. 结论

v2 实施能力体系门禁已由 commit-gate L0–L6 + docs_registry_gate + structure_gate + 契约/台账/指标测试全层接管，转正完成。
