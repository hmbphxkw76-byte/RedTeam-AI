#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""远端 GitHub 保护策略的幂等应用与审计（分支保护 + 版本标签 ruleset）。

退出码：0=通过；1=策略不符/应用失败；2=用法/前置条件错误。

用法：
  python scripts/branching/apply_remote_policy.py --root . --check
  python scripts/branching/apply_remote_policy.py --root . --apply
  python scripts/branching/apply_remote_policy.py --root . --fixture <path>

`--fixture` 为离线审计模式：从本地 JSON 读取远端现状，不调用 gh、不写远端。
文件结构：{"branch": <分支保护响应或 null>, "rulesets": [<ruleset 详情>, ...]}。
与 `--apply` 互斥，退出码语义与 `--check` 一致。
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

POLICY_REL = "docs/agents/branching/branch_policy.json"
REPORT_DIR = "docs/agents/reports"


def now_iso() -> str:
    return datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()


def load_policy(root: Path) -> dict:
    try:
        return json.loads((root / POLICY_REL).read_text(encoding="utf-8"))
    except Exception as exc:
        raise SystemExit(f"[remote-policy] 策略读取失败：{exc}")


def gh(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["gh", *args], text=True, encoding="utf-8",
                          errors="replace", capture_output=True)


def gh_json(*args: str) -> tuple[object | None, str, int]:
    proc = gh(*args)
    if proc.returncode != 0:
        return None, proc.stderr.strip(), proc.returncode
    if not proc.stdout.strip():
        return None, "", 0
    try:
        return json.loads(proc.stdout), "", 0
    except json.JSONDecodeError as exc:
        return None, str(exc), 2


def gh_body(method: str, endpoint: str, body: dict) -> tuple[bool, str]:
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", encoding="utf-8",
                                     delete=False) as tmp:
        json.dump(body, tmp, ensure_ascii=False)
        path = tmp.name
    try:
        proc = gh("api", "--method", method, endpoint, "--input", path)
    finally:
        Path(path).unlink(missing_ok=True)
    return proc.returncode == 0, proc.stderr.strip() or proc.stdout.strip()


def branch_body(policy: dict) -> dict:
    return {
        "required_status_checks": {
            "strict": True,
            "contexts": list(policy["required_checks"]),
        },
        "enforce_admins": bool(policy["enforce_admins"]),
        "required_pull_request_reviews": {
            "dismiss_stale_reviews": True,
            "require_code_owner_reviews": False,
            "required_approving_review_count": int(policy["required_approving_reviews"]),
            "require_last_push_approval": False,
        },
        "restrictions": None,
        "allow_force_pushes": not bool(policy["block_force_pushes"]),
        "allow_deletions": not bool(policy["block_branch_deletion"]),
        "required_linear_history": bool(policy["required_linear_history"]),
        "required_conversation_resolution": bool(policy["required_conversation_resolution"]),
        "block_creations": False,
        "lock_branch": False,
        "allow_fork_sync": False,
    }


def ruleset_body(policy: dict) -> dict:
    return {
        "name": policy["ruleset_name"],
        "target": "tag",
        "enforcement": "active",
        "bypass_actors": [],
        "conditions": {
            "ref_name": {
                "exclude": [],
                "include": [f"refs/tags/{policy['release_tag_glob']}"],
            }
        },
        "rules": [
            {"type": "deletion"},
            {"type": "non_fast_forward"},
        ],
    }


def wip_ruleset_body(policy: dict) -> dict:
    return {
        "name": policy["wip_ruleset_name"],
        "target": "branch",
        "enforcement": "active",
        "bypass_actors": [],
        "conditions": {
            "ref_name": {
                "exclude": [],
                "include": ["refs/heads/wip/*"],
            }
        },
        "rules": [
            {"type": "creation"},
            {"type": "deletion"},
            {"type": "non_fast_forward"},
        ],
    }


def repo_body(policy: dict) -> dict:
    return {
        "allow_merge_commit": False,
        "allow_squash_merge": True,
        "allow_rebase_merge": True,
        "delete_branch_on_merge": bool(policy["auto_delete_merged_branches"]),
    }


def check_branch(actual: dict | None, desired: dict) -> list[str]:
    issues: list[str] = []
    if not actual:
        return ["分支保护未配置"]
    checks = actual.get("required_status_checks") or {}
    if checks.get("strict") is not True:
        issues.append("未启用合并前分支最新（strict）")
    have = set(checks.get("contexts") or [])
    for ctx in desired["required_status_checks"]["contexts"]:
        if ctx not in have:
            issues.append(f"缺少必需检查：{ctx}")
    if actual.get("enforce_admins", {}).get("enabled") is not desired["enforce_admins"]:
        issues.append("enforce_admins 不一致")
    pr = actual.get("required_pull_request_reviews") or {}
    if pr.get("required_approving_review_count", 0) < desired[
            "required_pull_request_reviews"]["required_approving_review_count"]:
        issues.append("未要求审核批准")
    if actual.get("allow_force_pushes", {}).get("enabled", False):
        issues.append("仍允许强制推送")
    if actual.get("allow_deletions", {}).get("enabled", False):
        issues.append("仍允许删除分支")
    if not actual.get("required_linear_history", {}).get("enabled", False):
        issues.append("未启用线性历史")
    return issues


def check_ruleset(actual: dict | None, desired: dict) -> list[str]:
    if not actual:
        return ["版本标签 ruleset 未配置"]
    issues: list[str] = []
    if actual.get("enforcement") != "active":
        issues.append("ruleset 未启用")
    include = ((actual.get("conditions") or {}).get("ref_name") or {}).get("include") or []
    if f"refs/tags/{desired['conditions']['ref_name']['include'][0].removeprefix('refs/tags/')}" \
            not in include:
        issues.append("ruleset 未覆盖版本标签模式")
    types = {r.get("type") for r in actual.get("rules", [])}
    for needed in ("deletion", "non_fast_forward"):
        if needed not in types:
            issues.append(f"ruleset 缺少规则：{needed}")
    if actual.get("bypass_actors"):
        issues.append("ruleset 存在绕过主体")
    return issues


def check_wip_ruleset(actual: dict | None, desired: dict) -> list[str]:
    if not actual:
        return ["wip 远端隔离 ruleset 未配置"]
    issues: list[str] = []
    if actual.get("enforcement") != "active":
        issues.append("wip ruleset 未启用")
    include = ((actual.get("conditions") or {}).get("ref_name") or {}).get("include") or []
    if "refs/heads/wip/*" not in include:
        issues.append("wip ruleset 未覆盖 refs/heads/wip/*")
    types = {r.get("type") for r in actual.get("rules", [])}
    for needed in ("creation", "deletion", "non_fast_forward"):
        if needed not in types:
            issues.append(f"wip ruleset 缺少规则：{needed}")
    if actual.get("bypass_actors"):
        issues.append("wip ruleset 存在绕过主体")
    return issues


def emit(root: Path, verdict: str, checks: list[dict]) -> None:
    out = root / REPORT_DIR
    out.mkdir(parents=True, exist_ok=True)
    payload = {"generated_at": now_iso(), "kind": "remote-policy", "verdict": verdict,
               "checks": checks}
    (out / "remote-policy-report.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# 远端保护策略报告", "", f"- 时间：{payload['generated_at']}",
             f"- 终判：{verdict}", "", "| 结果 | 检查项 | 说明 |", "|---|---|---|"]
    lines += [f"| {'PASS' if c['ok'] else 'FAIL'} | {c['name']} | {c['detail']} |" for c in checks]
    (out / "remote-policy-report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def finish(root: Path, policy: dict, actual_branch: dict | None,
           tag_match: dict | None, wip_match: dict | None) -> int:
    """对已取得的远端现状做判定、落报告并返回退出码。"""
    branch_issues = check_branch(actual_branch, branch_body(policy))
    tag_issues = check_ruleset(tag_match, ruleset_body(policy))
    wip_issues = check_wip_ruleset(wip_match, wip_ruleset_body(policy))
    checks = [
        {"name": f"branch-protection:{policy['default_branch']}", "ok": not branch_issues,
         "detail": "；".join(branch_issues) or "仅 PR 合并、必需检查、禁强推/删除、含管理员"},
        {"name": f"tag-ruleset:{policy['ruleset_name']}", "ok": not tag_issues,
         "detail": "；".join(tag_issues) or "版本标签禁删除、禁改写，无绕过主体"},
        {"name": f"wip-ruleset:{policy['wip_ruleset_name']}", "ok": not wip_issues,
         "detail": "；".join(wip_issues) or "wip/* 远端创建被阻断，无绕过主体"},
    ]
    verdict = "PASS" if all(c["ok"] for c in checks) else "BLOCK"
    emit(root, verdict, checks)
    for c in checks:
        print(f"[remote-policy] {c['name']}: {'PASS' if c['ok'] else c['detail']}")
    return 0 if verdict == "PASS" else 1


def run_fixture(root: Path, policy: dict, path: Path) -> int:
    """离线判定：不触碰远端，仅按本地快照审计。"""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("顶层必须是 JSON 对象")
    except Exception as exc:
        print(f"[remote-policy] fixture 读取失败：{exc}", file=sys.stderr)
        return 2
    rulesets = data.get("rulesets") or []
    if not isinstance(rulesets, list):
        print("[remote-policy] fixture 的 rulesets 必须是数组", file=sys.stderr)
        return 2
    rulesets = [r for r in rulesets if isinstance(r, dict)]
    tag_match = next((r for r in rulesets if r.get("name") == policy["ruleset_name"]), None)
    wip_match = next((r for r in rulesets if r.get("name") == policy["wip_ruleset_name"]), None)
    branch = data.get("branch")
    print(f"[remote-policy] fixture 模式（离线，不访问远端）：{path}")
    return finish(root, policy, branch, tag_match, wip_match)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".", help="仓库根目录")
    grp = ap.add_mutually_exclusive_group(required=True)
    grp.add_argument("--check", action="store_true", help="只审计，不修改远端")
    grp.add_argument("--apply", action="store_true", help="幂等应用后再审计")
    grp.add_argument("--fixture", metavar="PATH",
                     help="离线审计：从本地 JSON 读取远端现状，不调用 gh")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    policy = load_policy(root)
    if args.fixture:
        return run_fixture(root, policy, Path(args.fixture))
    if gh("--version").returncode != 0:
        print("[remote-policy] 需要 GitHub CLI（gh）并完成认证", file=sys.stderr)
        return 2

    slug_proc = gh("repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner")
    slug = slug_proc.stdout.strip()
    if slug_proc.returncode != 0 or not slug:
        print(f"[remote-policy] 无法获取仓库标识：{slug_proc.stderr.strip()}", file=sys.stderr)
        return 2

    branch = policy["default_branch"]
    desired_branch = branch_body(policy)
    desired_ruleset = ruleset_body(policy)
    desired_wip = wip_ruleset_body(policy)
    ep = f"repos/{slug}/branches/{branch}/protection"

    if args.apply:
        ok, detail = gh_body("PUT", ep, desired_branch)
        if not ok:
            print(f"[remote-policy] 分支保护应用失败：{detail}", file=sys.stderr)
            return 1
        gh_body("PATCH", f"repos/{slug}", repo_body(policy))

    actual_branch, err, code = gh_json("api", ep)
    if code != 0 and "404" not in err:
        print(f"[remote-policy] 分支保护读取失败：{err}", file=sys.stderr)
        return 1
    if code != 0:
        actual_branch = None

    sets, err, code = gh_json("api", f"repos/{slug}/rulesets")
    if code != 0:
        print(f"[remote-policy] ruleset 读取失败：{err}", file=sys.stderr)
        return 1
    rulesets = sets if isinstance(sets, list) else []
    match = next((r for r in rulesets if r.get("name") == policy["ruleset_name"]), None)

    if args.apply:
        for name, body in ((policy["ruleset_name"], desired_ruleset),
                           (policy["wip_ruleset_name"], desired_wip)):
            existing = next((r for r in rulesets if r.get("name") == name), None)
            if existing and existing.get("id"):
                ok, detail = gh_body("PUT", f"repos/{slug}/rulesets/{existing['id']}", body)
            else:
                ok, detail = gh_body("POST", f"repos/{slug}/rulesets", body)
            if not ok:
                print(f"[remote-policy] ruleset {name} 应用失败：{detail}", file=sys.stderr)
                return 1
        sets, _, _ = gh_json("api", f"repos/{slug}/rulesets")
        rulesets = sets if isinstance(sets, list) else []
        match = next((r for r in rulesets if r.get("name") == policy["ruleset_name"]), None)

    if match and match.get("id"):
        detail_obj, detail_err, detail_code = gh_json(
            "api", f"repos/{slug}/rulesets/{match['id']}")
        if detail_code == 0 and isinstance(detail_obj, dict):
            match = detail_obj
        else:
            print(f"[remote-policy] ruleset 详情读取失败：{detail_err}", file=sys.stderr)
            return 1

    wip_match = next((r for r in rulesets if r.get("name") == policy["wip_ruleset_name"]), None)
    if wip_match and wip_match.get("id"):
        detail_obj, detail_err, detail_code = gh_json(
            "api", f"repos/{slug}/rulesets/{wip_match['id']}")
        if detail_code == 0 and isinstance(detail_obj, dict):
            wip_match = detail_obj
        else:
            print(f"[remote-policy] wip ruleset 详情读取失败：{detail_err}", file=sys.stderr)
            return 1
    return finish(root, policy, actual_branch, match, wip_match)


if __name__ == "__main__":
    raise SystemExit(main())
