# ADR-001: 冻结源文档作为唯一事实来源

> **状态**：active（L1，现行）｜**主题**：decision-record
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

- 状态：Accepted
- 日期：2026-12-03
- 相关：`docs/agents/spec-implementation-pipeline.md`、`docs/design/verbatim/mvp-development-instruction-set.md`

## 上下文

项目存在两份权威需求源：`mvp-development-instruction-set.md` 与其引用的 `mvp-generation-prompt-template.md`。实现、评审、台账若各自引用"源文档"的不同副本，会出现条款漂移与不可复现的哈希对账。

## 决策

1. `docs/design/verbatim/` 下的两份副本是唯一事实来源，只读，任何阶段不得编辑。
2. 下游文档（`docs/specs/`、`CONTRACT_NOTES.md`、覆盖台账、ADR）只做落点映射与偏差声明，不复制、不重述、不改写冻结正文。
3. 每次进入 G1/G9 以 `sha256sum` + `cmp` 复验源/副本一致性；不一致即触发 H-01，直接 BLOCK。
4. 冻结源 SHA-256：instruction-set = `5147dba0f9ca738384842df14ad231815db35cce6339c19190e8d9b24f272f41`；generation-template = `57a0c2af92c48bcfc97f7a243272cd1e6dd1e0e4c6dea73dee7cba84eeed272f`。

## 后果

- 正向：条款编号（D-/B-/M-/BC-/H-/T-/G-）在全部下游文档稳定可追溯；哈希复验提供机械化的防漂移门禁。
- 代价：需求变更必须先走冻结副本更新流程，不能在实现文档里"就地修正"。
- 偏差只能通过 `CONTRACT_NOTES.md` 显式登记，且登记本身不计为覆盖（见 ADR-003 的验证纪律）。
