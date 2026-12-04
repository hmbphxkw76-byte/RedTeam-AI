# 架构文档一致性校验报告

- 生成时间：2026-12-04T08:49:30+08:00
- 终判：PASS
- 统计：共 28 项，通过 27，阻断 0，登记未落地 1

| 规则 | 状态 | 说明 |
|---|---|---|
| AC-001 | PASS | 工件 docs/design/approval/config.json 与 2 项标记齐备 |
| AC-002 | PASS | 工件 .workbuddy/skills/research/scripts/approval/design_guard.py 与 4 项标记齐备 |
| AC-003 | PASS | 工件 .workbuddy/skills/research/scripts/alignment/design_alignment.py 与 3 项标记齐备 |
| AC-004 | PASS | 工件 scripts/quality/commit_gate.py 与 2 项标记齐备 |
| AC-005 | PASS | 工件 .github/workflows/commit-gate.yml 与 2 项标记齐备 |
| AC-006 | PASS | 工件 .github/workflows/architecture-governance.yml 与 3 项标记齐备 |
| AC-007 | PASS | 工件 scripts/quality/architecture_consistency_gate.py 与 3 项标记齐备 |
| AC-008 | PASS | 工件 scripts/quality/spec_pipeline_gate.py 与 3 项标记齐备 |
| AC-009 | PASS | 工件 docs/agents/branching/branch_policy.json 与 2 项标记齐备 |
| AC-010 | PASS | 工件 docs/design/alignment/policy.json 与 3 项标记齐备 |
| AC-011 | PASS | 工件 .github/CODEOWNERS 与 2 项标记齐备 |
| AC-012 | DEFERRED | phase=external；产品代码在独立 Gitee 仓库落地，本仓库只承载设计与治理；外部实现不作为本门阻断条件。 |
| AC-013 | PASS | 工件 scripts/quality/directory/health_gate.py 与 3 项标记齐备 |
| INV-SSOT-001 | PASS | design_doc = 'docs/design/skill-layer.md' |
| INV-SSOT-002 | PASS | 托管标记成对且顺序正确 |
| INV-SSOT-003 | PASS | enforcement.require_receipt_for_design_changes = True |
| INV-CI-001 | PASS | 5 项必需检查均有对应作业 |
| INV-CI-002 | PASS | 触发器与权限声明齐备 |
| INV-CI-003 | PASS | 已登记 LEGACY-ARCH-CONSISTENCY |
| INV-CI-004 | PASS | 必需命令齐备且废弃命令已移除 |
| INV-AUDIT-001 | PASS | 1 行字段完整 |
| INV-AUDIT-002 | PASS | instances 非空 |
| INV-NOTIFY-001 | PASS | notify 非空 |
| INV-CI-004 | PASS | 触发器与权限声明齐备 |
| INV-AUDIT-003 | PASS | 1 行字段完整 |
| INV-POLICY-001 | PASS | thresholds.max_depth = 7 |
| BP-REF | PASS | 全部归因有效 |
| BP-COVERAGE | PASS | 6 项原则均有落地契约 |
