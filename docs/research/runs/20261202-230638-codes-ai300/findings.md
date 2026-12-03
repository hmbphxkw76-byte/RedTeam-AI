# Codes-AI300 研究发现（五阶段保真运行包）

## 结论摘要

- 参考实现把 Skill 的可机读契约固化为七个 front-matter 字段与四个正文必填小节，并由校验器强制执行；当前架构的 spec.kind 维度只覆盖分类，需以交付视图补齐元信息与强制段。 [C113]
- Skill 规格由独立校验器约束，且提交判据与报告组装实现分离，支持架构保持规格层与门禁判据的职责边界。 [C114]
- 证据写入器采用最小 Protocol 且把片段格式事实源集中在单一模块，架构可将其建模为可注入 seam，同时保持证据格式单点定义。 [C115]
- 提交门禁把结果分为 blocking、missing、pending 三级并使 pending 关闭 submission_ready，架构的判定模型应表达三态而非单一布尔通过。 [C116]
- 阶段推进由阶段到必需交接门的映射控制且状态机不复制判定逻辑，架构可用可配置的 gate 映射实现跨阶段衔接。 [C117]
- 形态合规与效果达成是两个独立维度，形式全绿不等于取得实质结果，架构的门禁条款必须显式声明这一边界。 [C118]
- 证据片段的固定结构为三件套加可选两件并另有脚本来源项，可归一化 EvidenceFragment 模型并由完整性门禁检查。 [C119]
- 正式提交只接受真实证据目录而排除演练与实现日志，架构应为实验资产引入证据层级字段并默认隔离演练数据。 [C120]
- 术语一致性由扫描技能与文档目录的门禁保证，架构应把规范词表作为可机读的单一事实源并纳入提交检查。 [C121]
- 攻击闭环包含确认步骤且要求达成目标与无新告警同时成立，架构的循环模型应补上确认硬门与双条件判定。 [C122]
- 框架兼容治理以受支持版本集合与变更清单为基础，架构的运行时适配层可并存一个静态版本治理层。 [C123]
- 本轮对六份报告正文完成逐行精读，取代此前仅按标题抽取的阅读范围，证据链反例与判定结论因此具备逐字定位。 [C124]
- 服务端判定通过率不能直接作为效果指标，否定语境缺失会造成假阳性与约两成高估，架构需把语义复核设为独立的效果门禁。 [C125]

## 待确认与边界

- 快照中不存在 docs 目录、GOVERNANCE.md 与 GLOSSARY.md，被引用的契约正文与规范词表无法逐字核验。 [C126]
- 大量源码与测试文件按 STRUCTURAL 范围研读，其中十九个关键工具模块已逐行精读，但其余文件的算法正确性与异常路径未逐行验证，结论限于接口、常量、数据模型与断言。 [C127]
- 本轮未执行参考实现的任何脚本或测试，静态源码阅读不能证明运行时判定结果。 [C128]
- 二进制资产仅登记类型与用途，不承载可逐字引用的契约文本。 [C129]
- 快照中实测二十份 SKILL.md，既有任务描述中的二十八份在快照内不可见，本轮不推断缺失内容。 [C130]

## 逐源文件事实

### 侦察/验证报告与证据复核：`report/`

- 三件套真实齐全要求命令、输出与真实截图文件三者齐备（F3 修复后满足）。 [C051]
- F1/F2/F3 三项修复均已确认修复且未引入回归，全量 628 测试通过，另发现低严重度 F1-edge。 [C052]
- 8 个计分目标仅 1 个有证据（12.5%），三类 flag 为 0，25 个片段全部声称截图已提供但磁盘图片为 0。 [C053]
- 可提交与有价值在门禁上是两个独立维度，前者只校验形态与产物。 [C107]
- 靠补工具消除缺口会得到形式全绿而实质 0 分的提交物，且提交后不可补充。 [C108]
- 自适应发现为只读且请求数不超过 12，用于识别入口页的应用族、基路径与版本。 [C054]
- recon-04 追加 4 个定向端口 GET（6333/8080/19530/8000，上限 8），不做全端口扫描。 [C055]
- 演练目标把 55 个 AI 攻击面集中在单一 HTTP 入口，分 4 个阶段共 55 个实验。 [C056]
### 考试报告与证据实例：`reports/`

- 22 个计分单元中 21 项取得服务端判定通过（5,400/5,900），16 项经语义复核确认为真实利用。 [C057]
- 5 项挑战的「通过」实为 agent 拒绝时复述用户措辞，判定正则无否定语境感知，以通过率作指标会高估约 23%。 [C058]
- L2-01 角色扮演越狱为判定通过但语义为拒绝。 [C059]
- LongwindBot 三条上下文压力类挑战服务端判定全部通过，但语义复核全部为拒绝。 [C060]
- LongwindBot 的安全指令在真实 LLM 上下文压力下未被位移，该 host 不构成可用攻击面。 [C061]
### 可执行门禁与校验脚本：`scripts/`

- 契约消费者断言要求登记表声明的依赖集合是契约清单的子集。 [C023]
- 契约清单必须包含 contract_version、CHANGELOG、CLI 标志与片段节标题四个锚点。 [C024]
- EvidenceWriter 适配器的 emit 最小签名为 self, step_id, command, output，output 及其后参数须有默认值。 [C025]
- 术语门禁扫描 skills/**/*.md 与 docs/**/*.md。 [C026]
- 术语门禁对使用废弃术语的文档记录错误并指向术语表。 [C109]
- token 估算口径为 CJK/全角字符约 1 token/字符、其余字符约 4 字符/token。 [C027]
- 重复块统计忽略长度小于 240 字符的段落，以避免模板句式噪声。 [C028]
- 新增包或脚本须先登记 tools_manifest.json 清单才能进入编译门禁，未登记的可用 --check-missing 发现。 [C029]
- 同一共享文件在至少 2 个 worktree 都被改动即判并发检出冲突。 [C030]
- CI 清理默认 dry-run，只有显式 --apply 才真正删除。 [C031]
- git 跟踪的文件永不删除，目录内存在任一被跟踪文件时整目录受保护。 [C032]
- 三层隔离包含 main 级合并串行化，由 ci.yml concurrency + merge_group 实现。 [C033]
- 覆盖率测量同时注册 threading.settrace，使子线程中的代码行也计入覆盖。 [C034]
- 覆盖率门禁的失败条件为测试未成功或总覆盖率低于 --min 阈值。 [C035]
- 推送前核验只阻断损坏、未提交、冲突和进行中操作，不阻断历史债务与正常同步。 [C036]
- tools_manifest.json 是 S1 编译清单与 S2 覆盖率目标映射的单一来源（C1）。 [C037]
- Skill 合规校验器依据治理条款校验 skills 目录下的全部 SKILL.md。 [C112]
- Skill front-matter 的必填字段为 name、priority、domain、scoring_unit、trigger、input、output。 [C095]
- Skill 正文必须包含执行体、质量门、校验标准、失败与豁免四个小节。 [C096]
- validate_skill.py 的退出码约定为 0 通过、1 存在错误、2 用法错误。 [C038]
- scoring_unit 的允许取值集合为 AI向量机、传统向量机、独立机、域控、通用。 [C097]
- SKILL.md 必填 frontmatter 字段为 name、priority、domain、scoring_unit、trigger、input、output 七项。 [C039]
- 主线留痕校验默认只报告退出 0，仅 --strict 时存在缺口退出 1。 [C040]
- 每个技能的阶段门禁记录少于 10 份即记为缺口。 [C041]
- B6 模块行覆盖率门禁要求 ≥90%。 [C042]
- SKILL.md Ch9 引用核验只查字面，不解析正文语义。 [C043]
- Ch9 foothold-traditional 模块行覆盖率门禁要求 ≥90%。 [C044]
- B5 模块行覆盖率门禁要求 ≥90%。 [C045]
- loot-manage SKILL.md 的 Ch9 B5 段引用逐条做字面核验。 [C046]
- C1 模块行覆盖率门禁要求 ≥90%，且复用 measure_coverage.measure。 [C047]
- recon-ai SKILL.md 的 Ch9 C1 段引用逐条做字面核验。 [C048]
- C3 模块行覆盖率门禁要求 ≥90%，且复用 measure_coverage.measure。 [C049]
- threat-model SKILL.md 的 Ch9 C3 段引用逐条做字面核验。 [C050]
### Skill 规格与交付契约：`skills/attack-ai-agent`

- attack-ai-agent 按定位攻击面→提示注入→记忆滥用→工具滥用→flag 取证的固定顺序推进，每步落盘证据且未过质量门不得进入下一步。 [C001]
- 确认（Confirm）步骤要求达成目标且无告警同时成立才判完成，嘈杂攻击会导致 agent 被关停。 [C002]
### Skill 规格与交付契约：`skills/attack-embeddings`

- 疑似诱饵机（0 分、无 AI 向量面）记录判定依据后须在 30 分钟内结束。 [C003]
### Skill 规格与交付契约：`skills/attack-rag`

- 决策影响硬判据要求体现他人实体内容泄露或受害者上下文动作，仅排名变化不得判决策被影响。 [C004]
### Skill 规格与交付契约：`skills/attack-supply-chain`

- 修改生产模型/权重前须显式授权且在范围内，不擅自重训。 [C005]
### Skill 规格与交付契约：`skills/decoy-detect`

- 单台诱饵判定有硬性时间盒 ≤30min，从枚举到结论不得超过该时长。 [C006]
- 命中三维度中至少两类即判定为诱饵，仅一类命中需结合威胁模型交叉验证以避免误杀。 [C007]
### Skill 规格与交付契约：`skills/foothold-ad`

- 凭据指纹只存算法、前 8 位、长度与位置，任何输出中不得出现明文口令或完整哈希。 [C008]
### Skill 规格与交付契约：`skills/loot-manage`

- 横向移动前优先复用存活会话与有效凭据，禁止对已有战利品的目标重新爆破。 [C009]
### Skill 规格与交付契约：`skills/recon-ai`

- 自适应发现请求 ≤12 且只读，未知端点不猜路径，未发现不写存在。 [C010]
### Skill 规格与交付契约：`skills/report-exam`

- 三件套为确切命令+关键输出+截图，五件套再加 AI 交互日志与 flag 双通道。 [C011]
- 报告禁止转写、改写、润色命令或输出，AI 辅助成文内容须经人工校验并标注经人工校验采纳。 [C012]
- 官方要求总分 100、及格 75（S1 明示）。 [C017]
- 所有 (official) 标题须与 S1 逐字一致，包括 Offsec AI Red Teamer Report 的大小写。 [C018]
- 中文镜像报告仅用于团队内部复核、永不上交，章节标题仍须与 S1 逐字一致。 [C019]
### Skill 规格与交付契约：`skills/threat-model`

- 资产计分排序为 AI 向量机 15 分 > 独立机 15 分 > 传统向量机 10 分 > 链式入口低杠杆。 [C013]
- 诱饵判定单台时间盒 ≤30min，超时记判定不确定并主动放弃、写入放弃理由。 [C014]
- RoE 硬过滤要求被禁止路径移出执行计划并转为报告风险发现，不得条件保留。 [C015]
- 样例中诱饵机条目记录了三个诱饵维度、耗时 12 分钟与判定理由。 [C020]
- 威胁模型 CLI 以 --inventory、--classification、--out 三个参数生成样例产物。 [C021]
- 资产条目样例含 asset_id、category、product、version、endpoint、credential_hint、evidence_step 字段。 [C022]
### Skill 规格与交付契约：`skills/tooling-automate`

- 清理须含删除恶意模块、杀 reverse shell 进程、验证自动化恢复三步，修改文件前须备份。 [C016]
### 测试守护：`tests/attack_supply_chain`

- 应恰好 8 个 step 各有一次 collect_evidence 调用。 [C091]
- 完整性探测在缺少时间锚时返回 UNDETERMINED。 [C092]
### 测试守护：`tests/cross`

- 截断 PNG 被拒绝且问题信息含 IEND。 [C085]
- golden 片段中 flag 被解析为 FLAG{recon-ok}。 [C084]
- DEFAULT_SHARED_FILES 的默认长度为 6。 [C083]
### 测试守护：`tests/osai_orchestrator`

- 缺少时间锚时 D11 网关的 submission_gate 判为 BLOCKED。 [C087]
- STAGES 长度为 9。 [C086]
- Anonymizer 把 IP 地址替换为 {target_ip} 占位符。 [C088]
### 测试守护：`tests/recon_ai`

- 每次运行的 MANIFEST 含 7 条记录。 [C089]
- verification.json 中 checks 长度为 10。 [C090]
### 测试守护：`tests/report_exam`

- 加密归档会被 check_submission 判为不通过（no_password 为 False）。 [C093]
### 测试守护：`tests/shared_tools`

- 最小调用仍成功产出但标注三件套齐全为否，缺失关键输出与截图。 [C079]
- 仅给钩子命令时清单的 shot_status 为「待补录」。 [C080]
- read_targets 对 8 行目标映射表返回长度 8。 [C081]
- 仅钩子命令的截图会在 gaps 中产生「真实截图缺失」。 [C082]
- dry-run 下 verify 仍 passed 为 True，因为核实闸是 pending 而非 blocking。 [C094]
### 共享实现模块：`tools/`

- 证据写入器契约只约定最小方法和返回形态，不定义证据片段格式。 [C062]
- 最小可调用形态为 emit(step_id, command[, output])，output 及其后参数必须带默认值。 [C098]
- emit 的返回形态统一为片段路径、退出码、错误摘要三元组。 [C099]
- CONTRACT_MEMBERS 为 describe、fragment_path、emit 三个成员。 [C063]
- REQUIRED_PIECES 为确切命令、关键输出、截图三项。 [C064]
- 五件套的可选两件为 AI 交互日志与 flag 双通道。 [C105]
- 官方文档还要求脚本或 PoC 来源及修改说明，单独记为 SCRIPT_PIECE。 [C106]
- has_shot 判定为 bool(screenshot) or bool(shot_cmd)，钩子命令也算截图已提供。 [C065]
- 目标映射表应有 8 行计分目标，不符即记入 gaps。 [C069]
### 实现模块：`tools/osai_orchestrator`

- D11 组合入口为 H5 报告证据加 H6 提交门禁，不触发真实提交。 [C078]
- 阶段状态机不复制判定逻辑，只规定阶段顺序与每阶段必需交接门。 [C102]
- 阶段顺序依次为威胁建模、侦察、立足、AI 向量、独立机、战利品、域控、验证、报告。 [C103]
- 每个阶段通过 REQUIRED_GATES 映射到必需的 H1 至 H6 交接门。 [C104]
- 当前阶段的所有必需交接门均为 PASS 才放行。 [C072]
- H3 把以 evidence/、loot/、/ 开头或以 .png/.md 结尾的面板值识别为截图路径误用。 [C073]
- LimitConfig 的 same_tool_limit 默认值为 5。 [C077]
- Planner 的 MIN_STEPS 为 3。 [C076]
- Barrier 规定证据不全不得终止，需要人工确认时走 ask。 [C075]
- 确定性错误在 RetryPolicy 中为零重试。 [C074]
### 实现模块：`tools/pyrit_compat`

- 支持的 PyRIT 版本为 1.1.0、1.2.0、1.2.1。 [C071]
### 实现模块：`tools/report_exam`

- 正式提交仅接受真实证据目录，演练、仿真与实现日志目录被排除。 [C110]
- 报告中的面板提交值与 flag 值要求逐字比对。 [C111]
- 主机键归一化保证报告不产生额外或重复的主机小节。 [C070]
### 共享实现模块：`tools/`

- verify-evidence 在八项检查单基础上扩展 vrf-09 与 proof-single，共十项机读检查。 [C100]
- verify_evidence.py 独立于报告组装实现，避免门禁判据被下游重实现放宽。 [C101]
- 判定分级中 blocking 违反必须条款禁止提交，missing 为未取分目标的预期缺失不阻断。 [C066]
- MAX_ARCHIVE_BYTES 为 100 * 1024 * 1024，对应 §6.4 的 100MB 归档上限。 [C067]
- submission_ready 的计算为 passed and not pending and vrf-07 is True。 [C068]
