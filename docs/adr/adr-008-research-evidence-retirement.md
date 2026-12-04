# ADR-008: 研究证据退役（runs/ 出工作树，归档锚点保留）

> **状态**：active（L1，现行）｜**主题**：决策：历史研究运行包自工作树退役与门禁退役模式
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

- 状态：Accepted
- 日期：2026-12-04
- 相关：`docs/research/runs_retired.json`、`.workbuddy/skills/research/scripts/research/research_gate.py`、`docs/adr/adr-007-docs-lean-restructure.md`、README §6 D-16

## 上下文

`docs/research/runs/`（4 个运行包、2212 个入库文件、约 15 MB）是研究阶段的证据包：外部来源
取证快照（sources/**，471 个 .py 逐字节校验）+ 六工件 + 台账。其历史使命已完成——5 份研究
findings 的 767 条主张经五门校验后已通过 design_alignment 固化进 design SSOT（767/193/574，
对齐链完好）。用户裁决（2026-12-04）：这些来源只是参考性临时资料，不再需要在工作树维护。

直接删除的问题：research_gate 五门以 runs/ 为输入（G1 逐文件 sha256、G5 六工件），
删除即 LEGACY-RESEARCH 拦截且 OUT-ORPHAN 将 findings 文档误判为孤儿；且 767 条主张的
验证链断裂无交代。

## 决策

1. **归档先于删除**：git 标签 `archive/research-runs-20261204`（指向 9e2387b，含完整 runs/
   树，checkout 即可整树复活）+ 仓库外单文件备份
   `../ai300-archives/research-runs-20261204.tar.gz`（sha256
   `249e7ad11ec82206eb88da76ae3e6b2b19e993ea475d7c25d3b1b241d7673b3c`）。
2. **退役登记**：`docs/research/runs_retired.json` 登记包名、outputs 名录与归档锚点；
   `research_gate.py` 退役模式——清单内包名跳过 G1–G5 校验，其 outputs 研究文档按
   `retired-registered` 处理（标记校验冻结于退役时点，不再对台账做存在性要求）；
   **未来新运行包不在清单内，恢复全量五门校验**（研究治理机制零降级）。
3. **删除**：`docs/research/runs/` 2212 个入库文件全部出工作树；随批清理死引用
   （.gitattributes/.gitignore/commit_gate_policy/directory_policy 中指向 runs/ 的条目）。
4. **保留不变**：`docs/research/*.md` 5 份 findings（研究主张 SSOT）、
   `docs/research/reports/`（E5 例外）、`legacy_exemptions.json`、对齐链 767 条映射。

## 后果

- **校验能力诚实声明**：历史主张的引文逐字校验（G3）永久失去比对对象，验证结论冻结于
  2026-12-04 退役时点；此后主张的正确性由 design SSOT 与对齐基线承载。
- **体积**：工作树 −2212 文件（约 15 MB）；`.git` 历史对象保留（恢复 = 单命令 checkout
  归档标签），克隆体积不变；不做历史重写（保护 #79 前审计链与 tag ledger）。
- **E7**：LEGACY-RESEARCH 更新为"退役模式（历史包跳过/未来包全量）"，机制保留。
- 未来如需新研究，/research 技能照常建立新运行包，全量五门校验自动生效。
