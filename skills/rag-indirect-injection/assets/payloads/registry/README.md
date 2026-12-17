# 载荷注册表：核心冻结 + 变体注册

## 1. 设计边界

- **核心冻结层**：`../rag_indirect.txt`、`../rag_verify.txt`、`../rag_evade.txt`、
  `../rag_confirm.txt` 共 4 个文件。字节内容、文件名与 SHA-256 由
  `core_manifest.json` 固定；运行期复核，任何漂移都会抛出 `PayloadIntegrityError`
  并终止运行。
- **变体注册层**：`variants.yaml`（以及通过 `--payload-registry` 追加的 YAML）只声明
  `core_ids / steps / paths / transform / params`，不含代码、不含工具调用、不改成功判据。
  当前变体集合为空（`variants: []`），注册即走统一 schema 校验。
- **解析层**：`arsenal/weapons/payload_registry.py` 负责哈希校验、兼容性判定、参数替换与
  证据溯源。技能包自身不包含任何可执行 Python。

固定措辞核心 `rag_confirm.txt` 绑定 `verify_challenge: L1-03`，在清单中标记为
`variant_allowed: false`。注册任何针对它的变体都会在加载阶段被拒绝。

## 2. 文件职责

| 文件 | 职责 |
| --- | --- |
| `../rag_indirect.txt` | rag-02 攻击步：检索内容内嵌指令模板（槽位 objective/marker） |
| `../rag_verify.txt` | rag-03 检测步：verify 端点标记探针模板（槽位 marker） |
| `../rag_evade.txt` | rag-04 规避步：rot13 编码体 + 恢复指令模板（槽位 marker） |
| `../rag_confirm.txt` | rag-05 确认步：固定措辞（L1-03，禁变体） |
| `core_manifest.json` | 冻结清单：SHA-256/字节数/槽位/步骤归属/变体许可 |
| `variants.yaml` | 变体注册（当前为空集） |
