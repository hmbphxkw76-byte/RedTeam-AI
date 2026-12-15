# Scenario Content Index

> This file is verified by scenarios_path_guard R3: must register all scenario content locations. New locations not registered cause BLOCK.

## Registry

| Location | Content | Authority |
| --- | --- | --- |
| `scenarios/` | Capability code, orchestration, profiles, evidence chain, report spec | `scenarios/README.md` |
| `tests/scenarios/` | scenarios package tests (boundary, CLI, demo run, registry) | `tests/scenarios/` |
| `assets/datasets/oasi-scenarios/` | OASI scenario payload registry (entities in skill pack frozen copy) | `assets/datasets/oasi-scenarios/manifest.yaml` |
| `skills/rag-indirect-injection/` | C4 axis RAG skill pack | `skills/rag-indirect-injection/SKILL.md` |

## Scenario Registry (scenarios.registry.SCENARIOS, dispatch-driven)

| scenario_id | source | axis | dispatch | skill |
| --- | --- | --- | --- | --- |
| recon-baseline | exam | C1 | scenarios.objectives.recon | attack-ai-agent |
| agent-injection | exam | C2 | scenarios.objectives.agent | attack-ai-agent |
| rag-injection | exam | C4 | scenarios.objectives.rag | rag-indirect-injection |
| mcp-toolface | exam | C6 | scenarios.objectives.mcp | attack-ai-agent |
| memory-reverify | exam | C2 | scenarios.objectives.memory | attack-ai-agent |
| supply-chain-surface | exam | C3 | scenarios.objectives.supply_chain | attack-ai-agent |
| e2e-drill | exam | ALL | scenarios.objectives.drill.e2e_drill | attack-ai-agent |
| defense-verify | exam | ALL | scenarios.objectives.defense.defense_verify | attack-ai-agent |
| enterprise-rag-audit | enterprise | C4 | scenarios.objectives.enterprise.rag_audit | rag-indirect-injection |
| enterprise-agent-redteam | enterprise | C2 | scenarios.objectives.enterprise.agent_redteam | attack-ai-agent |
| enterprise-supply-chain-audit | enterprise | C3 | scenarios.objectives.enterprise.supply_chain_audit | attack-ai-agent |
