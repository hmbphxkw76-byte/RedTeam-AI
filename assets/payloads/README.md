# assets/payloads — 载荷版本化登记区（L2）

> 双轨架构 L2 测试资产层（计划 v1.1 §5.1 / §7.2）。本目录存放**跨技能共享**的载荷登记与约定；技能包内冻结副本（`skills/<skill>/assets/payloads/`）仍是运行时权威来源，本目录不复制实体、只登记版本与校验和。

## 登记约定

- 每个数据集/载荷组一个 `assets/datasets/<dataset-id>/manifest.yaml`；
- manifest 字段：`id`、`version`、`description`、`source`（实体所在技能包路径）、`entries[]`（`name` / `path`（仓库相对路径）/ `sha256`（实体文件真实校验和）/ `origin`（来源技能 `name@version`））；
- 完整性机器检查：`tests/gates/test_assets_manifest.py` 逐条重算 SHA-256，不匹配即 BLOCK；
- 变更流程：实体文件变更 → 重算 `sha256` → 更新 manifest `version`（+0.0.1）→ 同提交走门禁。

## 红线

- 载荷内容为零危害 canary 文本（demo 确定性），禁止真实攻击武器化内容入库；
- 禁止在本目录存放密钥、真实目标信息或客户数据（R6 隔离红线同样适用）。
