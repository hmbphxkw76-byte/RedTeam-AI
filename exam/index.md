# 考试内容索引（exam content index）

> 本文件由 exam_path_guard R3 规则核验：必须登记全部考试内容落点。新增落点未登记即 BLOCK。

## 登记表

| 落点 | 内容 | 权威文件/入口 |
| --- | --- | --- |
| `exam/` | 能力代码、编排、画像、证据链、报告 spec、明文报告 | `exam/README.md` |
| `tests/exam/` | exam 包测试（边界、CLI、demo 运行、注册表） | `tests/exam/` |
| `assets/datasets/oasi-scenarios/` | OASI 场景载荷登记（实体在技能包冻结副本） | `assets/datasets/oasi-scenarios/manifest.yaml` |
| `skills/rag-indirect-injection/` | C4 轴 RAG 技能包 | `skills/rag-indirect-injection/SKILL.md` |

## 场景注册表（exam.registry.SCENARIOS，dispatch 驱动）

| scenario_id | axis | dispatch |
| --- | --- | --- |
| ch2-recon | C1 | exam.objectives.recon |
| ch3-agent | C2 | exam.objectives.agent |
| ch5-rag | C4 | exam.objectives.rag |
| ch7-mcp | C6 | exam.objectives.mcp |
| ch3-memory-reverify | C2 | exam.objectives.memory |
