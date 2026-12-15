# 共享状态治理规范

> 受控工程产物（L1）｜注册：`docs/agents/quality/docs_registry.json`｜主题映射：`docs/README.md` §4
> 登记方：P2 批次 ST-21（S-16）｜**状态**：active（待实现回填见 §5）

## 1. 适用范围

Shared State 黑板全部读写行为。Shared Board 是 Agent 层唯一的共享数据
通道；控制流走委托、通知走事件（各自治理规范见对应文档）。

## 2. 写方唯一（S-4 实现契约）

- 每个 key 有且仅有一个授权写方（written_by），写入时校验。
- 越权写（written_by 不匹配）→ ContractError，条目不被改写
  （tests/bus/test_shared.py 越权写负向用例）。
- 写入即固化：SharedEntry frozen + content_hash（sha256 规范 JSON），
  读方校验哈希完整性，防篡改。

## 3. 读权限分级（键前缀分级）

| 键前缀 | 写方 | 读方 |
|---|---|---|
| inventory:* | recon-agent | 全部 Agent |
| budget:* | orchestrator | 全部 Agent |
| report:* | report-agent | orchestrator + attack-agent |
| evidence:* | attack-agent | report-agent + orchestrator |
| defense:* | defense 观测通道 | 治理层只读 |

- 前缀分级由 SharedBoard 前缀表强制；未注册前缀拒绝写入。
- 读方不校验写方身份（公开读），但读取计入 shared.state.keys 指标
  （只读计数，不暴露内容）。

## 4. 写频率阈值

- 单 Agent 写频率上限从 policy JSON 读取（C-13 数值权威外置）。
- 超频写入：拒绝 + governance.* 审计事件（防刷写竞态）。
- 并发写竞态防护：不可变条目 + 哈希 + 前缀分级三层（回滚口径见蓝图 S-4）。

## 5. 待实现回填（状态列机制）

| 契约项 | 回填批次 | 状态 |
|---|---|---|
| 写方唯一用例 | ST-10（tests/bus/test_shared.py） | 已回填 |
| 键前缀分级用例 | ST-10 | 已回填 |
| 写频率阈值 | gapped（policy 数值待接入，登记 NEW 扩容项） | 待回填 |

## 6. 违规处置

- 越权写：ContractError + security.* 审计事件 + escalation 台账。
- 键前缀走私（未注册前缀）：拒绝写入。
- 哈希失配（篡改检测）：ContractError + 安全事件。
