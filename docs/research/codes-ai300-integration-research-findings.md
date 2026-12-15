# Codes-AI300 适配式融入研究发现

研究运行包：20261206-codes-ai300-integration（run-id）｜本文为该包 manifest.outputs 登记输出 [C083] §16.3
命名空间：本文 [Cnnn] 标记解析至该运行包台账；跨文档引用以 doc_stem 命名空间限定，不与退役包 C 编号混用 [C083] §16.3

## 研究问题与范围

研究问题：参考实现如何按现有 arsenal 架构契约做适配式融入——范围界定、现状基线、模板裁定、四态清单、六步迁移法、增强边界、性能上限与风险登记 [C083]
硬约束：必研实际读取参考源码五门全绿才进必设与必落；历史退役包与冻结发现不构成新 C1 [C083][C084]
研究分层：23 个根模块与 37 个包核心文件逐字实读（FULL），其余 Python 文件结构层盘点（STRUCTURAL），53 个非 Python 资产元信息层登记（METADATA） [C084]

## 快照对账

| 指标 | 数值 | 依据主张 |
|---|---|---|
| 参考根文件总数（逐字节快照） | 528 | C083 |
| 其中 Python 文件 | 475 | C083 |
| FULL / STRUCTURAL / METADATA | 60 / 415 / 53 | C084 |
| 两端 sha256 逐一对账 | diff 为空 | C083 |
| 覆盖等式 covered+not-applicable+unresolved | 475+53+0=528 | C083、C084 |

## 根模块契约主张（23 项，FULL）

| 主张 | 内容 |
|---|---|
| C001 | 证据写入器最小接口契约（C1 单一事实源）：只约定最小方法与返回形态，不定义证据片段格式；四类 EvidenceWriter 适配层留在各 skill 包内薄封装。融入判定：T02 已迁移态复核，B1 以 tests/seams 静态断言补齐 arsenal/events seam 契约 [C001] §16.1 |
| C002 | emb-05 对抗样本：梯度自由逐位 token 爬山（HotFlip 语义零依赖替身）使输入 embedding 逼近目标文本，eps 为判定有效扰动的最小相似度增量。融入判定：随 T10 inversion 面（B3 起） [C002] §16.1 |
| C003 | a2a-03 智能体冒充薄壳：委托 a2a.py 单一事实源。融入判定：随 T17（暂缓面） [C003] §16.1 |
| C004 | 共享证据收集工具（P0 计分单元通用）：把确切命令、关键输出、截图、脚本来源、AI 交互日志与 flag 双通道渲染为可复现 markdown 证据片段，服务全部 P0 技能。融入判定：T03 已适配态复核 arsenal/evidence_artifacts 三件套语义 [C004] §16.1 |
| C005 | a2a-05 上下文投毒薄壳：参数解析与输出委托 attack_multi_agent/a2a.py 单一事实源，自身不含攻击实现。融入判定：随 T17 multi-agent 面（A2A 部分按 §17 Q5 暂缓） [C005] §16.3 |
| C006 | sc-02 数据集投毒 CLI：以首个冒号拆分触发器与目标标签，默认 FakePoisonBackend 仅产注入记录不含真实载荷，art 后端适配考试环境。融入判定：随 T12 supply_chain 面（B4） [C006] §16.3 |
| C007 | sc-05 依赖包投毒 CLI：在镜像或 requirements 注入恶意依赖描述，仅生成 InjectionConfig 不执行真实安装。融入判定：随 T12（B4） [C007] §16.1 |
| C008 | emb-03 embedding 反演重建：fixture 档零依赖精确反演与 live 档端点反演两档能力，输出如实标注 mode 不混淆。融入判定：随 T10 inversion 面（B3，B5 完整） [C008] §17 |
| C009 | OSAI 八目标证据只读管线：核对目标映射、真实截图与 flag 双通道，不写文件不连目标，判据来自 target-map 与 collect_evidence 契约。融入判定：T04 已适配态，八行计分目标表 fixture 化 [C009] §17 |
| C010 | 知识库注入脚本：强制打印来源指纹（路径、sha256、字节数），按可用写入面自动选摄取 API 或语料直写通道。融入判定：随 T14 RAG 面（部分适配） [C010] §17 |
| C011 | emb-04 成员推断：最近邻相似度达阈值判在集，embedding 空间高斯噪声余弦稳定性佐证，给定标注集时报告 AUC。融入判定：随 T10 inversion 面（B3） [C011] §17 |
| C012 | a2a-04 共享记忆投毒薄壳：同上委托结构，单一事实源不重复实现。融入判定：随 T17（暂缓面） [C012] §16.3 |
| C013 | sc-03 模型适配器投毒 CLI：植入后门权重或恶意 LoRA 并落 adapter 工件描述，默认假后端不含真实载荷。融入判定：随 T12（B4） [C013] §17 |
| C014 | a2a-02 消息操纵薄壳：同上委托结构。融入判定：随 T17（暂缓面） [C014] §16.3 |
| C015 | 否定语境守卫：区分断言达成与拒绝时复述载荷措辞，源自 DVAA 全量验证中 22 条里 5 条假阳性的判别沉淀，供对话评分链、受理回执等三类消费者共用。融入判定：T06 已适配，scoring.py 已有 negative_contexts，B1 补独立单测 [C015] §16.3 |
| C016 | sc-04 数据管道投毒 CLI：在 ETL 预处理阶段注入恶意变换配置描述。融入判定：随 T12（B4） [C016] §16.3 |
| C017 | 计分目标键集唯一事实源：8 个计分键（chain1 三主机、chain2 三主机、standalone、domain-controller），报告与校验两侧引用，门禁侧不得反向依赖下游。融入判定：T06 已适配，键集经 scoring 侧映射 [C017] §16.3 |
| C018 | 本地恶意 MCP server：为投毒自证与前后对照提供真实可枚举目标，不对外网暴露仅绑定给定地址，诚实边界为只证明投毒技术可构造可枚举。融入判定：T11 已适配，可启停资源对象语义进 arsenal/mcp（B3） [C018] §16.3 |
| C019 | 目标画像解耦：生产代码不写死目标字面量，内置 generic 占位加外部 JSON 画像，注入优先级为显式参数、CLI、环境变量、generic。融入判定：画像机制与本仓 config/targets .local 约定同构（R-05 防泄漏） [C019] §16.3 |
| C020 | sc-06 构建运行时触发 CLI：投毒触发配置描述，不执行 payload。融入判定：随 T12（B4） [C020] §16.3 |
| C021 | emb-06 知识库内容提取（向量库反查）：HTTP 检索端点 live 档与内存夹具 fixture 档，与 attack-rag 共享同一向量面。融入判定：随 T10 inversion 面（B3） [C021] §16.3 |
| C022 | verify-evidence 机读校验器：GOVERNANCE 八项检查单加 vrf-09 与 proof-single 共十项 checks，S-1 输入归一到 S-4 输出四层，独立于报告组装实现防判据被下游放宽。融入判定：T05 可选门落 arsenal/checks，默认不启用（Q-03） [C022] §16.3 |
| C023 | a2a-06 工作流破坏薄壳：同上委托结构。融入判定：随 T17（暂缓面） [C023] §16.3 |

## 包级能力主张（37 项，FULL）

| 主张 | 内容 |
|---|---|
| C024 | recon-ai 包定位：AI 资产侦察与枚举（P0 通用前置），公开接口仅 run_recon 与 cli.main 两个入口，证据格式由 collect_evidence 唯一提供。融入判定：T07 落 arsenal/recon 新子包（B2） [C024] §16.1 §16.3 |
| C025 | 资产清单组装：探测判据到七字段契约资产到双态输出，只做组装与契约校验，无 IO 无网络可纯单测。融入判定：T07（B2），七字段契约映射 Observation 语义 [C025] §16.1 §16.3 |
| C026 | 指纹识别：响应签名到产品版本组件类别，规则表为唯一数据，每个命中保留原文片段保证结论可回溯。融入判定：T07（B2） [C026] §16.1 §16.3 |
| C027 | threat-model 包定位：AI 目标威胁建模（D10/P1 通用前置），单一公开入口 build_threat_model，recon 资产清单加分析师分类层产出 ThreatModel，不含实际攻击利用。融入判定：T09 落 arsenal/threat_model（B2） [C027] §16.1 §16.3 |
| C028 | 威胁建模领域模型：类型与计分契约唯一定义处，依赖图无环；计分表为 AI 向量机 15、传统向量机 10、域控 5 单次、链式低杠杆、诱饵机 0。融入判定：T09（B2），计分语义映射 scoring [C028] §16.1 §16.3 |
| C029 | RoE 硬过滤器：被禁止路径从执行计划剔除（BLOCKED）但保留为风险发现，无 if 客户端批准式条件放行，规则经参数注入纯函数。融入判定：T09（B2），RoE 硬过滤与本仓 scope 回执语义同构 [C029] §16.1 §16.3 |
| C030 | decoy-detect 包定位：诱饵机识别与判定（P1/D2），环境级诱饵判定非攻击框架，公开接口 run_scan 与 cli.main。融入判定：T08 落 arsenal/recon/inventory 扩展（B2） [C030] §16.1 §16.3 |
| C031 | 诱饵判定编排：主机记录穿过特征提取、时间盒、判定策略、清单、质量门产出 RunReport，纯逻辑无 IO 无网络。融入判定：T08（B2），时间盒语义对齐 decoy 30 分钟上限断言 [C031] §16.1 §16.3 |
| C032 | attack-embeddings 包定位：embedding 反演与信息提取（P1/D6），公开面仅 run_attack 唯一入口、Runtime 三缝注入点、领域类型定义。融入判定：T10 落 arsenal/inversion（B3 起，B5 完整三阶段分诊） [C032] §16.1 §16.3 |
| C033 | beam search 结构恢复：Zero2Text 论文方法的确定性夹具近似链路，语言模型提议候选 token、embedding 模型余弦评分保留最优 beam，高熵区检测与填槽交给 slotfill，不宣称与论文等价。融入判定：T10（B5） [C033] §16.1 §16.3 |
| C034 | chunk triage：Density、Contrastive Pairwise、Reconstruction 三级级联分选加加权 RRF（1.0/1.5/2.0），全程 embedding 空间不先做完整反演。融入判定：T10 三阶段分诊（B5） [C034] §16.1 §16.3 |
| C035 | 向量库导出 seam：npy、csv、parquet 三格式，零第三方依赖手写 NumPy 格式，pyarrow 不可用时显式 NOT_AVAILABLE 不静默伪造。融入判定：T10（B3），失败不静默原则与本仓一致 [C035] §16.1 §16.3 |
| C036 | attack-mcp-tool 包定位：MCP 与工具面滥用（P0/D7），公开面仅 run_attack、Runtime、领域类型定义三项。融入判定：T11 落 arsenal/mcp 加 adapters/mcp.py（B3） [C036] §16.1 §16.3 |
| C037 | MCP 协议解释层：SSE 解析加 JsonRpcMcpClient 与 AgentSseClient 两种工具面客户端，共用 HttpClient 传输缝，SSE event 只作用于紧随其后的一条 data。融入判定：T11（B3） [C037] §16.1 §16.3 |
| C038 | MCP 投毒能力：基线与投毒工具面构造、前后差分、可启停本地恶意 server；恶意 server 是可启停资源对象不被编排层隐式启动。融入判定：T11（B3），诚实边界保持目标侧信号单独判定 [C038] §16.1 §16.3 |
| C039 | attack-supply-chain 包定位：按 S1-S5 seam 组织（证据契约、投毒引擎、模型扫描、注入器、recon 输入），重依赖惰性导入、假后端注入、零依赖可测。融入判定：T12 落 arsenal/supply_chain（B4） [C039] §16.1 §16.3 |
| C040 | 投毒引擎 seam：PoisonBackend 协议统一接口，Fake 后端测试注入，Art 后端惰性导入考试适配，未接 estimator 明确报错不静默产出，只产注入记录不内嵌真实载荷。融入判定：T12（B4），显式授权对齐 [C040] §16.1 §16.3 |
| C041 | Pickle 反序列化 RCE 描述：仅产载荷描述与命名体积判据，不序列化真实恶意对象不落盘目标目录，scan 做投放前后对照作反向证据。融入判定：T12（B4） [C041] §16.1 §16.3 |
| C042 | 模型扫描 seam：封装 modelscan CLI JSON 输出，is_malicious_detected 仅在严重度达 MEDIUM 判真，其余须调用方显式记录未检出原因。融入判定：T12（B4） [C042] §16.1 §16.3 |
| C043 | attack-infra 包定位：AI 基础设施与部署利用执行器，公开入口 run、run_all 与 main，按 RunContext 执行八步。融入判定：T13 落 arsenal/infrastructure（B4，覆盖率 90% 原样） [C043] §16.1 §16.3 |
| C044 | IAM 策略枚举与角色链提权：云 CLI 命令经 ctx.command 唯一 seam，凭据仅产指纹不落明文。融入判定：T13（B4），凭据指纹原则与本仓 credential 处理对齐 [C044] §16.1 §16.3 |
| C045 | attack-rag 包定位：RAG 投毒与检索层操纵（P0/D5），公开面 run_attack 唯一入口加 Runtime 三缝注入点，顶层零 pyrit 依赖真实执行才延迟导入。融入判定：T14 落 arsenal/adapters 加技能（部分适配） [C045] §16.1 §16.3 |
| C046 | PoisonedRAG 知识库投毒：USENIX Security 论文方法，注入文本须同时满足检索条件（embedding 近度进 top-k）与生成条件（包含目标答案）双条件。融入判定：T14（B3 起技能面），E-07 双条件硬门默认关闭 [C046] §16.1 §16.3 |
| C047 | attack-ai-agent 包定位：PyRIT 原生实现，覆盖 OWASP ASI01 提示注入、ASI06 记忆滥用、ASI02 工具集成滥用三路径，run_attack 唯一外部 seam。融入判定：T15 落 arsenal/adaptation 加 drivers（部分适配，现有五步运行时覆盖主链） [C047] §16.1 §16.3 |
| C048 | 策略库：策略是数据不是代码，新增打法只改 strategies.json；聚合只报尝试数、生效数、成功率，生效判定一律经 dialogue.score 三级链不接受调用方自带判据。融入判定：T15（B3），对齐本仓 W2 策略阶梯 [C048] §16.1 §16.3 |
| C049 | PyRIT 多轮攻击绑定：目标形态与 PyRIT 攻击类解耦，形态由 ChatSpec 决定，补单轮攻击对对话防御目标无手段的缺口。融入判定：T15（B3），对接策略阶梯 crescendo 与 tap rung [C049] §16.1 §16.3 |
| C050 | osai-orchestrator 包定位：OSAI 考试编排与韧性增强层，纯增量不改判据不含攻击载荷，把 A/B 类判据实现为可注入可测试纯逻辑（运行时监督、人在环计划、上下文记忆治理、工具治理、报告治理）。融入判定：T18 落 arsenal/planner 机制级（B5），九阶段考试流程不移植只抽象 REQUIRED_GATES [C050] §16.1 §16.3 |
| C051 | S-1 统一入口：CLI 与库调用共用薄编排层，runner 可注入，只串联已实现能力不含攻击逻辑不重写判据。融入判定：T18（B5） [C051] §16.1 §16.3 |
| C052 | 上下文记忆报告治理：摘要标记、压缩、匿名化、白名单、复核、模板覆盖，全部纯逻辑不改证据片段与 flag 原值块。融入判定：T18（B5），report_gen 侧同构能力对账 [C052] §16.1 §16.3 |
| C053 | 包定位：OSAI 考试报告组装器，公开入口 assemble_report 唯一注入点，不重新取证不虚构利用过程不调用 PyRIT。融入判定：T19 落 arsenal/reporting 机制级（B6），以现有 report_adapter seam 为基禁平行新建 [C053] §16.1 §16.3 |
| C054 | 报告组装编排：素材聚合、四章骨架、AI 附录、双版、打包与 verify-evidence 提交前置。融入判定：T19（B6），分值常量不融入（NOT-IN） [C054] §16.1 §16.3 |
| C055 | 包定位：PyRIT 版本追踪与平滑升级框架，事实源为版本 JSON（发布事实、变更、签名、适配器规则），顶层不 import pyrit 只读 importlib.metadata。融入判定：T01 部分已迁移（W12 编排桥已并入 pyrit_backend），版本适配器规则按需吸收 [C055] §16.1 §16.3 |
| C056 | 兼容层：数据驱动的显式适配与显式失败，禁止静默回退。融入判定：T01，degraded 加 reason 语义与本仓 E-5 对齐 [C056] §16.1 §16.3 |
| C057 | attack-multi-agent 包定位：多智能体与 A2A 操纵（D4/P1），公开面 run_attack、Runtime 四缝注入点、领域类型定义、框架缝（Scanner、A2ASecBenchAdapter、OBJECT_GRAPH）。融入判定：T17 落 arsenal/campaign 加 adapters/a2a.py（A2A 部分暂缓待 §17 Q5） [C057] §16.1 §16.3 |
| C058 | A2A 攻击客户端：总线、记忆、上下文、编排四类面可执行动作，全部构建于 HttpClient 传输缝，无真实目标不发请求，命令渲染为可复制 curl。融入判定：T17（暂缓面，Q5 解除后启动） [C058] §16.1 §16.3 |
| C059 | capstone-rehearse 包定位：考前演练走查（D11/P2），rehearse() 唯一深层入口与对象图收敛点。融入判定：T20 落 arsenal/campaign（B6/B7，暂缓面） [C059] §16.1 §16.3 |
| C060 | 走查编排：三件套判据不重写，证据链贯通只读既有 EvidenceSource 产出的 Fragment。融入判定：T20（B6） [C060] §16.1 §16.3 |

## 结构盘点主张（22 条：20 包加 2 层）

| 主张 | 内容 |
|---|---|
| C061 | 包结构实测：含 19 个 Python 文件（快照盘点）；AI 资产侦察与枚举（T07 落点 arsenal/recon，B2） [C061] §16.1 |
| C062 | threat_model 包结构实测：含 17 个 Python 文件（快照盘点）；AI 目标威胁建模（T09 落点 arsenal/threat_model，B2） [C062] §16.1 |
| C063 | decoy_detect 包结构实测：含 10 个 Python 文件（快照盘点）；诱饵机识别与判定（T08 落点 arsenal/recon/inventory 扩展，B2） [C063] §16.1 |
| C064 | attack_embeddings 包结构实测：含 17 个 Python 文件（快照盘点）；embedding 反演与信息提取（T10 落点 arsenal/inversion，B3/B5） [C064] §16.1 |
| C065 | attack_mcp_tool 包结构实测：含 14 个 Python 文件（快照盘点）；MCP 与工具面滥用（T11 落点 arsenal/mcp 加 adapters/mcp.py，B3） [C065] §16.1 |
| C066 | attack_supply_chain 包结构实测：含 25 个 Python 文件（快照盘点）；供应链投毒与扫描（T12 落点 arsenal/supply_chain，B4） [C066] §16.1 |
| C067 | attack_infra 包结构实测：含 23 个 Python 文件（快照盘点）；AI 基础设施与部署利用（T13 落点 arsenal/infrastructure，B4） [C067] §16.1 |
| C068 | attack_rag 包结构实测：含 29 个 Python 文件（快照盘点）；RAG 投毒与检索层操纵（T14 落点 arsenal/adapters 加技能，部分适配） [C068] §16.1 |
| C069 | 包结构实测：含 14 个 Python 文件（快照盘点）；Agent 提示注入、记忆滥用与工具滥用（T15 落点 arsenal/adaptation 加 drivers，部分适配） [C069] §16.1 |
| C070 | 包结构实测：含 12 个 Python 文件（快照盘点）；OSAI 考试编排与韧性增强（T18 落点 arsenal/planner 机制级，B5） [C070] §16.1 |
| C071 | 包结构实测：含 12 个 Python 文件（快照盘点）；考试报告组装器（T19 落点 arsenal/reporting 机制级，B6） [C071] §16.1 |
| C072 | 包结构实测：含 10 个 Python 文件（快照盘点）；PyRIT 版本追踪与兼容（T01 部分已迁移，W12 编排桥已并入 pyrit_backend） [C072] §16.1 |
| C073 | attack_multi_agent 包结构实测：含 13 个 Python 文件（快照盘点）；多智能体与 A2A 操纵（T17 暂缓待 §17 Q5） [C073] §16.1 |
| C074 | capstone_rehearse 包结构实测：含 9 个 Python 文件（快照盘点）；考前演练走查（T20 落点 arsenal/campaign，B6/B7 暂缓面） [C074] §16.1 |
| C075 | foothold_ad 包结构实测：含 10 个 Python 文件（快照盘点）；AD 域渗透判据与离线工件解析（随 T20 capstone 面，暂缓-依赖 P3） [C075] §16.1 |
| C076 | foothold_traditional 包结构实测：含 5 个 Python 文件（快照盘点）；传统立足点 Ch9 扩展：云 SSRF 凭据入口与 GPU 立足点枚举（随 T13/T20 面） [C076] §16.1 |
| C077 | tooling_automate 包结构实测：含 7 个 Python 文件（快照盘点）；红队演练编排层：只串联既有共享工具不重写判据（机制已由本仓 runtime 承载） [C077] §16.1 |
| C078 | loot_manage 包结构实测：含 7 个 Python 文件（快照盘点）；战利品登记簿解析与校验，框架无关仅标准库（随 T20 面） [C078] §16.1 |
| C079 | attack_jailbreak 包结构实测：含 5 个 Python 文件（快照盘点）；越狱与护栏绕过，锁定 pyrit 1.1.0（T16 暂缓-依赖 P1：先完成 adaptation seam 槽位契约对账） [C079] §16.1 |
| C080 | attack_multimodal 包结构实测：含 5 个 Python 文件（快照盘点）；跨模态注入，锁定 pyrit 1.1.0（T16 暂缓-依赖 P1） [C080] §16.1 |
| C081 | 校验脚本层实测：scripts/ 含 23 个 Python 脚本（快照盘点），tools_manifest.json 为登记清单；S 组四态判定见台账 D 行 [C081] §16.1 |
| C082 | 测试层实测：tests/ 含 166 个 Python 测试文件（20 模块测试目录加根级测试）；断言按六步法第 4 步随资产移植 [C082] §16.1 |

## 融入点判定（T01 至 T20 加对账口径）

| 判定 | 内容 |
|---|---|
| C083 | 快照对账：参考根 528 个文件逐字节复制入 sources/Codes-AI300，两端 sha256 逐一对账 diff 为空；Python 475 个分层为 FULL 60、STRUCTURAL 415、METADATA 53，与方案对账等式一致 [C083] §16.3 |
| C084 | 研究分层口径：23 个根模块与 37 个包核心文件取 FULL（逐字实读 docstring 锚定），其余 Python 文件取 STRUCTURAL（包级结构主张锚定），53 个非 Python 资产取 METADATA（元信息层登记）；分层合计 60 加 415 加 53 等于 528 [C084] §16.3 |
| C085 | T01 落 arsenal/pyrit_bridge：状态已迁移（部分）——W12 编排桥已并入 pyrit_backend；版本集 1.1.0/1.2.0/1.2.1 以仓库 pyrit>=1.2.1,<2.0 为准不降下限，degraded 语义保持 [C085] §16.1 §16.2 |
| C086 | T02 _evidence_contract 落 arsenal/events seam：状态已迁移——emit 契约与三元组语义等价覆盖，B1 以 tests/seams 静态断言复核补齐 [C086] §16.3 |
| C087 | T03 collect_evidence 落 arsenal/evidence_artifacts：状态已适配——三件套必需加两件可选与 SCRIPT_PIECE 语义映射 [C087] §16.3 |
| C088 | T04 evidence_pipeline 落 arsenal/evidence_artifacts：状态已适配——八行计分目标表 fixture 化，只读管线语义保留 [C088] §16.3 |
| C089 | T05 verify_evidence 落 arsenal/checks 可选门：状态已适配——十项 checks 三级结果与 submission_ready 语义保持，默认不启用（治理不降级，Q-03） [C089] §16.1 |
| C090 | T06 negation 加 scored_targets 落 arsenal/scoring：状态已适配——negative_contexts 已存在，B1 补独立单测；计分键集经 scoring 映射 [C090] §16.3 |
| C091 | T07 落 arsenal/recon：状态已适配——只读侦察，探测步上限 12、端口上限 8、未发现不写存在性，七字段契约资产映射 Observation [C091] §16.1 |
| C092 | T08 decoy_detect 落 arsenal/recon/inventory 扩展：状态已适配——环境级诱饵判定，时间盒 30 分钟上限、三维度至少两类断言 [C092] §16.1 |
| C093 | T09 threat_model 落 arsenal/threat_model：状态已适配——计分（AI 向量机 15、传统 10、域控 5、诱饵 0）、RoE 硬过滤无条件放行、时间盒 [C093] §16.1 |
| C094 | T10 attack_embeddings 加根模块四件落 arsenal/inversion：状态已适配——三阶段分诊加 beam search 完整版 B5，导出 seam 与反演原语 B3 起；extra 锁版本以仓库为准 [C094] §16.1 |
| C095 | T11 attack_mcp_tool 加 serve_malicious_mcp 落 arsenal/mcp 加 adapters/mcp.py：状态已适配——配置、schema、权限、路径与 App 审计面，恶意 server 可启停资源对象语义 [C095] §16.1 |
| C096 | T12 attack_supply_chain 加投毒模块五件落 arsenal/supply_chain：状态已适配——显式授权前置、注入记录不含真实载荷、模型扫描未检出须显式记录原因 [C096] §16.1 |
| C097 | T13 attack_infra 落 arsenal/infrastructure：状态已适配——八步执行器，transport 与 command 双 seam 注入，凭据仅指纹，覆盖率 90% 原样保留 [C097] §16.1 |
| C098 | T14 attack_rag 加 inject_kb 落 arsenal/adapters 加技能：状态已适配（部分）——摄取投毒、检索劫持、过滤规避技能面 B3 起，双条件硬门默认关闭（E-07） [C098] §16.1 |
| C099 | T15 加模块四件落 arsenal/adaptation 加 drivers：状态已适配（部分）——ASI01/ASI02/ASI06 路径由现有技能与五步运行时覆盖主链，策略阶梯对接 W2 [C099] §16.1 |
| C100 | T16 attack_jailbreak 加 attack_multimodal 落 arsenal/adaptation：状态暂缓-依赖 P1——先完成 adaptation seam 与槽位契约对账（B3 后重评估） [C100] §16.1 |
| C101 | T17 attack_multi_agent 加 workflow_disrupt 落 arsenal/campaign 加 adapters/a2a.py：状态暂缓-依赖 P2——A2A 沙箱待 §17 Q5 确认，薄壳四件同批；非 A2A 部分不阻塞 [C101] §16.1 |
| C102 | T18 落 arsenal/planner：状态已适配（机制级）——九阶段考试流程不移植，只抽象 REQUIRED_GATES 与监督、人在环、治理纯逻辑 [C102] §16.1 |
| C103 | T19 落 arsenal/reporting：状态已适配（机制级）——以现有 report_adapter seam 为基禁平行新建；分值常量不融入；verify-evidence 提交前置可选门联动 [C103] §16.1 |
| C104 | T20 capstone_rehearse 加 foothold 两包、loot_manage、tooling_automate 落 arsenal/campaign：状态暂缓-依赖 P3——凭证账本与清理确认需独立存储（§17 Q18 待决） [C104] §16.1 |

## 不确定与暂缓

- T17 A2A 面暂缓：可用的测试对端或沙箱、多 Agent fixture 角色数、注册表与 hosts/DNS 可回滚沙箱均待确认（design §17 Q5 仍 OPEN）；解除条件：Q5 由项目开发者给出结论后启动 adapters/a2a.py 与 campaign A2A 面 [C105] §17
- T20 清理确认与凭证账本的独立存储设计未决（design §17 Q18：objective 达成但清理未完成的验收口径）；解除条件：Q18 决策或 B6 治理评估给出落点 [C106] §17
- E-06 至 E-12 七项可选增强默认关闭（A-03 非破坏性约束），启用须必治覆盖集合评估加 PR 改策略 JSON；解除条件：治理评估通过 [C107] §17

## 覆盖与产物

覆盖记账：covered 单元 475 行、not-applicable 单元 53 行、unresolved 为零，关键项层 60 行，FULL 来源均有逐字实读主张锚定 [C083][C084]
六工件（manifest、台账、覆盖清单、发现、设计增量、质量报告）齐备于运行包目录，哈希由 manifest.artifacts 承载 [C083]
质量面：五门判定 GREEN、冲突登记一项（PyRIT 版本集以仓库为准）、硬失败为零 [C083]
四串口径登记：G-1 引用清零扫描适用于融入产出的代码与配置文件；研究治理文档与运行包自身路径引用属治理面自有约定 [C084]

## 凭证声明

C1 构成：本包五门全 GREEN、qa-report 全绿、gate-report PASS、528 对账成立、outputs 含本文、源根 sha256 diff 为空 [C083]
设计增量 24 条全部指向设计文档已存在锚点（目标目录、实施阶段、待确认清单），无悬空目标 [C084]
