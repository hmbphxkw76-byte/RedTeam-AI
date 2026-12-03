# 提交前置门禁报告

- 时间：2026-12-03T17:04:10+08:00
- 模式：pre-commit；分支：wip/prompt-template-alignment
- 检查文件：0；终判：**PASS**

| 状态 | 规则 | 说明 | 修复指引 |
|---|---|---|---|
| PASS | SCOPE-LIMITS | 文件 0 个，新增 0 行 | 拆分过大的提交：减少文件数/新增行数，或按配置提高 docs/agents/quality/commit_gate_policy.json 中的阈值（需 PR 审核） |
| PASS | UNIT-TESTS | 未触及代码路径，跳过单测 | 运行 python -m unittest discover -s tests -v 并修复失败用例 |
| PASS | CM-HOOKS | core.hooksPath=.githooks；缺失钩子：无 | 执行 git config core.hooksPath .githooks 安装钩子 |
| PASS | CM-WORK-BRANCH | 允许在当前工作分支提交 | 禁止在 main/develop 等非 wip 分支提交；执行 flow.py start <type>/<slug> 后迁移改动 |
