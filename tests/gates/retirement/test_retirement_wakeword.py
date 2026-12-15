"""必退唤醒词落地一致性测试。

校验唤醒词注册面与策略数值的一致性：
- AGENTS.md §3 注册表包含「必退」且 §1.2 计数为八个（2026-12-13 全跑注销批次后）；
- AGENTS.md §3 注册句不含「全跑」（注销回归防护）；
- docs_registry.json 登记两份新文档且状态 active；
- document_retirement_policy.json 宽限期两档为 14、redirect_stub 保持 90、观察期参数为 3；
- docs/README.md §4 已登记必退主题行。
"""

import json
import pathlib

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]


def _read(rel: str) -> str:
    return (REPO_ROOT / rel).read_text(encoding="utf-8")


def _registry_docs() -> list:
    data = json.loads(_read("docs/agents/quality/docs_registry.json"))
    return data["documents"]


def test_agents_md_registers_bitui():
    agents = _read("AGENTS.md")
    assert "必退" in agents, "AGENTS.md §3 注册表缺少「必退」"
    assert "八个双字唤醒词" in agents, "AGENTS.md §1.2 唤醒词计数未更新为八个"
    assert "全跑`（end-to-end F0–F7 chain）" not in agents, "AGENTS.md §3 注册句仍含已注销的「全跑」"
    assert "bitui-retirement-pipeline.md" in agents, "AGENTS.md 缺少必退全文入口指针"


def test_registry_entries_active():
    docs = {d["path"]: d for d in _registry_docs()}
    for path in (
        "docs/agents/prompts/wake-words/bitui-retirement-pipeline.md",
        "docs/agents/retirement-coverage-ledger.md",
    ):
        assert path in docs, f"registry 未登记：{path}"
        assert docs[path]["status"] == "active", f"{path} 状态非 active"


def test_policy_grace_periods_and_notice():
    policy = json.loads(_read("docs/agents/quality/document_retirement_policy.json"))
    grace = policy["grace_periods_days"]
    assert grace["deprecate_to_archive"] == 14, "deprecate_to_archive 应为 14"
    assert grace["archive_to_delete"] == 14, "archive_to_delete 应为 14"
    assert grace["redirect_stub_retention"] == 90, "redirect_stub_retention 应保持 90（SSOT §6.2 绑定）"
    assert grace["pre_archive_notice_days"] == 3, "pre_archive_notice_days 应为 3"


def test_readme_s4_has_bitui_rows():
    readme = _read("docs/README.md")
    assert "必退" in readme, "docs/README.md §4 缺少必退主题行"
    assert "bitui-retirement-pipeline.md" in readme, "docs/README.md §4 缺少必退全文路径"
    assert "retirement-coverage-ledger.md" in readme, "docs/README.md §4 缺少退役台账路径"


def test_full_prompt_and_authority_exist():
    assert (REPO_ROOT / "docs/agents/prompts/wake-words/bitui-retirement-pipeline.md").is_file()
    assert (REPO_ROOT / "docs/agents/document-retirement-policy.md").is_file()
