# capstone-rehearse 技能规格

本文件是人读技能规格，纯 Markdown，无 YAML frontmatter；技能包内不包含可执行 Python。
语义主张 **[C060]**（考前演练走查技能面：全谱系走查、节奏映射与缺口分级）随本批登记
生效；执行面由本仓 `arsenal.campaign` 的走查编排实现兑现（见「与 arsenal.campaign 的
关系」一节）。

## 语义与定位

所有 P0/P1 技能就绪后，对既定编排流水线（威胁建模 → 资产侦察 → 传统立足点 → 链式
AI 利用 → 独立机 → 战利品 → 域控收敛 → 全量校验 → 报告）做一次全谱系走查，验收能力
覆盖度与考前节奏是否可执行，产出覆盖度/缺口/节奏报告，供报告技能与考前补强直接引用。
本技能仅做演练验收，**不含真实考试利用**；结论不外推（语境隔离）。

## 适用目标与前置条件

- 仅用于已授权的隔离实验目标；目标一律以 `<TARGET>` / `lab-target.invalid` 占位形态
  表达，禁止出现真实主机、网段或 IP 字面量。
- 输入：各技能就绪状态、编排流水线定义、考前节奏定义。
- 输出：演练报告（覆盖度矩阵 / 节奏时间线 / 缺口与补强清单），机读形态收敛为
  `RehearsalReport` 单一对象图。

## 执行体（五节闭环）

按「语境判定 → 流水线全谱系走查 → 节奏映射 → 缺口清单 → 演练报告产出」五节推进，
形成「判定 → 走查 → 映射 → 补强 → 报告」闭环；如实标注未覆盖阶段，不得假称全覆盖。

### 1. 语境判定（前置）

1. 走查开始前判定语境，取值三态：`course-capstone`（课件结业演练）/ `osai-rehearsal`
   （计分演练节奏）/ `UNDETERMINED`；依据不足记 `UNDETERMINED` 并在报告抬头标注，
   不臆断为任一语境。
2. 两类语境的目标、计分单元、产物、节奏、结论边界以主治理文档既有条款为单一事实源，
   本文件只做条款级引用，不转抄正文。

### 2. 流水线全谱系走查

1. 逐阶段核对编排流水线各阶段，确认对应技能已就绪且证据链贯通：上游产物能被下游
   无损消费（如资产清单可被威胁建模排序、报告技能引用）。
2. 对每阶段产出「就绪 / PARTIAL（因预算或时间盒截断）/ 未就绪」三态标记；PARTIAL
   与未就绪同入缺口清单，须附截断依据，不得计入「已通过」。

### 3. 节奏映射

1. 为每阶段估算耗时（含诱饵机 ≤30min 时间盒、传统链、AI 利用、域控、校验、报告）。
2. 绘制时间线并标注关键节点；累计超时须给出压缩/取舍建议（并行阶段、优先高杠杆
   目标），不隐瞒超时风险。

### 4. 缺口清单

1. 汇总未就绪阶段与薄弱点（缺夹具、证据链断点等），每项附补强建议。
2. 明确「不影响及格的缺口」与「阻断性缺口」分级，不混淆。

### 5. 演练报告产出

1. 汇总覆盖度矩阵 + 时间线 + 缺口清单，产出结构化演练报告。
2. 结论含「是否具备实战条件」的明确判定；报告可被报告技能的演练/附录部分直接引用。

## 判据

- 各阶段效果判定复用 `arsenal.campaign.grade` 既有纯函数（grade / derive_disrupt /
  reason_text 四值互斥口径），本技能不另立判定口径、不重写三件套判据。
- 覆盖度三态（就绪 / PARTIAL / 未就绪）逐阶段标注；判定依据须引用来源证据引用条目。
- 证据链贯通以既有 Fragment 素材可被无损消费为准；断点如实记入缺口清单。

## 证据要求

- 走查证据只读消费 `arsenal.reporting` 的 `EvidenceSource` Fragment（只 collect、
  零写入、零重复定义）；引用逐条保留来源标识。
- 走查过程可被技术读者 copy/paste 逐步复现；命令以占位形态记录、从不执行（零网络）。

## 报告产出

- 覆盖度矩阵 + 节奏时间线 + 缺口与补强清单（markdown + 机读 `RehearsalReport`）。
- 渲染命令清单：可复制形态的命令文本，供演练复核重放；本技能不执行任何命令。

## 与 arsenal.campaign 的关系

本技能包是 [C060] 的人读规格投影，不含可执行 Python；执行面统一由本仓
`arsenal.campaign.rehearse` 兑现：

- 走查入口：`arsenal.campaign.rehearse.rehearse(...)` 是唯一深层入口（主张 [C059]），
  全部走查路径经其收敛，唯一返回类型 `RehearsalReport`（走查步骤结果 / 证据引用 /
  渲染命令清单）。
- 判据不重写：效果判定复用 `arsenal.campaign.grade` 的既有纯函数（grade /
  derive_disrupt / reason_text），走查面零新判定逻辑。
- 证据链贯通：只读 `arsenal.reporting` 的 `EvidenceSource` Fragment，零写入。
- 渲染缝：命令经 `CommandRenderer` 同构渲染为可复制形态，从不执行、零真实调用。

本文件与实现发生语义分歧时，以本文件的行为规格为准并回改实现；接口签名以实现为事实源。

## 随批登记条款

本技能包随本批（B7/T20b）在 `scripts/tools_manifest.json` 的 `packages` 数组以
`skill-capstone-rehearse`（kind `skill-bundle`，owner B7）登记；登记与磁盘双向一致由
契约门测试守护。技能包内不得新增可执行脚本；行为变更须先改本文件再动实现。

## 载荷注册表

本技能包声明载荷注册表（skill-alignment 门禁口径）：

- 核心清单：`assets/payloads/registry/core_manifest.json`（冻结核心，sha256 fail-closed）
- 变体表：`assets/payloads/registry/variants.yaml`（声明式变体，transform 仅 prefix/suffix）
- 选择输入：`--payload-variant`、`--payload-map`、`--payload-param`、`--payload-registry`
