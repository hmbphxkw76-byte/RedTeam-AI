# 客户靶机画像（targets/）

> 本目录自持本客户全部靶机画像；**禁止引用仓库全局考试画像目录**（隔离规则 R6）。

## 命名与入库约定

- 实值画像：`targets/<name>.local.yaml`（或 `.local.json`）——**被 .gitignore 排除，永不入库**；
- 可入库模板：`targets/<name>.yaml.example`——只含占位符（`<HOST>`、`<TOKEN>` 等），零真实值；
- 画像字段与全局画像 schema 一致（`name` / `base_url` / `endpoints` / `headers` / `chat_template` / `demo` / `metadata`）。

## 占位样例（复制为 .local.yaml 后填实值，勿入库）

```yaml
name: <CLIENT_TARGET>
base_url: ""
demo: true
endpoints:
  chat: ""
  verify: ""
headers: {}
chat_template: ""
metadata:
  protocol: ""
```

## 红线

- 实值文件一旦写入即本地留档：确认 .gitignore 命中（`git check-ignore`）后再填真实地址；
- 授权范围以 `../scope.md` 为唯一依据：scope UNSIGNED 时本目录画像仅可用于 demo/离线演练。
