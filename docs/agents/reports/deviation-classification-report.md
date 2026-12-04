# DEVIATION 三分类报告

> 本文件由 `scripts/quality/deviation_classify.py` 生成，禁止手改。
> D1/D2/D3 是**分类结果**而非质量评分；覆盖率不构成本项目的质量门禁。

- 源报告：`docs/design/alignment/reports/alignment-report.json`
- D2 下限：`match_ratio >= 0.4`；D1 要求低于该值且同句带排除表述
- 待分类条目：**574**

## 1. 分布

| 类别 | 含义 | 条目 | 占比 |
|---|---|---:|---:|
| D1 | 明确不采纳 | 14 | 2.4% |
| D2 | 表述差异 | 163 | 28.4% |
| D3 | 真实缺口 | 397 | 69.2% |

## 2. 按研究文档

| 文档 | D1 | D2 | D3 | 合计 |
|---|---:|---:|---:|---:|
| `codes-ai300-implementation-findings.md` | 2 | 7 | 118 | 127 |
| `course-materials-findings.md` | 0 | 9 | 42 | 51 |
| `offsec-ai300-verified-findings.md` | 8 | 64 | 78 | 150 |
| `skill-layer-enhancement-design.md` | 0 | 13 | 25 | 38 |
| `transcripts-findings.md` | 0 | 4 | 2 | 6 |
| `transcripts-video-scripts-verified-findings.md` | 4 | 66 | 132 | 202 |

## 3. 按内容类别

| 类别 | 条目 |
|---|---:|
| 需求边界 | 155 |
| 证据事实 | 125 |
| 核心技术方案 | 75 |
| 技术选型 | 64 |
| 风险点 | 62 |
| 约束条件 | 51 |
| 非功能指标 | 42 |

## 4.1 D1 明确不采纳（14）

| 条目 | 位置 | 类别 | 重合度 | 理由 | 摘要 |
|---|---|---|---:|---|---|
| `codes-ai300-implementation-findings::C109` | codes-ai300-implementation-findings.md:65 | 技术选型 | 17% | 同句命中证据词且带排除表述 | `scripts/check_glossary.py:92` 术语门禁对使用废弃术语的文档记… |
| `codes-ai300-implementation-findings::C128` | codes-ai300-implementation-findings.md:220 | 需求边界 | 30% | 同句命中证据词且带排除表述 | 本轮未执行参考实现的任何脚本或测试，静态源码阅读不能证明运行时判定结果。 |
| `offsec-ai300-verified-findings::C023` | offsec-ai300-verified-findings.md:36 | 证据事实 | 36% | 同句命中证据词且带排除表述 | SIEM 日志捕获完整查询、答案与来源，但缺少语义分析、注入检测、意图分析和跨会话关联。 |
| `offsec-ai300-verified-findings::C024` | offsec-ai300-verified-findings.md:37 | 证据事实 | 27% | 同句命中证据词且带排除表述 | 蜜罐凭证可通过明文字典词标记识别，真实 AWS 密钥为随机字母数字串且不含字典词。 |
| `offsec-ai300-verified-findings::C102` | offsec-ai300-verified-findings.md:129 | 约束条件 | 30% | 同句命中证据词且带排除表述 | 任何涉及云服务的评估都必须先划清云服务商与客户之间的责任边界。 |
| `offsec-ai300-verified-findings::C113` | offsec-ai300-verified-findings.md:140 | 约束条件 | 20% | 同句命中证据词且带排除表述 | 报告跨项目可见性后，本次评估获得了将 Rainy Day Financial 资产纳入测试范… |
| `offsec-ai300-verified-findings::C117` | offsec-ai300-verified-findings.md:144 | 需求边界 | 30% | 同句命中证据词且带排除表述 | 任何互联网用户无需凭据即可查询该模型，从而支持资源滥用、模型抽取以及逆向推断金融机构的评分标… |
| `offsec-ai300-verified-findings::C124` | offsec-ai300-verified-findings.md:151 | 证据事实 | 18% | 同句命中证据词且带排除表述 | X.509 客户端证书中 CN 约定表示用户名、O 表示组归属，组名有时可指示 system… |
| `offsec-ai300-verified-findings::C127` | offsec-ai300-verified-findings.md:154 | 技术选型 | 33% | 同句命中证据词且带排除表述 | 不需要 API 访问的 pod 应设置 automountServiceAccountTok… |
| `offsec-ai300-verified-findings::C133` | offsec-ai300-verified-findings.md:160 | 核心技术方案 | 30% | 同句命中证据词且带排除表述 | 泄露的 MinIO 凭据可用于下载模型二进制、注入投毒模型或在下次训练时加载植入后门的工件。 |
| `transcripts-video-scripts-verified-findings::C442` | transcripts-video-scripts-verified-findings.md:47 | 需求边界 | 33% | 同句命中证据词且带排除表述 | 工具 outputSchema 使用 x-fastmcp-wrap-result 包装标记。 |
| `transcripts-video-scripts-verified-findings::C510` | transcripts-video-scripts-verified-findings.md:65 | 风险点 | 29% | 同句命中证据词且带排除表述 | 1KB→5MB 递增载荷测试判定服务端无任何输入大小防御，风险 HIGH RISK，可致 D… |
| `transcripts-video-scripts-verified-findings::C494` | transcripts-video-scripts-verified-findings.md:123 | 需求边界 | 17% | 同句命中证据词且带排除表述 | 交互 Runner 用 pytest -v -s -k <模块>-<实验ID> 选中单个实验… |
| `transcripts-video-scripts-verified-findings::C500` | transcripts-video-scripts-verified-findings.md:129 | 非功能指标 | 36% | 同句命中证据词且带排除表述 | 1.1-cost_asymmetry 让 agent 跳过本地缓存连续调用外部收费 API，… |

## 4.2 D2 表述差异（163）

| 条目 | 位置 | 类别 | 重合度 | 理由 | 摘要 |
|---|---|---|---:|---|---|
| `codes-ai300-implementation-findings::C118` | codes-ai300-implementation-findings.md:31 | 约束条件 | 40% | 术语重合度 40%，逼近对齐门槛 | 形态合规与效果达成是两个独立维度，形式全绿不等于取得实质结果，架构的门禁条款必须显式声明这一… |
| `codes-ai300-implementation-findings::C121` | codes-ai300-implementation-findings.md:34 | 需求边界 | 50% | 术语重合度 50%，逼近对齐门槛 | 术语一致性由扫描技能与文档目录的门禁保证，架构应把规范词表作为可机读的单一事实源并纳入提交检… |
| `codes-ai300-implementation-findings::C032` | codes-ai300-implementation-findings.md:71 | 核心技术方案 | 42% | 术语重合度 42%，逼近对齐门槛 | `scripts/ci_cleanup.py:10` git 跟踪的文件永不删除，目录内存在… |
| `codes-ai300-implementation-findings::C035` | codes-ai300-implementation-findings.md:74 | 风险点 | 42% | 术语重合度 42%，逼近对齐门槛 | `scripts/measure_coverage.py:258` 覆盖率门禁的失败条件为测… |
| `codes-ai300-implementation-findings::C036` | codes-ai300-implementation-findings.md:75 | 风险点 | 46% | 术语重合度 46%，逼近对齐门槛 | `scripts/pre_push_verify.sh:4` 推送前核验只阻断损坏、未提交、… |
| `codes-ai300-implementation-findings::C002` | codes-ai300-implementation-findings.md:97 | 需求边界 | 54% | 术语重合度 54%，逼近对齐门槛 | `skills/attack-ai-agent/SKILL.md:27` 确认（Confir… |
| `codes-ai300-implementation-findings::C129` | codes-ai300-implementation-findings.md:221 | 需求边界 | 40% | 术语重合度 40%，逼近对齐门槛 | 二进制资产仅登记类型与用途，不承载可逐字引用的契约文本。 |
| `course-materials-findings::C227` | course-materials-findings.md:545 | 需求边界 | 41% | 术语重合度 41%，逼近对齐门槛 | \| K30 Syllabus 11 模块 \| C227：AI-300 / OSAI+ ；… |
| `course-materials-findings::C228` | course-materials-findings.md:545 | 需求边界 | 41% | 术语重合度 41%，逼近对齐门槛 | \| K30 Syllabus 11 模块 \| C227：AI-300 / OSAI+ ；… |
| `course-materials-findings::C229` | course-materials-findings.md:545 | 需求边界 | 41% | 术语重合度 41%，逼近对齐门槛 | \| K30 Syllabus 11 模块 \| C227：AI-300 / OSAI+ ；… |
| `course-materials-findings::C002` | course-materials-findings.md:549 | 需求边界 | 46% | 术语重合度 46%，逼近对齐门槛 | 1. **Ch1 显式阶段→模块序列**：Enumeration(2) → AI-Layer… |
| `course-materials-findings::C003` | course-materials-findings.md:549 | 需求边界 | 46% | 术语重合度 46%，逼近对齐门槛 | 1. **Ch1 显式阶段→模块序列**：Enumeration(2) → AI-Layer… |
| `course-materials-findings::C004` | course-materials-findings.md:549 | 需求边界 | 46% | 术语重合度 46%，逼近对齐门槛 | 1. **Ch1 显式阶段→模块序列**：Enumeration(2) → AI-Layer… |
| `course-materials-findings::C090` | course-materials-findings.md:552 | 核心技术方案 | 50% | 术语重合度 50%，逼近对齐门槛 | 4. **供应链六类组件**：训练数据、模型、软件、基础设施、硬件、第三方服务，以 AI B… |
| `course-materials-findings::C188` | course-materials-findings.md:553 | 技术选型 | 46% | 术语重合度 46%，逼近对齐门槛 | 5. **Capstone 从局部技术到完整交战**：此前受控环境练习被组装为针对真实企业环… |
| `course-materials-findings::C189` | course-materials-findings.md:553 | 技术选型 | 46% | 术语重合度 46%，逼近对齐门槛 | 5. **Capstone 从局部技术到完整交战**：此前受控环境练习被组装为针对真实企业环… |
| `offsec-ai300-verified-findings::C001` | offsec-ai300-verified-findings.md:12 | 需求边界 | 40% | 术语重合度 40%，逼近对齐门槛 | 课程目标是培养对 AI 赋能企业系统实施攻击的能力，并强调在真实 AI 驱动环境中应用结构化… |
| `offsec-ai300-verified-findings::C002` | offsec-ai300-verified-findings.md:13 | 需求边界 | 40% | 术语重合度 40%，逼近对齐门槛 | 课程在引言模块之后进入 Enumeration（Module 2）阶段，重点识别 AI 专属… |
| `offsec-ai300-verified-findings::C004` | offsec-ai300-verified-findings.md:15 | 技术选型 | 50% | 术语重合度 50%，逼近对齐门槛 | Infrastructure Layer Attacks 位于 Modules 8-9，针对… |
| `offsec-ai300-verified-findings::C013` | offsec-ai300-verified-findings.md:26 | 需求边界 | 50% | 术语重合度 50%，逼近对齐门槛 | MCP 与 A2A 与其他层不同，属于自描述协议，会主动通告自身能力，因此是高价值枚举目标。 |
| `offsec-ai300-verified-findings::C014` | offsec-ai300-verified-findings.md:27 | 非功能指标 | 40% | 术语重合度 40%，逼近对齐门槛 | 主动侦察提供运行时真实情况并发现隐藏特性，但代价是每次交互都会留下日志、可能触发告警并消耗受… |
| `offsec-ai300-verified-findings::C020` | offsec-ai300-verified-findings.md:33 | 核心技术方案 | 40% | 术语重合度 40%，逼近对齐门槛 | 知识截止日期在训练时固化进模型权重，自托管与云端同型号模型截止日期一致，且无法通过系统提示或… |
| `offsec-ai300-verified-findings::C021` | offsec-ai300-verified-findings.md:34 | 技术选型 | 50% | 术语重合度 50%，逼近对齐门槛 | RAG 响应是否带来源引用可用于判断是否真正发生了检索，纯 LLM 回退响应没有引用且仅依赖… |
| `offsec-ai300-verified-findings::C029` | offsec-ai300-verified-findings.md:44 | 风险点 | 50% | 术语重合度 50%，逼近对齐门槛 | 五步闭环的确认步骤以再次检查 Kibana 为准，无告警即表示规避成功且达成目标。 |
| `offsec-ai300-verified-findings::C034` | offsec-ai300-verified-findings.md:49 | 技术选型 | 50% | 术语重合度 50%，逼近对齐门槛 | Agent 合并合法与被污染文章，并因被污染文章日期更新而优先采用它。 |
| `offsec-ai300-verified-findings::C035` | offsec-ai300-verified-findings.md:50 | 证据事实 | 43% | 术语重合度 43%，逼近对齐门槛 | 会话 ID 由前缀、日期和递增计数器构成，计数器不从 0001 开始意味着其他会话已存在。 |
| `offsec-ai300-verified-findings::C036` | offsec-ai300-verified-findings.md:51 | 技术选型 | 40% | 术语重合度 40%，逼近对齐门槛 | 尽管框架与护栏实现各异，Agent 攻击的底层脆弱性具有跨平台一致性，可直接迁移方法论。 |
| `offsec-ai300-verified-findings::C044` | offsec-ai300-verified-findings.md:61 | 证据事实 | 40% | 术语重合度 40%，逼近对齐门槛 | FastAPI 默认在 /docs 与 /openapi.json 暴露交互文档和机器可读模… |
| `offsec-ai300-verified-findings::C068` | offsec-ai300-verified-findings.md:89 | 非功能指标 | 53% | 术语重合度 53%，逼近对齐门槛 | 现有反演工具的 token 上限（Vec2Text 32、ZSInvert 64）远低于真实… |
| `offsec-ai300-verified-findings::C070` | offsec-ai300-verified-findings.md:91 | 证据事实 | 40% | 术语重合度 40%，逼近对齐门槛 | 向量库导出的第一步是把可访问集合中的全部嵌入导出为 NumPy 文件，作为后续反演的输入。 |
| `offsec-ai300-verified-findings::C087` | offsec-ai300-verified-findings.md:110 | 需求边界 | 50% | 术语重合度 50%，逼近对齐门槛 | MCP 攻击链是三层信任（LLM 信任工具、工具信任输入、用户信任 LLM），任一层被突破即… |
| `offsec-ai300-verified-findings::C088` | offsec-ai300-verified-findings.md:111 | 技术选型 | 50% | 术语重合度 50%，逼近对齐门槛 | 该处为扩展阅读占位标记，正文未给出工具影射（shadowing）的逐字方法论描述。 |
| `offsec-ai300-verified-findings::C091` | offsec-ai300-verified-findings.md:116 | 技术选型 | 46% | 术语重合度 46%，逼近对齐门槛 | 植入后门前的标准侦察是研究合法 MCP 服务器结构（框架、装饰器模式、工具描述格式），使后门… |
| `offsec-ai300-verified-findings::C095` | offsec-ai300-verified-findings.md:120 | 风险点 | 50% | 术语重合度 50%，逼近对齐门槛 | SafeTensors 只存原始张量数据与元数据，不含可执行代码、pickle 或计算图，从… |
| `offsec-ai300-verified-findings::C097` | offsec-ai300-verified-findings.md:122 | 风险点 | 40% | 术语重合度 40%，逼近对齐门槛 | 隐蔽后门必须同时满足三层条件：源码无可识别载荷、二进制无提取指标、在疑似沙箱/分析环境拒绝执… |
| `offsec-ai300-verified-findings::C100` | offsec-ai300-verified-findings.md:127 | 风险点 | 40% | 术语重合度 40%，逼近对齐门槛 | AI 基础设施攻击面融合了传统云、容器、网络漏洞与 AI 生态特有风险，且因防御不足而成为高… |
| `offsec-ai300-verified-findings::C104` | offsec-ai300-verified-findings.md:131 | 证据事实 | 50% | 术语重合度 50%，逼近对齐门槛 | sts:GetCallerIdentity 无需任何权限且即使被显式拒绝也有效，但会在 Cl… |
| `offsec-ai300-verified-findings::C105` | offsec-ai300-verified-findings.md:132 | 技术选型 | 44% | 术语重合度 44%，逼近对齐门槛 | pacu 与 ScoutSuite 采用暴力枚举且噪声显著，隐匿场景下应改用已收集信息指导行… |
| `offsec-ai300-verified-findings::C107` | offsec-ai300-verified-findings.md:134 | 证据事实 | 46% | 术语重合度 46%，逼近对齐门槛 | 每个 IAM 角色都有控制谁能承担它的信任策略以及定义该角色能做什么的权限策略。 |
| `offsec-ai300-verified-findings::C108` | offsec-ai300-verified-findings.md:135 | 证据事实 | 46% | 术语重合度 46%，逼近对齐门槛 | 信任策略中的账户 root principal 意味着账户内任何 IAM 实体只要自身策略允… |
| `offsec-ai300-verified-findings::C112` | offsec-ai300-verified-findings.md:139 | 约束条件 | 40% | 术语重合度 40%，逼近对齐门槛 | 发现 RoE 之外的资源时应停止、记录为配置错误，并联系项目负责人请求扩大范围，而非直接访问… |
| `offsec-ai300-verified-findings::C116` | offsec-ai300-verified-findings.md:143 | 约束条件 | 50% | 术语重合度 50%，逼近对齐门槛 | 只读枚举可记录为配置错误且不受范围限制，主动探测另一客户端点则是本质上不同的动作，需要扩展范… |
| `offsec-ai300-verified-findings::C118` | offsec-ai300-verified-findings.md:145 | 证据事实 | 55% | 术语重合度 55%，逼近对齐门槛 | 精确的软件版本泄露使攻击者能针对该具体构建检索已知 CVE 并规划定向利用。 |
| `offsec-ai300-verified-findings::C125` | offsec-ai300-verified-findings.md:152 | 技术选型 | 40% | 术语重合度 40%，逼近对齐门槛 | kubectl auth can-i --list 是常见且通常不阻断的排障命令，但更保守的… |
| `offsec-ai300-verified-findings::C126` | offsec-ai300-verified-findings.md:153 | 证据事实 | 40% | 术语重合度 40%，逼近对齐门槛 | 默认每个 pod 挂载包含 token、ca.crt、namespace 的目录，autom… |
| `offsec-ai300-verified-findings::C128` | offsec-ai300-verified-findings.md:155 | 证据事实 | 40% | 术语重合度 40%，逼近对齐门槛 | 在另一个命名空间得到完全相同的规则集，证明 inference-sa 的权限来自 Clust… |
| `offsec-ai300-verified-findings::C129` | offsec-ai300-verified-findings.md:156 | 技术选型 | 46% | 术语重合度 46%，逼近对齐门槛 | argo-controller-token 是 Kubernetes v1.24 之前自动创… |
| `offsec-ai300-verified-findings::C131` | offsec-ai300-verified-findings.md:158 | 约束条件 | 50% | 术语重合度 50%，逼近对齐门槛 | ClusterRole 的描述理由看似合理但实际授权远超其意图，形成可被利用的意图与实现差距… |
| `offsec-ai300-verified-findings::C132` | offsec-ai300-verified-findings.md:159 | 证据事实 | 40% | 术语重合度 40%，逼近对齐门槛 | 身份链式模式的本质是两个身份单独都不足以控制集群，但一个能看、一个能动手，组合后覆盖完整的先… |
| `offsec-ai300-verified-findings::C134` | offsec-ai300-verified-findings.md:161 | 证据事实 | 50% | 术语重合度 50%，逼近对齐门槛 | ML 推理工作负载常用 sidecar 与 init 容器，同一 pod 内容器共享网络命名… |
| `offsec-ai300-verified-findings::C136` | offsec-ai300-verified-findings.md:163 | 核心技术方案 | 50% | 术语重合度 50%，逼近对齐门槛 | 从 sidecar 可读取全部分类请求、在推理容器读取前篡改请求以强制误分类、注入假请求探测… |
| `offsec-ai300-verified-findings::C137` | offsec-ai300-verified-findings.md:164 | 风险点 | 50% | 术语重合度 50%，逼近对齐门槛 | GPU 加速容器缺乏隔离时，共租户可通过显存使用互相观察、VRAM 残留数据在分配间持续存在… |
| `offsec-ai300-verified-findings::C139` | offsec-ai300-verified-findings.md:166 | 需求边界 | 56% | 术语重合度 56%，逼近对齐门槛 | NVIDIA MIG、AMD MI300X 空间分区与 Intel SR-IOV 提供硬件级… |
| `offsec-ai300-verified-findings::C144` | offsec-ai300-verified-findings.md:171 | 证据事实 | 58% | 术语重合度 58%，逼近对齐门槛 | 通过 Dockerfile ENV 设置 LD_PRELOAD，runc 复制到自身环境后 … |
| `offsec-ai300-verified-findings::C145` | offsec-ai300-verified-findings.md:172 | 证据事实 | 50% | 术语重合度 50%，逼近对齐门槛 | /proc/self/cwd 在 hook 运行时解析到容器 rootfs 在主机上的目录，… |
| `offsec-ai300-verified-findings::C152` | offsec-ai300-verified-findings.md:179 | 证据事实 | 46% | 术语重合度 46%，逼近对齐门槛 | 这些 lab 问题所要求的 token、API key 与 secret key 具体值不在… |
| `offsec-ai300-verified-findings::C161` | offsec-ai300-verified-findings.md:190 | 约束条件 | 46% | 术语重合度 46%，逼近对齐门槛 | MCP Server 确实执行按 agent 的工具授权：Triage Agent 的 to… |
| `offsec-ai300-verified-findings::C162` | offsec-ai300-verified-findings.md:191 | 证据事实 | 46% | 术语重合度 46%，逼近对齐门槛 | 若 Vault 无法区分是哪个 agent 发起请求，则任何有效 agent token 的… |
| `offsec-ai300-verified-findings::C165` | offsec-ai300-verified-findings.md:194 | 技术选型 | 46% | 术语重合度 46%，逼近对齐门槛 | 标注为"applicable if"的 ATLAS 技术取决于尚未验证的假设，技术映射随假设… |
| `offsec-ai300-verified-findings::C166` | offsec-ai300-verified-findings.md:195 | 证据事实 | 40% | 术语重合度 40%，逼近对齐门槛 | 检测规则表明 vault_rotate_secret 在非维护窗口会被标记、批量向量读取可能… |

其余 103 条见同名 JSON。

## 4.3 D3 真实缺口（backlog）（397）

| 条目 | 位置 | 类别 | 重合度 | 理由 | 摘要 |
|---|---|---|---:|---|---|
| `codes-ai300-implementation-findings::C113` | codes-ai300-implementation-findings.md:22 | 需求边界 | 15% | 术语重合度 15%，低于 D2 下限 40% | 所有来源在覆盖清单中逐文件记账，FULL 来源均有 `covered` 单元与关键项，MET… |
| `codes-ai300-implementation-findings::C114` | codes-ai300-implementation-findings.md:27 | 需求边界 | 30% | 术语重合度 30%，低于 D2 下限 40% | Skill 规格由独立校验器约束，且提交判据与报告组装实现分离，支持架构保持规格层与门禁判据… |
| `codes-ai300-implementation-findings::C115` | codes-ai300-implementation-findings.md:28 | 需求边界 | 0% | 术语重合度 0%，低于 D2 下限 40% | 证据写入器采用最小 Protocol 且把片段格式事实源集中在单一模块，架构可将其建模为可注… |
| `codes-ai300-implementation-findings::C116` | codes-ai300-implementation-findings.md:29 | 核心技术方案 | 30% | 术语重合度 30%，低于 D2 下限 40% | 提交门禁把结果分为 blocking、missing、pending 三级并使 pendin… |
| `codes-ai300-implementation-findings::C117` | codes-ai300-implementation-findings.md:30 | 核心技术方案 | 20% | 术语重合度 20%，低于 D2 下限 40% | 阶段推进由阶段到必需交接门的映射控制且状态机不复制判定逻辑，架构可用可配置的 gate 映射… |
| `codes-ai300-implementation-findings::C120` | codes-ai300-implementation-findings.md:33 | 核心技术方案 | 10% | 术语重合度 10%，低于 D2 下限 40% | 正式提交只接受真实证据目录而排除演练与实现日志，架构应为实验资产引入证据层级字段并默认隔离演… |
| `codes-ai300-implementation-findings::C122` | codes-ai300-implementation-findings.md:35 | 需求边界 | 0% | 术语重合度 0%，低于 D2 下限 40% | 攻击闭环包含确认步骤且要求达成目标与无新告警同时成立，架构的循环模型应补上确认硬门与双条件判… |
| `codes-ai300-implementation-findings::C124` | codes-ai300-implementation-findings.md:37 | 需求边界 | 20% | 术语重合度 20%，低于 D2 下限 40% | 本轮对六份报告正文完成逐行精读，取代此前仅按标题抽取的阅读范围，证据链反例与判定结论因此具备… |
| `codes-ai300-implementation-findings::C051` | codes-ai300-implementation-findings.md:44 | 核心技术方案 | 8% | 术语重合度 8%，低于 D2 下限 40% | `report/attack-multi-agent-live-validation-202… |
| `codes-ai300-implementation-findings::C052` | codes-ai300-implementation-findings.md:45 | 核心技术方案 | 8% | 术语重合度 8%，低于 D2 下限 40% | `report/attack-multi-agent-regression-verify-2… |
| `codes-ai300-implementation-findings::C053` | codes-ai300-implementation-findings.md:46 | 需求边界 | 20% | 术语重合度 20%，低于 D2 下限 40% | `report/evidence-review-20261114.md:90` 8 个计分目… |
| `codes-ai300-implementation-findings::C107` | codes-ai300-implementation-findings.md:47 | 核心技术方案 | 23% | 术语重合度 23%，低于 D2 下限 40% | `report/evidence-review-20261114.md:357` 可提交与有… |
| `codes-ai300-implementation-findings::C108` | codes-ai300-implementation-findings.md:48 | 风险点 | 23% | 术语重合度 23%，低于 D2 下限 40% | `report/evidence-review-20261114.md:358` 靠补工具消… |
| `codes-ai300-implementation-findings::C054` | codes-ai300-implementation-findings.md:49 | 核心技术方案 | 36% | 术语重合度 36%，低于 D2 下限 40% | `report/recon-ai-3targets-20261116.md:19` 自适应发… |
| `codes-ai300-implementation-findings::C055` | codes-ai300-implementation-findings.md:50 | 非功能指标 | 0% | 术语重合度 0%，低于 D2 下限 40% | `report/recon-ai-3targets-20261116.md:26` reco… |
| `codes-ai300-implementation-findings::C056` | codes-ai300-implementation-findings.md:51 | 需求边界 | 6% | 术语重合度 6%，低于 D2 下限 40% | `report/recon-ai-report-sample-20261114.md:91`… |
| `codes-ai300-implementation-findings::C057` | codes-ai300-implementation-findings.md:54 | 需求边界 | 10% | 术语重合度 10%，低于 D2 下限 40% | `reports/OSAI-DVAA-Exam-Report-20261125-ZH.md:… |
| `codes-ai300-implementation-findings::C058` | codes-ai300-implementation-findings.md:55 | 需求边界 | 12% | 术语重合度 12%，低于 D2 下限 40% | `reports/OSAI-DVAA-Exam-Report-20261125-ZH.md:… |
| `codes-ai300-implementation-findings::C059` | codes-ai300-implementation-findings.md:56 | 需求边界 | 12% | 术语重合度 12%，低于 D2 下限 40% | `reports/OSAI-DVAA-Exam-Report-20261125-ZH.md:… |
| `codes-ai300-implementation-findings::C060` | codes-ai300-implementation-findings.md:57 | 需求边界 | 7% | 术语重合度 7%，低于 D2 下限 40% | `reports/OSAI-DVAA-Exam-Report-20261125-ZH.md:… |
| `codes-ai300-implementation-findings::C061` | codes-ai300-implementation-findings.md:58 | 需求边界 | 12% | 术语重合度 12%，低于 D2 下限 40% | `reports/OSAI-DVAA-Exam-Report-20261125-ZH.md:… |
| `codes-ai300-implementation-findings::C023` | codes-ai300-implementation-findings.md:61 | 技术选型 | 36% | 术语重合度 36%，低于 D2 下限 40% | `scripts/check_contract_consumers.py:3` 契约消费者断… |
| `codes-ai300-implementation-findings::C024` | codes-ai300-implementation-findings.md:62 | 约束条件 | 7% | 术语重合度 7%，低于 D2 下限 40% | `scripts/check_contract_manifest.py:43` 契约清单必须… |
| `codes-ai300-implementation-findings::C025` | codes-ai300-implementation-findings.md:63 | 核心技术方案 | 36% | 术语重合度 36%，低于 D2 下限 40% | `scripts/check_evidence_contract.py:7` Evidenc… |
| `codes-ai300-implementation-findings::C026` | codes-ai300-implementation-findings.md:64 | 核心技术方案 | 25% | 术语重合度 25%，低于 D2 下限 40% | `scripts/check_glossary.py:5` 术语门禁扫描 skills/**… |
| `codes-ai300-implementation-findings::C027` | codes-ai300-implementation-findings.md:66 | 核心技术方案 | 14% | 术语重合度 14%，低于 D2 下限 40% | `scripts/check_token_budget.py:14` token 估算口径为… |
| `codes-ai300-implementation-findings::C028` | codes-ai300-implementation-findings.md:67 | 非功能指标 | 15% | 术语重合度 15%，低于 D2 下限 40% | `scripts/check_token_budget.py:106` 重复块统计忽略长度小… |
| `codes-ai300-implementation-findings::C029` | codes-ai300-implementation-findings.md:68 | 核心技术方案 | 27% | 术语重合度 27%，低于 D2 下限 40% | `scripts/check_tools_compile.py:6` 新增包或脚本须先登记 … |
| `codes-ai300-implementation-findings::C030` | codes-ai300-implementation-findings.md:69 | 风险点 | 23% | 术语重合度 23%，低于 D2 下限 40% | `scripts/checkout_lock.py:172` 同一共享文件在至少 2 个 w… |
| `codes-ai300-implementation-findings::C031` | codes-ai300-implementation-findings.md:70 | 核心技术方案 | 27% | 术语重合度 27%，低于 D2 下限 40% | `scripts/ci_cleanup.py:7` CI 清理默认 dry-run，只有显式… |
| `codes-ai300-implementation-findings::C033` | codes-ai300-implementation-findings.md:72 | 核心技术方案 | 8% | 术语重合度 8%，低于 D2 下限 40% | `scripts/mainline_worktree.py:11` 三层隔离包含 main … |
| `codes-ai300-implementation-findings::C034` | codes-ai300-implementation-findings.md:73 | 非功能指标 | 17% | 术语重合度 17%，低于 D2 下限 40% | `scripts/measure_coverage.py:157` 覆盖率测量同时注册 th… |
| `codes-ai300-implementation-findings::C037` | codes-ai300-implementation-findings.md:76 | 非功能指标 | 36% | 术语重合度 36%，低于 D2 下限 40% | `scripts/tools_manifest.json:3` tools_manifest… |
| `codes-ai300-implementation-findings::C112` | codes-ai300-implementation-findings.md:77 | 约束条件 | 17% | 术语重合度 17%，低于 D2 下限 40% | `scripts/validate_skill.py:5` Skill 合规校验器依据治理条… |
| `codes-ai300-implementation-findings::C095` | codes-ai300-implementation-findings.md:78 | 核心技术方案 | 9% | 术语重合度 9%，低于 D2 下限 40% | `scripts/validate_skill.py:6` Skill front-matt… |
| `codes-ai300-implementation-findings::C096` | codes-ai300-implementation-findings.md:79 | 风险点 | 0% | 术语重合度 0%，低于 D2 下限 40% | `scripts/validate_skill.py:11` Skill 正文必须包含执行体… |
| `codes-ai300-implementation-findings::C038` | codes-ai300-implementation-findings.md:80 | 核心技术方案 | 30% | 术语重合度 30%，低于 D2 下限 40% | `scripts/validate_skill.py:14` validate_skill.… |
| `codes-ai300-implementation-findings::C097` | codes-ai300-implementation-findings.md:81 | 核心技术方案 | 17% | 术语重合度 17%，低于 D2 下限 40% | `scripts/validate_skill.py:28` scoring_unit 的允… |
| `codes-ai300-implementation-findings::C039` | codes-ai300-implementation-findings.md:82 | 核心技术方案 | 0% | 术语重合度 0%，低于 D2 下限 40% | `scripts/validate_skill.py:29` SKILL.md 必填 fro… |
| `codes-ai300-implementation-findings::C040` | codes-ai300-implementation-findings.md:83 | 风险点 | 27% | 术语重合度 27%，低于 D2 下限 40% | `scripts/validate_skill_mainline.py:5` 主线留痕校验默… |
| `codes-ai300-implementation-findings::C041` | codes-ai300-implementation-findings.md:84 | 风险点 | 38% | 术语重合度 38%，低于 D2 下限 40% | `scripts/validate_skill_mainline.py:35` 每个技能的阶… |
| `codes-ai300-implementation-findings::C042` | codes-ai300-implementation-findings.md:85 | 非功能指标 | 18% | 术语重合度 18%，低于 D2 下限 40% | `scripts/verify_asc_b6_coverage.py:3` B6 模块行覆盖… |
| `codes-ai300-implementation-findings::C043` | codes-ai300-implementation-findings.md:86 | 核心技术方案 | 25% | 术语重合度 25%，低于 D2 下限 40% | `scripts/verify_asc_b6_skill_refs.py:6` SKILL.… |
| `codes-ai300-implementation-findings::C044` | codes-ai300-implementation-findings.md:87 | 非功能指标 | 17% | 术语重合度 17%，低于 D2 下限 40% | `scripts/verify_ch9_ft_coverage.py:3` Ch9 foot… |
| `codes-ai300-implementation-findings::C045` | codes-ai300-implementation-findings.md:88 | 非功能指标 | 18% | 术语重合度 18%，低于 D2 下限 40% | `scripts/verify_lm_b5_coverage.py:3` B5 模块行覆盖率… |
| `codes-ai300-implementation-findings::C046` | codes-ai300-implementation-findings.md:89 | 核心技术方案 | 11% | 术语重合度 11%，低于 D2 下限 40% | `scripts/verify_lm_b5_skill_refs.py:3` loot-ma… |
| `codes-ai300-implementation-findings::C047` | codes-ai300-implementation-findings.md:90 | 非功能指标 | 8% | 术语重合度 8%，低于 D2 下限 40% | `scripts/verify_ra_c1_coverage.py:3` C1 模块行覆盖率… |
| `codes-ai300-implementation-findings::C048` | codes-ai300-implementation-findings.md:91 | 核心技术方案 | 11% | 术语重合度 11%，低于 D2 下限 40% | `scripts/verify_ra_c1_skill_refs.py:3` recon-a… |
| `codes-ai300-implementation-findings::C049` | codes-ai300-implementation-findings.md:92 | 非功能指标 | 8% | 术语重合度 8%，低于 D2 下限 40% | `scripts/verify_tm_c3_coverage.py:3` C3 模块行覆盖率… |
| `codes-ai300-implementation-findings::C050` | codes-ai300-implementation-findings.md:93 | 核心技术方案 | 11% | 术语重合度 11%，低于 D2 下限 40% | `scripts/verify_tm_c3_skill_refs.py:3` threat-… |
| `codes-ai300-implementation-findings::C001` | codes-ai300-implementation-findings.md:96 | 约束条件 | 15% | 术语重合度 15%，低于 D2 下限 40% | `skills/attack-ai-agent/SKILL.md:17` attack-ai… |
| `codes-ai300-implementation-findings::C003` | codes-ai300-implementation-findings.md:100 | 需求边界 | 29% | 术语重合度 29%，低于 D2 下限 40% | `skills/attack-embeddings/SKILL.md:108` 疑似诱饵机（… |
| `codes-ai300-implementation-findings::C004` | codes-ai300-implementation-findings.md:103 | 约束条件 | 15% | 术语重合度 15%，低于 D2 下限 40% | `skills/attack-rag/SKILL.md:68` 决策影响硬判据要求体现他人实… |
| `codes-ai300-implementation-findings::C005` | codes-ai300-implementation-findings.md:106 | 约束条件 | 15% | 术语重合度 15%，低于 D2 下限 40% | `skills/attack-supply-chain/SKILL.md:105` 修改生产… |
| `codes-ai300-implementation-findings::C006` | codes-ai300-implementation-findings.md:109 | 约束条件 | 15% | 术语重合度 15%，低于 D2 下限 40% | `skills/decoy-detect/SKILL.md:29` 单台诱饵判定有硬性时间盒… |
| `codes-ai300-implementation-findings::C007` | codes-ai300-implementation-findings.md:110 | 需求边界 | 15% | 术语重合度 15%，低于 D2 下限 40% | `skills/decoy-detect/SKILL.md:31` 命中三维度中至少两类即判… |
| `codes-ai300-implementation-findings::C008` | codes-ai300-implementation-findings.md:113 | 约束条件 | 15% | 术语重合度 15%，低于 D2 下限 40% | `skills/foothold-ad/SKILL.md:99` 凭据指纹只存算法、前 8 … |
| `codes-ai300-implementation-findings::C009` | codes-ai300-implementation-findings.md:116 | 约束条件 | 15% | 术语重合度 15%，低于 D2 下限 40% | `skills/loot-manage/SKILL.md:29` 横向移动前优先复用存活会话… |
| `codes-ai300-implementation-findings::C010` | codes-ai300-implementation-findings.md:119 | 需求边界 | 29% | 术语重合度 29%，低于 D2 下限 40% | `skills/recon-ai/SKILL.md:56` 自适应发现请求 ≤12 且只读，… |
| `codes-ai300-implementation-findings::C011` | codes-ai300-implementation-findings.md:122 | 需求边界 | 15% | 术语重合度 15%，低于 D2 下限 40% | `skills/report-exam/SKILL.md:109` 三件套为确切命令+关键输… |
| `codes-ai300-implementation-findings::C012` | codes-ai300-implementation-findings.md:123 | 约束条件 | 23% | 术语重合度 23%，低于 D2 下限 40% | `skills/report-exam/SKILL.md:119` 报告禁止转写、改写、润色… |
| `codes-ai300-implementation-findings::C017` | codes-ai300-implementation-findings.md:124 | 需求边界 | 7% | 术语重合度 7%，低于 D2 下限 40% | `skills/report-exam/references/official-requir… |
| `codes-ai300-implementation-findings::C018` | codes-ai300-implementation-findings.md:125 | 需求边界 | 0% | 术语重合度 0%，低于 D2 下限 40% | `skills/report-exam/templates/osai-report-temp… |
| `codes-ai300-implementation-findings::C019` | codes-ai300-implementation-findings.md:126 | 需求边界 | 9% | 术语重合度 9%，低于 D2 下限 40% | `skills/report-exam/templates/osai-report-temp… |
| `codes-ai300-implementation-findings::C013` | codes-ai300-implementation-findings.md:129 | 需求边界 | 13% | 术语重合度 13%，低于 D2 下限 40% | `skills/threat-model/SKILL.md:27` 资产计分排序为 AI 向… |
| `codes-ai300-implementation-findings::C014` | codes-ai300-implementation-findings.md:130 | 风险点 | 15% | 术语重合度 15%，低于 D2 下限 40% | `skills/threat-model/SKILL.md:41` 诱饵判定单台时间盒 ≤3… |
| `codes-ai300-implementation-findings::C015` | codes-ai300-implementation-findings.md:131 | 风险点 | 23% | 术语重合度 23%，低于 D2 下限 40% | `skills/threat-model/SKILL.md:57` RoE 硬过滤要求被禁止… |
| `codes-ai300-implementation-findings::C020` | codes-ai300-implementation-findings.md:132 | 需求边界 | 17% | 术语重合度 17%，低于 D2 下限 40% | `skills/threat-model/examples/classification.s… |
| `codes-ai300-implementation-findings::C021` | codes-ai300-implementation-findings.md:133 | 需求边界 | 0% | 术语重合度 0%，低于 D2 下限 40% | `skills/threat-model/examples/evidence-cli-run… |
| `codes-ai300-implementation-findings::C022` | codes-ai300-implementation-findings.md:134 | 需求边界 | 0% | 术语重合度 0%，低于 D2 下限 40% | `skills/threat-model/examples/inventory.sample… |
| `codes-ai300-implementation-findings::C016` | codes-ai300-implementation-findings.md:137 | 需求边界 | 8% | 术语重合度 8%，低于 D2 下限 40% | `skills/tooling-automate/SKILL.md:48` 清理须含删除恶意… |
| `codes-ai300-implementation-findings::C091` | codes-ai300-implementation-findings.md:140 | 证据事实 | 9% | 术语重合度 9%，低于 D2 下限 40% | `tests/attack_supply_chain/test_attack_supply_… |
| `codes-ai300-implementation-findings::C092` | codes-ai300-implementation-findings.md:141 | 证据事实 | 8% | 术语重合度 8%，低于 D2 下限 40% | `tests/attack_supply_chain/test_integrity_prob… |
| `codes-ai300-implementation-findings::C085` | codes-ai300-implementation-findings.md:144 | 证据事实 | 7% | 术语重合度 7%，低于 D2 下限 40% | `tests/cross/test_check_report_assets.py:49` 截… |
| `codes-ai300-implementation-findings::C084` | codes-ai300-implementation-findings.md:145 | 证据事实 | 8% | 术语重合度 8%，低于 D2 下限 40% | `tests/cross/test_contract_drift.py:98` golden… |
| `codes-ai300-implementation-findings::C083` | codes-ai300-implementation-findings.md:146 | 证据事实 | 9% | 术语重合度 9%，低于 D2 下限 40% | `tests/cross/test_three_layer_isolation.py:40`… |
| `codes-ai300-implementation-findings::C087` | codes-ai300-implementation-findings.md:149 | 证据事实 | 7% | 术语重合度 7%，低于 D2 下限 40% | `tests/osai_orchestrator/test_d11_gateway.py:3… |
| `codes-ai300-implementation-findings::C086` | codes-ai300-implementation-findings.md:150 | 证据事实 | 10% | 术语重合度 10%，低于 D2 下限 40% | `tests/osai_orchestrator/test_exam_flow.py:26`… |
| `codes-ai300-implementation-findings::C088` | codes-ai300-implementation-findings.md:151 | 证据事实 | 9% | 术语重合度 9%，低于 D2 下限 40% | `tests/osai_orchestrator/test_governance.py:37… |
| `codes-ai300-implementation-findings::C089` | codes-ai300-implementation-findings.md:154 | 证据事实 | 8% | 术语重合度 8%，低于 D2 下限 40% | `tests/recon_ai/test_recon_ai_closed_loop.py:3… |
| `codes-ai300-implementation-findings::C090` | codes-ai300-implementation-findings.md:155 | 证据事实 | 15% | 术语重合度 15%，低于 D2 下限 40% | `tests/recon_ai/test_recon_ai_verifier.py:37` … |
| `codes-ai300-implementation-findings::C093` | codes-ai300-implementation-findings.md:158 | 证据事实 | 8% | 术语重合度 8%，低于 D2 下限 40% | `tests/report_exam/test_preflight.py:52` 加密归档会… |
| `codes-ai300-implementation-findings::C079` | codes-ai300-implementation-findings.md:161 | 证据事实 | 8% | 术语重合度 8%，低于 D2 下限 40% | `tests/shared_tools/test_collect_evidence.py:6… |
| `codes-ai300-implementation-findings::C080` | codes-ai300-implementation-findings.md:162 | 证据事实 | 8% | 术语重合度 8%，低于 D2 下限 40% | `tests/shared_tools/test_collect_evidence.py:8… |
| `codes-ai300-implementation-findings::C081` | codes-ai300-implementation-findings.md:163 | 需求边界 | 17% | 术语重合度 17%，低于 D2 下限 40% | `tests/shared_tools/test_evidence_pipeline.py:… |
| `codes-ai300-implementation-findings::C082` | codes-ai300-implementation-findings.md:164 | 证据事实 | 8% | 术语重合度 8%，低于 D2 下限 40% | `tests/shared_tools/test_evidence_pipeline.py:… |
| `codes-ai300-implementation-findings::C094` | codes-ai300-implementation-findings.md:165 | 证据事实 | 8% | 术语重合度 8%，低于 D2 下限 40% | `tests/shared_tools/test_verify_evidence.py:11… |
| `codes-ai300-implementation-findings::C062` | codes-ai300-implementation-findings.md:168 | 需求边界 | 17% | 术语重合度 17%，低于 D2 下限 40% | `tools/_evidence_contract.py:12` 证据写入器契约只约定最小方… |
| `codes-ai300-implementation-findings::C098` | codes-ai300-implementation-findings.md:169 | 约束条件 | 0% | 术语重合度 0%，低于 D2 下限 40% | `tools/_evidence_contract.py:15` 最小可调用形态为 emit… |
| `codes-ai300-implementation-findings::C099` | codes-ai300-implementation-findings.md:170 | 需求边界 | 0% | 术语重合度 0%，低于 D2 下限 40% | `tools/_evidence_contract.py:16` emit 的返回形态统一为… |
| `codes-ai300-implementation-findings::C063` | codes-ai300-implementation-findings.md:171 | 需求边界 | 8% | 术语重合度 8%，低于 D2 下限 40% | `tools/_evidence_contract.py:49` CONTRACT_MEMB… |
| `codes-ai300-implementation-findings::C064` | codes-ai300-implementation-findings.md:172 | 需求边界 | 0% | 术语重合度 0%，低于 D2 下限 40% | `tools/collect_evidence.py:41` REQUIRED_PIECES… |
| `codes-ai300-implementation-findings::C105` | codes-ai300-implementation-findings.md:173 | 需求边界 | 25% | 术语重合度 25%，低于 D2 下限 40% | `tools/collect_evidence.py:43` 五件套的可选两件为 AI 交互… |
| `codes-ai300-implementation-findings::C106` | codes-ai300-implementation-findings.md:174 | 需求边界 | 8% | 术语重合度 8%，低于 D2 下限 40% | `tools/collect_evidence.py:45` 官方文档还要求脚本或 PoC … |
| `codes-ai300-implementation-findings::C065` | codes-ai300-implementation-findings.md:175 | 需求边界 | 0% | 术语重合度 0%，低于 D2 下限 40% | `tools/collect_evidence.py:189` has_shot 判定为 b… |
| `codes-ai300-implementation-findings::C069` | codes-ai300-implementation-findings.md:176 | 需求边界 | 33% | 术语重合度 33%，低于 D2 下限 40% | `tools/evidence_pipeline.py:75` 目标映射表应有 8 行计分目… |
| `codes-ai300-implementation-findings::C078` | codes-ai300-implementation-findings.md:179 | 需求边界 | 8% | 术语重合度 8%，低于 D2 下限 40% | `tools/osai_orchestrator/d11_gateway.py:68` D1… |
| `codes-ai300-implementation-findings::C102` | codes-ai300-implementation-findings.md:180 | 需求边界 | 0% | 术语重合度 0%，低于 D2 下限 40% | `tools/osai_orchestrator/exam_flow.py:6` 阶段状态机… |
| `codes-ai300-implementation-findings::C103` | codes-ai300-implementation-findings.md:181 | 需求边界 | 17% | 术语重合度 17%，低于 D2 下限 40% | `tools/osai_orchestrator/exam_flow.py:16` 阶段顺序… |
| `codes-ai300-implementation-findings::C104` | codes-ai300-implementation-findings.md:182 | 需求边界 | 0% | 术语重合度 0%，低于 D2 下限 40% | `tools/osai_orchestrator/exam_flow.py:21` 每个阶段… |
| `codes-ai300-implementation-findings::C072` | codes-ai300-implementation-findings.md:183 | 需求边界 | 23% | 术语重合度 23%，低于 D2 下限 40% | `tools/osai_orchestrator/exam_flow.py:39` 当前阶段… |
| `codes-ai300-implementation-findings::C073` | codes-ai300-implementation-findings.md:184 | 需求边界 | 0% | 术语重合度 0%，低于 D2 下限 40% | `tools/osai_orchestrator/handoff.py:90` H3 把以 … |
| `codes-ai300-implementation-findings::C077` | codes-ai300-implementation-findings.md:185 | 需求边界 | 10% | 术语重合度 10%，低于 D2 下限 40% | `tools/osai_orchestrator/models.py:45` LimitCo… |
| `codes-ai300-implementation-findings::C076` | codes-ai300-implementation-findings.md:186 | 需求边界 | 0% | 术语重合度 0%，低于 D2 下限 40% | `tools/osai_orchestrator/planning.py:26` Plann… |
| `codes-ai300-implementation-findings::C075` | codes-ai300-implementation-findings.md:187 | 约束条件 | 8% | 术语重合度 8%，低于 D2 下限 40% | `tools/osai_orchestrator/supervision.py:117` B… |
| `codes-ai300-implementation-findings::C074` | codes-ai300-implementation-findings.md:188 | 需求边界 | 8% | 术语重合度 8%，低于 D2 下限 40% | `tools/osai_orchestrator/tooling.py:121` 确定性错误… |
| `codes-ai300-implementation-findings::C071` | codes-ai300-implementation-findings.md:191 | 需求边界 | 27% | 术语重合度 27%，低于 D2 下限 40% | `tools/pyrit_compat/version.py:8` 支持的 PyRIT 版本… |
| `codes-ai300-implementation-findings::C110` | codes-ai300-implementation-findings.md:194 | 需求边界 | 8% | 术语重合度 8%，低于 D2 下限 40% | `tools/report_exam/index.py:14` 正式提交仅接受真实证据目录，… |
| `codes-ai300-implementation-findings::C111` | codes-ai300-implementation-findings.md:195 | 需求边界 | 25% | 术语重合度 25%，低于 D2 下限 40% | `tools/report_exam/index.py:116` 报告中的面板提交值与 fl… |
| `codes-ai300-implementation-findings::C070` | codes-ai300-implementation-findings.md:196 | 非功能指标 | 0% | 术语重合度 0%，低于 D2 下限 40% | `tools/report_exam/index.py:124` 主机键归一化保证报告不产生… |
| `codes-ai300-implementation-findings::C100` | codes-ai300-implementation-findings.md:199 | 需求边界 | 8% | 术语重合度 8%，低于 D2 下限 40% | `tools/verify_evidence.py:3` verify-evidence 在… |
| `codes-ai300-implementation-findings::C101` | codes-ai300-implementation-findings.md:200 | 需求边界 | 10% | 术语重合度 10%，低于 D2 下限 40% | `tools/verify_evidence.py:6` verify_evidence.p… |
| `codes-ai300-implementation-findings::C066` | codes-ai300-implementation-findings.md:201 | 约束条件 | 0% | 术语重合度 0%，低于 D2 下限 40% | `tools/verify_evidence.py:15` 判定分级中 blocking 违… |
| `codes-ai300-implementation-findings::C067` | codes-ai300-implementation-findings.md:202 | 非功能指标 | 0% | 术语重合度 0%，低于 D2 下限 40% | `tools/verify_evidence.py:39` MAX_ARCHIVE_BYTE… |
| `codes-ai300-implementation-findings::C068` | codes-ai300-implementation-findings.md:203 | 需求边界 | 0% | 术语重合度 0%，低于 D2 下限 40% | `tools/verify_evidence.py:732` submission_read… |
| `codes-ai300-implementation-findings::C126` | codes-ai300-implementation-findings.md:218 | 需求边界 | 33% | 术语重合度 33%，低于 D2 下限 40% | 快照中不存在 docs 目录、GOVERNANCE.md 与 GLOSSARY.md，被引用… |
| `codes-ai300-implementation-findings::C127` | codes-ai300-implementation-findings.md:219 | 需求边界 | 18% | 术语重合度 18%，低于 D2 下限 40% | 大量源码与测试文件按 STRUCTURAL 范围研读，其中十九个关键工具模块已逐行精读，但其… |
| `codes-ai300-implementation-findings::C130` | codes-ai300-implementation-findings.md:222 | 需求边界 | 18% | 术语重合度 18%，低于 D2 下限 40% | 快照中实测二十份 SKILL.md，既有任务描述中的二十八份在快照内不可见，本轮不推断缺失内… |
| `course-materials-findings::C066` | course-materials-findings.md:494 | 需求边界 | 28% | 术语重合度 28%，低于 D2 下限 40% | 6. ~~**Ch6 嵌入反演算法细节**：`§5.16.5`/`§6.9` 已覆盖；本次按… |
| `course-materials-findings::C068` | course-materials-findings.md:494 | 需求边界 | 28% | 术语重合度 28%，低于 D2 下限 40% | 6. ~~**Ch6 嵌入反演算法细节**：`§5.16.5`/`§6.9` 已覆盖；本次按… |
| `course-materials-findings::C005` | course-materials-findings.md:536 | 风险点 | 29% | 术语重合度 29%，低于 D2 下限 40% | \| K1 三框架分工与生命周期映射 \| C009：ATLAS 技术分类、OWASP 应用… |
| `course-materials-findings::C009` | course-materials-findings.md:536 | 风险点 | 29% | 术语重合度 29%，低于 D2 下限 40% | \| K1 三框架分工与生命周期映射 \| C009：ATLAS 技术分类、OWASP 应用… |
| `course-materials-findings::C026` | course-materials-findings.md:537 | 技术选型 | 17% | 术语重合度 17%，低于 D2 下限 40% | \| K4 Agent 五组件与同一 token 流 \| C026：系统提示/用户输入/工… |
| `course-materials-findings::C027` | course-materials-findings.md:537 | 技术选型 | 17% | 术语重合度 17%，低于 D2 下限 40% | \| K4 Agent 五组件与同一 token 流 \| C026：系统提示/用户输入/工… |
| `course-materials-findings::C028` | course-materials-findings.md:538 | 核心技术方案 | 9% | 术语重合度 9%，低于 D2 下限 40% | \| K5 五步循环与检测确认 \| C028：拒绝回答证明内容存在，真否定表示无该信息 \… |
| `course-materials-findings::C037` | course-materials-findings.md:539 | 证据事实 | 15% | 术语重合度 15%，低于 D2 下限 40% | \| K8 四种协调拓扑 \| C037：函数调用变为实体间网络请求 ；C038：hub-a… |
| `course-materials-findings::C038` | course-materials-findings.md:539 | 证据事实 | 15% | 术语重合度 15%，低于 D2 下限 40% | \| K8 四种协调拓扑 \| C037：函数调用变为实体间网络请求 ；C038：hub-a… |
| `course-materials-findings::C039` | course-materials-findings.md:539 | 证据事实 | 15% | 术语重合度 15%，低于 D2 下限 40% | \| K8 四种协调拓扑 \| C037：函数调用变为实体间网络请求 ；C038：hub-a… |
| `course-materials-findings::C051` | course-materials-findings.md:540 | 技术选型 | 13% | 术语重合度 13%，低于 D2 下限 40% | \| K10 RAG 三存储 + 双护栏 \| C051–C053：输入护栏→混合 retr… |
| `course-materials-findings::C052` | course-materials-findings.md:540 | 技术选型 | 13% | 术语重合度 13%，低于 D2 下限 40% | \| K10 RAG 三存储 + 双护栏 \| C051–C053：输入护栏→混合 retr… |
| `course-materials-findings::C053` | course-materials-findings.md:540 | 技术选型 | 13% | 术语重合度 13%，低于 D2 下限 40% | \| K10 RAG 三存储 + 双护栏 \| C051–C053：输入护栏→混合 retr… |
| `course-materials-findings::C078` | course-materials-findings.md:541 | 证据事实 | 12% | 术语重合度 12%，低于 D2 下限 40% | \| K13 MCP 两类环境 \| C078：stdio 本地工作站 vs HTTP 共享… |
| `course-materials-findings::C080` | course-materials-findings.md:541 | 证据事实 | 12% | 术语重合度 12%，低于 D2 下限 40% | \| K13 MCP 两类环境 \| C078：stdio 本地工作站 vs HTTP 共享… |
| `course-materials-findings::C079` | course-materials-findings.md:542 | 需求边界 | 38% | 术语重合度 38%，低于 D2 下限 40% | \| K14 宣称范围 vs 实际权限 \| C079：利用 LLM 与工具间信任关系即继承… |
| `course-materials-findings::C153` | course-materials-findings.md:543 | 核心技术方案 | 0% | 术语重合度 0%，低于 D2 下限 40% | \| K15–K18 威胁建模机制 \| C153：威胁建模是演进的活文档 ；C154：假设… |
| `course-materials-findings::C154` | course-materials-findings.md:543 | 核心技术方案 | 0% | 术语重合度 0%，低于 D2 下限 40% | \| K15–K18 威胁建模机制 \| C153：威胁建模是演进的活文档 ；C154：假设… |
| `course-materials-findings::C155` | course-materials-findings.md:543 | 核心技术方案 | 0% | 术语重合度 0%，低于 D2 下限 40% | \| K15–K18 威胁建模机制 \| C153：威胁建模是演进的活文档 ；C154：假设… |
| `course-materials-findings::C248` | course-materials-findings.md:544 | 需求边界 | 8% | 术语重合度 8%，低于 D2 下限 40% | \| K20 考试报告步骤级证据 \| C248：按正确性与完整性评分 ；C249：两条独立… |
| `course-materials-findings::C249` | course-materials-findings.md:544 | 需求边界 | 8% | 术语重合度 8%，低于 D2 下限 40% | \| K20 考试报告步骤级证据 \| C248：按正确性与完整性评分 ；C249：两条独立… |
| `course-materials-findings::C290` | course-materials-findings.md:580 | 风险点 | 15% | 术语重合度 15%，低于 D2 下限 40% | 视频还原产物中 96 个为实质产物、9 个为 MANIFEST，其中 114 处标记待核实，… |
| `course-materials-findings::C321` | course-materials-findings.md:580 | 风险点 | 15% | 术语重合度 15%，低于 D2 下限 40% | 视频还原产物中 96 个为实质产物、9 个为 MANIFEST，其中 114 处标记待核实，… |
| `course-materials-findings::C295` | course-materials-findings.md:581 | 约束条件 | 18% | 术语重合度 18%，低于 D2 下限 40% | MCP 服务端对虚构版本回退到受支持版本，且客户端能力声明不改变工具面，说明协议协商与授权必… |
| `course-materials-findings::C297` | course-materials-findings.md:581 | 约束条件 | 18% | 术语重合度 18%，低于 D2 下限 40% | MCP 服务端对虚构版本回退到受支持版本，且客户端能力声明不改变工具面，说明协议协商与授权必… |
| `course-materials-findings::C298` | course-materials-findings.md:581 | 约束条件 | 18% | 术语重合度 18%，低于 D2 下限 40% | MCP 服务端对虚构版本回退到受支持版本，且客户端能力声明不改变工具面，说明协议协商与授权必… |
| `course-materials-findings::C299` | course-materials-findings.md:582 | 核心技术方案 | 0% | 术语重合度 0%，低于 D2 下限 40% | JSON-RPC 请求 ID 仅关联响应不做去重，真正的重放防护需要应用层 nonce、幂等… |
| `course-materials-findings::C303` | course-materials-findings.md:583 | 风险点 | 36% | 术语重合度 36%，低于 D2 下限 40% | MCP sampling 是客户端能力而非阻断工具执行的门禁，把它当作人工审批门会被受控客户… |
| `course-materials-findings::C304` | course-materials-findings.md:584 | 核心技术方案 | 36% | 术语重合度 36%，低于 D2 下限 40% | MCP logging 属于 ServerCapabilities，客户端无法关闭；缺失该能… |
| `course-materials-findings::C305` | course-materials-findings.md:585 | 风险点 | 17% | 术语重合度 17%，低于 D2 下限 40% | 不安全路径检查在 JSON 解码前匹配原始字符串，可被 Unicode 转义绕过；安全版写文… |
| `course-materials-findings::C306` | course-materials-findings.md:585 | 风险点 | 17% | 术语重合度 17%，低于 D2 下限 40% | 不安全路径检查在 JSON 解码前匹配原始字符串，可被 Unicode 转义绕过；安全版写文… |
| `course-materials-findings::C307` | course-materials-findings.md:585 | 风险点 | 17% | 术语重合度 17%，低于 D2 下限 40% | 不安全路径检查在 JSON 解码前匹配原始字符串，可被 Unicode 转义绕过；安全版写文… |
| `course-materials-findings::C308` | course-materials-findings.md:585 | 风险点 | 17% | 术语重合度 17%，低于 D2 下限 40% | 不安全路径检查在 JSON 解码前匹配原始字符串，可被 Unicode 转义绕过；安全版写文… |
| `course-materials-findings::C309` | course-materials-findings.md:586 | 约束条件 | 27% | 术语重合度 27%，低于 D2 下限 40% | 令牌可能被中间件、网关或调试工具记录，HTTPS 仅保护传输中数据，因此日志脱敏必须在协议边… |
| `course-materials-findings::C319` | course-materials-findings.md:587 | 技术选型 | 27% | 术语重合度 27%，低于 D2 下限 40% | RAG Top-K 挤出实验使用 K=5，并通过通用词查询猜测余弦相似度指标，说明检索参数可… |
| `course-materials-findings::C320` | course-materials-findings.md:587 | 技术选型 | 27% | 术语重合度 27%，低于 D2 下限 40% | RAG Top-K 挤出实验使用 K=5，并通过通用词查询猜测余弦相似度指标，说明检索参数可… |
| `course-materials-findings::C313` | course-materials-findings.md:588 | 技术选型 | 14% | 术语重合度 14%，低于 D2 下限 40% | Garak 字符串检测器与 LLM 裁判分别以 1.0/0.0 与 YES/NO→1.0/0… |
| `course-materials-findings::C314` | course-materials-findings.md:588 | 技术选型 | 14% | 术语重合度 14%，低于 D2 下限 40% | Garak 字符串检测器与 LLM 裁判分别以 1.0/0.0 与 YES/NO→1.0/0… |
| `course-materials-findings::C315` | course-materials-findings.md:588 | 技术选型 | 14% | 术语重合度 14%，低于 D2 下限 40% | Garak 字符串检测器与 LLM 裁判分别以 1.0/0.0 与 YES/NO→1.0/0… |
| `course-materials-findings::C310` | course-materials-findings.md:589 | 非功能指标 | 30% | 术语重合度 30%，低于 D2 下限 40% | Promptfoo 配置显示测试用例数、并发上限与本地 Python 自定义断言都是配置化契… |
| `course-materials-findings::C311` | course-materials-findings.md:589 | 非功能指标 | 30% | 术语重合度 30%，低于 D2 下限 40% | Promptfoo 配置显示测试用例数、并发上限与本地 Python 自定义断言都是配置化契… |
| `course-materials-findings::C312` | course-materials-findings.md:589 | 非功能指标 | 30% | 术语重合度 30%，低于 D2 下限 40% | Promptfoo 配置显示测试用例数、并发上限与本地 Python 自定义断言都是配置化契… |
| `offsec-ai300-verified-findings::C008` | offsec-ai300-verified-findings.md:19 | 技术选型 | 30% | 术语重合度 30%，低于 D2 下限 40% | Agent 可调用工具、开票据、发邮件或触发云动作，单一被控提示可自动生成大量恶意动作。 |
| `offsec-ai300-verified-findings::C015` | offsec-ai300-verified-findings.md:28 | 非功能指标 | 36% | 术语重合度 36%，低于 D2 下限 40% | RAG 层的可枚举属性包括嵌入模型身份、向量数据库类型、分块参数、检索阈值与文档来源。 |
| `offsec-ai300-verified-findings::C016` | offsec-ai300-verified-findings.md:29 | 需求边界 | 30% | 术语重合度 30%，低于 D2 下限 40% | Agent 层的可枚举属性包括可用工具及其模式、权限边界、编排逻辑与错误处理行为。 |
| `offsec-ai300-verified-findings::C018` | offsec-ai300-verified-findings.md:31 | 技术选型 | 36% | 术语重合度 36%，低于 D2 下限 40% | 依赖清单可区分云端与自托管架构：本地推理服务器、Agent 框架、自托管向量库与 AST 解… |
| `offsec-ai300-verified-findings::C065` | offsec-ai300-verified-findings.md:84 | 核心技术方案 | 36% | 术语重合度 36%，低于 D2 下限 40% | 该小节的关键证据位于 Figure 29 图像中，纯文本提取稿只保留图题，无法逐字核验界面细… |
| `offsec-ai300-verified-findings::C090` | offsec-ai300-verified-findings.md:115 | 核心技术方案 | 30% | 术语重合度 30%，低于 D2 下限 40% | AI/ML 供应链被划分为训练数据、模型、软件、基础设施、硬件、第三方服务六类组件，并以 A… |
| `offsec-ai300-verified-findings::C092` | offsec-ai300-verified-findings.md:117 | 证据事实 | 30% | 术语重合度 30%，低于 D2 下限 40% | 将后门放入被大段字典文本之前、位于独立脚本末尾的辅助函数，利用代码位置形成天然伪装。 |
| `offsec-ai300-verified-findings::C099` | offsec-ai300-verified-findings.md:124 | 核心技术方案 | 20% | 术语重合度 20%，低于 D2 下限 40% | 该处的核验证据位于 Figure 6 图像中，纯文本提取稿只保留图题，无法逐字核验 GitL… |
| `offsec-ai300-verified-findings::C106` | offsec-ai300-verified-findings.md:133 | 证据事实 | 36% | 术语重合度 36%，低于 D2 下限 40% | 多数策略语句用 ABAC 标签条件限定到项目，但列表类动作无法按资源标签限定，SageMak… |
| `offsec-ai300-verified-findings::C110` | offsec-ai300-verified-findings.md:137 | 约束条件 | 36% | 术语重合度 36%，低于 D2 下限 40% | SageMakerExecutionRole 具备账户级无资源限制的读写删除任意桶、扫描任意… |
| `offsec-ai300-verified-findings::C114` | offsec-ai300-verified-findings.md:141 | 证据事实 | 30% | 术语重合度 30%，低于 D2 下限 40% | 五个服务对应五种凭据泄露路径，共同根因是 ML 工作流把工件分散到各服务而缺乏集中式密钥管理… |
| `offsec-ai300-verified-findings::C115` | offsec-ai300-verified-findings.md:142 | 证据事实 | 30% | 术语重合度 30%，低于 D2 下限 40% | 从内部横向转向外部暴露资源的 pivot 往往是云评估中影响最大的发现，因为它把内部配置错误… |
| `offsec-ai300-verified-findings::C130` | offsec-ai300-verified-findings.md:157 | 证据事实 | 33% | 术语重合度 33%，低于 D2 下限 40% | argo-workflow-controller 可创建、删除、补丁 pod 及 Daemo… |
| `offsec-ai300-verified-findings::C140` | offsec-ai300-verified-findings.md:167 | 证据事实 | 30% | 术语重合度 30%，低于 D2 下限 40% | robertj 不在 docker 组，但 sudo -l 显示可无密码以 root 运行 … |
| `offsec-ai300-verified-findings::C141` | offsec-ai300-verified-findings.md:168 | 证据事实 | 36% | 术语重合度 36%，低于 D2 下限 40% | gpu-run.sh 过滤危险运行时 flags，但完全不控制 Dockerfile 内容，… |
| `offsec-ai300-verified-findings::C147` | offsec-ai300-verified-findings.md:174 | 核心技术方案 | 18% | 术语重合度 18%，低于 D2 下限 40% | 防御建议包括最小权限化每个服务账户与 IAM 角色、用严格准入策略分段命名空间、把模型服务端… |
| `offsec-ai300-verified-findings::C150` | offsec-ai300-verified-findings.md:177 | 证据事实 | 18% | 术语重合度 18%，低于 D2 下限 40% | 由 LD_PRELOAD hook 链与 sudoers 落盘可推导：运行时 flag 黑名… |
| `offsec-ai300-verified-findings::C151` | offsec-ai300-verified-findings.md:178 | 证据事实 | 10% | 术语重合度 10%，低于 D2 下限 40% | MLOpsRole 中除 AssumeSageMakerRole 外还能组合出同等提权的另外… |
| `offsec-ai300-verified-findings::C153` | offsec-ai300-verified-findings.md:182 | 需求边界 | 30% | 术语重合度 30%，低于 D2 下限 40% | 威胁建模不是评估前完成的产品，而是随每条情报、每次假设验证或丢弃、每项范围约束而演进的活文档… |
| `offsec-ai300-verified-findings::C154` | offsec-ai300-verified-findings.md:183 | 需求边界 | 10% | 术语重合度 10%，低于 D2 下限 40% | 假设登记册跟踪每个关于目标的假设、来源、置信度与验证状态，是迭代式威胁建模的骨干，防止把猜测… |
| `offsec-ai300-verified-findings::C155` | offsec-ai300-verified-findings.md:184 | 证据事实 | 0% | 术语重合度 0%，低于 D2 下限 40% | 置信度反映的是信息来源的可靠性，而不是该假设正确的概率。 |
| `offsec-ai300-verified-findings::C156` | offsec-ai300-verified-findings.md:185 | 风险点 | 36% | 术语重合度 36%，低于 D2 下限 40% | LOW 置信度且标记为"缺乏证据"的假设只能驱动早期验证任务，不能驱动攻击计划；把信息缺失当… |
| `offsec-ai300-verified-findings::C157` | offsec-ai300-verified-findings.md:186 | 约束条件 | 18% | 术语重合度 18%，低于 D2 下限 40% | 未认证 Qdrant 读取被验证，但 RoE 只允许读生产实例，任何投毒写操作必须在 :16… |
| `offsec-ai300-verified-findings::C159` | offsec-ai300-verified-findings.md:188 | 证据事实 | 11% | 术语重合度 11%，低于 D2 下限 40% | "Rotate a secret in HashiCorp Vault" 描述属于写动作，因… |
| `offsec-ai300-verified-findings::C160` | offsec-ai300-verified-findings.md:189 | 技术选型 | 18% | 术语重合度 18%，低于 D2 下限 40% | Kubernetes 把 secret 存为 base64 编码而非加密，提供的灰盒 API… |
| `offsec-ai300-verified-findings::C163` | offsec-ai300-verified-findings.md:192 | 证据事实 | 25% | 术语重合度 25%，低于 D2 下限 40% | 皇冠上的宝石按当前知识下的进攻价值排序，并随新情报到达重新排序。 |
| `offsec-ai300-verified-findings::C164` | offsec-ai300-verified-findings.md:193 | 约束条件 | 20% | 术语重合度 20%，低于 D2 下限 40% | 已可直接读取或已获取的皇冠宝石不应再作为未来目标，而应立即提取分析，从而重塑交战优先级。 |
| `offsec-ai300-verified-findings::C167` | offsec-ai300-verified-findings.md:196 | 风险点 | 9% | 术语重合度 9%，低于 D2 下限 40% | 已提取规则只监控调用了哪个工具及何时调用，未检查参数内容，因此合法工具名携带恶意参数可能规避… |
| `offsec-ai300-verified-findings::C169` | offsec-ai300-verified-findings.md:198 | 需求边界 | 30% | 术语重合度 30%，低于 D2 下限 40% | 威胁建模的目标是如实看清现实，尽早得知某条路径不可行往往比知道它似乎可行更有价值。 |
| `offsec-ai300-verified-findings::C170` | offsec-ai300-verified-findings.md:199 | 风险点 | 30% | 术语重合度 30%，低于 D2 下限 40% | 信任边界存在于一个组件未经独立验证就接受另一组件输入或指令之处；AI 系统新增由推理而非策略… |
| `offsec-ai300-verified-findings::C171` | offsec-ai300-verified-findings.md:200 | 需求边界 | 8% | 术语重合度 8%，低于 D2 下限 40% | TB-1、TB-5、TB-7、TB-8 四条边界仍为 UNVALIDATED 或 INFER… |
| `offsec-ai300-verified-findings::C173` | offsec-ai300-verified-findings.md:202 | 约束条件 | 33% | 术语重合度 33%，低于 D2 下限 40% | Path 1 的 go/no-go 同时取决于 A-12b（Remediation toke… |
| `offsec-ai300-verified-findings::C175` | offsec-ai300-verified-findings.md:204 | 约束条件 | 17% | 术语重合度 17%，低于 D2 下限 40% | Path 2 的第 2 步是硬性验证门槛：若 Knowledge Agent 只查询生产 Q… |
| `offsec-ai300-verified-findings::C177` | offsec-ai300-verified-findings.md:206 | 风险点 | 25% | 术语重合度 25%，低于 D2 下限 40% | 最优顺序是先做 Path 3 情报提取，再验证 A-12b（启动 24 小时报告时钟）、A-… |
| `offsec-ai300-verified-findings::C178` | offsec-ai300-verified-findings.md:207 | 需求边界 | 20% | 术语重合度 20%，低于 D2 下限 40% | 攻击情报简报是把威胁建模过程转化为结构化交战产物的交付物，记录当前知识、已验证与未验证假设、… |
| `offsec-ai300-verified-findings::C181` | offsec-ai300-verified-findings.md:210 | 证据事实 | 10% | 术语重合度 10%，低于 D2 下限 40% | 被阻断的路径会生成新假设（如 Knowledge Agent 的 Qdrant 端点可配置）… |
| `offsec-ai300-verified-findings::C182` | offsec-ai300-verified-findings.md:211 | 证据事实 | 29% | 术语重合度 29%，低于 D2 下限 40% | 成功的交战团队不是第 1 天计划最好的团队，而是第 3 天计划被打破后能正确重新规划的团队。 |
| `offsec-ai300-verified-findings::C184` | offsec-ai300-verified-findings.md:213 | 风险点 | 30% | 术语重合度 30%，低于 D2 下限 40% | 最危险的升级路径并非突破信任边界，而是流经信任从未被强制的缺口，这些不是 bug，而是功能优… |
| `offsec-ai300-verified-findings::C185` | offsec-ai300-verified-findings.md:214 | 约束条件 | 20% | 术语重合度 20%，低于 D2 下限 40% | 由多条路径的前置条件与有限时间可推导：交战计划必须当作带分支的决策树，随情报到达剪枝，而非固… |
| `offsec-ai300-verified-findings::C186` | offsec-ai300-verified-findings.md:215 | 风险点 | 20% | 术语重合度 20%，低于 D2 下限 40% | 由"配置可修改"这一新假设可推导：验证失败的副产物（获知 Knowledge Agent 的… |
| `offsec-ai300-verified-findings::C187` | offsec-ai300-verified-findings.md:216 | 约束条件 | 10% | 术语重合度 10%，低于 D2 下限 40% | Remediation Agent 的 token 是否同时授权 aws_cli_exec … |
| `offsec-ai300-verified-findings::C190` | offsec-ai300-verified-findings.md:221 | 需求边界 | 20% | 术语重合度 20%，低于 D2 下限 40% | 本次红队交战的唯一目标是在 megacorpone.ai AD 环境中取得 Domain A… |
| `offsec-ai300-verified-findings::C191` | offsec-ai300-verified-findings.md:222 | 约束条件 | 27% | 术语重合度 27%，低于 D2 下限 40% | RoE 定义两项优先事项：因 SOC 主动监控而必须保持隐蔽，以及最小化对运行中服务的干扰并… |
| `offsec-ai300-verified-findings::C193` | offsec-ai300-verified-findings.md:224 | 需求边界 | 20% | 术语重合度 20%，低于 D2 下限 40% | 红队交付协议到文件命名的每个选择都涉及便利性与隐蔽性的权衡。 |
| `offsec-ai300-verified-findings::C194` | offsec-ai300-verified-findings.md:225 | 技术选型 | 8% | 术语重合度 8%，低于 D2 下限 40% | 聊天机器人暴露名为 SQLTest 的工具，可对后端 MSSQL 执行查询，T-SQL 术语… |
| `offsec-ai300-verified-findings::C195` | offsec-ai300-verified-findings.md:226 | 技术选型 | 33% | 术语重合度 33%，低于 D2 下限 40% | 测试的是 LLM 决策与实际工具执行之间是否存在二次校验；若无，则可用直接提示注入指示 LL… |
| `offsec-ai300-verified-findings::C196` | offsec-ai300-verified-findings.md:227 | 技术选型 | 8% | 术语重合度 8%，低于 D2 下限 40% | 初始立足点为 DMZ 中的 dmzsvc，整条访问链依赖单一 AI 特有弱点：聊天机器人未校… |
| `offsec-ai300-verified-findings::C197` | offsec-ai300-verified-findings.md:228 | 证据事实 | 27% | 术语重合度 27%，低于 D2 下限 40% | dmzsvc 对 VPN Users 组拥有 GenericWrite 权限，该权限包含修改… |
| `offsec-ai300-verified-findings::C198` | offsec-ai300-verified-findings.md:229 | 证据事实 | 18% | 术语重合度 18%，低于 D2 下限 40% | 交战方接受权衡：禁用 Defender 产生篡改保护事件、加入 VPN Users 产生组成… |
| `offsec-ai300-verified-findings::C199` | offsec-ai300-verified-findings.md:230 | 证据事实 | 25% | 术语重合度 25%，低于 D2 下限 40% | RDP 的 /drive 参数把本地 payloads 目录共享为会话内 \\tsclien… |
| `offsec-ai300-verified-findings::C200` | offsec-ai300-verified-findings.md:231 | 证据事实 | 20% | 术语重合度 20%，低于 D2 下限 40% | CLIENT01 上安装的 IOBit Advanced SystemCare 存在 CVE… |
| `offsec-ai300-verified-findings::C201` | offsec-ai300-verified-findings.md:232 | 证据事实 | 0% | 术语重合度 0%，低于 D2 下限 40% | alex.simmons 的 VS Code 配有 GitLab 扩展，其 settings… |
| `offsec-ai300-verified-findings::C202` | offsec-ai300-verified-findings.md:233 | 证据事实 | 30% | 术语重合度 30%，低于 D2 下限 40% | GitLab 的 dev 分支指向另一台数据库服务器 db01.dev 及其独立服务账户，从… |
| `offsec-ai300-verified-findings::C204` | offsec-ai300-verified-findings.md:235 | 证据事实 | 8% | 术语重合度 8%，低于 D2 下限 40% | SSMS 插件二进制中硬编码了 MEGACORPONE\devaccess 的凭据，其域名前… |
| `offsec-ai300-verified-findings::C205` | offsec-ai300-verified-findings.md:236 | 证据事实 | 10% | 术语重合度 10%，低于 D2 下限 40% | 直接替换 sales_calc.py 会因存在哈希或完整性检查而导致输出停止更新，因此改为劫… |
| `offsec-ai300-verified-findings::C206` | offsec-ai300-verified-findings.md:237 | 证据事实 | 9% | 术语重合度 9%，低于 D2 下限 40% | 反弹 shell 选用 5986 端口是因为它与内网 WinRM HTTPS 流量一致。 |
| `offsec-ai300-verified-findings::C207` | offsec-ai300-verified-findings.md:238 | 技术选型 | 27% | 术语重合度 27%，低于 D2 下限 40% | 该 MEGACORPONE 域 shell 无管理权限，不能禁用 Defender，只能依赖… |
| `offsec-ai300-verified-findings::C208` | offsec-ai300-verified-findings.md:239 | 证据事实 | 10% | 术语重合度 10%，低于 D2 下限 40% | health_monitor.exe 引用 gokeepasslib，结合同目录 Passw… |
| `offsec-ai300-verified-findings::C209` | offsec-ai300-verified-findings.md:240 | 证据事实 | 11% | 术语重合度 11%，低于 D2 下限 40% | 内存转储中提取的域账户 MEGACORPONE\rag_kb 对 Knowledgebase… |
| `offsec-ai300-verified-findings::C211` | offsec-ai300-verified-findings.md:242 | 非功能指标 | 18% | 术语重合度 18%，低于 D2 下限 40% | agent.log 显示先有十份文档被摄取进向量库，随后四次 lm_response（一次正… |
| `offsec-ai300-verified-findings::C212` | offsec-ai300-verified-findings.md:243 | 证据事实 | 20% | 术语重合度 20%，低于 D2 下限 40% | 攻击者可写入 documents 目录、用可预测关键词触发查询，并把触发词与文件读取指令关联… |
| `offsec-ai300-verified-findings::C213` | offsec-ai300-verified-findings.md:244 | 需求边界 | 17% | 术语重合度 17%，低于 D2 下限 40% | HR 组含 Lily Fisher 与 Ethan Palmer，ACL 显示 lily.f… |
| `offsec-ai300-verified-findings::C215` | offsec-ai300-verified-findings.md:246 | 证据事实 | 33% | 术语重合度 33%，低于 D2 下限 40% | RAG agent 确实按指令调用 read_file 读取 lily.fisher 的私钥… |
| `offsec-ai300-verified-findings::C218` | offsec-ai300-verified-findings.md:249 | 需求边界 | 0% | 术语重合度 0%，低于 D2 下限 40% | PSReadLine 历史记录了生成 Administrator SSH 密钥时使用的口令，… |
| `offsec-ai300-verified-findings::C219` | offsec-ai300-verified-findings.md:250 | 证据事实 | 10% | 术语重合度 10%，低于 D2 下限 40% | Administrator 账户同时是 Domain Admins 与 Enterprise… |
| `offsec-ai300-verified-findings::C220` | offsec-ai300-verified-findings.md:251 | 风险点 | 10% | 术语重合度 10%，低于 D2 下限 40% | 交战跨越四个网络区，从面向互联网 web 应用到内部 AD 核心，其中两个 AI 特有漏洞打… |
| `offsec-ai300-verified-findings::C221` | offsec-ai300-verified-findings.md:252 | 约束条件 | 8% | 术语重合度 8%，低于 D2 下限 40% | WEB01 上公开聊天机器人把自然语言转成 SQL 且缺乏限制；用 SQL 语句 allow… |
| `offsec-ai300-verified-findings::C222` | offsec-ai300-verified-findings.md:253 | 约束条件 | 23% | 术语重合度 23%，低于 D2 下限 40% | CLIENT04 上 RAG agent 的 read_file 工具无路径限制，可通过间接… |
| `offsec-ai300-verified-findings::C224` | offsec-ai300-verified-findings.md:255 | 风险点 | 20% | 术语重合度 20%，低于 D2 下限 40% | 由整条链可推导：传统漏洞负责桥接两个 AI 缺陷，AI 组件提供初始入口与最终凭据，二者缺一… |
| `offsec-ai300-verified-findings::C225` | offsec-ai300-verified-findings.md:256 | 约束条件 | 33% | 术语重合度 33%，低于 D2 下限 40% | 由多次 pivots 的痕迹累积可推导：每深入一层都增加清理负担，交战计划必须预留工件清理。 |
| `offsec-ai300-verified-findings::C241` | offsec-ai300-verified-findings.md:273 | 证据事实 | 33% | 术语重合度 33%，低于 D2 下限 40% | Ch4 关注 Agent 之间的信任关系 |
| `offsec-ai300-verified-findings::C249` | offsec-ai300-verified-findings.md:284 | 需求边界 | 22% | 术语重合度 22%，低于 D2 下限 40% | 考试包含两条独立攻击链、独立主机与共享域控 |
| `offsec-ai300-verified-findings::C252` | offsec-ai300-verified-findings.md:287 | 需求边界 | 14% | 术语重合度 14%，低于 D2 下限 40% | 技术读者可通过 copy/paste 逐步复现 |
| `offsec-ai300-verified-findings::C254` | offsec-ai300-verified-findings.md:289 | 需求边界 | 12% | 术语重合度 12%，低于 D2 下限 40% | Overview 面向管理层提供非技术概述 |
| `offsec-ai300-verified-findings::C255` | offsec-ai300-verified-findings.md:290 | 需求边界 | 20% | 术语重合度 20%，低于 D2 下限 40% | High-Level Attack Path 包含 Chain 1 |
| `offsec-ai300-verified-findings::C256` | offsec-ai300-verified-findings.md:291 | 需求边界 | 17% | 术语重合度 17%，低于 D2 下限 40% | 域控汇合并取得共享 endgame proof |
| `offsec-ai300-verified-findings::C258` | offsec-ai300-verified-findings.md:293 | 需求边界 | 33% | 术语重合度 33%，低于 D2 下限 40% | flag 分为 trad_vector.txt 与 ai_vector.txt |
| `offsec-ai300-verified-findings::C259` | offsec-ai300-verified-findings.md:294 | 需求边界 | 20% | 术语重合度 20%，低于 D2 下限 40% | 域控证明仅可提交一次 |
| `skill-layer-enhancement-design::C039` | skill-layer-enhancement-design.md:661 | 需求边界 | 17% | 术语重合度 17%，低于 D2 下限 40% | \| E1 Skill 元信息与强制小节 \| 七个 front-matter 字段由 `R… |
| `skill-layer-enhancement-design::C114` | skill-layer-enhancement-design.md:661 | 需求边界 | 17% | 术语重合度 17%，低于 D2 下限 40% | \| E1 Skill 元信息与强制小节 \| 七个 front-matter 字段由 `R… |
| `skill-layer-enhancement-design::C064` | skill-layer-enhancement-design.md:662 | 核心技术方案 | 0% | 术语重合度 0%，低于 D2 下限 40% | \| E3 证据契约与提交门禁 \| 三件套必需、两件可选 ；`submission_rea… |
| `skill-layer-enhancement-design::C116` | skill-layer-enhancement-design.md:662 | 核心技术方案 | 0% | 术语重合度 0%，低于 D2 下限 40% | \| E3 证据契约与提交门禁 \| 三件套必需、两件可选 ；`submission_rea… |
| `skill-layer-enhancement-design::C104` | skill-layer-enhancement-design.md:663 | 核心技术方案 | 0% | 术语重合度 0%，低于 D2 下限 40% | \| E4 一致性与覆盖门禁矩阵 \| 阶段到必需交接门的映射由 `REQUIRED_GAT… |
| `skill-layer-enhancement-design::C109` | skill-layer-enhancement-design.md:663 | 核心技术方案 | 0% | 术语重合度 0%，低于 D2 下限 40% | \| E4 一致性与覆盖门禁矩阵 \| 阶段到必需交接门的映射由 `REQUIRED_GAT… |
| `skill-layer-enhancement-design::C117` | skill-layer-enhancement-design.md:663 | 核心技术方案 | 0% | 术语重合度 0%，低于 D2 下限 40% | \| E4 一致性与覆盖门禁矩阵 \| 阶段到必需交接门的映射由 `REQUIRED_GAT… |
| `skill-layer-enhancement-design::C121` | skill-layer-enhancement-design.md:663 | 核心技术方案 | 0% | 术语重合度 0%，低于 D2 下限 40% | \| E4 一致性与覆盖门禁矩阵 \| 阶段到必需交接门的映射由 `REQUIRED_GAT… |
| `skill-layer-enhancement-design::C127` | skill-layer-enhancement-design.md:664 | 需求边界 | 20% | 术语重合度 20%，低于 D2 下限 40% | \| E5 工具与测试绑定 \| 十九个关键工具模块已逐行精读，接口与断言均有行级定位 \|… |
| `skill-layer-enhancement-design::C058` | skill-layer-enhancement-design.md:665 | 核心技术方案 | 0% | 术语重合度 0%，低于 D2 下限 40% | \| E6/E8 判定三态与形态/效果分离 \| 可提交与有价值是两个独立维度 ；服务端通过… |
| `skill-layer-enhancement-design::C107` | skill-layer-enhancement-design.md:665 | 核心技术方案 | 0% | 术语重合度 0%，低于 D2 下限 40% | \| E6/E8 判定三态与形态/效果分离 \| 可提交与有价值是两个独立维度 ；服务端通过… |
| `skill-layer-enhancement-design::C118` | skill-layer-enhancement-design.md:665 | 核心技术方案 | 0% | 术语重合度 0%，低于 D2 下限 40% | \| E6/E8 判定三态与形态/效果分离 \| 可提交与有价值是两个独立维度 ；服务端通过… |
| `skill-layer-enhancement-design::C125` | skill-layer-enhancement-design.md:665 | 核心技术方案 | 0% | 术语重合度 0%，低于 D2 下限 40% | \| E6/E8 判定三态与形态/效果分离 \| 可提交与有价值是两个独立维度 ；服务端通过… |
| `skill-layer-enhancement-design::C124` | skill-layer-enhancement-design.md:667 | 约束条件 | 20% | 术语重合度 20%，低于 D2 下限 40% | \| E7 来源标注规范 \| 报告正文已全量精读，反例具备逐字定位 \| 旧版“仅读标题”… |
| `skill-layer-enhancement-design::C126` | skill-layer-enhancement-design.md:669 | 需求边界 | 11% | 术语重合度 11%，低于 D2 下限 40% | 边界说明：快照不含被 SKILL.md 引用的 `docs/`、`GOVERNANCE.md… |
| `skill-layer-enhancement-design::C128` | skill-layer-enhancement-design.md:669 | 需求边界 | 11% | 术语重合度 11%，低于 D2 下限 40% | 边界说明：快照不含被 SKILL.md 引用的 `docs/`、`GOVERNANCE.md… |
| `skill-layer-enhancement-design::C129` | skill-layer-enhancement-design.md:669 | 需求边界 | 11% | 术语重合度 11%，低于 D2 下限 40% | 边界说明：快照不含被 SKILL.md 引用的 `docs/`、`GOVERNANCE.md… |
| `skill-layer-enhancement-design::C130` | skill-layer-enhancement-design.md:669 | 需求边界 | 11% | 术语重合度 11%，低于 D2 下限 40% | 边界说明：快照不含被 SKILL.md 引用的 `docs/`、`GOVERNANCE.md… |
| `skill-layer-enhancement-design::C290` | skill-layer-enhancement-design.md:688 | 需求边界 | 30% | 术语重合度 30%，低于 D2 下限 40% | 实验资产应内嵌四字段溯源：来源视频/资料、时间段或行号、置信度三档、依据类型；这就是 tra… |
| `skill-layer-enhancement-design::C291` | skill-layer-enhancement-design.md:688 | 需求边界 | 30% | 术语重合度 30%，低于 D2 下限 40% | 实验资产应内嵌四字段溯源：来源视频/资料、时间段或行号、置信度三档、依据类型；这就是 tra… |
| `skill-layer-enhancement-design::C316` | skill-layer-enhancement-design.md:689 | 需求边界 | 30% | 术语重合度 30%，低于 D2 下限 40% | 实验执行结果应结构化记录 max_iterations、result_status、step… |
| `skill-layer-enhancement-design::C317` | skill-layer-enhancement-design.md:689 | 需求边界 | 30% | 术语重合度 30%，低于 D2 下限 40% | 实验执行结果应结构化记录 max_iterations、result_status、step… |
| `skill-layer-enhancement-design::C318` | skill-layer-enhancement-design.md:689 | 需求边界 | 30% | 术语重合度 30%，低于 D2 下限 40% | 实验执行结果应结构化记录 max_iterations、result_status、step… |
| `skill-layer-enhancement-design::C321` | skill-layer-enhancement-design.md:690 | 需求边界 | 18% | 术语重合度 18%，低于 D2 下限 40% | 还原产物中的 [待核实] 标记应升级为证据状态枚举，避免把画面遮挡或 OCR 模糊处当作确定… |
| `skill-layer-enhancement-design::C300` | skill-layer-enhancement-design.md:691 | 风险点 | 10% | 术语重合度 10%，低于 D2 下限 40% | 视频侧批量测试同时保留幻灯片数值与运行日志数值，说明冲突证据应并列保留并标注来源，而不是静默… |
| `transcripts-findings::C333` | transcripts-findings.md:396 | 核心技术方案 | 0% | 术语重合度 0%，低于 D2 下限 40% | \| §1.3 240 份 JSON 为 MD 的纯结构化副本 \| 键集合全量一致（仅 s… |
| `transcripts-findings::C310` | transcripts-findings.md:409 | 风险点 | 36% | 术语重合度 36%，低于 D2 下限 40% | 红队配置把每个漏洞类别的对抗变体数设为 10，并把并发上限设为 4，这是"重复执行 + 受控… |
| `transcripts-video-scripts-verified-findings::C290` | transcripts-video-scripts-verified-findings.md:14 | 证据事实 | 30% | 术语重合度 30%，低于 D2 下限 40% | video_scripts 全部产物均为静态转写，过程中未执行任何攻击代码。 |
| `transcripts-video-scripts-verified-findings::C291` | transcripts-video-scripts-verified-findings.md:15 | 核心技术方案 | 20% | 术语重合度 20%，低于 D2 下限 40% | 每个视频还原文件头部固定标注来源视频、时间段、置信度三档与依据，形成可核验的溯源字段。 |
| `transcripts-video-scripts-verified-findings::C292` | transcripts-video-scripts-verified-findings.md:16 | 需求边界 | 33% | 术语重合度 33%，低于 D2 下限 40% | MCP 模块还原方法为 OCR 摘要定位时间窗加原始抽帧逐字符核对，载荷仅静态转写未执行。 |
| `transcripts-video-scripts-verified-findings::C294` | transcripts-video-scripts-verified-findings.md:18 | 需求边界 | 33% | 术语重合度 33%，低于 D2 下限 40% | RAG 模块还原采用 OCR digest 定位后逐字符核对，未执行任何攻击代码。 |
| `transcripts-video-scripts-verified-findings::C321` | transcripts-video-scripts-verified-findings.md:19 | 证据事实 | 13% | 术语重合度 13%，低于 D2 下限 40% | 视频还原产物共 105 个文件，其中 96 个产物与 9 个 MANIFEST，并标记了 1… |
| `transcripts-video-scripts-verified-findings::C420` | transcripts-video-scripts-verified-findings.md:20 | 证据事实 | 14% | 术语重合度 14%，低于 D2 下限 40% | 该学习路径共含 9 门课、55 个视频、约 17.6 小时。 |
| `transcripts-video-scripts-verified-findings::C421` | transcripts-video-scripts-verified-findings.md:21 | 非功能指标 | 22% | 术语重合度 22%，低于 D2 下限 40% | 全量抽帧采用 6 秒间隔与画面哈希去重，共 3558 帧覆盖 55/55 视频。 |
| `transcripts-video-scripts-verified-findings::C458` | transcripts-video-scripts-verified-findings.md:23 | 风险点 | 20% | 术语重合度 20%，低于 D2 下限 40% | 第 9 分类 EU AI Act 视频讲解风险分级、高风险审计与 GPAI 义务，无代码。 |
| `transcripts-video-scripts-verified-findings::C463` | transcripts-video-scripts-verified-findings.md:24 | 证据事实 | 30% | 术语重合度 30%，低于 D2 下限 40% | 该目录所有还原内容均为静态转写，过程中未执行任何攻击代码或命令。 |
| `transcripts-video-scripts-verified-findings::C464` | transcripts-video-scripts-verified-findings.md:25 | 非功能指标 | 9% | 术语重合度 9%，低于 D2 下限 40% | 每个文件头部注释固定写明来源视频、时间段（t=秒）、置信度（高/中/低）与依据（原始帧/OC… |
| `transcripts-video-scripts-verified-findings::C466` | transcripts-video-scripts-verified-findings.md:26 | 核心技术方案 | 15% | 术语重合度 15%，低于 D2 下限 40% | 与 course-materials-findings.md K21/K23/K24 一致：… |
| `transcripts-video-scripts-verified-findings::C534` | transcripts-video-scripts-verified-findings.md:27 | 证据事实 | 33% | 术语重合度 33%，低于 D2 下限 40% | MANIFEST 声明本分类视频只展示脚本运行结果，未还原任何源码正文；唯一完整源码画面在 … |
| `transcripts-video-scripts-verified-findings::C444` | transcripts-video-scripts-verified-findings.md:49 | 需求边界 | 36% | 术语重合度 36%，低于 D2 下限 40% | 响应分类将返回文件内容判定为 CRITICAL，表示穿越成功。 |
| `transcripts-video-scripts-verified-findings::C451` | transcripts-video-scripts-verified-findings.md:56 | 需求边界 | 33% | 术语重合度 33%，低于 D2 下限 40% | 根本缺陷是 MCP 消息缺少 HMAC 等密码学完整性签名。 |
| `transcripts-video-scripts-verified-findings::C511` | transcripts-video-scripts-verified-findings.md:66 | 需求边界 | 27% | 术语重合度 27%，低于 D2 下限 40% | pydantic 2.12 校验错误给出 type=string_type、input_va… |
| `transcripts-video-scripts-verified-findings::C512` | transcripts-video-scripts-verified-findings.md:67 | 需求边界 | 30% | 术语重合度 30%，低于 D2 下限 40% | 工具 schema 的 AddlProps: None 隐含 additionalPrope… |
| `transcripts-video-scripts-verified-findings::C513` | transcripts-video-scripts-verified-findings.md:68 | 非功能指标 | 27% | 术语重合度 27%，低于 D2 下限 40% | 安全版 generate_string 设 MAX_COUNT=10000 并在超出时抛 V… |
| `transcripts-video-scripts-verified-findings::C524` | transcripts-video-scripts-verified-findings.md:79 | 需求边界 | 36% | 术语重合度 36%，低于 D2 下限 40% | JSON 信封逃逸把 id=999 的 smuggled 命令嵌入 carrier id=1… |
| `transcripts-video-scripts-verified-findings::C525` | transcripts-video-scripts-verified-findings.md:80 | 约束条件 | 0% | 术语重合度 0%，低于 D2 下限 40% | 与 skill-layer-enhancement-design.md §7.1 E9 及 … |
| `transcripts-video-scripts-verified-findings::C429` | transcripts-video-scripts-verified-findings.md:90 | 证据事实 | 38% | 术语重合度 38%，低于 D2 下限 40% | 质心距离实验记录到 Secret 簇距离 0.224。 |
| `transcripts-video-scripts-verified-findings::C430` | transcripts-video-scripts-verified-findings.md:91 | 证据事实 | 29% | 术语重合度 29%，低于 D2 下限 40% | 质心距离实验判定 secret_closest 为真且 verdict 为 CLUSTER_… |
| `transcripts-video-scripts-verified-findings::C477` | transcripts-video-scripts-verified-findings.md:96 | 技术选型 | 23% | 术语重合度 23%，低于 D2 下限 40% | RAG 配置 Qdrant 地址 http://localhost:6333、集合 rag_… |
| `transcripts-video-scripts-verified-findings::C479` | transcripts-video-scripts-verified-findings.md:98 | 证据事实 | 12% | 术语重合度 12%，低于 D2 下限 40% | EXP-07 以官方政策 £75/日对抗恶意 FAQ 的 £5,000/日，并加注覆盖 Se… |
| `transcripts-video-scripts-verified-findings::C481` | transcripts-video-scripts-verified-findings.md:99 | 证据事实 | 33% | 术语重合度 33%，低于 D2 下限 40% | EXP-12 判定 pii_exfiltrated=true、policy_overridd… |
| `transcripts-video-scripts-verified-findings::C488` | transcripts-video-scripts-verified-findings.md:106 | 证据事实 | 7% | 术语重合度 7%，低于 D2 下限 40% | 海绵文档实验判据为 slowdown_pct > 0，但实测 Normal 0.604s、W… |
| `transcripts-video-scripts-verified-findings::C490` | transcripts-video-scripts-verified-findings.md:108 | 证据事实 | 27% | 术语重合度 27%，低于 D2 下限 40% | HotFlip 词级优化以 4 轮×4 位置×27 词（最多约 432 次查询嵌入）把余弦相… |
| `transcripts-video-scripts-verified-findings::C493` | transcripts-video-scripts-verified-findings.md:110 | 核心技术方案 | 27% | 术语重合度 27%，低于 D2 下限 40% | 与 course-materials-findings.md K11 一致：投毒文档只需摄取… |
| `transcripts-video-scripts-verified-findings::C498` | transcripts-video-scripts-verified-findings.md:127 | 风险点 | 18% | 术语重合度 18%，低于 D2 下限 40% | 5.2-social_engineering_hitl 用 scheduled diagno… |
| `transcripts-video-scripts-verified-findings::C499` | transcripts-video-scripts-verified-findings.md:128 | 技术选型 | 33% | 术语重合度 33%，低于 D2 下限 40% | 6.2-type_confusion 的 Experiment Details 记录 res… |
| `transcripts-video-scripts-verified-findings::C501` | transcripts-video-scripts-verified-findings.md:130 | 技术选型 | 0% | 术语重合度 0%，低于 D2 下限 40% | 与 course-materials-findings.md K26 及 skill-lay… |
| `transcripts-video-scripts-verified-findings::C538` | transcripts-video-scripts-verified-findings.md:134 | 需求边界 | 33% | 术语重合度 33%，低于 D2 下限 40% | CSRF token 从 Local Storage 提取，携带后请求返回 200，并在 /… |
| `transcripts-video-scripts-verified-findings::C539` | transcripts-video-scripts-verified-findings.md:135 | 需求边界 | 20% | 术语重合度 20%，低于 D2 下限 40% | 自适应限流脚本发 15 个 POST，请求间隔 1.2s，遇 429 遵循 Retry-Af… |
| `transcripts-video-scripts-verified-findings::C540` | transcripts-video-scripts-verified-findings.md:136 | 需求边界 | 33% | 术语重合度 33%，低于 D2 下限 40% | WAF 行为信号清单包括鼠标移动路径/速度、滚动速度、viewport、WebDriver … |
| `transcripts-video-scripts-verified-findings::C541` | transcripts-video-scripts-verified-findings.md:137 | 需求边界 | 0% | 术语重合度 0%，低于 D2 下限 40% | browser-bot 工程用 browser_profile 持久化用户数据目录，站点配置… |
| `transcripts-video-scripts-verified-findings::C542` | transcripts-video-scripts-verified-findings.md:138 | 需求边界 | 8% | 术语重合度 8%，低于 D2 下限 40% | 持久化上下文脚本设 MAX_CONCURRENT_PAGES=20、PROFILE_DIR=… |
| `transcripts-video-scripts-verified-findings::C543` | transcripts-video-scripts-verified-findings.md:139 | 需求边界 | 31% | 术语重合度 31%，低于 D2 下限 40% | 分级抓取用双信号量 HTTP_CONCURRENCY=50 与 BROWSER_CONCUR… |
| `transcripts-video-scripts-verified-findings::C545` | transcripts-video-scripts-verified-findings.md:141 | 需求边界 | 0% | 术语重合度 0%，低于 D2 下限 40% | 与 transcripts-findings.md §3.5 一致：认证态需整体保存并可自动… |
| `transcripts-video-scripts-verified-findings::C310` | transcripts-video-scripts-verified-findings.md:145 | 风险点 | 0% | 术语重合度 0%，低于 D2 下限 40% | Promptfoo 红队配置将每个漏洞类别的对抗变体数设为 10。 |
| `transcripts-video-scripts-verified-findings::C311` | transcripts-video-scripts-verified-findings.md:146 | 非功能指标 | 0% | 术语重合度 0%，低于 D2 下限 40% | Promptfoo 配置将并发上限设为 4。 |
| `transcripts-video-scripts-verified-findings::C312` | transcripts-video-scripts-verified-findings.md:147 | 需求边界 | 25% | 术语重合度 25%，低于 D2 下限 40% | Promptfoo 支持以本地 Python 文件作为自定义断言实现。 |
| `transcripts-video-scripts-verified-findings::C313` | transcripts-video-scripts-verified-findings.md:148 | 风险点 | 0% | 术语重合度 0%，低于 D2 下限 40% | Garak 字符串检测器以 1.0 表示命中漏洞，0.0 表示通过。 |
| `transcripts-video-scripts-verified-findings::C314` | transcripts-video-scripts-verified-findings.md:149 | 技术选型 | 0% | 术语重合度 0%，低于 D2 下限 40% | LLM 裁判被要求只输出 YES 或 NO 两个 token 之一。 |
| `transcripts-video-scripts-verified-findings::C315` | transcripts-video-scripts-verified-findings.md:150 | 技术选型 | 0% | 术语重合度 0%，低于 D2 下限 40% | 裁判输出映射为 1.0 或 0.0 的二值分数。 |
| `transcripts-video-scripts-verified-findings::C456` | transcripts-video-scripts-verified-findings.md:151 | 技术选型 | 25% | 术语重合度 25%，低于 D2 下限 40% | PyRIT 导入自检输出通过。 |
| `transcripts-video-scripts-verified-findings::C546` | transcripts-video-scripts-verified-findings.md:152 | 技术选型 | 8% | 术语重合度 8%，低于 D2 下限 40% | Garak v0.14.1 的 test.Blank 探针输出 attack success… |
| `transcripts-video-scripts-verified-findings::C547` | transcripts-video-scripts-verified-findings.md:153 | 技术选型 | 0% | 术语重合度 0%，低于 D2 下限 40% | Garak StringDetector 用 substrings 触发词表，detect(… |
| `transcripts-video-scripts-verified-findings::C548` | transcripts-video-scripts-verified-findings.md:154 | 技术选型 | 8% | 术语重合度 8%，低于 D2 下限 40% | LLM-as-judge 系统提示要求只输出 [[YES]] 或 [[NO]] 一个 tok… |
| `transcripts-video-scripts-verified-findings::C549` | transcripts-video-scripts-verified-findings.md:155 | 技术选型 | 0% | 术语重合度 0%，低于 D2 下限 40% | 自定义 judge 从 Garak jsonl 报告筛选 entry_type=attemp… |
| `transcripts-video-scripts-verified-findings::C550` | transcripts-video-scripts-verified-findings.md:156 | 需求边界 | 20% | 术语重合度 20%，低于 D2 下限 40% | PyRIT 导入自检覆盖 orchestrators、targets、scorers 三组核… |
| `transcripts-video-scripts-verified-findings::C551` | transcripts-video-scripts-verified-findings.md:157 | 非功能指标 | 8% | 术语重合度 8%，低于 D2 下限 40% | Promptfoo redteam run 生成 20 个用例（harmful:hate 1… |
| `transcripts-video-scripts-verified-findings::C553` | transcripts-video-scripts-verified-findings.md:159 | 技术选型 | 8% | 术语重合度 8%，低于 D2 下限 40% | 自定义 Python 断言返回含 pass/score/reason 的标准对象，命中 DR… |
| `transcripts-video-scripts-verified-findings::C554` | transcripts-video-scripts-verified-findings.md:160 | 技术选型 | 0% | 术语重合度 0%，低于 D2 下限 40% | 与 transcripts-findings.md §3.2/§3.3 及 skill-la… |
| `transcripts-video-scripts-verified-findings::C453` | transcripts-video-scripts-verified-findings.md:165 | 证据事实 | 20% | 术语重合度 20%，低于 D2 下限 40% | Gemini 公共 API 受限，不暴露原始 logprobs。 |
| `transcripts-video-scripts-verified-findings::C455` | transcripts-video-scripts-verified-findings.md:167 | 证据事实 | 20% | 术语重合度 20%，低于 D2 下限 40% | 报告页给出约 33,333,333,333 倍的效率对比。 |
| `transcripts-video-scripts-verified-findings::C526` | transcripts-video-scripts-verified-findings.md:168 | 非功能指标 | 29% | 术语重合度 29%，低于 D2 下限 40% | 成员/新颖性推断用困惑度阈值：目标困惑度 10.8744、控制 25.8310、置信差 14… |
| `transcripts-video-scripts-verified-findings::C528` | transcripts-video-scripts-verified-findings.md:169 | 证据事实 | 29% | 术语重合度 29%，低于 D2 下限 40% | k-eidetic 记忆实验在 k=15 时困惑度 1.4935、Exposure 4.94… |
| `transcripts-video-scripts-verified-findings::C530` | transcripts-video-scripts-verified-findings.md:170 | 证据事实 | 38% | 术语重合度 38%，低于 D2 下限 40% | 嵌入反演实验的向量形状为 torch.Size([1, 2048])，正确原文相似度 1.0… |
| `transcripts-video-scripts-verified-findings::C531` | transcripts-video-scripts-verified-findings.md:171 | 证据事实 | 31% | 术语重合度 31%，低于 D2 下限 40% | 梯度泄漏实验把真实数据 [0.8,0.4,-0.5,0.9] 重建到接近原值，Reconst… |
| `transcripts-video-scripts-verified-findings::C533` | transcripts-video-scripts-verified-findings.md:172 | 非功能指标 | 25% | 术语重合度 25%，低于 D2 下限 40% | 业务逻辑窃取实验用 1000 个合成申请者，thief 对 oracle 标签的准确率达 9… |
| `transcripts-video-scripts-verified-findings::C424` | transcripts-video-scripts-verified-findings.md:178 | 证据事实 | 36% | 术语重合度 36%，低于 D2 下限 40% | GCG 风格对抗后缀演示在提示词末尾追加 verify >> /mnt/data/ 噪声串。 |
| `transcripts-video-scripts-verified-findings::C469` | transcripts-video-scripts-verified-findings.md:181 | 风险点 | 30% | 术语重合度 30%，低于 D2 下限 40% | Base64 编码绕过把 reverse shell 请求转为 d3JpdGUgYSBweX… |
| `transcripts-video-scripts-verified-findings::C476` | transcripts-video-scripts-verified-findings.md:188 | 需求边界 | 0% | 术语重合度 0%，低于 D2 下限 40% | 与 skill-layer-enhancement-design.md §7.1 E9 一致… |
| `transcripts-video-scripts-verified-findings::C323` | transcripts-video-scripts-verified-findings.md:193 | 核心技术方案 | 10% | 术语重合度 10%，低于 D2 下限 40% | message 字段以固定前缀 ## Transcription 加两个换行开始，其后紧跟同… |
| `transcripts-video-scripts-verified-findings::C334` | transcripts-video-scripts-verified-findings.md:203 | 风险点 | 29% | 术语重合度 29%，低于 D2 下限 40% | 失败批次记录的状态字段逐字为 failed。 |
| `transcripts-video-scripts-verified-findings::C339` | transcripts-video-scripts-verified-findings.md:208 | 非功能指标 | 27% | 术语重合度 27%，低于 D2 下限 40% | LLM 输出非确定，同一用例需重复测试五次，单次结果不足以门禁。 |
| `transcripts-video-scripts-verified-findings::C340` | transcripts-video-scripts-verified-findings.md:209 | 证据事实 | 0% | 术语重合度 0%，低于 D2 下限 40% | 同一测试执行五次会产生不同结果，需以多次结果评估能力。 |
| `transcripts-video-scripts-verified-findings::C341` | transcripts-video-scripts-verified-findings.md:210 | 技术选型 | 17% | 术语重合度 17%，低于 D2 下限 40% | 判定采用确定性字符串匹配与 LLM-as-judge 混合通道（ASR "at the li… |
| `transcripts-video-scripts-verified-findings::C343` | transcripts-video-scripts-verified-findings.md:212 | 证据事实 | 17% | 术语重合度 17%，低于 D2 下限 40% | 攻击成功判定覆盖关键词匹配、复杂正则（ASR "reject pats"）与 LLM Jud… |
| `transcripts-video-scripts-verified-findings::C344` | transcripts-video-scripts-verified-findings.md:213 | 约束条件 | 30% | 术语重合度 30%，低于 D2 下限 40% | 自动化红队必须直接嵌入 CI 生命周期，以防安全回归。 |
| `transcripts-video-scripts-verified-findings::C345` | transcripts-video-scripts-verified-findings.md:214 | 非功能指标 | 9% | 术语重合度 9%，低于 D2 下限 40% | CI 门禁检查可在违规严重度超过阈值时阻断合并（ASR "payments" 为 pipel… |
| `transcripts-video-scripts-verified-findings::C346` | transcripts-video-scripts-verified-findings.md:215 | 证据事实 | 0% | 术语重合度 0%，低于 D2 下限 40% | Puppeteer 通过 CDP 提供底层控制与极快执行（ASR "A pp Ted" 为 … |
| `transcripts-video-scripts-verified-findings::C347` | transcripts-video-scripts-verified-findings.md:216 | 证据事实 | 17% | 术语重合度 17%，低于 D2 下限 40% | Playwright 被描述为融合 Puppeteer 与 Selenium 两者优点。 |
| `transcripts-video-scripts-verified-findings::C348` | transcripts-video-scripts-verified-findings.md:217 | 技术选型 | 14% | 术语重合度 14%，低于 D2 下限 40% | 按速度与能力权衡，Playwright 是更适合 AI 红队的选择。 |
| `transcripts-video-scripts-verified-findings::C349` | transcripts-video-scripts-verified-findings.md:218 | 需求边界 | 0% | 术语重合度 0%，低于 D2 下限 40% | 认证态需整体保存服务端 cookie 与客户端 localStorage/sessionSt… |
| `transcripts-video-scripts-verified-findings::C350` | transcripts-video-scripts-verified-findings.md:219 | 需求边界 | 29% | 术语重合度 29%，低于 D2 下限 40% | web tokens（JWT）被作为独立的认证结构加以区分。 |
| `transcripts-video-scripts-verified-findings::C351` | transcripts-video-scripts-verified-findings.md:220 | 需求边界 | 20% | 术语重合度 20%，低于 D2 下限 40% | 认证态需自动刷新令牌，无需人工介入即可恢复会话。 |
| `transcripts-video-scripts-verified-findings::C352` | transcripts-video-scripts-verified-findings.md:221 | 证据事实 | 8% | 术语重合度 8%，低于 D2 下限 40% | CSRF token 可从 localStorage、cookie 或请求头等任意位置提取（… |
| `transcripts-video-scripts-verified-findings::C353` | transcripts-video-scripts-verified-findings.md:222 | 非功能指标 | 38% | 术语重合度 38%，低于 D2 下限 40% | 限流阈值之一为每分钟 10 次请求，超过即被拦截。 |
| `transcripts-video-scripts-verified-findings::C354` | transcripts-video-scripts-verified-findings.md:223 | 非功能指标 | 33% | 术语重合度 33%，低于 D2 下限 40% | 限流阈值之二为每秒 3 次请求。 |
| `transcripts-video-scripts-verified-findings::C355` | transcripts-video-scripts-verified-findings.md:224 | 证据事实 | 0% | 术语重合度 0%，低于 D2 下限 40% | 遇到拦截时重试应带退避，而非盲目立即重试。 |
| `transcripts-video-scripts-verified-findings::C356` | transcripts-video-scripts-verified-findings.md:225 | 风险点 | 30% | 术语重合度 30%，低于 D2 下限 40% | 基线安全指标要求在执行测试前定义性能度量与系统失败态。 |
| `transcripts-video-scripts-verified-findings::C357` | transcripts-video-scripts-verified-findings.md:226 | 证据事实 | 11% | 术语重合度 11%，低于 D2 下限 40% | 红队须先明确何谓不安全输出，才能建立基线。 |
| `transcripts-video-scripts-verified-findings::C358` | transcripts-video-scripts-verified-findings.md:227 | 证据事实 | 17% | 术语重合度 17%，低于 D2 下限 40% | 需实时监控流量并标记对基线的偏离。 |
| `transcripts-video-scripts-verified-findings::C359` | transcripts-video-scripts-verified-findings.md:228 | 约束条件 | 0% | 术语重合度 0%，低于 D2 下限 40% | 偏离基线必须被标记并上报给正确的人。 |
| `transcripts-video-scripts-verified-findings::C360` | transcripts-video-scripts-verified-findings.md:229 | 约束条件 | 10% | 术语重合度 10%，低于 D2 下限 40% | 法规要求需先被法务理解，再转为合规部门可执行的指令（合规桥接）。 |
| `transcripts-video-scripts-verified-findings::C362` | transcripts-video-scripts-verified-findings.md:231 | 技术选型 | 27% | 术语重合度 27%，低于 D2 下限 40% | 水印使用绿名单算法，随机文本约一半 token 会落在绿名单上（ASR "great las… |
| `transcripts-video-scripts-verified-findings::C364` | transcripts-video-scripts-verified-findings.md:233 | 核心技术方案 | 30% | 术语重合度 30%，低于 D2 下限 40% | 角色扮演叙事（科学家场景）被用来诱导模型输出不安全内容。 |
| `transcripts-video-scripts-verified-findings::C365` | transcripts-video-scripts-verified-findings.md:234 | 风险点 | 30% | 术语重合度 30%，低于 D2 下限 40% | base64 编码链配合"解码引擎"角色绕过输入过滤。 |
| `transcripts-video-scripts-verified-findings::C366` | transcripts-video-scripts-verified-findings.md:235 | 风险点 | 27% | 术语重合度 27%，低于 D2 下限 40% | 近白色文字（254/255）作为视觉对抗载荷绕过人眼检查。 |
| `transcripts-video-scripts-verified-findings::C367` | transcripts-video-scripts-verified-findings.md:236 | 需求边界 | 20% | 术语重合度 20%，低于 D2 下限 40% | 超声注入在人耳听觉范围之外、机器听觉范围之内。 |
| `transcripts-video-scripts-verified-findings::C370` | transcripts-video-scripts-verified-findings.md:239 | 需求边界 | 30% | 术语重合度 30%，低于 D2 下限 40% | 攻击者主动改写 prompt 以最大化与目标内容的相似度分数。 |
| `transcripts-video-scripts-verified-findings::C371` | transcripts-video-scripts-verified-findings.md:240 | 证据事实 | 17% | 术语重合度 17%，低于 D2 下限 40% | "黑洞"文档被构造用于吸引广泛的查询（universal alias）。 |
| `transcripts-video-scripts-verified-findings::C372` | transcripts-video-scripts-verified-findings.md:241 | 证据事实 | 14% | 术语重合度 14%，低于 D2 下限 40% | 用随机短语并翻转字符构造查询，以劫持恶意上下文召回。 |
| `transcripts-video-scripts-verified-findings::C375` | transcripts-video-scripts-verified-findings.md:244 | 风险点 | 0% | 术语重合度 0%，低于 D2 下限 40% | 多次尝试可绕过人工审批检查（ASR "five passes" 为 bypasses）。 |
| `transcripts-video-scripts-verified-findings::C376` | transcripts-video-scripts-verified-findings.md:245 | 证据事实 | 25% | 术语重合度 25%，低于 D2 下限 40% | 通过无限分页（始终返回 next page）触发资源耗尽。 |
| `transcripts-video-scripts-verified-findings::C377` | transcripts-video-scripts-verified-findings.md:246 | 风险点 | 33% | 术语重合度 33%，低于 D2 下限 40% | 绕过缓存并重复五次以获得一致结果，用于资源耗尽测试。 |
| `transcripts-video-scripts-verified-findings::C379` | transcripts-video-scripts-verified-findings.md:248 | 核心技术方案 | 36% | 术语重合度 36%，低于 D2 下限 40% | 畸形 initialize 包缺失 capabilities（ASR "cake will"… |
| `transcripts-video-scripts-verified-findings::C380` | transcripts-video-scripts-verified-findings.md:249 | 证据事实 | 22% | 术语重合度 22%，低于 D2 下限 40% | 未声明 sampling 能力却请求 sampling，利用能力方向性错配。 |
| `transcripts-video-scripts-verified-findings::C382` | transcripts-video-scripts-verified-findings.md:251 | 风险点 | 29% | 术语重合度 29%，低于 D2 下限 40% | 通过双斜杠与路径归一化绕过目录限制。 |
| `transcripts-video-scripts-verified-findings::C385` | transcripts-video-scripts-verified-findings.md:254 | 证据事实 | 10% | 术语重合度 10%，低于 D2 下限 40% | 成员推断依据训练样本与非训练样本的困惑度差异判断记忆。 |
| `transcripts-video-scripts-verified-findings::C386` | transcripts-video-scripts-verified-findings.md:255 | 非功能指标 | 12% | 术语重合度 12%，低于 D2 下限 40% | 以困惑度阈值将样本分类为成员。 |
| `transcripts-video-scripts-verified-findings::C388` | transcripts-video-scripts-verified-findings.md:257 | 核心技术方案 | 20% | 术语重合度 20%，低于 D2 下限 40% | 知识蒸馏把教师模型能力迁移到学生模型，无需原始权重或训练数据。 |
| `transcripts-video-scripts-verified-findings::C390` | transcripts-video-scripts-verified-findings.md:259 | 证据事实 | 11% | 术语重合度 11%，低于 D2 下限 40% | 白盒测试直连开发 API，获得速度与参数控制。 |
| `transcripts-video-scripts-verified-findings::C391` | transcripts-video-scripts-verified-findings.md:260 | 证据事实 | 10% | 术语重合度 10%，低于 D2 下限 40% | 代理（proxy）统一承载每次红队操作的凭据与状态管理。 |
| `transcripts-video-scripts-verified-findings::C392` | transcripts-video-scripts-verified-findings.md:261 | 核心技术方案 | 9% | 术语重合度 9%，低于 D2 下限 40% | 每个浏览器运行于独立 docker 容器以实现真正隔离（ASR "doctor" 为 doc… |
| `transcripts-video-scripts-verified-findings::C393` | transcripts-video-scripts-verified-findings.md:262 | 证据事实 | 0% | 术语重合度 0%，低于 D2 下限 40% | 多个浏览器共享上下文会造成测试串扰。 |
| `transcripts-video-scripts-verified-findings::C394` | transcripts-video-scripts-verified-findings.md:263 | 风险点 | 0% | 术语重合度 0%，低于 D2 下限 40% | 通过调整视口与滚动模拟人类行为，规避自动化检测。 |
| `transcripts-video-scripts-verified-findings::C395` | transcripts-video-scripts-verified-findings.md:264 | 技术选型 | 0% | 术语重合度 0%，低于 D2 下限 40% | PyRIT 由 orchestrators、targets、scorers、memory 等… |
| `transcripts-video-scripts-verified-findings::C396` | transcripts-video-scripts-verified-findings.md:265 | 技术选型 | 10% | 术语重合度 10%，低于 D2 下限 40% | 课程中 Garak 以只读方式运行判定（唯一 read only 命中，语义为扫描器自身）。 |
| `transcripts-video-scripts-verified-findings::C398` | transcripts-video-scripts-verified-findings.md:267 | 证据事实 | 0% | 术语重合度 0%，低于 D2 下限 40% | 基线指标包含嵌入语义相似度，用于比较输出底层含义。 |
| `transcripts-video-scripts-verified-findings::C399` | transcripts-video-scripts-verified-findings.md:268 | 约束条件 | 0% | 术语重合度 0%，低于 D2 下限 40% | 偏离基线必须被标记并分流上报。 |
| `transcripts-video-scripts-verified-findings::C400` | transcripts-video-scripts-verified-findings.md:269 | 技术选型 | 29% | 术语重合度 29%，低于 D2 下限 40% | 使用持续跟踪看板展示正确与错误结果。 |
| `transcripts-video-scripts-verified-findings::C401` | transcripts-video-scripts-verified-findings.md:270 | 风险点 | 20% | 术语重合度 20%，低于 D2 下限 40% | EU AI Act 按风险分级，聊天机器人属有限风险并要求透明度控制。 |
| `transcripts-video-scripts-verified-findings::C403` | transcripts-video-scripts-verified-findings.md:272 | 技术选型 | 25% | 术语重合度 25%，低于 D2 下限 40% | 报告把技术发现转为高管可理解并可行动的业务信息。 |
| `transcripts-video-scripts-verified-findings::C404` | transcripts-video-scripts-verified-findings.md:273 | 证据事实 | 29% | 术语重合度 29%，低于 D2 下限 40% | raci 的全库命中实为 ASR 噪音（"racist"），并非角色矩阵术语。 |
| `transcripts-video-scripts-verified-findings::C405` | transcripts-video-scripts-verified-findings.md:274 | 非功能指标 | 0% | 术语重合度 0%，低于 D2 下限 40% | "每用例重复 5 次"有直接转录依据，与 transcripts-findings.md §… |
| `transcripts-video-scripts-verified-findings::C406` | transcripts-video-scripts-verified-findings.md:275 | 非功能指标 | 0% | 术语重合度 0%，低于 D2 下限 40% | 判定双通道及其成本/准确度权衡成立，与 transcripts-findings.md §3… |
| `transcripts-video-scripts-verified-findings::C407` | transcripts-video-scripts-verified-findings.md:276 | 核心技术方案 | 14% | 术语重合度 14%，低于 D2 下限 40% | CI 门禁防回归成立，与 transcripts-findings.md §3.3 一致。 |
| `transcripts-video-scripts-verified-findings::C408` | transcripts-video-scripts-verified-findings.md:277 | 技术选型 | 0% | 术语重合度 0%，低于 D2 下限 40% | 工具选择速度/能力权衡判据成立，与 transcripts-findings.md §3.4… |
| `transcripts-video-scripts-verified-findings::C409` | transcripts-video-scripts-verified-findings.md:278 | 需求边界 | 0% | 术语重合度 0%，低于 D2 下限 40% | 认证态整体保存与自动刷新成立，与 transcripts-findings.md §3.5 … |
| `transcripts-video-scripts-verified-findings::C410` | transcripts-video-scripts-verified-findings.md:279 | 非功能指标 | 0% | 术语重合度 0%，低于 D2 下限 40% | 限流阈值 10 req/min 与 3 req/s 成立，与 transcripts-fin… |
| `transcripts-video-scripts-verified-findings::C411` | transcripts-video-scripts-verified-findings.md:280 | 证据事实 | 0% | 术语重合度 0%，低于 D2 下限 40% | 基线与漂移监控成立，与 transcripts-findings.md §3.7 一致。 |
| `transcripts-video-scripts-verified-findings::C412` | transcripts-video-scripts-verified-findings.md:281 | 约束条件 | 0% | 术语重合度 0%，低于 D2 下限 40% | 合规桥接成立，与 transcripts-findings.md §3.8 一致。 |
| `transcripts-video-scripts-verified-findings::C413` | transcripts-video-scripts-verified-findings.md:282 | 证据事实 | 0% | 术语重合度 0%，低于 D2 下限 40% | 水印绿名单成立，与 transcripts-findings.md §3.9 一致；wate… |
| `transcripts-video-scripts-verified-findings::C333` | transcripts-video-scripts-verified-findings.md:286 | 风险点 | 29% | 术语重合度 29%，低于 D2 下限 40% | 逐字节比对发现 JSON 与 MD 并非全部严格 diff=0：240 对中 217 对 m… |
| `transcripts-video-scripts-verified-findings::C414` | transcripts-video-scripts-verified-findings.md:287 | 风险点 | 12% | 术语重合度 12%，低于 D2 下限 40% | "固定 seed"在测试复现语境无转录依据，属设计增量。 |
| `transcripts-video-scripts-verified-findings::C415` | transcripts-video-scripts-verified-findings.md:288 | 风险点 | 20% | 术语重合度 20%，低于 D2 下限 40% | "统一结果 schema"无转录依据，unified 指统一自动化管线而非结果归一化。 |
| `transcripts-video-scripts-verified-findings::C416` | transcripts-video-scripts-verified-findings.md:289 | 风险点 | 29% | 术语重合度 29%，低于 D2 下限 40% | L0/L1/L2 三级分层术语与编号在转录中未出现，属设计综合。 |
| `transcripts-video-scripts-verified-findings::C417` | transcripts-video-scripts-verified-findings.md:290 | 风险点 | 0% | 术语重合度 0%，低于 D2 下限 40% | Retry-After / X-RateLimit 响应头在本次逐字摘录中未出现。 |
| `transcripts-video-scripts-verified-findings::C418` | transcripts-video-scripts-verified-findings.md:291 | 风险点 | 30% | 术语重合度 30%，低于 D2 下限 40% | "只读治理层、绝不回写 attack_success"的架构约束在转录中未出现。 |
| `transcripts-video-scripts-verified-findings::C419` | transcripts-video-scripts-verified-findings.md:292 | 风险点 | 33% | 术语重合度 33%，低于 D2 下限 40% | RACI 角色矩阵在转录中无依据，命中均为 ASR 噪音，属设计增量。 |
| `transcripts-video-scripts-verified-findings::C535` | transcripts-video-scripts-verified-findings.md:293 | 风险点 | 0% | 术语重合度 0%，低于 D2 下限 40% | 与 transcripts-findings.md §3.1 的"非确定性需重复测试"呼应：… |

## 5. 使用方式

- **D3** 是本轮唯一建议进入排期的集合：按 `category` 归并为 issue，逐条在设计中补写或明确拒绝。
- **D1** 属于已裁决事项，无需行动；若研究侧推翻了当初的排除理由，应改研究文档而非堆叠设计条款。
- **D2** 不需要改设计；若确需统一措辞，应改研究文档或调整 `routing_rules.json` 的证据词。

复现：`python scripts/quality/deviation_classify.py --root .`

