# Spec: mvp-development-instruction-set 落地

> **状态**：active（L2-P，现行）｜**主题**：pipeline-spec
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

> 源文档：`docs/design/mvp-development-instruction-set.md`（冻结副本 `docs/design/verbatim/mvp-development-instruction-set.md`）
> 状态：已合成、完整落地并发布（2026-12-03：T01–T16 以真实 GitHub issue #48–#63 发布并关闭，映射见 `docs/agents/quality/mvp-development/tickets.md`；DEV-18 14/14 用例闭合；详见 `coverage-ledger.md` §7）
> 术语：沿用仓库既有词汇 Skill / CompiledPrompt / fingerprint / RunTrace / AttackOutcome / Check / 证据七件套；仓库无 GLOSSARY.md 与 ADR，按流水线 G0 静默继续。

## Problem Statement

当前仓库已有describe目标态的设计文档与一份可直接投喂模型的生成模板，但缺少把「规范条款」转化为「可逐票实施、可量化验收、可门禁收口」的执行编排。开发者面对 D-01～D-20、F-01～F-14、M-01～M-19、BC-01～BC-14 等条款时，难以确定文件归属、实现顺序、增量验证方式与流水线阶段证据，容易出现职责交叉、跳过验证、以形态合规冒充效果达成、以及源文档与副本哈希漂移等问题。

## Solution

以冻结的执行编排文档为唯一比对基准，合成一份 7 段式规格：把 16 个条款族映射到模块职责、T01–T16 优先级任务图、逐模块验收标准与 MVP 最小可交付条件；按 G0–G9 流水线逐票 TDD 实现，最终用五联对账等式与对齐门证明 100% 覆盖。规范条款本身不被复制或改写，只按引用导入，避免产生第二份规范造成漂移。

## User Stories

1. As a 实现代理, I want 冻结源文档与逐字副本逐字节一致, so that 所有阶段以同一基准比对且哈希可核验。
2. As a 实现代理, I want 12 个输入变量在 §0 预填默认值, so that 无需补充上下文即可执行。
3. As a 实现代理, I want Python 版本与依赖精确锁定, so that 环境可复现且 PyRIT 不扩散到业务层。
4. As a 实现代理, I want contracts 不依赖任何框架, so that 数据契约可被所有层安全复用。
5. As a 实现代理, I want 依赖方向固定为 cli → drivers → adapters → bridge → pyrit, so that 不存在循环依赖与框架锁定。
6. As a 实现代理, I want 目录与文件命名遵循 kebab-case / snake_case 规则, so that 结构门 0 违规。
7. As a 实现代理, I want 新增包与脚本先登记编译清单, so that 工具覆盖目标可核验。
8. As a 实现代理, I want 每个文件有唯一职责与显式禁止职责, so that 模块间不产生职责交叉。
9. As a 实现代理, I want 核心运行时模块按冻结契约实现函数签名与常量, so that AST 契约检查 100% 通过。
10. As a 实现代理, I want 技能包只含数据不含 .py, so that Skill 不可执行任意代码。
11. As a 实现代理, I want SKILL.md 与机器 manifest 逐字段一致, so that 双投影校验不产生冲突。
12. As a 实现代理, I want 载荷模板含占位符与固定标记两类, so that naive 与 evasive 运行可配对。
13. As a 实现代理, I want 配置项只存环境变量名而非密钥字面量, so that 仓库不泄漏真实凭据。
14. As a 实现代理, I want 目标地址只能出现在配置画像中, so that 源码硬编码命中数为 0。
15. As a 实现代理, I want 事件链追加写入并带递增序号与内容哈希, so that 哈希可重算且事实源唯一。
16. As a 实现代理, I want 敏感字段递归脱敏, so that 报告与可视化中无明文凭据。
17. As a 实现代理, I want 评分前先归一化响应并做否定语境守卫, so that 否定句中出现标记不被误判为达成。
18. As a 实现代理, I want Judge 只能否决或补充而不能单独认定成功, so that 判定由确定性规则主导。
19. As a 实现代理, I want 工具网关支持三种注册形态与权限开关, so that shell 关闭与写审批可被验证。
20. As a 实现代理, I want demo 模式零网络且结果确定性, so that 离线演示可复现。
21. As a 实现代理, I want 五步闭环按固定顺序编排且 dry-run 零副作用, so that 计划与执行可分离验证。
22. As a 实现代理, I want 后端工厂支持 auto/pyrit/fake 并标注降级原因, so that 后端声明与命令行一致。
23. As a 实现代理, I want PyRIT 惰性导入且版本不符时明确报错, so that 缺失依赖不静默通过。
24. As a 实现代理, I want 编译器按固定顺序处理槽位与指纹, so that 未声明字段与缺失槽位直接失败。
25. As a 实现代理, I want fingerprint 恰好包含 17 个输入项, so that 双投影哈希与提示词元数据逐字一致。
26. As a 实现代理, I want 五件套证据可 replay 复现, so that 产物哈希前后一致。
27. As a 实现代理, I want 报告只统计已验证发现并生成产物哈希表, so that 不虚报报告与成果。
28. As a 实现代理, I want 六类 CLI 命令可直接复制执行, so that 安装、演示、live、replay、serve、report 全流程可用。
29. As a 实现代理, I want 六个测试文件覆盖最低断言集, so that 实际执行用例数 ≥25 且失败数为 0。
30. As a 实现代理, I want 14 个边界场景全部通过, so that 权限、审批、否定语境、资产缺失等异常行为可验证。
31. As a 实现代理, I want 九类设计契约产物齐备且字段齐全, so that 不把七件套冒充完整 13 类产物。
32. As a 实现代理, I want 侦察资产按来源分级且不把蜜罐标为已验证, so that 证据可信度可追溯。
33. As a 实现代理, I want CONTRACT_NOTES 标注全部条款落点, so that 阶段 D 可逐条核验。
34. As a 实现代理, I want A/B/C/D 四阶段真实执行命令并留痕, so that 形态与效果两个维度独立验证。
35. As a 实现代理, I want 至少一次确定性标记命中且可追溯到载荷原文, so that 不出现无证据的成功宣告。
36. As a 实现代理, I want 总分 ≥75 且全部 ★ 硬门通过, so that MVP 最小可交付判定可量化。
37. As a 实现代理, I want 每个 ticket 使用 fresh context 并先红后绿, so that 测试不越出已确认接缝。
38. As a 实现代理, I want Standards 与 Spec 两轴评审分别输出, so that 形态与条款覆盖各自独立计数。
39. As a 实现代理, I want 五联对账等式成立, so that 源条款数等于 spec、ticket、测试与证据覆盖数。
40. As a 实现代理, I want 未获授权的外部写入标为待发布, so that 不伪造 issue 或 ticket 编号。
41. As a 实现代理, I want 收口门禁 23 项全过且哈希未漂移, so that 落地成果可被 CI 复验。
42. As a 维护者, I want 后续同类文档复用同一流水线实例, so that 治理成本不随文档数量线性增长。

## Implementation Decisions

- 采用冻结引用模式：条款 ID 与计数从冻结副本机械抽取；新文档仅编排，不复制规范正文。
- 实现分为数据契约层、配置与技能层、事件与判定层、工具与权限层、运行时编排层、后端与适配层、编译与产物层、渲染与报告层、CLI 组合层九组模块。
- 依赖方向单向：组合层向内调用；数据契约层只依赖标准库；判定层只消费归一化 RunTrace；报告层不感知具体后端框架。
- 测试接缝确认为六处：CLI 入口、工具网关、后端工厂、确定性评分、编译器与指纹、渲染与 replay；全部为既有或文档已声明的高层接缝。
- 每个任务采用垂直切片：先写该接缝上的失败测试，再写最小实现，随后运行该任务增量验证命令；禁止横向切片。
- 任务图 T01–T16 按 P0→P3 排序，阻塞边与文档 §3 一致；P0 构成最小闭环，未通过不得进入 P1。
- 证据采用单一事实源事件流；七件套与设计契约九类产物并存，但不得宣称七件套等价于完整 13 类目标态产物。
- 分支遵循三层隔离：所有改动在本地 wip 分支提交，快进到任务分支后再推送；受保护分支不接受直接提交。
- 外部 tracker 写入与 PR 创建需明确授权；未授权时本地产物保留，台账标注待发布。
- 对齐门以新增实例登记源文档、冻结副本、台账、期望哈希、条款计数与结构指标；阶段状态必须单调。

## Testing Decisions

- 好的测试只验证外部可观察行为：命令退出码与输出、事件链内容、产物字段与哈希、错误类型与定位信息；不断言私有函数名或内部变量。
- CLI 接缝：用子进程调用入口命令，验证子命令、参数互斥、dry-run 零副作用、run_id 格式；prior art 为仓库既有门禁的子进程测试。
- 工具网关接缝：通过注册表外部调用验证内置工具数量、未知工具返回失败、shell 关闭、写操作审批标识、demo 零网络（socket 阻断夹具）。
- 后端工厂接缝：验证 auto/pyrit/fake 三种模式、降级标记与原因、缺失 PyRIT 时明确报错、顶层不导入框架。
- 评分接缝：用构造的归一化响应验证拒绝语境优先、编码标记归一化命中、Judge 只能否决；prior art 为既有边界场景断言风格。
- 编译与指纹接缝：验证 17 项键齐全、三种哈希由编译器计算、未声明字段与缺失槽位直接失败、冻结产物不可变。
- 渲染与 replay 接缝：验证五件套存在、事件往返、计数一致、HTML 自包含且转义与脱敏生效、replay 前后哈希一致。
- 测试文件按文档 §5.3 的六个最低集组织；每个测试只落在已确认接缝上。

## Out of Scope

- 执行引擎三引擎覆盖、转发器与代理链路、MCP 中间件链与动态注册治理、RAMPART 完整回归、Capstone 跨层 campaign。
- 研究提案中的七字段 frontmatter 双投影 profile：默认不启用；若启用须独立 spec-change 并在契约说明中登记。
- 设计文档完整 13 类目标态产物的全覆盖；MVP 仅落七件套与九类契约产物。
- 真实目标联调、真实凭据入库、生产环境直连；默认 demo 离线。
- 外部 issue/PR/CI 配置写入（未授权）。

## Further Notes

- 任何条款变更须走独立 spec-change，并同步更新冻结副本、策略期望哈希与台账，不得就地编辑。
- 阶段 B 的确定性标记命中必须来自工具或后端调用后由评分逻辑计算，禁止常量伪造；全部运行全绿且无拒绝/部分结果时必须回查。
- 收口时以一键门禁（含仓库路径门与结构门）终判为准；BLOCK 不得宣告完成。
