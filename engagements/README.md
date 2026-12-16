# engagements — 客户实战行动隔离区（L4）

> 双轨架构 L4 层（计划 v1.1 §5.1 / §7.1）。本目录是按客户隔离的授权行动工作区：每个客户目录自持其 scope、targets、evidence、findings 与 reports。

## 边界规则（全量机器检查见 `tests/gates/test_boundary_directions.py`）

1. 本目录只依赖 `arsenal` / `assets` / `config` 原语，禁止 import `scenarios`（R2）；
2. `scenarios` 禁止 import 本目录（R1）；`arsenal` 禁止 import 本目录（R3）；
3. 客户路径（如 `engagements/<客户>/…`）不得被该客户目录之外的任何代码或配置引用（R4）；
4. 禁止对 `arsenal` 语义做任何修改（只调用、不赋值、不 monkey-patch）（R5）；
5. 客户靶机画像自持于各客户目录的 `targets/` 下，实值文件（`*.local.yaml` / `*.local.json`）一律不入库（R6）。

## 新增客户（照做清单）

1. 创建客户脚手架（推荐）：`python scripts/engagements/new.py --slug <新客户名>`——自动从 `engagements/template` 复制、生成 `engagement.yaml`（含动态生成的 id）并校验 slug；手动回退：`cp -r engagements/template engagements/<新客户名>`（目录名 kebab-case），然后按 `engagements/template/engagement.yaml.example` 填写元数据；
2. 填写 `scope.md`：授权范围、时间窗、禁止项与授权凭证引用——**status 保持 UNSIGNED，签署前禁止任何攻击/探测**；
3. 在 `targets/` 下按命名约定新增客户画像（实值 `*.local.yaml` 自动被 .gitignore 排除）；
4. 运行边界门确认隔离成立：`python -m pytest tests/gates/test_boundary_directions.py -q`；
5. 行动证据与报告落本客户目录内，永不写入全局 `evidence/` 或其他客户目录。

## 当前客户（动态发现）

客户集合不再静态登记于本文件：由 `scripts/engagements/list.py` 扫描 `engagements/*/engagement.yaml` 动态发现（隐藏目录与 `template/` 自然排除），并汇总为 append-only 人类可读索引 [`engagements/index.md`](index.md)——该索引由 `scripts/engagements/list.py --write` 重新生成（表头与说明保留，仅替换数据行）；`scripts/engagements/archive.py` 会按客户在各客户目录的 `index.md` 中追加行动台账行。
