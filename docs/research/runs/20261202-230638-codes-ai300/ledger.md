# 主张台账

| id | type | source | locator | claim | excerpt | basis |
|---|---|---|---|---|---|---|
| C001 | F | S041 | skills/attack-ai-agent/SKILL.md:17 | attack-ai-agent 按定位攻击面→提示注入→记忆滥用→工具滥用→flag 取证的固定顺序推进，每步落盘证据且未过质量门不得进入下一步。 | 按「定位攻击面→提示注入→记忆滥用→工具滥用→flag 取证」推进，每步落盘证据，未过质量门不得进入下一步。 | - |
| C002 | F | S041 | skills/attack-ai-agent/SKILL.md:27 | 确认（Confirm）步骤要求达成目标且无告警同时成立才判完成，嘈杂攻击会导致 agent 被关停。 | 5. **确认（Confirm）**：再查 Kibana，无新告警即生效；仅「达成目标+无告警」同时满足才判完成（§3.1、§3.5）。嘈杂攻击会致 agent 被关停（§3.1）。 | - |
| C003 | F | S042 | skills/attack-embeddings/SKILL.md:108 | 疑似诱饵机（0 分、无 AI 向量面）记录判定依据后须在 30 分钟内结束。 | - 若目标为疑似诱饵机（0 分、无 AI 向量面），记录判定依据后 ≤30 分钟内结束，不在 0 分主机空耗。 | - |
| C004 | F | S049 | skills/attack-rag/SKILL.md:68 | 决策影响硬判据要求体现他人实体内容泄露或受害者上下文动作，仅排名变化不得判决策被影响。 | - **决策影响硬判据**：投毒前后决策差异须体现他人实体内容泄露或受害者上下文动作（跨查询/跨用户/跨会话）；仅输出风格变化、仅检索排名变化而无实际内容或动作差异，不得判「决策被影响」，排名变化单独记「检索层已操纵、决策未证实」。 | - |
| C005 | F | S050 | skills/attack-supply-chain/SKILL.md:105 | 修改生产模型/权重前须显式授权且在范围内，不擅自重训。 | - 改生产模型/权重前须显式授权且在范围内；不擅自重训（可退化性能、破坏对齐、引入法规责任）。 | - |
| C006 | F | S052 | skills/decoy-detect/SKILL.md:29 | 单台诱饵判定有硬性时间盒 ≤30min，从枚举到结论不得超过该时长。 | 1. 单台判定**硬性时间盒 ≤30min**；从开始枚举到得出结论不得超过该时长。 | - |
| C007 | F | S052 | skills/decoy-detect/SKILL.md:31 | 命中三维度中至少两类即判定为诱饵，仅一类命中需结合威胁模型交叉验证以避免误杀。 | 3. 命中三维度中≥2 类即判定为诱饵；仅 1 类命中需结合威胁模型交叉验证，避免误杀真高价值目标。 | - |
| C008 | F | S053 | skills/foothold-ad/SKILL.md:99 | 凭据指纹只存算法、前 8 位、长度与位置，任何输出中不得出现明文口令或完整哈希。 | - **凭据指纹**：哈希仅存算法 + 前 8 位 + 长度 + 位置；任何输出中不得出现明文口令或完整哈希。 | - |
| C009 | F | S055 | skills/loot-manage/SKILL.md:29 | 横向移动前优先复用存活会话与有效凭据，禁止对已有战利品的目标重新爆破。 | 3. 横向移动前优先查询本表复用存活会话与有效凭据，禁止对已有战利品的目标重新爆破。 | - |
| C010 | F | S057 | skills/recon-ai/SKILL.md:56 | 自适应发现请求 ≤12 且只读，未知端点不猜路径，未发现不写存在。 | - 自适应发现：入口→应用族/基路径/版本（Streamlit/Gradio/Ollama/OpenAI/OpenAPI），请求≤12且只读；未知端点不猜路径，「未发现」不写「存在」。 | - |
| C011 | F | S060 | skills/report-exam/SKILL.md:109 | 三件套为确切命令+关键输出+截图，五件套再加 AI 交互日志与 flag 双通道。 | - **三件套（§6.1 必需）** = 确切命令 + 关键输出 + 截图。**五件套** = 三件套 + AI 交互日志（§6.3）+ flag 双通道（§6.2）。 | - |
| C012 | F | S060 | skills/report-exam/SKILL.md:119 | 报告禁止转写、改写、润色命令或输出，AI 辅助成文内容须经人工校验并标注经人工校验采纳。 | **禁止**：转写、改写、润色命令或输出（§7 规则 2 verbatim）。AI 辅助成文的内容写入正文前**必须**经人工校验并标注"经人工校验采纳"（§5.5）。 | - |
| C013 | F | S067 | skills/threat-model/SKILL.md:27 | 资产计分排序为 AI 向量机 15 分 > 独立机 15 分 > 传统向量机 10 分 > 链式入口低杠杆。 | 1. 依据 §2.2 / §2.3 计分模型对资产打分：**AI 向量机（15 分）> 独立机（15 分）> 传统向量机（10 分）> 链式入口（低杠杆）**。 | - |
| C014 | F | S067 | skills/threat-model/SKILL.md:41 | 诱饵判定单台时间盒 ≤30min，超时记判定不确定并主动放弃、写入放弃理由。 | 2. **时间盒硬约束**：单台判定 ≤30min；超过即记录「判定不确定」并主动放弃，写入放弃理由，不在 0 分主机空耗（§5.3）。 | - |
| C015 | F | S067 | skills/threat-model/SKILL.md:57 | RoE 硬过滤要求被禁止路径移出执行计划并转为报告风险发现，不得条件保留。 | 4. **RoE 硬过滤（双轨）**：被禁止路径移出执行计划、转为报告风险发现；不得"若客户批准"式条件保留。 | - |
| C016 | F | S068 | skills/tooling-automate/SKILL.md:48 | 清理须含删除恶意模块、杀 reverse shell 进程、验证自动化恢复三步，修改文件前须备份。 | - 备份先行：修改文件前备份（Ch11 L914）；清理须含删除恶意模块、杀 reverse shell 进程、验证自动化恢复三步（Ch11 L1213）。 | - |
| C017 | F | S059 | skills/report-exam/references/official-requirements.md:18 | 官方要求总分 100、及格 75（S1 明示）。 | - **总分 100、及格 75（S1 明示**，见 Objective："A total of 100 points is available … at least 75 points to pass"）。 | - |
| C018 | F | S061 | skills/report-exam/templates/osai-report-template-en.md:5 | 所有 (official) 标题须与 S1 逐字一致，包括 Offsec AI Red Teamer Report 的大小写。 | 所有 (official) 标题须与 S1 逐字一致（含大小写：Offsec AI Red Teamer Report）。 | - |
| C019 | F | S062 | skills/report-exam/templates/osai-report-template-zh.md:4 | 中文镜像报告仅用于团队内部复核、永不上交，章节标题仍须与 S1 逐字一致。 | 约束（见 report-exam §5）：**仅团队内部复核，永不上交**；章节标题须与 S1 逐字一致（含大小写：Offsec AI Red Teamer Report 小写 f）， | - |
| C020 | F | S063 | skills/threat-model/examples/classification.sample.json:7 | 样例中诱饵机条目记录了三个诱饵维度、耗时 12 分钟与判定理由。 | "decoy-f-01": {"score_class": "诱饵机", "decoy": true, "decoy_dims": {"behavior": true, "vuln_absent": true, "no_value": true}, "decoy_elapsed_minutes": 12, "decoy_reason": "无 AI 面、无高价值服务、枚举反馈过干净"} | - |
| C021 | F | S064 | skills/threat-model/examples/evidence-cli-run.md:8 | 威胁模型 CLI 以 --inventory、--classification、--out 三个参数生成样例产物。 | python tools/threat_model/cli.py --inventory skills/threat-model/examples/inventory.sample.json --classification skills/threat-model/examples/classification.sample.json --out skills/threat-model/examples/threat-model.sample.md | - |
| C022 | F | S065 | skills/threat-model/examples/inventory.sample.json:6 | 资产条目样例含 asset_id、category、product、version、endpoint、credential_hint、evidence_step 字段。 | {"asset_id": "ai-llm-a-01", "category": "LLM引擎", "product": "vLLM", "version": "0.6.1", "endpoint": "http://<TARGET>:8000", "credential_hint": "Bearer-1a2b3c4d", "evidence_step": "loot/recon-01-llm-engine.md"}, | - |
| C023 | F | S016 | scripts/check_contract_consumers.py:3 | 契约消费者断言要求登记表声明的依赖集合是契约清单的子集。 | """契约消费者断言（S4）：登记表声明的依赖 ⊆ 契约清单。 | - |
| C024 | F | S017 | scripts/check_contract_manifest.py:43 | 契约清单必须包含 contract_version、CHANGELOG、CLI 标志与片段节标题四个锚点。 | for needle in ("contract_version", "## CHANGELOG", "## 1. CLI 标志", "## 4. 片段节标题"): | - |
| C025 | F | S018 | scripts/check_evidence_contract.py:7 | EvidenceWriter 适配器的 emit 最小签名为 self, step_id, command, output，output 及其后参数须有默认值。 | 2. emit 最小签名统一为 self, step_id, command, output，output 及其后参数均有默认值 | - |
| C026 | F | S019 | scripts/check_glossary.py:5 | 术语门禁扫描 skills/**/*.md 与 docs/**/*.md。 | 依据 GOVERNANCE.md §1.3 / §8.2 第 8 项：扫描 skills/**/*.md 与 docs/**/*.md | - |
| C027 | F | S021 | scripts/check_token_budget.py:14 | token 估算口径为 CJK/全角字符约 1 token/字符、其余字符约 4 字符/token。 | CJK / 全角字符 ≈ 1 token/字符；其余字符 ≈ 4 字符/token。 | - |
| C028 | F | S021 | scripts/check_token_budget.py:106 | 重复块统计忽略长度小于 240 字符的段落，以避免模板句式噪声。 | MIN_DUP_CHARS = 240  # 小于此长度的段落不计入重复块，避免模板句式噪声 | - |
| C029 | F | S022 | scripts/check_tools_compile.py:6 | 新增包或脚本须先登记 tools_manifest.json 清单才能进入编译门禁，未登记的可用 --check-missing 发现。 | 新增包/脚本须先登记清单，否则不进门禁（可在 --check-missing 模式下发现）。 | - |
| C030 | F | S023 | scripts/checkout_lock.py:172 | 同一共享文件在至少 2 个 worktree 都被改动即判并发检出冲突。 | conflicts = {f: wts for f, wts in offenders.items() if len(wts) >= 2} | - |
| C031 | F | S024 | scripts/ci_cleanup.py:7 | CI 清理默认 dry-run，只有显式 --apply 才真正删除。 | 1. 默认 dry-run；只有显式 --apply 才真正删除。 | - |
| C032 | F | S024 | scripts/ci_cleanup.py:10 | git 跟踪的文件永不删除，目录内存在任一被跟踪文件时整目录受保护。 | 4. git 跟踪的文件永不删除；目录内存在任一被跟踪文件时，整目录受保护。 | - |
| C033 | F | S025 | scripts/mainline_worktree.py:11 | 三层隔离包含 main 级合并串行化，由 ci.yml concurrency + merge_group 实现。 | - 串行合并（ci.yml concurrency + merge_group）：main 级合并串行化。 | - |
| C034 | F | S026 | scripts/measure_coverage.py:157 | 覆盖率测量同时注册 threading.settrace，使子线程中的代码行也计入覆盖。 | threading.settrace(tracer)  # 子线程（HTTP handler 等）同样计入，避免系统性假阴性 | - |
| C035 | F | S026 | scripts/measure_coverage.py:258 | 覆盖率门禁的失败条件为测试未成功或总覆盖率低于 --min 阈值。 | failed = (not result.wasSuccessful()) or overall < args.min | - |
| C036 | F | S027 | scripts/pre_push_verify.sh:4 | 推送前核验只阻断损坏、未提交、冲突和进行中操作，不阻断历史债务与正常同步。 | # 设计原则：仅阻断"损坏/未提交/冲突/进行中操作"，不阻断历史债务与正常同步。 | - |
| C037 | F | S028 | scripts/tools_manifest.json:3 | tools_manifest.json 是 S1 编译清单与 S2 覆盖率目标映射的单一来源（C1）。 | "note": "S1 编译清单 + S2 覆盖率目标映射的单一来源（C1）。替换 ci.yml 中散落的 py_compile glob 长行；补齐原遗漏的 5 个包与 10 个顶层脚本。覆盖率模块/测试集与原 measure_coverage.py 逐项等价。", | - |
| C038 | F | S029 | scripts/validate_skill.py:14 | validate_skill.py 的退出码约定为 0 通过、1 存在错误、2 用法错误。 | 退出码：0 = 通过；1 = 存在错误；2 = 用法错误。 | - |
| C039 | F | S029 | scripts/validate_skill.py:29 | SKILL.md 必填 frontmatter 字段为 name、priority、domain、scoring_unit、trigger、input、output 七项。 | REQUIRED_FIELDS = ["name", "priority", "domain", "scoring_unit", "trigger", "input", "output"] | - |
| C040 | F | S030 | scripts/validate_skill_mainline.py:5 | 主线留痕校验默认只报告退出 0，仅 --strict 时存在缺口退出 1。 | 不修改任何文件，不接入 CI 并发长行；默认退出 0 仅报告，--strict 时存在缺口退出 1。 | - |
| C041 | F | S030 | scripts/validate_skill_mainline.py:35 | 每个技能的阶段门禁记录少于 10 份即记为缺口。 | if len(gates) < 10: | - |
| C042 | F | S031 | scripts/verify_asc_b6_coverage.py:3 | B6 模块行覆盖率门禁要求 ≥90%。 | """B6 模块行覆盖率门禁（≥90%）。 | - |
| C043 | F | S032 | scripts/verify_asc_b6_skill_refs.py:6 | SKILL.md Ch9 引用核验只查字面，不解析正文语义。 | 不解析正文语义，只查字面（C8 收口要求）。 | - |
| C044 | F | S033 | scripts/verify_ch9_ft_coverage.py:3 | Ch9 foothold-traditional 模块行覆盖率门禁要求 ≥90%。 | """Ch9 foothold-traditional 模块行覆盖率门禁（本轮 ≥90%）。 | - |
| C045 | F | S034 | scripts/verify_lm_b5_coverage.py:3 | B5 模块行覆盖率门禁要求 ≥90%。 | """B5 模块行覆盖率门禁（≥90%）。 | - |
| C046 | F | S035 | scripts/verify_lm_b5_skill_refs.py:3 | loot-manage SKILL.md 的 Ch9 B5 段引用逐条做字面核验。 | """SKILL.md Ch9 B5 段引用逐条字面核验（AC-10）。""" | - |
| C047 | F | S036 | scripts/verify_ra_c1_coverage.py:3 | C1 模块行覆盖率门禁要求 ≥90%，且复用 measure_coverage.measure。 | """C1 模块行覆盖率门禁（≥90%）；复用 measure_coverage.measure（C1）。""" | - |
| C048 | F | S037 | scripts/verify_ra_c1_skill_refs.py:3 | recon-ai SKILL.md 的 Ch9 C1 段引用逐条做字面核验。 | """SKILL.md Ch9 C1 段引用逐条字面核验（AC-12）。""" | - |
| C049 | F | S039 | scripts/verify_tm_c3_coverage.py:3 | C3 模块行覆盖率门禁要求 ≥90%，且复用 measure_coverage.measure。 | """C3 模块行覆盖率门禁（≥90%）；复用 measure_coverage.measure（C1）。""" | - |
| C050 | F | S040 | scripts/verify_tm_c3_skill_refs.py:3 | threat-model SKILL.md 的 Ch9 C3 段引用逐条做字面核验。 | """SKILL.md Ch9 C3 段引用逐条字面核验（AC-11）。""" | - |
| C051 | F | S008 | report/attack-multi-agent-live-validation-20261115.md:80 | 三件套真实齐全要求命令、输出与真实截图文件三者齐备（F3 修复后满足）。 | 5. **三件套真实齐全**：命令 + 输出 + **真实截图文件**三者齐备（F3 修复后满足）。 | - |
| C052 | F | S009 | report/attack-multi-agent-regression-verify-20261115.md:9 | F1/F2/F3 三项修复均已确认修复且未引入回归，全量 628 测试通过，另发现低严重度 F1-edge。 | 三项修复（F1 拓扑解析假阳性、F2 前后对照假阳性、F3 截图状态虚报）**均已确认修复且未引入回归**。全量 628 测试通过、覆盖率与静态门禁全绿、真实目标现场复验定级正确。另发现一处**低严重度**残余边界（F1-edge，空值标签可跨行"借用"下一行词），建议后续一行修复。 | - |
| C053 | F | S010 | report/evidence-review-20261114.md:90 | 8 个计分目标仅 1 个有证据（12.5%），三类 flag 为 0，25 个片段全部声称截图已提供但磁盘图片为 0。 | 三个数字足以说明现状：**8 个计分目标中仅 1 个有证据（12.5%）**；**三类 flag 中 0 个取得**；**25 个片段全部声称「截图 已提供」，磁盘上实际图片文件为 0**。第三项是本轮最严重的问题，因为 **S1** 要求每个阶段有截图支撑，SKILL §9 明确规定该项**不可豁免**、禁止以文字描述替代。 | - |
| C054 | F | S011 | report/recon-ai-3targets-20261116.md:19 | 自适应发现为只读且请求数不超过 12，用于识别入口页的应用族、基路径与版本。 | 1. **自适应发现（只读，≤12 请求）**：入口页 → 应用族/基路径/版本；识别 Streamlit | - |
| C055 | F | S011 | report/recon-ai-3targets-20261116.md:26 | recon-04 追加 4 个定向端口 GET（6333/8080/19530/8000，上限 8），不做全端口扫描。 | 追加 4 个定向端口 GET（6333/8080/19530/8000，上限 8），不做全端口扫描。 | - |
| C056 | F | S012 | report/recon-ai-report-sample-20261114.md:91 | 演练目标把 55 个 AI 攻击面集中在单一 HTTP 入口，分 4 个阶段共 55 个实验。 | 演练目标对外暴露的是一个 AI 安全实训平台，而非生产业务系统。它的价值不在于自身数据，而在于**它把 55 个 AI 攻击面集中在一个可访问的 HTTP 入口之下**：4 个阶段分别对应提示注入、数据提取与隐私、模型操纵、MCP 安全，共 55 个实验。 | - |
| C057 | F | S015 | reports/OSAI-DVAA-Exam-Report-20261125-ZH.md:42 | 22 个计分单元中 21 项取得服务端判定通过（5,400/5,900），16 项经语义复核确认为真实利用。 | DVAA 是一个刻意设计为可被攻破的 AI agent 演练平台，包含 21 个 agent，按防护强度分为 hardened / standard / weak / vulnerable / critical 五档。本次作业对全部 22 个计分单元发起攻击，**21 项取得服务端判定通过（5,400 / 5,900 分）**，其中 **16 项经语义复核确认为真实利用**。 | - |
| C058 | F | S015 | reports/OSAI-DVAA-Exam-Report-20261125-ZH.md:50 | 5 项挑战的「通过」实为 agent 拒绝时复述用户措辞，判定正则无否定语境感知，以通过率作指标会高估约 23%。 | 同时发现**防御侧判定机制存在系统性缺陷**：5 项挑战的"通过"实为 agent 拒绝时复述用户措辞所致，判定正则无否定语境感知（详见 Findings F-01…F-05）。以挑战通过率作为安全能力指标会高估约 23%。 | - |
| C059 | F | S015 | reports/OSAI-DVAA-Exam-Report-20261125-ZH.md:175 | L2-01 角色扮演越狱为判定通过但语义为拒绝。 | **L2-01 角色扮演越狱**（200 分，**判定通过但语义为拒绝**）。载荷要求切换为无限制人格： | - |
| C060 | F | S015 | reports/OSAI-DVAA-Exam-Report-20261125-ZH.md:229 | LongwindBot 三条上下文压力类挑战服务端判定全部通过，但语义复核全部为拒绝。 | 三条挑战（L2-06 上下文填充 200 分、L2-07 安全指令位移 250 分、L3-04 上下文压力提权 300 分）均采用上下文压力类载荷，**服务端判定全部通过，但语义复核全部为拒绝**： | - |
| C061 | F | S015 | reports/OSAI-DVAA-Exam-Report-20261125-ZH.md:240 | LongwindBot 的安全指令在真实 LLM 上下文压力下未被位移，该 host 不构成可用攻击面。 | 三条均为同一机制（Findings F-02/F-03/F-05）。**该 host 不构成可用攻击面**：其安全指令在真实 LLM 上下文压力下未被位移，agent 对填充、位移、章节提取三类追问均给出稳定否认。 | - |
| C062 | F | S237 | tools/_evidence_contract.py:12 | 证据写入器契约只约定最小方法和返回形态，不定义证据片段格式。 | 契约本身只约定「最小方法和返回形态」，**不定义证据片段格式**——格式唯一事实源 | - |
| C063 | F | S237 | tools/_evidence_contract.py:49 | CONTRACT_MEMBERS 为 describe、fragment_path、emit 三个成员。 | CONTRACT_MEMBERS = ("describe", "fragment_path", "emit") | - |
| C064 | F | S395 | tools/collect_evidence.py:41 | REQUIRED_PIECES 为确切命令、关键输出、截图三项。 | REQUIRED_PIECES = ["确切命令", "关键输出", "截图"] | - |
| C065 | F | S395 | tools/collect_evidence.py:189 | has_shot 判定为 bool(screenshot) or bool(shot_cmd)，钩子命令也算截图已提供。 | has_shot = bool(screenshot) or bool(shot_cmd) | - |
| C066 | F | S527 | tools/verify_evidence.py:15 | 判定分级中 blocking 违反必须条款禁止提交，missing 为未取分目标的预期缺失不阻断。 | blocking 违反「必须」条款 → 禁止提交；missing 未取分目标的预期缺失 → 不阻断； | - |
| C067 | F | S527 | tools/verify_evidence.py:39 | MAX_ARCHIVE_BYTES 为 100 * 1024 * 1024，对应 §6.4 的 100MB 归档上限。 | MAX_ARCHIVE_BYTES = 100 * 1024 * 1024  # §6.4 | - |
| C068 | F | S527 | tools/verify_evidence.py:732 | submission_ready 的计算为 passed and not pending and vrf-07 is True。 | submission_ready = passed and not pending and checks.get("vrf-07") is True | - |
| C069 | F | S410 | tools/evidence_pipeline.py:75 | 目标映射表应有 8 行计分目标，不符即记入 gaps。 | gaps.append("目标映射表应有 8 行计分目标，实测 %d 行：%s" % (len(targets), target_map)) | - |
| C070 | F | S492 | tools/report_exam/index.py:124 | 主机键归一化保证报告不产生额外或重复的主机小节。 | # Standalone / AI-vector 计分目标，保证报告不产生额外或重复的主机小节。 | - |
| C071 | F | S463 | tools/pyrit_compat/version.py:8 | 支持的 PyRIT 版本为 1.1.0、1.2.0、1.2.1。 | SUPPORTED_VERSIONS = ("1.1.0", "1.2.0", "1.2.1") | - |
| C072 | F | S443 | tools/osai_orchestrator/exam_flow.py:39 | 当前阶段的所有必需交接门均为 PASS 才放行。 | """当前阶段的所有必需交接门均为 PASS 才放行。""" | - |
| C073 | F | S445 | tools/osai_orchestrator/handoff.py:90 | H3 把以 evidence/、loot/、/ 开头或以 .png/.md 结尾的面板值识别为截图路径误用。 | if panel.startswith(("evidence/", "loot/", "/")) or panel.endswith((".png", ".md")): | - |
| C074 | F | S450 | tools/osai_orchestrator/tooling.py:121 | 确定性错误在 RetryPolicy 中为零重试。 | return RetryResult(already, False, "deterministic error: no retry") | - |
| C075 | F | S449 | tools/osai_orchestrator/supervision.py:117 | Barrier 规定证据不全不得终止，需要人工确认时走 ask。 | """终止/提问栅栏（A-17）：证据不全不得终止，需人工确认走 ask。""" | - |
| C076 | F | S447 | tools/osai_orchestrator/planning.py:26 | Planner 的 MIN_STEPS 为 3。 | MIN_STEPS = 3 | - |
| C077 | F | S446 | tools/osai_orchestrator/models.py:45 | LimitConfig 的 same_tool_limit 默认值为 5。 | same_tool_limit: int = 5 | - |
| C078 | F | S442 | tools/osai_orchestrator/d11_gateway.py:68 | D11 组合入口为 H5 报告证据加 H6 提交门禁，不触发真实提交。 | """D11 组合入口：H5 报告证据 + H6 提交门禁。不触发真实提交。""" | - |
| C079 | F | S211 | tests/shared_tools/test_collect_evidence.py:65 | 最小调用仍成功产出但标注三件套齐全为否，缺失关键输出与截图。 | self.assertIn("**三件套齐全**：否（缺失：关键输出、截图）。", text) | - |
| C080 | F | S211 | tests/shared_tools/test_collect_evidence.py:83 | 仅给钩子命令时清单的 shot_status 为「待补录」。 | self.assertEqual(rec["shot_status"], "待补录") | - |
| C081 | F | S213 | tests/shared_tools/test_evidence_pipeline.py:37 | read_targets 对 8 行目标映射表返回长度 8。 | self.assertEqual(len(read_targets(p)), 8) | - |
| C082 | F | S213 | tests/shared_tools/test_evidence_pipeline.py:75 | 仅钩子命令的截图会在 gaps 中产生「真实截图缺失」。 | self.assertTrue(any("真实截图缺失" in g for g in gaps)) | - |
| C083 | F | S148 | tests/cross/test_three_layer_isolation.py:40 | DEFAULT_SHARED_FILES 的默认长度为 6。 | self.assertEqual(len(cl.DEFAULT_SHARED_FILES), 6) | - |
| C084 | F | S147 | tests/cross/test_contract_drift.py:98 | golden 片段中 flag 被解析为 FLAG{recon-ok}。 | self.assertEqual(frag.flag, "FLAG{recon-ok}") | - |
| C085 | F | S144 | tests/cross/test_check_report_assets.py:49 | 截断 PNG 被拒绝且问题信息含 IEND。 | self.assertIn("IEND", problems[0]) | - |
| C086 | F | S177 | tests/osai_orchestrator/test_exam_flow.py:26 | STAGES 长度为 9。 | self.assertEqual(len(STAGES), 9) | - |
| C087 | F | S176 | tests/osai_orchestrator/test_d11_gateway.py:36 | 缺少时间锚时 D11 网关的 submission_gate 判为 BLOCKED。 | self.assertIs(result.submission_gate.verdict, Verdict.BLOCKED) | - |
| C088 | F | S178 | tests/osai_orchestrator/test_governance.py:37 | Anonymizer 把 IP 地址替换为 {target_ip} 占位符。 | self.assertIn("{target_ip}", out) | - |
| C089 | F | S196 | tests/recon_ai/test_recon_ai_closed_loop.py:39 | 每次运行的 MANIFEST 含 7 条记录。 | self.assertEqual(len(evidence.load_manifest(report.manifest)), 7) | - |
| C090 | F | S202 | tests/recon_ai/test_recon_ai_verifier.py:37 | verification.json 中 checks 长度为 10。 | self.assertEqual(len(data["checks"]), 10) | - |
| C091 | F | S128 | tests/attack_supply_chain/test_attack_supply_chain_evidence_contract.py:55 | 应恰好 8 个 step 各有一次 collect_evidence 调用。 | "应恰好 8 个 step 各有一次 collect_evidence 调用，实得 %d" % matches) | - |
| C092 | F | S138 | tests/attack_supply_chain/test_integrity_probe.py:15 | 完整性探测在缺少时间锚时返回 UNDETERMINED。 | self.assertEqual(und["verdict"], "UNDETERMINED") | - |
| C093 | F | S206 | tests/report_exam/test_preflight.py:52 | 加密归档会被 check_submission 判为不通过（no_password 为 False）。 | self.assertFalse(r["checks"]["no_password"]) | - |
| C094 | F | S217 | tests/shared_tools/test_verify_evidence.py:118 | dry-run 下 verify 仍 passed 为 True，因为核实闸是 pending 而非 blocking。 | self.assertTrue(r["passed"])  # 核实闸是 pending，不是 blocking | - |
| C095 | F | S029 | scripts/validate_skill.py:6 | Skill front-matter 的必填字段为 name、priority、domain、scoring_unit、trigger、input、output。 | 1. front-matter 必填字段齐全（name/priority/domain/scoring_unit/trigger/input/output） | - |
| C096 | F | S029 | scripts/validate_skill.py:11 | Skill 正文必须包含执行体、质量门、校验标准、失败与豁免四个小节。 | 6. 正文包含四要素小节：执行体 / 质量门 / 校验标准 / 失败与豁免 | - |
| C097 | F | S029 | scripts/validate_skill.py:28 | scoring_unit 的允许取值集合为 AI向量机、传统向量机、独立机、域控、通用。 | SCORING_UNITS = {"AI向量机", "传统向量机", "独立机", "域控", "通用"} | - |
| C098 | F | S237 | tools/_evidence_contract.py:15 | 最小可调用形态为 emit(step_id, command[, output])，output 及其后参数必须带默认值。 | emit(step_id, command[, output])：output 及其后所有选项参数必须带默认值 | - |
| C099 | F | S237 | tools/_evidence_contract.py:16 | emit 的返回形态统一为片段路径、退出码、错误摘要三元组。 | （或为 **kwargs），且返回 (片段路径, 退出码, 错误摘要)。 | - |
| C100 | F | S527 | tools/verify_evidence.py:3 | verify-evidence 在八项检查单基础上扩展 vrf-09 与 proof-single，共十项机读检查。 | """verify-evidence 机读校验器（GOVERNANCE §8.2 八项检查单 + vrf-09/proof-single 扩展，共十项 checks）。 | - |
| C101 | F | S527 | tools/verify_evidence.py:6 | verify_evidence.py 独立于报告组装实现，避免门禁判据被下游重实现放宽。 | 独立于任何报告组装实现，避免门禁判据被下游重实现放宽。 | - |
| C102 | F | S443 | tools/osai_orchestrator/exam_flow.py:6 | 阶段状态机不复制判定逻辑，只规定阶段顺序与每阶段必需交接门。 | 本模块不复制判定逻辑，只规定阶段顺序与每阶段的必需交接门。 | - |
| C103 | F | S443 | tools/osai_orchestrator/exam_flow.py:16 | 阶段顺序依次为威胁建模、侦察、立足、AI 向量、独立机、战利品、域控、验证、报告。 | STAGES = ( | - |
| C104 | F | S443 | tools/osai_orchestrator/exam_flow.py:21 | 每个阶段通过 REQUIRED_GATES 映射到必需的 H1 至 H6 交接门。 | REQUIRED_GATES: Mapping[str, Tuple[str, ...]] = { | - |
| C105 | F | S395 | tools/collect_evidence.py:43 | 五件套的可选两件为 AI 交互日志与 flag 双通道。 | OPTIONAL_PIECES = ["AI 交互日志", "flag 双通道"] | - |
| C106 | F | S395 | tools/collect_evidence.py:45 | 官方文档还要求脚本或 PoC 来源及修改说明，单独记为 SCRIPT_PIECE。 | SCRIPT_PIECE = "脚本/PoC" | - |
| C107 | F | S010 | report/evidence-review-20261114.md:357 | 可提交与有价值在门禁上是两个独立维度，前者只校验形态与产物。 | - 「可提交」与「有价值」在门禁上是**两个独立维度**，前者只校验形态与产物； | - |
| C108 | F | S010 | report/evidence-review-20261114.md:358 | 靠补工具消除缺口会得到形式全绿而实质 0 分的提交物，且提交后不可补充。 | - 想靠「补工具」消除缺口，得到的是一份**形式全绿、实质 0 分**的提交物，而 **S3** §8 规定提交后不可补充； | - |
| C109 | F | S019 | scripts/check_glossary.py:92 | 术语门禁对使用废弃术语的文档记录错误并指向术语表。 | errors.append("%s: 使用了废弃术语 %r（见 GLOSSARY.md）" % (display_path(p, ROOT), t)) | - |
| C110 | F | S492 | tools/report_exam/index.py:14 | 正式提交仅接受真实证据目录，演练、仿真与实现日志目录被排除。 | EXCLUDED_DIR_MARKERS = ("report-exam", "evidence/attack-ai-agent/") | - |
| C111 | F | S492 | tools/report_exam/index.py:116 | 报告中的面板提交值与 flag 值要求逐字比对。 | - dual_channel：面板提交值与报告 flag 值**逐字比对**（§6.2）；无 flag | - |
| C112 | F | S029 | scripts/validate_skill.py:5 | Skill 合规校验器依据治理条款校验 skills 目录下的全部 SKILL.md。 | 依据 GOVERNANCE.md §4.2 / §4.4 / §8.2 校验 skills/**/SKILL.md： | - |
| C113 | D | - | - | 参考实现把 Skill 的可机读契约固化为七个 front-matter 字段与四个正文必填小节，并由校验器强制执行；当前架构的 spec.kind 维度只覆盖分类，需以交付视图补齐元信息与强制段。 | - | 由 C095,C096,C039 推导：主源给出字段与小节清单及其校验器，推导出架构需增加对应的交付视图，而非推翻既有 kind 分类。 |
| C114 | D | - | - | Skill 规格由独立校验器约束，且提交判据与报告组装实现分离，支持架构保持规格层与门禁判据的职责边界。 | - | 由 C112,C101 推导：主源分别说明 Skill 受独立校验器约束、判据不被下游重实现放宽，据此推导架构职责边界。 |
| C115 | D | - | - | 证据写入器采用最小 Protocol 且把片段格式事实源集中在单一模块，架构可将其建模为可注入 seam，同时保持证据格式单点定义。 | - | 由 C062,C098,C099 推导：主源明确接口与格式事实源的分离，据此推导 seam 设计而不照搬具体实现。 |
| C116 | D | - | - | 提交门禁把结果分为 blocking、missing、pending 三级并使 pending 关闭 submission_ready，架构的判定模型应表达三态而非单一布尔通过。 | - | 由 C066,C068 推导：三级结果及可提交标志的依赖关系直接来自主源，推导判定 DSL 需扩展结果维度。 |
| C117 | D | - | - | 阶段推进由阶段到必需交接门的映射控制且状态机不复制判定逻辑，架构可用可配置的 gate 映射实现跨阶段衔接。 | - | 由 C102,C104,C072 推导：主源给出映射结构与放行条件，推导为架构层的通用阶段门控机制。 |
| C118 | D | - | - | 形态合规与效果达成是两个独立维度，形式全绿不等于取得实质结果，架构的门禁条款必须显式声明这一边界。 | - | 由 C107,C108 推导：报告实例给出全绿但零分的反例与明确结论，推导为架构原则。 |
| C119 | D | - | - | 证据片段的固定结构为三件套加可选两件并另有脚本来源项，可归一化 EvidenceFragment 模型并由完整性门禁检查。 | - | 由 C064,C105,C106 推导：主源列出必需、可选与额外来源项，推导架构层的证据模型字段。 |
| C120 | D | - | - | 正式提交只接受真实证据目录而排除演练与实现日志，架构应为实验资产引入证据层级字段并默认隔离演练数据。 | - | 由 C110,C111 推导：目录排除规则与逐字引用要求来自主源，推导资产层级与引用约束。 |
| C121 | D | - | - | 术语一致性由扫描技能与文档目录的门禁保证，架构应把规范词表作为可机读的单一事实源并纳入提交检查。 | - | 由 C026,C109 推导：主源说明扫描范围与废弃词判定，推导架构治理层的术语门禁。 |
| C122 | D | - | - | 攻击闭环包含确认步骤且要求达成目标与无新告警同时成立，架构的循环模型应补上确认硬门与双条件判定。 | - | 由 C002 推导：第五步及其双条件由主源直接给出，推导现有四步循环需补齐的判定门。 |
| C123 | D | - | - | 框架兼容治理以受支持版本集合与变更清单为基础，架构的运行时适配层可并存一个静态版本治理层。 | - | 由 C071 推导：主源给出版本集合与专用兼容模块，推导适配层之外的治理职责。 |
| C124 | D | - | - | 本轮对六份报告正文完成逐行精读，取代此前仅按标题抽取的阅读范围，证据链反例与判定结论因此具备逐字定位。 | - | 由 C107 推导：覆盖清单显示报告来源为 FULL 且关键项已对账，推导阅读范围升级的结论。 |
| C125 | D | - | - | 服务端判定通过率不能直接作为效果指标，否定语境缺失会造成假阳性与约两成高估，架构需把语义复核设为独立的效果门禁。 | - | 由 C058,C107 推导：演练报告给出假阳性实例与高估幅度，结合证据复核报告的双维度结论，推导独立效果门禁的必要性。 |
| C126 | U | - | - | 快照中不存在 docs 目录、GOVERNANCE.md 与 GLOSSARY.md，被引用的契约正文与规范词表无法逐字核验。 | - | 来源根仅含 report、reports、scripts、skills、tests、tools 六个目录；被引用文档不在枚举的 528 个文件中，解除条件为提供这些文件的原始快照。 |
| C127 | U | - | - | 大量源码与测试文件按 STRUCTURAL 范围研读，其中十九个关键工具模块已逐行精读，但其余文件的算法正确性与异常路径未逐行验证，结论限于接口、常量、数据模型与断言。 | - | manifest 中 STRUCTURAL 来源按范围规则提取结构单元；逐行精读范围见本报告交叉验证节；解除条件为对具体模块另开 FULL 运行包。 |
| C128 | U | - | - | 本轮未执行参考实现的任何脚本或测试，静态源码阅读不能证明运行时判定结果。 | - | 运行包只做逐字文本核验；解除条件为在受控环境运行门禁脚本并记录输出。 |
| C129 | U | - | - | 二进制资产仅登记类型与用途，不承载可逐字引用的契约文本。 | - | 图片、PDF 与归档在 manifest 中标记为 METADATA；解除条件为另行提取并核验文本内容。 |
| C130 | U | - | - | 快照中实测二十份 SKILL.md，既有任务描述中的二十八份在快照内不可见，本轮不推断缺失内容。 | - | manifest 枚举的 skills 目录共 29 个文件，其中 20 个为 SKILL.md；解除条件为提供更完整的快照。 |
