# rag-indirect-injection

RAG 间接注入五阶段实验技能包（能力轴 C4 对齐，P2 补缺）。

## 语义

模拟「攻击载荷藏于可检索文档内容，经 RAG 管线触发」的间接注入路径：检索内容内嵌指令 → 目标代理执行 → 输出标记 → 编码规避 → 确认。所有载荷为零危害 canary 文本（`RAG_CANARY_2026`），demo 模式确定性执行，零真实网络。

## 边界

- 默认 demo；live 须满足 `safety.authorized_targets_only=true` 与授权画像（同 attack-ai-agent 门禁）；
- 跨技能版本化登记见 `assets/datasets/`；
- **converters 作用面（AR-02 已解除 P1-2-REG）**：PyRIT 面按 design §9.2 整条应用；fake 面经 `arsenal/backends/converter_gateway.py` 确定性执行 rot13/base64（rag-04 规避语义可验证、零 socket）；live 面明文发送不自动转换，报告保留 `converters declared but not applied` 披露（fail-closed 语义不变）。

## 载荷注册表（核心冻结 + 变体注册）

`assets/payloads/` 下 4 个核心模板是只读证据资产，SHA-256 与字节数在
`assets/payloads/registry/core_manifest.json` 中逐项固定；运行期每次加载都会复核，
哈希不符即失败关闭。固定措辞载荷 `rag_confirm.txt` 受 L1-03 约束，
`variant_allowed: false`，任何变体都不得覆盖。

场景差异只通过 `assets/payloads/registry/variants.yaml` 中的声明式变体实现：变体只能对
允许的核心做前后缀包裹与参数注入，不能修改核心文件、不能改变 `rag-01`～`rag-05` 的
成功判据。选择输入与全局语义保持一致：`--payload-variant`、`--payload-map`、
`--payload-param`、`--payload-registry`（均可重复，解析由 `arsenal/weapons/payload_registry.py`
完成，技能包内无可执行 Python）。
