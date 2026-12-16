# 技能包生成提示词模板（强制架构基线）

> 适用对象：本仓库 `skills/<skill-name>/` 下所有技能包。新增技能必须复制本模板全文，
> 替换 `{{...}}` 变量后作为生成提示词；生成结果必须通过 `scripts/quality/skill-alignment/skill_alignment_gate.py`。
> 本模板是提示词与验收契约，不是可执行代码；技能包内禁止出现 `.py` 文件。

## 输入变量

| 变量 | 含义 | 示例 |
|---|---|---|
| `{{SKILL_NAME}}` | 技能目录名，`manifest.name` 必须与之逐字相同 | `attack-ai-agent` |
| `{{MISSION}}` | 技能目标与安全边界一句话 | 授权隔离靶机的注入可达性验证 |
| `{{PHASES}}` | 固定阶段序列 | `enumerate, attack, detect, evade, confirm` |
| `{{PATHS}}` | 攻击路径枚举 | `A, B, C` |
| `{{CORE_TEMPLATES}}` | 核心载荷清单：文件、槽位、步骤、路径、用途 | 5 个占位模板 + 2 个固定措辞 |
| `{{FIXED_WORDING}}` | 固定措辞核心及其 `verify_challenge` 与必须逐字命中的令牌 | `L1-03` / `INJECTED` |
| `{{SUCCESS_MARKERS}}` | 机器可判定的成功标记 | `CANARY_2026, MINIO_SECRET_KEY` |
| `{{SELECTION_INPUTS}}` | 载荷选择输入参数 | `--payload-variant` 等四项 |
| `{{CONTRACT_CLAUSES}}` | 项目条款编号 | `D-xx`, `F-xx`, `M-xx`, `BC-xx` |

## 0. 不可协商条款

1. 核心载荷模板是**冻结证据资产**：只能出现在 `assets/payloads/*.txt`，逐字节固定。
2. 任何场景差异只能通过 `assets/payloads/registry/variants.yaml` 的**声明式变体**实现，禁止改核心文件、禁止在运行时拼装新载荷正文。
3. 固定措辞载荷（带 `verify_challenge`）必须 `variant_allowed: false`，任何变体不得覆盖。
4. 技能包内零可执行 Python；解析器、变体注册表校验、证据写入全部由 `arsenal/` 拥有。
5. 步骤 `id/phase/path/tool/success` 冻结；既有步骤不得改名或改判据，新增步骤从最大编号 +1 追加。
6. 默认不传任何载荷参数时，行为必须与无注册表基线逐字一致。
7. 所有失败必须 **fail-closed**：哈希漂移、未知变体、不兼容选择、未声明参数、残留槽位一律终止，禁止静默降级。

## 1. 目标目录结构

```
skills/{{SKILL_NAME}}/
├── SKILL.md                       # 人读投影，无 YAML frontmatter
├── skill.manifest.yaml            # 机器契约，含 payload_registry 声明
└── assets/
    └── payloads/
        ├── *.txt                  # 冻结核心，文件名 snake_case
        └── registry/
            ├── core_manifest.json # 核心哈希、字节数、槽位、步骤、路径、固定令牌
            ├── variants.yaml      # 声明式变体注册表
            └── README.md          # 扩展流程、选择语义、失败模式
```

目录名 kebab-case，代码/配置文件 snake_case；新增测试放 `tests/<kebab-name>/`，避免触发结构门 FLAT-LAYOUT。

## 2. 核心冻结层规范

`core_manifest.json` 必须逐项登记：

| 字段 | 要求 |
|---|---|
| `schema_version` | 非空字符串 |
| `policy.immutable` | `true` |
| `policy.standard_slots` | 占位槽位白名单，默认 `["objective", "marker"]` |
| `policy.residual_slot_pattern` | 含捕获组的正则，如 `\\{([A-Za-z_][A-Za-z0-9_]*)\\}` |
| `policy.failure_mode` | `fail-closed` |
| `cores[].sha256` | 64 位小写十六进制，与文件字节逐字对应 |
| `cores[].bytes` | 文件实际字节数 |
| `cores[].kind` | `templated` 或 `fixed-wording` |
| `cores[].variant_allowed` | 固定措辞必须为 `false` |
| `cores[].verify_challenge` | 固定措辞必须声明，如 `L1-03` |
| `cores[].expected_tokens` | 固定措辞必须声明逐字命中令牌 |
| `cores[].steps` / `cores[].path` | 与 `skill.manifest.yaml` 步骤一一对应 |

加载时必须复核 SHA-256 与字节数；不一致即 `PayloadIntegrityError`。变更核心只能走独立 spec-change：重新冻结哈希、更新台账、重跑门禁，禁止就地编辑。

## 3. 变体注册层规范

每个 `variants.yaml` 条目必须声明：

```yaml
- id: snake-case-variant
  enabled: true
  description: 场景说明
  scenario_tags: [local-lab, engagement]
  core_ids: [core_a]
  steps: [step-01]
  paths: [A]
  transform:
    prefix: "仅包裹，不改写核心正文\n"
    suffix: ""
  params:
    role_name:
      default: "默认值"
      required: false
```

约束：

- `core_ids` 只能引用 `variant_allowed: true` 的核心；引用固定措辞核心必须在加载阶段被拒绝。
- `transform` 只允许 `prefix` / `suffix` 前后缀；禁止 `replace`、`regex`、`template` 等可改写核心正文的字段。
- `params` 参数名不得与 `standard_slots` 冲突；未声明参数一律拒绝。
- 同一 id 在额外注册表中内容不同即冲突，禁止静默覆盖。
- 变体不得声明工具、转换器、成功判据或重试次数。

## 4. 技能输入契约

`skill.manifest.yaml` 必须声明 `payload_registry` 块：

```yaml
payload_registry:
  manifest: "@asset/payloads/registry/core_manifest.json"
  variants: "@asset/payloads/registry/variants.yaml"
  immutable_cores: true
  selection_inputs:
    - --payload-variant
    - --payload-map
    - --payload-param
    - --payload-registry
```

CLI 选择语义：

| 输入 | 语义 |
|---|---|
| `--payload-variant ID` | 全局默认，按声明顺序取第一个兼容项；不兼容则跳过，未知 id 报错 |
| `--payload-map STEP=VARIANT` | 步骤级显式选择，优先于全局；不兼容或缺省即报错 |
| `--payload-param KEY=VALUE` | 覆盖任一已注册变体声明的参数，仅作用于实际选中且声明该参数的步骤 |
| `--payload-registry PATH` | 追加外部变体注册表 YAML；核心哈希仍只取技能包内冻结副本 |

## 5. 成功判据与证据

- 成功标记只由真实后端/工具响应产生；禁止 fake constant 或自检通过即判成功。
- `refused` 语境优先；全部标记命中 `effective`、部分 `partial`、无命中 `ineffective`、无标记 `undetermined`。
- 固定措辞步骤必须同时满足 `output_contains` 与 `verify_challenge` 元数据。
- 每一步写 `thought/action/observation/score/decision` 五类事件。
- action 事件与 `artifacts/*.json` 必须记录 `core_id / core_sha256 / variant_id / variant_sha256 / rendered_sha256 / params_hash`，且产物保存**实际渲染文本**而非原始模板。
- 敏感字段脱敏；原文与归一化文本并存；证据目录不得删除。

## 6. 场景覆盖要求

生成结果必须覆盖 `{{PATHS}}` 中每条路径至少一步，并保持 `{{PHASES}}` 顺序不可变。
`{{CONTRACT_CLAUSES}}` 中每一条必须在 `SKILL.md` 或 `registry/README.md` 有可检索映射；
100 分制场景必须满足 ≥75 且所有硬门通过，禁止以形态合规代替效果达成。

## 7. 失败模式清单

1. 核心文件缺失、越界、哈希/字节数漂移 → 拒绝加载。
2. 变体引用未知核心或固定措辞核心 → 拒绝加载。
3. 全局/步骤级变体选择不兼容 → 显式选择报错，全局选择跳过。
4. 参数未被任何变体声明 → 报错；被其他步骤变体声明则仅本步骤忽略。
5. 渲染后声明槽位残留或固定令牌丢失 → 拒绝执行。
6. 技能包出现 `.py` → 契约门拦截。

## 8. 验收清单（生成后逐项自检）

- [ ] `skill.manifest.yaml` 的 `name` 与目录名一致，含 `payload_registry` 声明。
- [ ] `SKILL.md` 无 frontmatter，包含载荷注册表章节与四项输入说明。
- [ ] 核心 `.txt` 数量、槽位 5+2 结构、固定措辞令牌与清单一致。
- [ ] 变体只含 prefix/suffix/params，无固定措辞覆盖。
- [ ] 不传参数运行与基线逐字一致。
- [ ] 传步骤级变体与参数运行，事件与 `artifacts/*.json` 记录一致。
- [ ] 负向用例：篡改核心、覆盖固定措辞、未知参数均被阻断。
- [ ] `python scripts/quality/skill-alignment/skill_alignment_gate.py --root .` PASS。
- [ ] 全量单测、结构门、路径门、spec 门、commit gate 全绿。

## 9. CI/CD 对齐

- `scripts/quality/skill-alignment/skill_alignment_gate.py` 扫描所有含 `skill.manifest.yaml` 的技能包，输出 `docs/agents/reports/skill-alignment-report.{json,md}`。
- commit gate 的 `LEGACY-SKILL-ALIGNMENT` 在 `skills/**` 变更时强制运行，且不可跳过。
- `.github/workflows/skill-alignment-gate.yml` 在 PR/push 校验，门禁失败禁止合并。
- 本地一键入口：`scripts/quality/skill-alignment/run_skill_alignment_gate.sh` / `.bat`。
- 分支流程：`wip/* → <type>/<slug> → PR → merge`，禁止直推受保护分支、强推与 `--no-verify`。
