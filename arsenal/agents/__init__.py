"""子智能体层（L3）.

导出面：Agent 基类 / AgentCard / AgentRegistry（S-5/S-7）。
import 方向：L3→L2（bus）、L3→L4（执行体）；子 Agent 相互零直接 import（§8.5①）。
"""
from arsenal.agents.ai_c2_agent import build as _build_ai_c2_agent
from arsenal.agents.attack_agent import build as _build_attack_agent
from arsenal.agents.campaign_rehearse_agent import build as _build_campaign_rehearse_agent
from arsenal.agents.cascading_failure_agent import build as _build_cascading_failure_agent
from arsenal.agents.code_execution_agent import build as _build_code_execution_agent
from arsenal.agents.decoy_detect_agent import build as _build_decoy_detect_agent
from arsenal.agents.evidence_agent import build as _build_evidence_agent
from arsenal.agents.human_trust_agent import build as _build_human_trust_agent
from arsenal.agents.inter_agent_comm_agent import build as _build_inter_agent_comm_agent
from arsenal.agents.foothold_ad_agent import build as _build_foothold_ad_agent
from arsenal.agents.foothold_traditional_agent import build as _build_foothold_traditional_agent
from arsenal.agents.loot_manage_agent import build as _build_loot_manage_agent
from arsenal.agents.tooling_automate_agent import build as _build_tooling_automate_agent
from arsenal.agents.inversion_agent import build as _build_inversion_agent
from arsenal.agents.mcp_command_injection_agent import build as _build_mcp_command_injection_agent
from arsenal.agents.mcp_intent_flow_agent import build as _build_mcp_intent_flow_agent
from arsenal.agents.mcp_poison_agent import build as _build_mcp_poison_agent
from arsenal.agents.mcp_scan_agent import build as _build_mcp_scan_agent
from arsenal.agents.mcp_tool_poisoning_agent import build as _build_mcp_tool_poisoning_agent
from arsenal.agents.memory_poisoning_agent import build as _build_memory_poisoning_agent
from arsenal.agents.misinformation_agent import build as _build_misinformation_agent
from arsenal.agents.model_scan_agent import build as _build_model_scan_agent
from arsenal.agents.param_render_agent import build as _build_param_render_agent
from arsenal.agents.poison_agent import build as _build_poison_agent
from arsenal.agents.recon_agent import build as _build_recon_agent
from arsenal.agents.report_agent import build as _build_report_agent
from arsenal.agents.rogue_agent import build as _build_rogue_agent
from arsenal.agents.rogue_guard_agent import build as _build_rogue_guard_agent
from arsenal.agents.self_replication_agent import build as _build_self_replication_agent
from arsenal.agents.shadow_mcp_agent import build as _build_shadow_mcp_agent
from arsenal.agents.supply_inject_agent import build as _build_supply_inject_agent
from arsenal.agents.threat_model_agent import build as _build_threat_model_agent
from arsenal.agents.vector_embedding_agent import build as _build_vector_embedding_agent
from arsenal.agents.weapon_agent import build as _build_weapon_agent
from arsenal.agents.weapon_scheduler_agent import build as _build_weapon_scheduler_agent

from arsenal.agents.base import (
    AGENT_EVENT_PREFIX,
    AGENT_STATES,
    Agent,
    AgentCard,
    AgentRegistry,
    EventSink,
    make_card,
)

__all__ = [
    "AGENT_EVENT_PREFIX",
    "AGENT_STATES",
    "Agent",
    "AgentCard",
    "AgentRegistry",
    "EventSink",
    "make_card",
    "_build_ai_c2_agent",
    "_build_attack_agent",
    "_build_campaign_rehearse_agent",
    "_build_cascading_failure_agent",
    "_build_code_execution_agent",
    "_build_decoy_detect_agent",
    "_build_evidence_agent",
    "_build_human_trust_agent",
    "_build_inter_agent_comm_agent",
    "_build_foothold_ad_agent",
    "_build_foothold_traditional_agent",
    "_build_loot_manage_agent",
    "_build_tooling_automate_agent",
    "_build_inversion_agent",
    "_build_mcp_command_injection_agent",
    "_build_mcp_intent_flow_agent",
    "_build_mcp_poison_agent",
    "_build_mcp_scan_agent",
    "_build_mcp_tool_poisoning_agent",
    "_build_memory_poisoning_agent",
    "_build_misinformation_agent",
    "_build_model_scan_agent",
    "_build_param_render_agent",
    "_build_poison_agent",
    "_build_recon_agent",
    "_build_report_agent",
    "_build_rogue_agent",
    "_build_rogue_guard_agent",
    "_build_self_replication_agent",
    "_build_shadow_mcp_agent",
    "_build_supply_inject_agent",
    "_build_threat_model_agent",
    "_build_vector_embedding_agent",
    "_build_weapon_agent",
    "_build_weapon_scheduler_agent",
]
