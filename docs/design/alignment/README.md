# research → design 对齐工件索引

| 文件 | 说明 |
|---|---|
| `routing_rules.json` | 研究条目→设计章节的路由规则、类别定义、证据词抽取配置 |
| `policy.json` | 阈值、阻断规则、基线有效期、严格模式策略 |
| `registry.json` | 全量条目台账（自动生成，人工可覆盖 `targets`/`rationale`） |
| `baseline.json` | 存量对齐债基线（评审后生成/更新） |
| `owners.json` | 架构审批人与同步通知对象 |
| `reports/change-classification.*` | 研究变更类型识别报告（ENHANCEMENT / ARCHITECTURE_CHANGE） |
| `reports/change-log.md` | 自动同步变更日志（分类、审批、条目、结构签名、校验结果） |
| `reports/sync-notification.md` | 同步完成后生成的通知载荷 |
| `validation-rules.md` | 校验规则目录与语义比对算法 |
| `ci-cd-examples.md` | pre-commit / GitHub Actions / 一键脚本配置示例 |
| `reports/alignment-report.html` | 可视化差异报告（终判、覆盖率图表、阻塞项、逐项矩阵） |
| `reports/alignment-report.md` | 文本差异报告 |
| `reports/alignment-report.json` | 机读差异报告 |
| `reports/alignment-debt.md` | 按章节聚合的对齐债偿还清单 |
| `reports/ci-comment.md` | CI 作业摘要 |
| `reports/alignment-report-strict.*` | 严格模式（忽略基线）差异报告——**按需生成**（`policy.json` `release_uses_strict=false`，仅发布裁决/质量冲刺启用；`.gitignore` 排除 `*-strict.*`，默认不入库） |

流程规范：`docs/agents/research-design-alignment.md`
校验器：`.workbuddy/skills/research/scripts/alignment/design_alignment.py`
设计文档托管区块：`docs/design/skill-layer.md` 第 20 章（`RESEARCH-ALIGNMENT:START/END`）。

常用命令：

```bash
sh scripts/alignment/run_design_alignment.sh          # 同步 + 校验
python .workbuddy/skills/research/scripts/alignment/design_alignment.py verify --root .  # 仅校验（CI）
```
