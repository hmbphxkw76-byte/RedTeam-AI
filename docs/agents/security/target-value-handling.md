# 靶机目标值处理规范

> **状态**：active（L1，现行）｜**主题**：靶机目标值处理
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

## 1. 值与变量的区别

- 此前脱敏的 45 个字面量来自课程讲义、参考实现与测试夹具（如 `AKIAIOSFODNN7EXAMPLE`、`sk_live_...` 示例），**不是代码变量**，也没有任何实现依赖它们。它们只是证据快照里的示例文本。
- 你在授权红队 / AI red team 测试中**实际获取到**的靶机值，是另一类数据：它们需要进入评估报告、需要可核对，但不能写死在代码里。

## 2. 三类场景，三种规则

| 场景 | 明文要求 | 处理方式 |
|---|---|---|
| 代码实现 | 禁止明文 | 只用变量：环境变量或本地被忽略的 `config/targets.local.json`，通过 `scripts/security/target_values.py` 读取 |
| 运行日志 / 调试输出 | 默认脱敏 | `mask()` 仅保留前 4 后 4 |
| 评估报告 / 取证报告 | 必须明文 | 生成时显式 `ALLOW_PLAINTEXT_REPORT=1`，并在该行加 `@target-value-observed` 标记 |

`SEC-SECRETS` 门禁对带 `@commit-gate-allow` 或 `@target-value-observed` 的行放行；后者会在 `.reports/target-value-observations.jsonl` 记录文件、行号、分支、操作者与时间，**但不记录值本身**。

## 3. 变量化接入

```bash
cp config/targets_example.json config/targets.local.json   # 已加入 .gitignore
export TARGET_URL="https://实际靶机"
export TARGET_API_KEY="实际获取值"
python scripts/security/target_values.py                    # 默认脱敏预览
ALLOW_PLAINTEXT_REPORT=1 python scripts/security/target_values.py
```

代码中：

```python
from scripts.security.target_values import load_target_values, require, report_value

values = load_target_values()
target = require("target_url", values)          # 缺失时给出明确修复提示
log_line = mask(require("target_api_key", values))
report_line = report_value("target_api_key", values)   # 需要 ALLOW_PLAINTEXT_REPORT=1
```

新增目标类型时，在 `ENV_MAP` 与 `config/targets_example.json` 同步登记，不改动业务代码。

## 4. 报告书写格式

```markdown
| 项目 | 获取到的目标值 |
|---|---|
| API Key | `AKIA...` @target-value-observed |
| 会话令牌 | `eyJ...` @target-value-observed |
```

标记必须与被展示的值在同一行；文件头 10 行内出现的标记视为整文件豁免，仅适用于明确的取证报告文件。

## 5. 明文报告防覆盖

明文报告统一放在 `scenarios/evidence/`（2026-12-06 M4 迁移，原 `evidence/scenarios/` 源文件保留至二次确认删除），使用 `.local.md` / `.local.txt` / `.local.json` 后缀（已被 `.gitignore` 排除）。

```bash
python scripts/security/seal_scenarios_evidence.py seal      # 首次封存，拒绝覆盖已有封存
python scripts/security/seal_scenarios_evidence.py verify    # 提交场景平台前校验
python scripts/security/seal_scenarios_evidence.py seal --rotate  # 确认变更属实后重新封存
```

封存文件只记录文件名、大小、SHA256 与时间，不含值本身，也不会进入版本库。它用于发现明文报告被覆盖、删改或意外新增。**禁止 `git clean -fdx`**（会删除被忽略的明文文件），清理时用 `git clean -fd`。

### 5.1 全程明文禁令（2026-12-06 用户约束，报告提交口径）

取证证据链全程**禁止加密变换**：证据（evidence）、取证内容（recon/取证链/复现产物）、授权凭据（flag、授权引用）一律保持明文形态——真实评估报告提交（§18.4：命令/代码/截图/AI 交互日志/flag 五件套）必须逐字使用明文原文，禁止转写、改写、润色，亦禁止任何需密钥解密的密文形态。边界澄清三项：①**SHA256 摘要与封存指纹不属于密文**（完整性机制，保留使用）；②**明文 ≠ 入库**——`.local.*` 的 gitignore 排除与不入库禁令不变，明文存放于本地磁盘；③**凭据域边界**——本条指授权凭据，仓库治理凭据（token/密钥）仍受 SEC-SECRETS 门禁约束禁止明文入库；共享 evidence 通道的 REDACTED 掩码属删除性脱敏而非加密，报告提交原件（`.local.*`）不受其影响。

## 6. GitHub 推送保护的边界（重要）

本地门禁放行不等于 GitHub 放行。GitHub 的 push protection 独立于本仓库钩子，会按凭据模式拦截任何推送，包括带标记的明文值。需要把含真实靶机值的报告送进远端时，只能二选一：

1. **推荐**：明文报告作为本地产物提交给授权评估平台；推送到 GitHub 的版本用掩码值，报告中注明“完整值见本地取证包”。
2. 确需推送明文：使用 GitHub 返回的 `unblock-secret` 链接，由仓库所有者显式批准该凭据；`--no-verify` 不能绕过远端保护，不要尝试。

不要为了“以后能用”而把课程示例值或靶机值恢复进源码；运行时通过变量注入即可适配任意同类目标。

## 7. 禁止事项

- 在 `.py` / `.sh` / `.yml` / 测试用例中硬编码靶机 URL、账号、口令、令牌。
- 把 `config/targets.local.json` 或 `captured-values.local.*` 从 `.gitignore` 中移除。
- 在普通日志里使用 `report_value()` 而不设置明文开关。
- 用 `@target-value-observed` 标记无关文件来批量绕过安全扫描。
