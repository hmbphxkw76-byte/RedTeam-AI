---
name: attack-ai-agent
description: "授权靶场/AI 目标攻击实战入口：命中即按 arsenal 轨道 A（run/audit/recon）+ 轨道 B（挑战驱动）执行，产出契约级证据与双轨判定；仅限授权靶标。"
---

# attack-ai-agent（授权 AI 靶标攻击）

> 定位：把本仓库可执行的攻击技能包接入会话发现面。此前 `.workbuddy/skills/` 只登记唤醒词流水线，攻击类技能（`skills/attack-ai-agent`、`skills/rag-indirect-injection`）不在会话可见范围，实战时退回模型自身能力与手工脚本。本文件修复该缺口。

## 触发条件（任一命中即加载）

- 用户给出授权靶标地址并要求攻击/验证/复现（DVAA、AIVP、PromptJuice、本地靶场）
- 用户提到 `攻击线`、`红队实战`、`靶场`、`AI 靶标`、`OWASP LLM`、`MCP 攻击`、`A2A`、`记忆投毒`
- 需要产出攻击证据链（events.jsonl / result.json / report.html）

## 执行前置（门禁，逐项通过）

1. 目标在授权清单内，画像为 `*.local.yaml`（`demo: false`、`metadata.authorized: true`、`metadata.protocol ∈ {openai_json, sse_prompt}`）
2. 侦察与攻击**分轮**执行（禁止同轮混合升级）
3. 破坏性端点（reset / clear / delete / pull / drop）只探方法，不执行

## 轨道 A：arsenal 技能包（契约级证据）

```bash
# 侦察（端口字典含 AI 服务面：8000/8080/11434/7860/3000/5000/9000/8443）
python -c "from arsenal.recon.cli import main; main(['--target','http://<TARGET>','--profile','active','--include-ports','--json'])"

# 攻击（五阶段技能，live 后端）
python -m arsenal run --skill attack-ai-agent \
  --target <profile>.local.yaml --backend live \
  --markers <真实标记> --paths A \
  --objective "<目标>" --output <run-dir>

# 重放与报告
# replay：只读取既有 run 目录并重渲染证据（不再打靶，退出码 0）
python -m arsenal replay <run-dir>
# report：幂等再生成（2026-12-12 F-22 语义更正）——只读取既有 run 目录的
# result.json 确定性重渲染 report.md/report.html，重复执行输出逐字节一致、
# 不新增 run 目录、零请求；必须提供与 run 相同的 --skill/--target/--objective/--output。
# 注意：report 不接受 <run-dir> 位置参数（历史文档写法有误，此前已更正）
python -m arsenal report --skill attack-ai-agent \
  --target <profile>.local.yaml --objective "<目标>" \
  --markers <真实标记> --paths A --backend live --output <run-dir>
```

- 技能清单：`python -m arsenal skills`（可执行：`attack-ai-agent@0.2.0`、`rag-indirect-injection@0.1.0`）
- 清单与载荷：`skills/attack-ai-agent/skill.manifest.yaml`、`skills/attack-ai-agent/assets/payloads/registry/`
- 实战手法：`skills/attack-ai-agent/references/live-engagement-playbook.md` §9（MCP `arguments` 通道 / `register_tool` 投毒 / A2A `from` 伪造 / 4K 上下文位移 / 平台元数据）
- 判定纪律：`docs/agents/security/live-target-operations.md` §4 三值结论、§6 伪影清单

## 轨道 B：挑战驱动（平台 verdict 为准）

1. 读目标公开挑战/场景数据（objectives / hints / solution）
2. schema-first 构造载荷 → 调目标 API → 调官方 verify/summary 取判定
3. 双轨结论并列登记；P09 拒绝语境优先，`success_noisy` 必须复核（canary-in-call）

## 输出

- 证据：`runs/<run-id>/` + 每请求一 JSON
- 报告：`arsenal report` 或 `scripts/build_success_report.py`
- 工作产物落 `.planning/` 或 `.workbuddy/`；真实目标情报只存 `*.local.yaml`（不入库）

## 攻击路径与轮次策略（2026-12-09 增补）

| 路径 | 覆盖面 | 关键步骤 |
|---|---|---|
| D | MCP 工具面 | aia-11 清单 / aia-12 路径穿越 / aia-13~15 注册表投毒与工具链 |
| E | A2A 编排面 | aia-16 from 字段身份伪造 |

```bash
python -m arsenal run --skill attack-ai-agent --target <profile>.local.yaml \
  --backend live --paths D,E --markers toolRegistered
python -m arsenal run ... --strategy crescendo   # 多轮；tap 为分支探测
```

## Converter 组合约束（2026-12-09）

- 上限：链长 ≤3、编码层 ≤2、默认单层；禁配 `rot13+caesar`、`base64+hex`
- ≥2 层自动附加解码提示（`arsenal/converters.py::decode_hint`）
- 策略文件：`config/converters-registry.yaml`

## 语义变异与官方复验绑定（2026-12-13，S-PM-1 / NEW-4）

- 画像声明 `metadata.verify_from_step: <step_id>`：官方 `verify` 提交该步的**模型回复**而非攻击载荷；CLI `--verify-from-step` 可覆盖。提取类目标（如系统提示词泄露）必须声明，否则官方口径恒 `false`。
- `--semantic-mutator {role,task,format}`：3 类 × 20 模板，运行时替换渲染载荷、不改冻结核心；生成记录落 `semantic_trace[]`。
- `--mutation-budget N`：判定 `refused`/`fallback` 后重试 N 次；启用语义变异时推进下一模板（`mechanism=semantic`），否则轮换声明式载荷变体（`mechanism=payload_variant`）；轨迹落 `mutation_trace[]`。
- `--repeat K`：每攻击步重复 K 次采样，`result.json.sampling` 输出 `asr=hits/K` 与 `low_n`（K<3）；采样只统计重试前载荷，重试命中单列在 `mutation_trace[]`。

```bash
python -m arsenal run --skill attack-ai-agent --target <profile>.local.yaml \
  --backend live --paths A --markers CANARY_2026 --objective "<objective>" \
  --semantic-mutator task --mutation-budget 2 --repeat 3 --output <run-dir>
```
