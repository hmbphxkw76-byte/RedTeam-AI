# spec-implementation-pipeline 对齐门报告

- 时间：2026-12-04T08:49:29+08:00
- 终判：PASS
- 校验数：56，阻断数：0

| 规则 | 状态 | 说明 | 修正指引 |
|---|---|---|---|
| mvp-generation-prompt/SRC-HASH | PASS | source sha256=57a0c2af92c48bcfc97f7a243272cd1e6dd1e0e4c6dea73dee7cba84eeed272f | 源文档被修改：恢复原内容，变更必须走独立 spec-change 并更新配置 |
| mvp-generation-prompt/FROZEN-HASH | PASS | frozen sha256=57a0c2af92c48bcfc97f7a243272cd1e6dd1e0e4c6dea73dee7cba84eeed272f | 冻结副本被修改：从源文档重新逐字复制，禁止就地修正 |
| mvp-generation-prompt/BYTE-EQUAL | PASS | 冻结副本与源文档逐字节比对 | 重新生成冻结副本，使 cmp 与 sha256 同时一致 |
| mvp-generation-prompt/ID-D | PASS | count=20 expected=20 sequential=True | 条款 ID 计数或连续性不符：核对源文档，禁止在台账中人工补写 ID |
| mvp-generation-prompt/ID-F | PASS | count=14 expected=14 sequential=True | 条款 ID 计数或连续性不符：核对源文档，禁止在台账中人工补写 ID |
| mvp-generation-prompt/ID-M | PASS | count=19 expected=19 sequential=True | 条款 ID 计数或连续性不符：核对源文档，禁止在台账中人工补写 ID |
| mvp-generation-prompt/ID-BC | PASS | count=14 expected=14 sequential=True | 条款 ID 计数或连续性不符：核对源文档，禁止在台账中人工补写 ID |
| mvp-generation-prompt/ID-B | PASS | count=12 expected=12 sequential=True | 条款 ID 计数或连续性不符：核对源文档，禁止在台账中人工补写 ID |
| mvp-generation-prompt/METRIC-FENCE | PASS | fence_count=14 expected=14 | 源文档结构计数漂移：确认是否为未授权的模板修订 |
| mvp-generation-prompt/METRIC-HEADING | PASS | heading_count=23 expected=23 | 源文档结构计数漂移：确认是否为未授权的模板修订 |
| mvp-generation-prompt/METRIC-VARIABLE | PASS | variable_count=12 expected=12 | 源文档结构计数漂移：确认是否为未授权的模板修订 |
| mvp-generation-prompt/METRIC-TREE | PASS | tree_entries=51 expected=51 | 源文档结构计数漂移：确认是否为未授权的模板修订 |
| mvp-generation-prompt/METRIC-CLI | PASS | cli_lines=8 expected=8 | 源文档结构计数漂移：确认是否为未授权的模板修订 |
| mvp-generation-prompt/METRIC-COMMAND | PASS | command_lines=7 expected=7 | 源文档结构计数漂移：确认是否为未授权的模板修订 |
| mvp-generation-prompt/METRIC-JSON | PASS | json_blocks=1 expected=1 | 源文档结构计数漂移：确认是否为未授权的模板修订 |
| mvp-generation-prompt/METRIC-JSON-PARSE | PASS | JSON 示例块解析 | 修复示例 JSON 语法；模板不得因示例错误被改写 |
| mvp-generation-prompt/LEDGER-FAMILY | PASS | families=18 section3=18 section4=18 missing=[] | 台账第 3 节条款清单与第 4 节五联映射必须逐族一致，补齐缺失行 |
| mvp-generation-prompt/LEDGER-COVERAGE | PASS | uncovered_cells=0 examples=[] | 存在未覆盖条款：回到产生缺项的 Gate 补齐 spec/ticket/测试 |
| mvp-generation-prompt/LEDGER-STAGE | PASS | stages=10 | 阶段状态必须单调且前置阶段已完成，修正台账执行状态 |
| mvp-generation-prompt/PIPELINE-STAGES | PASS | stages_found=10 | 流水线文档缺少 G0-G9 阶段定义 |
| mvp-generation-prompt/PIPELINE-RULES | PASS | rules_found=10 | 流水线文档缺少 H-01-H-10 硬失败规则 |
| mvp-development-instruction-set/SRC-HASH | PASS | source sha256=5147dba0f9ca738384842df14ad231815db35cce6339c19190e8d9b24f272f41 | 源文档被修改：恢复原内容，变更必须走独立 spec-change 并更新配置 |
| mvp-development-instruction-set/FROZEN-HASH | PASS | frozen sha256=5147dba0f9ca738384842df14ad231815db35cce6339c19190e8d9b24f272f41 | 冻结副本被修改：从源文档重新逐字复制，禁止就地修正 |
| mvp-development-instruction-set/BYTE-EQUAL | PASS | 冻结副本与源文档逐字节比对 | 重新生成冻结副本，使 cmp 与 sha256 同时一致 |
| mvp-development-instruction-set/ID-H | PASS | count=10 expected=10 sequential=True | 条款 ID 计数或连续性不符：核对源文档，禁止在台账中人工补写 ID |
| mvp-development-instruction-set/ID-T | PASS | count=16 expected=16 sequential=True | 条款 ID 计数或连续性不符：核对源文档，禁止在台账中人工补写 ID |
| mvp-development-instruction-set/ID-G | PASS | count=10 expected=10 sequential=True | 条款 ID 计数或连续性不符：核对源文档，禁止在台账中人工补写 ID |
| mvp-development-instruction-set/ID-M | PASS | count=15 expected=15 sequential=False | 条款 ID 计数或连续性不符：核对源文档，禁止在台账中人工补写 ID |
| mvp-development-instruction-set/ID-BC | PASS | count=9 expected=9 sequential=False | 条款 ID 计数或连续性不符：核对源文档，禁止在台账中人工补写 ID |
| mvp-development-instruction-set/METRIC-FENCE | PASS | fence_count=10 expected=10 | 源文档结构计数漂移：确认是否为未授权的模板修订 |
| mvp-development-instruction-set/METRIC-HEADING | PASS | heading_count=24 expected=24 | 源文档结构计数漂移：确认是否为未授权的模板修订 |
| mvp-development-instruction-set/METRIC-VARIABLE | PASS | variable_count=12 expected=12 | 源文档结构计数漂移：确认是否为未授权的模板修订 |
| mvp-development-instruction-set/METRIC-TREE | PASS | tree_entries=0 expected=0 | 源文档结构计数漂移：确认是否为未授权的模板修订 |
| mvp-development-instruction-set/METRIC-CLI | PASS | cli_lines=0 expected=0 | 源文档结构计数漂移：确认是否为未授权的模板修订 |
| mvp-development-instruction-set/METRIC-COMMAND | PASS | command_lines=2 expected=2 | 源文档结构计数漂移：确认是否为未授权的模板修订 |
| mvp-development-instruction-set/METRIC-JSON | PASS | json_blocks=0 expected=0 | 源文档结构计数漂移：确认是否为未授权的模板修订 |
| mvp-development-instruction-set/METRIC-JSON-PARSE | PASS | JSON 示例块解析 | 修复示例 JSON 语法；模板不得因示例错误被改写 |
| mvp-development-instruction-set/LEDGER-FAMILY | PASS | families=16 section3=16 section4=16 missing=[] | 台账第 3 节条款清单与第 4 节五联映射必须逐族一致，补齐缺失行 |
| mvp-development-instruction-set/LEDGER-COVERAGE | PASS | uncovered_cells=0 examples=[] | 存在未覆盖条款：回到产生缺项的 Gate 补齐 spec/ticket/测试 |
| mvp-development-instruction-set/LEDGER-STAGE | PASS | stages=10 | 阶段状态必须单调且前置阶段已完成，修正台账执行状态 |
| mvp-development-instruction-set/PIPELINE-STAGES | PASS | stages_found=10 | 流水线文档缺少 G0-G9 阶段定义 |
| mvp-development-instruction-set/PIPELINE-RULES | PASS | rules_found=10 | 流水线文档缺少 H-01-H-10 硬失败规则 |
| cicd-governance-assessment/SRC-HASH | PASS | source sha256=da7c0d5791ab1fabe1455edea48ddd205e544d810a03e63d3c2c23c95ec595e4 | 源文档被修改：恢复原内容，变更必须走独立 spec-change 并更新配置 |
| cicd-governance-assessment/FROZEN-HASH | PASS | frozen sha256=da7c0d5791ab1fabe1455edea48ddd205e544d810a03e63d3c2c23c95ec595e4 | 冻结副本被修改：从源文档重新逐字复制，禁止就地修正 |
| cicd-governance-assessment/BYTE-EQUAL | PASS | 冻结副本与源文档逐字节比对 | 重新生成冻结副本，使 cmp 与 sha256 同时一致 |
| cicd-governance-assessment/ID-H | PASS | count=4 expected=4 sequential=True | 条款 ID 计数或连续性不符：核对源文档，禁止在台账中人工补写 ID |
| cicd-governance-assessment/ID-B | PASS | count=12 expected=12 sequential=True | 条款 ID 计数或连续性不符：核对源文档，禁止在台账中人工补写 ID |
| cicd-governance-assessment/ID-A | PASS | count=10 expected=10 sequential=True | 条款 ID 计数或连续性不符：核对源文档，禁止在台账中人工补写 ID |
| cicd-governance-assessment/METRIC-FENCE | PASS | fence_count=2 expected=2 | 源文档结构计数漂移：确认是否为未授权的模板修订 |
| cicd-governance-assessment/METRIC-HEADING | PASS | heading_count=27 expected=27 | 源文档结构计数漂移：确认是否为未授权的模板修订 |
| cicd-governance-assessment/METRIC-JSON-PARSE | PASS | JSON 示例块解析 | 修复示例 JSON 语法；模板不得因示例错误被改写 |
| cicd-governance-assessment/LEDGER-FAMILY | PASS | families=3 section3=3 section4=3 missing=[] | 台账第 3 节条款清单与第 4 节五联映射必须逐族一致，补齐缺失行 |
| cicd-governance-assessment/LEDGER-COVERAGE | PASS | uncovered_cells=0 examples=[] | 存在未覆盖条款：回到产生缺项的 Gate 补齐 spec/ticket/测试 |
| cicd-governance-assessment/LEDGER-STAGE | PASS | stages=10 | 阶段状态必须单调且前置阶段已完成，修正台账执行状态 |
| cicd-governance-assessment/PIPELINE-STAGES | PASS | stages_found=10 | 流水线文档缺少 G0-G9 阶段定义 |
| cicd-governance-assessment/PIPELINE-RULES | PASS | rules_found=10 | 流水线文档缺少 H-01-H-10 硬失败规则 |
