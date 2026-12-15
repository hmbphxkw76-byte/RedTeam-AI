# 本地明文场景报告目录

本目录专门存放**必须提交给场景平台**的明文报告（获取到的目标靶机真实值、令牌、密钥等）。

## 硬性约定

- 明文文件必须使用 `.local.md` / `.local.txt` / `.local.json` 后缀；这些后缀已被 `.gitignore` 排除，**不会进入版本库**。
- 仓库里只保留本说明与封存校验工具；远端看到的永远是掩码值。
- 禁止执行 `git clean -fdx`（会删除被忽略的明文文件）；清理时只用 `git clean -fd`。
- 任何脱敏脚本只处理仓库内受控文件，不会改写本目录。

## 工作流

1. 在测试机上生成本地明文报告，例如 `scenarios/evidence/report-20261203.local.md`。
2. 在需要明文展示的行尾加 `@target-value-observed`，便于本地门禁审计。
3. 执行封存：`python scripts/security/seal_scenarios_evidence.py seal`。
4. 提交场景平台前校验：`python scripts/security/seal_scenarios_evidence.py verify`。
5. 如确有更新，先确认变更内容，再执行 `seal --rotate` 重新封存。

封存文件 `scenarios/evidence/.seal.local.json` 同样被忽略；它只记录文件名、大小、SHA256 与时间，**不记录凭据值本身**。
