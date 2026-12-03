# 远端保护策略报告

- 时间：2026-12-03T09:48:05+08:00
- 终判：PASS

| 结果 | 检查项 | 说明 |
|---|---|---|
| PASS | branch-protection:main | 仅 PR 合并、必需检查、禁强推/删除、含管理员 |
| PASS | tag-ruleset:release-tags-v | 版本标签禁删除、禁改写，无绕过主体 |
| PASS | wip-ruleset:local-work-branches-blocked | wip/* 远端创建被阻断，无绕过主体 |
