# AR-10 执行面解除覆盖对账台账（G9）

> **状态**：active（L2-P，流水线台账）｜**主题**：AR-10 workflow_disrupt 执行面（通道 C，G1–G9）
> **G1 冻结源**：`docs/design/skill-layer.md` §5.17.2 审批增量块（design_guard `20261208225532-2092d3`）｜SHA-256 `421e5a9e2445ab04…`｜cmp=0
> **同步注记**：本卡在 PR #280 阶段因 main 前进（#276/#279）执行 rebase，线性历史保持；C1/C2 凭证与 G1 冻结哈希不变。
> **五联对账等式**：源条款 4 = spec 4 = ticket 3（T3 覆盖全部）= 测试覆盖 4 = 证据覆盖 4 ｜ `未覆盖` = 0 ｜ `NEW-DEVIATION`/`HASH-DRIFT`/`TGT-MISSING` = 0

| 条款 ID | 源文档定位 | spec 条目 | ticket | 实现/测试落点 | 证据产物 | Gate | 状态 |
|---|---|---|---|---|---|---|---|
| AR-10-01 信任边界 | §5.17.2 增量块 | US-1/IMPL-1 | T1 | `runner.py::execute_plan`（本地对端调用、authorized 门） | 提交 aa96c68；`test_campaign_execution.py` 授权/未授权用例 | commit-gate + pytest | 已覆盖-已验证 |
| AR-10-02 判定规则 | 同上 | US-2/IMPL-2 | T2 | `grade.py::derive_disrupt` 移除执行拒绝分支；四值/双轨/封顶保留 | 提交 aa96c68；GradeExecutionTest 两用例 | pytest 全量 exit=0 | 已覆盖-已验证 |
| AR-10-03 状态机 | 同上 | US-3/IMPL-3 | T1 | `model.py` `execution_state` + `ExecutionEvent`/`ExecutionResult`；`executed` 按事实 | 提交 aa96c68；状态断言与事件链用例 | pytest + 契约 | 已覆盖-已验证 |
| AR-10-04 安全边界 | 同上 | US-4/IMPL-4~5 | T2/T3 | 零 socket（本地对端注入）、未授权 skipped、空计划 skipped、live 不在本批 | 提交 aa96c68；`test_no_network_calls`/`test_unauthorized…` | pytest + BOUNDARY-DIRECTIONS | 已覆盖-已验证 |

## 偏差与例外登记

- **DEV-AR10-01（已闭环）**：design_guard 首轮 plan 措辞未含白名单关键词被自动判 enhancement 放行；改用含「信任边界/判定规则/状态机」的 plan 重提为 architecture（f51de1→dd8ca3→2092d3）；dd8ca3 因 `replace_block` 不受 execute 支持被拒，2092d3 用 `append_block` 成功写入。前两请求均未写设计。
- **DEV-AR10-02（已闭环）**：G5 初次提交被 LEGACY-PATHS 阻断——本地靶场 raw evidence 中形如 `0x79 0x3a 0x20` 的字节被误判为路径；将证据移入 `.planning/redteam-exercise/`（正确工作产物归属）后 PASS，未改证据内容、未放宽门禁。
- **DEV-AR10-03（登记）**：G3 工单图 T3 原拟改三处 `assert executed is False`，实施复核发现其测的是 `build_disrupt_plan`/`run_attack` 描述层入口（AR-10 未改变该语义），故保留断言，另增 `test_campaign_execution.py`；新增"构造入口仍规划态"回归用例。非测试弱化。
- **DEV-AR10-04（登记）**：G8 全量 pytest 首轮 `test_cookie_jar_shared_across_registries`（loopback HTTP）flaky 失败，单独与重跑全量均 PASS；与本批无关。

## G7 双轴评审结论（单遍化）

- **Standards 轴**：纯函数/类型注解保留；执行调度零 socket、executor 注入；测试接缝 `tests/contracts/multi-agent/`（新增 seam 数 0）；设计写入仅在已批准托管块内。
- **Spec 轴**：4 条款逐条比对——执行面/判定/状态机/安全边界全部命中；四值语义、双轨定级、封顶、skipped、只降级不升级保持不变；缺失 0、范围外行为 0。

## G8 验证闭环

- 全量 pytest exit=0；commit-gate L0–L6 全绿（含 LEGACY-PATHS PASS）；registry/drift 绿；
- 两轮研究门返工（标记与哈希）后终判 PASS；design_alignment verify PASS（874 条目/阻塞 0）；design_guard execute 完成并写入 §5.17.2。
- C1/C2/C3 三凭证齐全，回放路径见流转卡 `20261208-ar10-execution-face.md`。
