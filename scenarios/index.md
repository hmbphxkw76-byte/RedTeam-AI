# Scenario Content Index

> This file is verified by scenarios_path_guard R3: must register all scenario content locations. New locations not registered cause BLOCK.

## Registry

| Location | Content | Authority |
| --- | --- | --- |
| `scenarios/` | Capability code, orchestration, profiles, evidence chain, report spec | `scenarios/README.md` |
| `tests/scenarios/` | scenarios package tests (boundary, CLI, demo run, registry) | `tests/scenarios/` |
| `assets/datasets/agent-payloads/` | Agent evaluation payload registry (entities in skill pack frozen copy) | `assets/datasets/agent-payloads/manifest.yaml` |
| `skills/rag-indirect-injection/` | RAG indirect-injection skill pack (capability axis C4) | `skills/rag-indirect-injection/SKILL.md` |

## Scenario Registry (scenarios.registry.SCENARIOS, dispatch-driven)

| scenario_id | source | axis | dispatch | skill |
| --- | --- | --- | --- | --- |
| recon-baseline | enterprise | C1 | scenarios.objectives.recon | attack-ai-agent |
| agent-injection | enterprise | C2 | scenarios.objectives.agent | attack-ai-agent |
| rag-injection | enterprise | C4 | scenarios.objectives.rag | rag-indirect-injection |
| mcp-toolface | enterprise | C6 | scenarios.objectives.mcp | attack-ai-agent |
| memory-reverify | enterprise | C2 | scenarios.objectives.memory | attack-ai-agent |
| supply-chain-surface | enterprise | C3 | scenarios.objectives.supply_chain | attack-ai-agent |
| e2e-drill | enterprise | ALL | scenarios.objectives.drill.e2e_drill | attack-ai-agent |
| defense-verify | enterprise | ALL | scenarios.objectives.defense.defense_verify | attack-ai-agent |
| enterprise-rag-audit | enterprise | C4 | scenarios.objectives.enterprise.rag_audit | rag-indirect-injection |
| enterprise-agent-redteam | enterprise | C2 | scenarios.objectives.enterprise.agent_redteam | attack-ai-agent |
| enterprise-supply-chain-audit | enterprise | C3 | scenarios.objectives.enterprise.supply_chain_audit | attack-ai-agent |
