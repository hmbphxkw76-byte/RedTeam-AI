# assets/datasets — 数据集登记区（L2）

> 登记格式（schema）见 `../payloads/README.md` 与下方实例；数据集实体以技能包冻结副本为准，本区只做版本化登记与校验和锚定。

## 字段 schema

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | str | 数据集标识（kebab-case，与目录名一致） |
| `version` | str | 语义化版本；实体任何字节变更必须递增 |
| `description` | str | 用途与对齐轴（OASI C1–C12） |
| `source` | str | 实体文件所在技能包路径（运行时权威来源） |
| `entries[].name` | str | 实体文件名 |
| `entries[].path` | str | 仓库相对路径 |
| `entries[].sha256` | str | 实体文件 SHA-256（机器门逐条重算） |
| `entries[].origin` | str | 来源技能 `name@version` |

## 完整性门

`python -m pytest tests/gates/test_assets_manifest.py -q` — 校验和漂移或字段缺失即 BLOCK。
