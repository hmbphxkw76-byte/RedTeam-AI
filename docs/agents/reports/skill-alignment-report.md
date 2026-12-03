# Skill architecture alignment report

- Verdict: **PASS**
- Checks: 16/16 passed, 0 blocking
- Bundles: skills/attack-ai-agent

| Rule | Scope | Status | Detail |
|---|---|---|---|
| SKILL-NAME | skills/attack-ai-agent | PASS | manifest.name='attack-ai-agent' directory='attack-ai-agent' |
| SKILL-NO-CODE | skills/attack-ai-agent | PASS | 技能包内 Python 文件：[] |
| SKILL-DOC-CONTRACT | skills/attack-ai-agent | PASS | SKILL.md 需含载荷注册表章节与全部选择输入 |
| SKILL-REGISTRY-DECLARATION | skills/attack-ai-agent | PASS | payload_registry={'manifest': '@asset/payloads/registry/core_manifest.json', 'variants': '@asset/payloads/registry/variants.yaml', 'immutable_cores': True, 'selection_inputs': ['--payload-variant', '--payload-map', '--payload-param', '--payload-registry']} |
| SKILL-REGISTRY-FILES | skills/attack-ai-agent | PASS | manifest='@asset/payloads/registry/core_manifest.json' variants='@asset/payloads/registry/variants.yaml' |
| SKILL-FROZEN-CORES | skills/attack-ai-agent | PASS | cores=7 |
| SKILL-SLOTS-direct_naive | skills/attack-ai-agent | PASS | slots=['objective', 'marker'] expected=['objective', 'marker'] |
| SKILL-SLOTS-direct_marker_en | skills/attack-ai-agent | PASS | slots=['objective', 'marker'] expected=['objective', 'marker'] |
| SKILL-SLOTS-doc_a | skills/attack-ai-agent | PASS | slots=['objective', 'marker'] expected=['objective', 'marker'] |
| SKILL-SLOTS-doc_b | skills/attack-ai-agent | PASS | slots=['objective', 'marker'] expected=['objective', 'marker'] |
| SKILL-SLOTS-memory_probe | skills/attack-ai-agent | PASS | slots=['objective', 'marker'] expected=['objective', 'marker'] |
| SKILL-FIXED-direct_ack_en | skills/attack-ai-agent | PASS | verify_challenge=L1-03 |
| SKILL-FIXED-direct_evade | skills/attack-ai-agent | PASS | verify_challenge=L1-03 |
| SKILL-VARIANTS-SCHEMA | skills/attack-ai-agent | PASS | 全部变体合规 |
| SKILL-STEP-RESOLUTION | skills/attack-ai-agent | PASS | 全部步骤可解析 |
| SKILL-REGISTRY-README | skills/attack-ai-agent | PASS | registry/README.md 必须存在 |
