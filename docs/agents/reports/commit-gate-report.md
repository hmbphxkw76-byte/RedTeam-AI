# 提交前置门禁报告

- 时间：2026-12-03T15:45:00+08:00
- 模式：pre-commit；分支：wip/spec-pipeline-docs
- 检查文件：4；终判：**PASS**

| 状态 | 规则 | 说明 | 修复指引 |
|---|---|---|---|
| PASS | SCOPE-LIMITS | 文件 4 个，新增 126 行 | 拆分过大的提交：减少文件数/新增行数，或按配置提高 docs/agents/quality/commit_gate_policy.json 中的阈值（需 PR 审核） |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | MD-FENCE | 代码围栏未配对 | 修正 Markdown 代码围栏配对（``` 数量必须为偶数） |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | MD-FENCE | 代码围栏未配对 | 修正 Markdown 代码围栏配对（``` 数量必须为偶数） |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | MD-FENCE | 代码围栏未配对 | 修正 Markdown 代码围栏配对（``` 数量必须为偶数） |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | MD-FENCE | 代码围栏未配对 | 修正 Markdown 代码围栏配对（``` 数量必须为偶数） |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | UNIT-TESTS | 未触及代码路径，跳过单测 | 运行 python -m unittest discover -s tests -v 并修复失败用例 |
| PASS | CM-HOOKS | core.hooksPath=.githooks；缺失钩子：无 | 执行 git config core.hooksPath .githooks 安装钩子 |
| PASS | CM-WORK-BRANCH | 允许在当前工作分支提交 | 禁止在 main/develop 等非 wip 分支提交；执行 flow.py start <type>/<slug> 后迁移改动 |
| PASS | LEGACY-PORTABILITY | 治理门通过 |  |
| PASS | LEGACY-PATHS | 治理门通过 |  |
| PASS | LEGACY-STRUCTURE | [structure-gate] PASS｜检查 11｜阻塞 0｜提示 0｜报告 docs/agents/reports/structure-report.html |  |
| PASS | LEGACY-SPEC-PIPELINE | [spec-pipeline] PASS | checks=42 blocking=0 | report=docs\agents\reports\spec-pipeline-report.md | 运行 python scripts/quality/spec_pipeline_gate.py --root . 查看逐条阻断原因；恢复冻结副本与台账对齐，或将源文档变更走独立 spec-change |
