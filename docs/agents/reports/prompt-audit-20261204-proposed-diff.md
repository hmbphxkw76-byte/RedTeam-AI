# 建议 diff — prompt-audit 2026-12-04

> **状态**：historical（L4，建议 diff）｜**主题**：ai300 提示面首次审计的待采纳改动
> **重要**：本文件是建议，**未应用**。每个 hunk 对应报告 `docs/agents/reports/prompt-audit-20261204.md` 中的一条发现；可按 hunk 选择性采纳。Group 2 的改写属只 propose 类别，即使请求要求"清理"也不自动应用。

## Hunk F1 — `.workbuddy/skills/research/SKILL.md:6`

仅替换行末的路径片段（该行其余内容不变）：

```diff
- validate with `scripts/verify_research.py`.
+ validate with `.workbuddy/skills/research/scripts/research/verify_research.py`.
```

## Hunk F2 — `.workbuddy/skills/research/SKILL.md:16`

```diff
-5. Archive the run bundle, append the audit record, and run `scripts/research_gate.py` before reporting completion.
+5. Archive the run bundle, append the audit record, and run `.workbuddy/skills/research/scripts/research/research_gate.py` before reporting completion.
```

## Hunk F3 — `.workbuddy/skills/research/SKILL.md:18`

```diff
-Run all five gates in one pass with `scripts/run_research_gate.bat` (Windows) or `scripts/run_research_gate.sh` (POSIX); no push and no phase-by-phase invocation is required.
+Run all five gates in one pass with `.workbuddy/skills/research/scripts/research/run_research_gate.bat` (Windows) or `.workbuddy/skills/research/scripts/research/run_research_gate.sh` (POSIX); no push and no phase-by-phase invocation is required.
```

（该行其余内容不变；建议只替换这两个路径片段。）

## Hunk F4 — `.workbuddy/skills/research/references/FIDELITY-WORKFLOW.md:183,185`

```diff
-具体禁用模式由 `scripts/check_paths.py` 的规则定义给出；文档不复述字面样例，避免自身成为违规源。
+具体禁用模式由 `.workbuddy/skills/research/scripts/quality/check_paths.py` 的规则定义给出；文档不复述字面样例，避免自身成为违规源。

-执行 `scripts/check_paths.py --root .`，退出码 `1` 即阻断。被研究对象的路径（如
+执行 `python .workbuddy/skills/research/scripts/quality/check_paths.py --root .`，退出码 `1` 即阻断。被研究对象的路径（如
```

## Hunk F5 — `.workbuddy/skills/research/references/FIDELITY-WORKFLOW.md:202`

```diff
-治理门由 `scripts/research_gate.py` 统一编排。日常直接运行自动化脚本即可，无需推送：
+治理门由 `.workbuddy/skills/research/scripts/research/research_gate.py` 统一编排。日常直接运行自动化脚本即可，无需推送：
```

## 采纳后的验证步骤

1. 对每个被改文件执行 `python scripts/quality/docs_registry_gate.py --root .` 与 `python scripts/quality/structure_gate.py --all`。
2. 重新扫描错误路径：`grep -RInE '\bscripts/(verify_research\.py|research_gate\.py|run_research_gate\.(bat|sh)|check_paths\.py)\b' .workbuddy/skills/research`，确认 0 命中。
3. `docs/research/codes-ai300-implementation-findings.md` 的两处同样错误路径不在本 diff 内（L2 只读）；如需修订，走研究治理门。
4. 不要修改 `docs/agents/reports/**` 的生成报告与审计报告本体。
