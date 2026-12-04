# 提示缓存失效检查

> **状态**：active（L1，现行）｜**主题**：提示词审计的缓存失效检查
> **索引**：`docs/README.md` §4｜**校验**：`python scripts/quality/docs_registry_gate.py --root .`

本文件是上游原文 `shared/prompt-caching.md` 在本仓库的等价入口。原文不在本仓库内；本文件保留其检查项与 grep 信号，不复制任何未经核验的具体 API 断言。

## 1. Silent invalidators（静默失效因子）

以下元素若出现在稳定内容**之上**，会使稳定前缀的缓存前缀失效：

- 时间戳（当前时间、生成日期、运行时钟）。
- UUID / 随机 ID / 每次请求变化的 nonce。
- 每用户内容（用户名、用户 ID、会话 ID、账号属性）。
- 按轮次变化的状态计数、预算倒计时、工具调用计数。

判据是**位置**：同样的内容放在稳定内容之后不破坏前缀缓存；放在之前会。报告时给出 `file:line` 与它相对稳定段的顺序。

## 2. 本仓库适用性

本仓库**没有** Claude API 请求构造代码（见 [model-targets.md](model-targets.md) §2），因此本文件当前作为**规则保留**，Step 4 Group 4 的缓存条目对本仓库判为 `not applicable`。

若后续新增调用模型 API 的应用代码，本文件立即转为适用，并须在执行审计时实际运行第 3 节 grep。

## 3. 审计用 grep 信号

在 Step 1 清单中的请求构造代码与提示模板上运行（不读取含密钥的设置/凭据文件）：

```bash
grep -RInE \
  '(datetime|now\(\)|timestamp|uuid|uuid4|random\.uuid|nonce|session[_ -]?id|user[_ -]?id|turn[_ -]?count|budget)' \
  ai300_core/ scripts/ --include='*.py' --include='*.yaml' --include='*.yml'
```

命中不等于发现：须确认该值确实进入模型请求、且位于稳定内容之前。否则在报告中记为"信号命中、非发现"。

## 4. 修复方向

- 把易变内容移到稳定段之后；稳定系统提示词前置。
- 每用户内容改为请求尾部的文本块，不进入缓存前缀。
- 倒计时类信息不渲染进模型上下文。

```bash
python scripts/quality/docs_registry_gate.py --root .
```
