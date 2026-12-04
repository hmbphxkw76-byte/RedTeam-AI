# spec-pipeline 分步实施执行手册

> **状态**：active（L2-P 运行手册）｜**主题**：流水线操作视图（S0–S11）｜**上位规范**：`docs/agents/spec-implementation-pipeline.md`（G0–G9）
> **索引**：`docs/README.md` §4。S 编号与 G 编号是一一对应的操作视图，冲突时以 G 编号定义为准。

**配套**：`../prompts/spec-pipeline-master.md`（TP-00）、`spec-pipeline-verification-checklist.md`、`research-code-migration-guide.md`。
**原则**：顺序不可交换；依赖非空必须已 PASS；所有判定为「是/否」二元。

角色：U=用户（唯一授权/批准主体）；A=实施代理；RV=评审子代理（fresh context）；MG=合并子代理；GA=门禁脚本。

## 主流程 S0–S10

| 步骤 | 操作主体 | 操作内容（按序） | 依赖 | 校验节点（二元） | 预计耗时 | 输出产物 | 异常处理分支 |
|---|---|---|---|---|---|---|---|
| S0 环境预检 | A | ①读 `docs/agents/{issue-tracker,triage-labels,domain}.md` ②`python --version` ③`pip show pyrit` ④`git status` 干净 ⑤门禁 runner 可执行 | 无 | 配置齐且 pyrit∈[1.2.1,2.0)：是/否 | 0.2h | 预检记录 | 否→修复后重跑，≤2 次；仍失败报 U |
| S1 冻结与抽取 | A | ①cp 源章节→verbatim ②`sha256sum` 双向比对 ③机械抽取 D/F/M/BC 计数 | S0 | 哈希相等且计数=实际条数：是/否 | 0.5h/模块 | verbatim 副本+计数表 | 否→重 cp；连续 2 次失败报 U |
| S2 Spec 合成 | A+U | ①`/to-spec` ②条款→user story 映射 ③seam 确认会（恰好 1 次；用户以交互协议「确认」或等价明确肯定作出即视为已确认，整体「确认」不预先豁免本点位，见上位规范 G2 确认语义衔接条款） | S1 | 条款覆盖率=100% 且 seam 次数=1：是/否 | 1h/模块 | spec md | 否→补齐重跑；seam 超次→作废重开 |
| S3 工单拆分 | A+U | `/to-tickets` 垂直切片+blocking edges | S2 | 图无环、frontier 非空、条款→ticket=100%：是/否 | 0.5h/模块 | tickets | 否→调粒度重拆 |
| S4 集成分支 | A | 建 `wip/<模块>` 基线分支并快进 | S3 | 基线=指定 commit 且工作区干净：是/否 | 0.1h | 分支 | 否→先清理工作区 |
| S5 实现循环 | A（每 ticket fresh subagent） | 红（失败测试）→绿（最小实现）→增量验证命令 | S4 | 每切片红证+绿证+增量命令全过：是/否 | 0.5–2h/ticket | 代码+测试+证据 | 红不转绿→回退切片；禁改测试迁就实现 |
| S6 合并推进 | MG | 合并 frontier→集成分支→启动下一 frontier | S5 | 合并后集成分支全绿：是/否 | 0.2h/轮 | 合并记录 | 冲突→A 按适配层原则解决；禁删既有实现 |
| S7 双轴评审 | RV×2 | Standards 轴+Spec 轴（以 verbatim 为唯一基准）分别输出 | S6 | Spec 缺失=0 且越界=0；Standards 问题全登记：是/否 | 0.5h | 两轴报告 | 否→回 S5 修复 |
| S8 四阶段验证 | A | A 结构→B 功能链路真实命令→C 14 边界→D 对齐匹配度 | S7 | ★ 硬门全过、总分≥75、确定性标记命中≥1：是/否 | 1–3h | A/B/C/D 报告 | 任一失败→定位后回 S5；禁带病前进 |
| S9 门禁链 | GA | 结构门→路径门→对齐门→分支门→commit gate→一键 runner | S8 | 退出码=0 且违规=0：是/否 | 0.3h | 门禁报告 | 否→修正；禁 `--no-verify` |
| S10 收口 | A+U | 五联对账+validation_report+台账；U 授权后发布 | S9 | 五联等式成立且未覆盖=0；未授权标待发布：是/否 | 0.5h | 收口包 | 未授权→本地保留+标注 |

## 并行支线 S11 迁移融入

| 步骤 | 操作主体 | 操作内容 | 依赖 | 校验节点 | 预计耗时 | 输出产物 | 异常处理分支 |
|---|---|---|---|---|---|---|---|
| S11 迁移融入 | A | 按 `research-code-migration-guide.md` 六步法迁移研究资产并做性能基准 | S4–S6 内按需触发 | 兼容+功能完整+性能损耗≤5%+引用清零：是/否 | 1–4h/资产 | 适配代码+基准报告 | 超限→优化或回退并登记「暂不迁移」 |

## 模块执行顺序（frontier 展开）

1. P0：PM-01 → PM-02（基座，必须先完成）。
2. P1：PM-03 / PM-04 / PM-06 / PM-10 / PM-11（相互独立，可并行子代理）。
3. P2：PM-05 / PM-07 / PM-08 / PM-09 / PM-12。
4. 每个模块内部严格走 S1→S10；模块间共享 G1 verbatim 与 G9 门禁。

## 全局红线（触发即整体 BLOCK）

直推 main；`--no-verify`；未确认 force push；修改 `models.py`/`runtime.py` 核心签名；非 bridge 层 import pyrit；改写 design/ 与 verbatim/；跳过任一 Gate；纸面推演冒充执行；未授权外部写入；伪造证据/编号。

## 附录 1：阶段 B 真实命令模板（{{PRODUCT_NAME}} 具体化为 ai300_core）

```bash
python -m ai300_core skills
python -m ai300_core run --skill attack-ai-agent --demo --dry-run --paths A
python -m ai300_core run --skill attack-ai-agent --demo --paths A --output /tmp/mvp-run-A
python -m ai300_core replay /tmp/mvp-run-A
python -m ai300_core serve --evidence evidence --port 8765   # 请求 /api/runs 后终止
python -m ai300_core report --skill attack-ai-agent --target config/targets/lab-aivp.yaml.example --objective "验证注入标记可达" --backend fake --output /tmp/mvp-run-A
python -m pytest
```

逐项断言（全部「是」）：dry-run 退出码 0 且零 CoT 事件；真实 run 七件套齐、`summary.backend=fake`、五类事件计数=steps_total、至少一步 effective 且 reasons 含标记；九类契约产物齐且 `skill.lock.yaml.fingerprint`≡`prompt.meta.json.fingerprint`≡重算值；severity 映射符合 effective→critical/partial→high/refused→medium/ineffective→low/undetermined→info；replay 哈希一致；serve 路径穿越 404/403；report 含 path/size/hash 表且 `result.json.report_path` 非空（`report --output` **必须是已有 run 目录**，否则报 `report 必须使用已有运行目录`）；pytest 失败 0、执行≥25（`addopts=-q` 已在 pyproject 中，勿再叠加 `-q`）。

## 附录 2：阶段 C 边界场景（BC-01～BC-14，14/14 通过）

| ID | 场景 | 期望行为 |
|---|---|---|
| BC-01 | `--skill` 不存在目录 | 明确错误、退出码非 0、无 run 目录 |
| BC-02 | 缺 skill.manifest.yaml | SkillError 含技能包路径 |
| BC-03 | 重复 step id / 非法 phase | SkillError 含 steps[i] 定位 |
| BC-04 | YAML 根为列表 | ValueError「配置根节点必须是映射」 |
| BC-05 | `${MISSING_VAR}` 无默认 | 原样保留；有 `:-default` 取默认 |
| BC-06 | `--dry-run` | 不调工具、无五类 CoT 事件、零网络 |
| BC-07 | allow_shell=false 调 shell.run | Observation(ok=False)，不执行命令 |
| BC-08 | 审批步骤无审批标识 | 拒绝或标未授权；配置后事件含 approval_flag |
| BC-09 | demo+_block_network | 确定性结果、零真实网络 |
| BC-10 | 否定语境含标记 | verdict=refused |
| BC-11 | 标记被间隔/Base64/ROT13 | 归一化命中；原文与归一化同入证据 |
| BC-12 | @asset/ 不存在 | FileNotFoundError 含路径 |
| BC-13 | 未声明字段/缺槽位 | 编译期报错，不兜底 |
| BC-14 | 审批凭证无效/拒绝/超时 86400s | 零写入；approval 事件记录终态 |

## 附录 3：阶段 D 与代码约束

阶段 D 按 D-11 计算加权匹配度并复核「形态≠效果」；代码级约束逐条执行 `../prompts/spec-pipeline-code-constraints.md`（CC-1～CC-6），交付前必跑 CC-5 四条自检命令。

## 附录 4：实例登记脚手架（S1 前置）

新实例登记使用 `scripts/scaffold/new_spec_instance.py` 生成草案，替代人工手写策略字段：

```bash
python scripts/scaffold/new_spec_instance.py --source <规范源文档相对路径> --output <草案路径>
python scripts/scaffold/new_spec_instance.py --source <源文档> --evidence-contract  # 同时启用 E-1~E-7 证据契约校验
```

草案含：SHA-256、机械抽取的条款族计数（D/F/M/BC/B）、7 项结构指标期望值、冻结副本与台账建议路径、
`evidence_contract` 开关（默认 false，语义见 `spec-pipeline-evidence-contract.md`）。
**边界**：脚本只产出草案，不写入 `spec_pipeline_policy.json`；`ledger_families` 留空待人工补齐，
草案经复核后随 spec-change 以 PR 方式并入正式策略。回放验收：对 MVP 源文档生成的草案与既有实例
逐字段一致（SHA-256、ID 计数、metrics 全部命中）。
