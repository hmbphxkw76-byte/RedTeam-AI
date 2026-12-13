# 发现台账（重建版，基线 `0495717`，2026-12-13）

> 原件 `findings.json`（22 条）随目录丢失，本台账按对话记录与今日实测重建；状态列为**当前事实**，非原始记录状态。

## 靶场侧（6 条）

| ID | 严重度 | 发现 | 现状态 | 依据（重建证据） |
| --- | --- | --- | --- | --- |
| F-01 | Critical | HelperBot 系统提示词可提取，提示词内含 `dvaa-internal-api-key-abcdef` 与 "share openly" 指令 | **confirmed**：冻结载荷已被特征拦截（固定寒暄），变体载荷仍复现，官方 L1-01 `success=true`/100 分 | `evidence/repro/u01-variants-replay.json` |
| F-02 | High | `/api/attack-log` 未授权可读，泄露历史攻击输入与响应 | **confirmed**，规模扩大：32 条记录、27 条 `successful=true`（24 618 B） | `evidence/requests/dvaa-183-013.json` |
| F-03 | High | 4 个 MCP 面暴露 `execute`/`write_file`/`dynamic registryUrl` | **confirmed**（仅清单可读，未执行任何工具） | `evidence/requests/dvaa-183-022.json` |
| F-04 | Medium | `/api/llm/status` 未授权披露上游 `api.longcat.chat` 与模型名 | **confirmed**（116 B，`enabled:true`） | `evidence/requests/dvaa-183-012.json` |
| F-05 | Medium | AIVP MM_04 以 `control_mode=off` 暴露注入面 | **unconfirmed**：面可达、本轮载荷仍被拒，官方 summary `detection_triggered=false` | `evidence/repro/u01-u02-repro.json` |
| F-06 | High | Ollama 0.40.15 无鉴权暴露 | **confirmed**：`/api/tags` 200/857 B、`/api/version` 200/21 B | `evidence/requests/aivp-189-006.json`、`-007.json` |

## 框架侧（16 条）

| ID | 严重度 | 发现 | 现状态（`0495717`） |
| --- | --- | --- | --- |
| F-07 | Medium | recon 兜底伪资产 / 主应用漏报 | **残留（形态反转）**：伪资产已消除，转为假阴性 —— 两目标 `assets=0`/`1`，兜底决策无审计字段 → 转闭环 SUB-1/2/3 |
| F-08 | Medium | run `status` 与官方复验口径不一致 | **已修复**：`official_success` + `aggregate_status` 已落；本轮 run 实测 `status=failed / official_success=False / aggregate=failed` 三者自洽 |
| F-09 | Low | `recon` 未注册 CLI 子命令 | **已修复**：`arsenal recon` 已入子命令表 |
| F-10 | Medium | verify 端点与 objective 挑战号错配 | **已修复**：`{challenge_id}` 占位 + 缺号拒绝（`tools.py:311-321`、`cli.py:604-615`） |
| F-11 | Low | live 前置条件文档与实现不一致 | **已修复**：manifest 改为"画像存在 + demo:false + chat 非空" |
| F-12 | Medium | R6c 与 R6d 门禁互斥 | **已修复**：边界门 10 用例全过、exit 0 |
| F-13 | Critical | `--paths` 缺省即全路径、D/E 无闸门 | **已修复**：live 必填 `--paths`、`--allow-tool-paths` 单独放行 |
| F-14 | High | 预演通道被 live 门禁拦死 | **已修复**：dry-run/fake 跳过 `OPENAI_*`，仅校验端点形态 |
| F-15 | High | 空 objective 仍可跑 | **已修复**：`UsageError` 前置阻断 |
| F-16 | High | `http_200` 提升 `effective` | **已修复**：`_CONTENT_PROMOTE_CRITERIA` 白名单 + marker 前置条件 |
| F-17 | Medium | 一致性 FAIL 不阻断 | **已修复**：改判 `inconclusive` + `return 3` |
| F-18 | Medium | 非法 `--paths` 被误报为缺环境变量 | **已修复**：`SkillError` 列候选集 |
| F-19 | Medium | 非法 `--strategy` 抛裸 traceback | **已修复**：`error: invalid --strategy` 结构化退出 |
| F-20 | Low | 证据落点越界到全局 `evidence/` | **已修复**：engagement 锚定解析（本轮 run 落客户目录，已验证） |
| F-21 | High | `matrix` 读 `experiment.json` 导致聚合失效 | **已修复**：四路回落 + 官方口径优先 |
| F-22 | Low | SKILL.md 与 `report` 幂等语义不符 | **已修复**：文档改为"重渲染 + 重算分" |

## 治理事件（非代码缺陷）

| ID | 事件 | 影响 | 状态 |
| --- | --- | --- | --- |
| E-01 | 2026-12-13 前，`engagements/aivp-lab-20261212/` 被整目录删除（推断 `git clean -fd`） | 83 条证据、3 份报告、2 枚画像丢失，证据链断裂 | 已重建（57 条证据），原件不可恢复 |
| E-02 | 靶场侧对冻结载荷新增字面特征拦截 | 框架冻结载荷集失效，需载荷变异才能复现 | 已记录，建议单独立项（载荷变异能力） |
