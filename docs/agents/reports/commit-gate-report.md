# 提交前置门禁报告

- 时间：2026-12-03T17:47:21+08:00
- 模式：pre-commit；分支：wip/directory-governance
- 检查文件：28；终判：**BLOCK**

| 状态 | 规则 | 说明 | 修复指引 |
|---|---|---|---|
| PASS | SCOPE-LIMITS | 文件 28 个，新增 1413 行 | 拆分过大的提交：减少文件数/新增行数，或按配置提高 docs/agents/quality/commit_gate_policy.json 中的阈值（需 PR 审核） |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | YAML-BASIC | 基本格式合规 | 修正 YAML 缩进（禁止 Tab）与空键 |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | YAML-BASIC | 基本格式合规 | 修正 YAML 缩进（禁止 Tab）与空键 |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | YAML-BASIC | 基本格式合规 | 修正 YAML 缩进（禁止 Tab）与空键 |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | YAML-BASIC | 基本格式合规 | 修正 YAML 缩进（禁止 Tab）与空键 |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | YAML-BASIC | 基本格式合规 | 修正 YAML 缩进（禁止 Tab）与空键 |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | JSON-PARSE | JSON 合法 | 修正 JSON 语法（注意逗号、引号与括号配对） |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | JSON-PARSE | JSON 合法 | 修正 JSON 语法（注意逗号、引号与括号配对） |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | JSON-PARSE | JSON 合法 | 修正 JSON 语法（注意逗号、引号与括号配对） |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | MD-FENCE | 代码围栏未配对 | 修正 Markdown 代码围栏配对（``` 数量必须为偶数） |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | JSON-PARSE | JSON 合法 | 修正 JSON 语法（注意逗号、引号与括号配对） |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | MD-FENCE | 代码围栏未配对 | 修正 Markdown 代码围栏配对（``` 数量必须为偶数） |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | JSON-PARSE | JSON 合法 | 修正 JSON 语法（注意逗号、引号与括号配对） |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | MD-FENCE | 代码围栏未配对 | 修正 Markdown 代码围栏配对（``` 数量必须为偶数） |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | JSON-PARSE | JSON 合法 | 修正 JSON 语法（注意逗号、引号与括号配对） |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | MD-FENCE | 代码围栏未配对 | 修正 Markdown 代码围栏配对（``` 数量必须为偶数） |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | PY-SYNTAX | 语法正确 | 运行 python -m py_compile <file> 修复语法错误 |
| PASS | PY-STYLE | 风格合规 | 缩短超长行、统一 4 空格缩进，行宽上限见配置 |
| PASS | PY-ANNOTATIONS | 类型注解覆盖率 100%（函数 0 个） | 为新增函数补充参数与返回值类型注解（self/cls 可省略） |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | SEC-DANGEROUS | 危险调用行：[] | 避免 eval/exec/os.system/shell=True/pickle；必要时加 @commit-gate-allow 注释并说明 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | PY-SYNTAX | 语法正确 | 运行 python -m py_compile <file> 修复语法错误 |
| FAIL | PY-STYLE | 184: 行宽 129 超过 120 | 缩短超长行、统一 4 空格缩进，行宽上限见配置 |
| PASS | PY-ANNOTATIONS | 类型注解覆盖率 100%（函数 10 个） | 为新增函数补充参数与返回值类型注解（self/cls 可省略） |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | SEC-DANGEROUS | 危险调用行：[] | 避免 eval/exec/os.system/shell=True/pickle；必要时加 @commit-gate-allow 注释并说明 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | PY-SYNTAX | 语法正确 | 运行 python -m py_compile <file> 修复语法错误 |
| PASS | PY-STYLE | 风格合规 | 缩短超长行、统一 4 空格缩进，行宽上限见配置 |
| PASS | PY-ANNOTATIONS | 类型注解覆盖率 100%（函数 9 个） | 为新增函数补充参数与返回值类型注解（self/cls 可省略） |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | SEC-DANGEROUS | 危险调用行：[] | 避免 eval/exec/os.system/shell=True/pickle；必要时加 @commit-gate-allow 注释并说明 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | PY-SYNTAX | 语法正确 | 运行 python -m py_compile <file> 修复语法错误 |
| PASS | PY-STYLE | 风格合规 | 缩短超长行、统一 4 空格缩进，行宽上限见配置 |
| PASS | PY-ANNOTATIONS | 类型注解覆盖率 100%（函数 11 个） | 为新增函数补充参数与返回值类型注解（self/cls 可省略） |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | SEC-DANGEROUS | 危险调用行：[] | 避免 eval/exec/os.system/shell=True/pickle；必要时加 @commit-gate-allow 注释并说明 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | PY-SYNTAX | 语法正确 | 运行 python -m py_compile <file> 修复语法错误 |
| PASS | PY-STYLE | 风格合规 | 缩短超长行、统一 4 空格缩进，行宽上限见配置 |
| PASS | PY-ANNOTATIONS | 类型注解覆盖率 100%（函数 5 个） | 为新增函数补充参数与返回值类型注解（self/cls 可省略） |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | SEC-DANGEROUS | 危险调用行：[] | 避免 eval/exec/os.system/shell=True/pickle；必要时加 @commit-gate-allow 注释并说明 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | PY-SYNTAX | 语法正确 | 运行 python -m py_compile <file> 修复语法错误 |
| PASS | PY-STYLE | 风格合规 | 缩短超长行、统一 4 空格缩进，行宽上限见配置 |
| PASS | PY-ANNOTATIONS | 类型注解覆盖率 100%（函数 0 个） | 为新增函数补充参数与返回值类型注解（self/cls 可省略） |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | SEC-DANGEROUS | 危险调用行：[] | 避免 eval/exec/os.system/shell=True/pickle；必要时加 @commit-gate-allow 注释并说明 |
| PASS | TEXT-TRAILING | 行尾空格：[] | 删除行尾空格（编辑器开启 trim trailing whitespace） |
| PASS | TEXT-CONFLICT | 冲突标记行：[] | 解决 Git 冲突标记 <<<<<<< / ======= / >>>>>>> 后再提交 |
| PASS | TEXT-EOF | 文件末尾缺少换行符 | 文件末尾补齐一个换行符 |
| PASS | PY-SYNTAX | 语法正确 | 运行 python -m py_compile <file> 修复语法错误 |
| PASS | PY-STYLE | 风格合规 | 缩短超长行、统一 4 空格缩进，行宽上限见配置 |
| PASS | PY-ANNOTATIONS | 类型注解覆盖率 100%（函数 0 个） | 为新增函数补充参数与返回值类型注解（self/cls 可省略） |
| PASS | SEC-SECRETS | 疑似明文密钥行：[] | 移除明文密钥/口令；确属示例可在该行加 @commit-gate-allow 注释 |
| PASS | SEC-DANGEROUS | 危险调用行：[] | 避免 eval/exec/os.system/shell=True/pickle；必要时加 @commit-gate-allow 注释并说明 |
| WARN | PY-TYPE-OPTIONAL | mypy 未安装，已由 PY-ANNOTATIONS 兜底；安装后自动启用 | 可选类型检查未通过；安装 mypy 后按提示修复，或设置 COMMIT_GATE_SKIP=PY-TYPE-OPTIONAL 并说明理由 |
| PASS | UNIT-TESTS | test_mask_and_plaintext_gate (test_target_values.TargetValuesTest.test_mask_and_plaintext_gate) ... ok
test_placeholder_ignored (test_target_values.TargetValuesTest.test_placeholder_ignored) ... ok
test_require_raises_with_hint (test_target_values.TargetValuesTest.test_require_raises_with_hint) ... ok

----------------------------------------------------------------------
Ran 64 tests in 6.655s

OK | 运行 python -m unittest discover -s tests -v 并修复失败用例 |
| PASS | CM-HOOKS | core.hooksPath=.githooks；缺失钩子：无 | 执行 git config core.hooksPath .githooks 安装钩子 |
| PASS | CM-WORK-BRANCH | 允许在当前工作分支提交 | 禁止在 main/develop 等非 wip 分支提交；执行 flow.py start <type>/<slug> 后迁移改动 |
| PASS | LEGACY-PORTABILITY | 治理门通过 |  |
| PASS | LEGACY-PATHS | 治理门通过 |  |
| PASS | LEGACY-SPEC-PIPELINE | [spec-pipeline] PASS | checks=42 blocking=0 | report=docs\agents\reports\spec-pipeline-report.md | 运行 python scripts/quality/spec_pipeline_gate.py --root . 查看逐条阻断原因；恢复冻结副本与台账对齐，或将源文档变更走独立 spec-change |
| PASS | LEGACY-ARCH-CONSISTENCY | 治理门通过 | 运行 python scripts/quality/architecture_consistency_gate.py --root . 查看逐条阻断原因；按 docs/agents/quality/architecture-validation-standards.md 整改并更新告警台账 |
| PASS | LEGACY-SKILL-ALIGNMENT | [skill-alignment] PASS | checks=16 blocking=0 | report=D:\文档\GitHub\ai300\docs\agents\reports\skill-alignment-report.md | 运行 python scripts/quality/skill-alignment/skill_alignment_gate.py --root . 查看逐条阻断原因；按 skills/templates/skill-architecture-prompt.md 整改后重新提交 |
