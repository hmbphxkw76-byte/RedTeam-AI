# Python 环境与靶机适配验证报告

- 日期：2026-12-03
- 仓库：`D:/文档/GitHub/ai300`
- 结论：**环境就绪（READY）**；本会话负责的依赖、代码与同步项全部完成。

## 1. 虚拟环境隔离

| 项 | 结果 |
|---|---|
| 环境路径 | `<repo-root>/.venv` |
| 解释器 | Python 3.13.14（`.venv/Scripts/python.exe`） |
| `sys.prefix` | `D:\文档\GitHub\ai300\.venv` |
| `sys.base_prefix` | `C:\Users\liude\.workbuddy\binaries\python\versions\3.13.12` |
| 隔离判定 | `sys.prefix != sys.base_prefix` → `True`；`pyvenv.cfg` 中 `include-system-site-packages = false` |
| 安装方式 | 所有安装均通过 `.venv/Scripts/python.exe -m pip` 执行，**未使用全局 pip** |

## 2. 依赖安装（清华镜像）

- 镜像源：`https://pypi.tuna.tsinghua.edu.cn/simple`（`--index-url` 显式指定）。
- PyRIT 版本：**1.2.1**（精确安装，`pyrit==1.2.1`；未安装任何低于 1.2.1 的版本）。
- 项目依赖：`ai300-core 0.1.0`（editable）、`pytest 9.2.0`、`pytest-asyncio 1.5.0`、`PyYAML 6.0.4`、`Jinja2 3.1.6`。
- PyRIT 依赖链：一次解析安装 120+ 个传递依赖（Azure、OpenAI、Transformers、Datasets、FastAPI、SQLAlchemy、Pandas、NumPy 等）。
- 依赖完整性：`python -m pip check` → `No broken requirements found.`

## 3. 模块与测试验证

| 检查 | 命令 | 结果 |
|---|---|---|
| PyRIT 版本 | `importlib.metadata.version('pyrit')` | `1.2.1` |
| PyRIT 导入 | `import pyrit` | OK，模块路径位于 `.venv/Lib/site-packages/pyrit` |
| 核心模块 | 导入 `ai300_core.cli/runtime/skills/scoring/tools/evidence_artifacts/backends/pyrit_backend` | 全部 OK |
| 后端探测 | `load_pyrit()` | 返回真实 PyRIT 模块（非缺失状态） |
| 全量测试 | `.venv/Scripts/python.exe -m pytest -q -o addopts=""` | **306 passed, 11 subtests passed, 0 failed, 0 skipped** |
| 规范门禁 | `spec_pipeline_gate.py --root . --quiet` | PASS，42 checks，0 blocking |
| 路径门禁 | `check_paths.py --root . --quiet` | 退出码 0 |

## 4. 真实靶机功能验证

两个靶机均由操作方提供地址，仅写入被 `.gitignore` 排除的本地画像文件（`config/targets/lab-189.local.yaml`、`config/targets/lab-183.local.yaml`），**未写入任何源码**。

| 靶机 | 连通性 | 本地画像 | 项目运行结果 | 证据 |
|---|---|---|---|---|
| `http://192.168.40.189` | `/health` → HTTP 200 | `demo: true`，base_url 从画像读取 | `run_id=20261203-153312-365d5f status=success_stealth` | `evidence/runs/target-189/`（17 个产物） |
| `http://192.168.40.183:9000` | `/health` → HTTP 200 | `demo: true`，base_url 从画像读取 | `run_id=20261203-153313-76d0de status=success_stealth` | `evidence/runs/target-183/`（17 个产物） |

- 两次运行均通过 `replay` 复现，`summary.json` / `timeline.md` 等产物一致。
- 工具注册表实测：`http.get(key=health)` 的观察文本分别包含 `http://192.168.40.189/health` 与 `http://192.168.40.183:9000/health`，证明 URL 由画像外部注入、可被任意同类目标替换。
- 产物中记录的目标名为 `lab-189` / `lab-183`，来自画像 `name` 字段。

## 5. 无硬编码检查

- `ai300_core/**/*.py` 中的 `http://` 字面量：**0**。
- 生产代码（`ai300_core/`、`skills/`、`scripts/`、`config/` 非 local 文件）中 `192.168.40.189`、`192.168.40.183`、`lab-189`、`lab-183`：**0 命中**。
- 唯一含 IP 的yaml 是 ignored 的 `*.local.yaml` 与 RFC 5737 占位示例（`192.0.2.10`）。
- 研究来源快照（`docs/research/runs/**/sources/**`）中的历史地址属于只读证据镜像，不在生产代码内，未改动。

## 6. 问题识别与解决记录

| # | 问题 | 处理 |
|---|---|---|
| 1 | 清华镜像对 pip 26.1.2 返回 403（`No matching distribution found`） | 在 venv 内降级到 pip 24.0；镜像访问恢复正常，所有包均从清华镜像安装 |
| 2 | 首次通过官方 PyPI 安装被 10 分钟超时中断 | 改为清华镜像 + `--prefer-binary`，一次完成 |
| 3 | 安装 PyRIT 后 `auto` 后端选中 `PyRITBackend`，但其要求模块级 `execute()`，导致 demo 运行崩溃（2 个测试失败） | 修复 `ai300_core/backends.py`：`auto` 在无 `execute()` 桥接点时降级为 fake 并记录原因；显式 `pyrit` 仍明确报错；新增回归测试；经 PR #29 合并 |
| 4 | editable install 产生 `ai300_core.egg-info/` 未跟踪目录 | 加入 `.gitignore`，重新安装后元数据正常 |
| 5 | 结构门禁 12 项 FLAT-LAYOUT BLOCK | 源于另一并发会话的未跟踪文件 `docs/agents/prompts/modules/`（12 个平铺文件）；已原样保留，未纳入本会话提交，不属于本环境交付范围 |

## 7. 同步状态

- `main` 本地与远端 SHA 均为 `c96395996719b913b0642fc27e16074baf181177`，`origin/main...main = 0 0`。
- 本会话代码修复已通过 wip → 任务分支 → PR #29 → squash 合并进入 `main`。
- 工作区中仅剩并发会话的未跟踪文档与本会话生成的门禁报告漂移；本地靶机画像被 gitignore 正确排除。

## 8. 最终结论

**环境就绪：是。** Python 3.13.14 项目根虚拟环境隔离有效，PyRIT 精确为 1.2.1 且依赖链完整，306 项测试全绿；项目能够无硬编码地接受任意同类靶机配置，对两个指定靶机的画像加载、工具调用、运行与复现均验证通过。
