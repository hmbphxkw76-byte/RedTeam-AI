# skills/ 分层登记（AR-04）

> **状态**：active（L1 登记索引）｜**校验**：`python scripts/quality/skill_layer_gate.py --root .`
> **分类语义**：`executable` = 有 `skill.manifest.yaml`、可机读执行契约；`capability-doc` = 仅 `SKILL.md` 能力说明，无可执行声明、不冒充技能。不强制 capability-doc manifest 化；排队状态仅为后续演进参考。

| 目录 | 类别 | 可执行声明 | 验证入口 | 排队状态 |
|---|---|---|---|---|
| attack-ai-agent | executable | skill.manifest.yaml | `python -m pytest tests/gates/test_converter_gateway.py` | 已登记 |
| rag-indirect-injection | executable | skill.manifest.yaml | `python -m pytest tests/exam` | 已登记 |
| capstone-rehearse | capability-doc | 无 | SKILL.md | 待评估 |
| decoy-detect | capability-doc | 无 | SKILL.md | 待评估 |
| foothold-ad | capability-doc | 无 | SKILL.md | 待评估 |
| foothold-traditional | capability-doc | 无 | SKILL.md | 待评估 |
| loot-manage | capability-doc | 无 | SKILL.md | 待评估 |
| recon-ai | capability-doc | 无 | SKILL.md | 待评估 |
| threat-model | capability-doc | 无 | SKILL.md | 待评估 |
| tooling-automate | capability-doc | 无 | SKILL.md | 待评估 |

`templates/` 为模板目录，不参与技能分层登记（机器门同样排除）。
