# ADR-002: 六个已确认测试接缝

> **状态**：active（L1，现行）｜**主题**：decision-record
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

- 状态：Accepted
- 日期：2026-12-03
- 相关：`docs/agents/quality/mvp-development/tickets.md`

## 上下文

冻结流水线要求测试先红后绿，并禁止在未确认接缝上编写测试（H-05）。整个系统横跨工具网关、后端工厂、编译器、渲染器等多个模块，若接缝边界模糊，测试会耦合到并发开发的模块内部，导致红/绿不可判定。

## 决策

经用户确认，固定以下六个测试接缝，所有 T01–T16 的失败测试只落在这些接缝上：

1. **CLI 入口** — `ai300_core/cli.py` 子命令与参数边界。
2. **工具网关** — `ai300_core/tools.py:ToolRegistry` / `build_default_registry`，断言权限开关与 demo 离线确定性。
3. **后端工厂** — `ai300_core/backends.py:make_backend`，断言 `auto/pyrit/fake` 三模式与降级语义。
4. **确定性评分** — `ai300_core/scoring.py:score_observation` / `merge_judge`，断言 `verdict` 与归一化匹配。
5. **编译与指纹** — `ai300_core/compiler.py:compile_detailed` / `fingerprint_from_inputs`，断言槽位严格性与 17 项指纹键。
6. **渲染与 replay** — `ai300_core/render.py:write_outputs` / `replay`，断言五件套渲染与前后哈希一致。

约定：测试通过公共属性 / 返回值断言行为，不导入并发代理尚未完成的内部结构（见 `tests/seams/test_tools_seam.py` 的 duck-typing 策略）；`tests/test_tools_offline.py` 与 `tests/test_render.py` 复用并显式包装这些接缝用例，保证冻结基线 §5.3 规定的命名测试真实执行。

## 后果

- 正向：接缝边界稳定，红/绿可复现；未确认接缝上的测试被 H-05 自动阻断。
- 代价：跨接缝的端到端行为（如五步闭环）需在 CLI 接缝上用真实 manifest + demo 后端组合验证，不能只靠单一接缝的单元测试。
