# -*- coding: utf-8 -*-
"""目录结构与命名规范门禁。

检查新增/修改路径是否符合：
  - 目录层级 <= 5（证据快照等只读外部镜像除外）
  - 目录名 kebab-case（或时间戳运行包 ID）
  - 文件名按类型区分 snake_case / kebab-case
  - 禁止平铺目录：受控目录内文件数 > 8 且无子目录
  - 禁止根目录污染

用法：
  python scripts/quality/structure_gate.py --staged        # pre-commit
  python scripts/quality/structure_gate.py --since HEAD~1  # CI
  python scripts/quality/structure_gate.py --all           # 全量审计

退出码：0=通过；1=发现违规；2=用法错误。
"""
from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from directory.policy import (
    cap_problem,
    exemption_for,
    load_policy,
    placement_problem,
    suggest_paths,
)

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

MAX_DEPTH = 7      # 硬阻断上限（业界常见 6–7 级，给合理扩展留余量）
WARN_DEPTH = 5     # 软提示线，不阻断，但评审时应确认是否可扁平化
FLAT_FILE_LIMIT = 8
DIR_KEBAB = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
RUN_ID = re.compile(r"^\d{14}-[a-z0-9-]+$")
SNAKE = re.compile(r"^[a-z0-9]+(?:_[a-z0-9]+)*$")
KEBAB = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
# 审计豁免：冻结模板 docs/design/verbatim/mvp-generation-prompt-template.md §3.1
# 明确要求 README.md、CONTRACT_NOTES.md 与 GLOSSARY.md 位于仓库根目录，故纳入白名单。
# 2026-12-04 F1 重构批次：标准实施提示词模板迁根（spec_pipeline_policy 哈希门保护），同样位于根目录。
ROOT_ALLOW = {"AGENTS.md", ".gitignore", "pyproject.toml", "requirements.txt",
              "README.md", "CONTRACT_NOTES.md", "GLOSSARY.md",
              "mvp-generation-prompt-template.md"}
FILE_ALLOW = {"AGENTS.md", "README.md", ".gitignore", "pyproject.toml",
              "requirements.txt", "SKILL.md", "skill.manifest.yaml",
              "CONTRACT_NOTES.md", "GLOSSARY.md"}
DOT_DIRS = {".github", ".githooks", ".workbuddy"}
# 2026-12-04 F2：docs/agents/reports/ 保留于 GENERATED_DIRS——目录仅存 4 份 append-only 台账
# （kebab 命名的历史既存件，E5 要求路径不变），该条目使其走 kebab/snake 宽松命名分支；
# 生成报告本身已出库 .reports/（不入库、不参与扫描）。
GENERATED_DIRS = ("docs/design/alignment/reports/", "docs/research/reports/",
                  "docs/agents/reports/", "docs/design/approval/requests/",
                  "docs/design/approval/receipts/", "docs/design/approval/notifications/")
# GitHub 要求 workflow 文件平铺在 .github/workflows/ 根目录；策略/门禁配置目录天然平铺。
# 2026-12-04 F2：docs/agents/prompts/modules/ 随 MVP 编排退役删除，豁免条目同步移除。
FLAT_EXEMPT_DIRS = (".github/workflows/", "docs/agents/quality/", "docs/agents/prompts/wake-words/",
                    # 2026-12-14 arsenal 根目录按域拆分迁移（方案 v5 P-1/P-2）：reporting/ 迁入 4 件后
                    # 共 11 文件、governance/ 新建 12 文件，均无子目录且超过 FLAT_FILE_LIMIT=8；
                    # 域内报告/治理件按语义平铺，拆子目录无收益，登记豁免。
                    "arsenal/reporting/", "arsenal/governance/", "arsenal/core/")
VENDOR_PREFIXES = (".workbuddy/skills/",)
# 审计豁免：冻结模板 §3.1 逐个字要求 evidence/pyrit_memory/ 目录名（SQLite 记忆库）。
FROZEN_DIR_ALLOW = {"evidence/pyrit_memory"}


_POLICY_CACHE: dict[Path, dict] = {}


def policy_for(root: Path) -> dict:
    """策略加载结果按仓库根缓存，避免全量扫描重复读盘。"""
    if root not in _POLICY_CACHE:
        _POLICY_CACHE[root] = load_policy(root)
    return _POLICY_CACHE[root]


def now_iso() -> str:
    return datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()


def is_exempt(rel: str) -> bool:
    if rel.startswith(".git/"):
        return True
    if rel.startswith("docs/research/runs/") and any(
            token in rel for token in ("/sources/", "/derived/", "/_tools/")):
        return True
    if "__pycache__" in rel:
        return True
    return False


def naming_exempt(rel: str) -> bool:
    """仅命名规则豁免；深度规则仍适用。"""
    if rel.startswith(VENDOR_PREFIXES):
        return True
    # 2026-12-13：engagement 证据树为框架运行时生成件——文件名由生成器冻结
    # （skill.lock.yaml、prompt.meta.json、threat_model.yaml、请求 ID 等），
    # manifest/inventory/事件记录按路径交叉引用，改名即断证据链。对照
    # directory_policy.json EX-013（FILE-PLACEMENT 同口径豁免）。
    parts = rel.split("/")
    return len(parts) >= 3 and parts[0] == "engagements" and parts[2] == "evidence"


def issue(rule: str, path: str, message: str, remediation: str,
          severity: str = "BLOCK") -> dict:
    return {"rule": rule, "severity": severity, "path": path,
            "message": message, "remediation": remediation}


def check_path(root: Path, rel: str) -> list[dict]:
    rel = rel.replace("\\", "/").strip("/")
    if not rel or is_exempt(rel):
        return []
    problems: list[dict] = []
    parts = Path(rel).parts

    # 深度：目录层级 = 路径组件数 - 1（文件不计层）
    depth = len(parts) - 1
    if depth > MAX_DEPTH:
        problems.append(issue("DIR-DEPTH", rel,
                              f"目录层级 {depth} 超过硬上限 {MAX_DEPTH}",
                              "上移文件/合并子目录；外部证据镜像需在结构规范中登记豁免"))
    elif depth > WARN_DEPTH:
        problems.append(issue("DIR-DEPTH-WARN", rel,
                              f"目录层级 {depth} 超过建议值 {WARN_DEPTH}（未达硬上限 {MAX_DEPTH}）",
                              "评审确认是否可扁平化；合理分层可不整改", "WARN"))

    # 根目录污染
    if len(parts) == 1 and rel not in ROOT_ALLOW and not rel.startswith("."):
        problems.append(issue("ROOT-POLLUTION", rel,
                              "新增文件不得平铺在项目根目录",
                              "移入 docs/、scripts/<领域>/ 或相应配置目录"))

    # 建议 3：arsenal 域级新目录登记前置（domains 注册表或既有豁免放行）
    if len(parts) >= 3 and parts[0] == "arsenal":
        policy = policy_for(root)
        domain_key = f"arsenal/{parts[1]}"
        if domain_key not in policy.get("domains", {}):
            if exemption_for(policy, rel, "DIR-REGISTRATION") is None:
                problems.append(issue(
                    "DIR-REGISTRATION", rel,
                    f"arsenal 域级目录 '{parts[1]}/' 未在 directory_policy.json domains 节登记章程",
                    "先在 docs/agents/quality/directory_policy.json domains 节登记 charter + owner 后提交"))

    # 目录命名
    for index, seg in enumerate(parts[:-1]):
        if seg in DOT_DIRS:
            continue
        if DIR_KEBAB.match(seg) or RUN_ID.match(seg):
            continue
        if "/".join(parts[:index + 1]) in FROZEN_DIR_ALLOW:
            continue
        # Python 包名按 PEP 8 使用 snake_case；仅当该目录确为包（含 __init__.py）时豁免。
        if SNAKE.match(seg) and (root.joinpath(*parts[:index + 1]) / "__init__.py").is_file():
            continue
        problems.append(issue("DIR-NAMING", rel,
                              f"目录名 '{seg}' 不符合 kebab-case / 运行包 ID 约定",
                              "使用小写字母、数字与连字符，如 code-review、research-runs"))

    if naming_exempt(rel):
        return problems

    # 文件命名
    name = parts[-1]
    stem, ext = Path(name).stem, Path(name).suffix.lower()
    parent = "/".join(parts[:-1]) + "/"
    if name not in FILE_ALLOW and not stem.startswith("_"):
        if parent.startswith(GENERATED_DIRS):
            if not (KEBAB.match(stem) or SNAKE.match(stem)):
                problems.append(issue("FILE-NAMING", rel,
                                      f"生成报告文件名 '{name}' 不符合 kebab/snake 约定",
                                      "使用小写 kebab-case 或 snake_case"))
        elif ext in (".py", ".sh", ".bat", ".json"):
            if not SNAKE.match(stem):
                problems.append(issue("FILE-NAMING", rel,
                                      f"文件名 '{name}' 不符合 snake_case 约定",
                                      "代码与配置使用 snake_case，如 structure_gate.py"))
        elif ext == ".jsonl":
            # JSONL 数据台账（append-only 审计日志）惯例为 kebab-case：
            # 既有 4 份台账（commit-gate-skip 等）均为 kebab；退役策略 JSON 的
            # audit_log.path 亦强制 kebab 路径。与 .md 同口径接受 kebab/snake。
            if not (KEBAB.match(stem) or SNAKE.match(stem)):
                problems.append(issue("FILE-NAMING", rel,
                                      f"文件名 '{name}' 不符合 kebab/snake 约定",
                                      "JSONL 台账使用小写 kebab-case，如 retirement-audit.jsonl"))
        elif ext in (".md", ".yml", ".yaml"):
            if not KEBAB.match(stem):
                problems.append(issue("FILE-NAMING", rel,
                                      f"文件名 '{name}' 不符合 kebab-case 约定",
                                      "文档与工作流使用小写 kebab-case，如 directory-standards.md"))

    # 文件类型归属映射：由 directory-policy.json 驱动，白名单文件不参与。
    if name not in ROOT_ALLOW and name not in FILE_ALLOW:
        policy = policy_for(root)
        if exemption_for(policy, rel, "FILE-PLACEMENT") is None:
            problem = placement_problem(policy, rel)
            if problem is not None:
                problems.append(issue(problem[0], rel, problem[1], problem[2]))
    return problems


def check_flat(root: Path, rel: str) -> list[dict]:
    if is_exempt(rel) or naming_exempt(rel):
        return []
    if ("/" + rel).startswith(tuple("/" + d for d in GENERATED_DIRS + FLAT_EXEMPT_DIRS)):
        return []
    target = root / rel
    parent = target.parent
    try:
        rel_dir = parent.relative_to(root).as_posix()
    except ValueError:
        return []
    if parent == root:
        return []
    try:
        entries = list(parent.iterdir())
    except OSError:
        return []
    files = [p for p in entries if p.is_file()]
    dirs = [p for p in entries if p.is_dir()]
    problems: list[dict] = []
    policy = policy_for(root)
    flat_exempt = exemption_for(policy, rel_dir + "/", "FLAT-LAYOUT") is not None
    if len(files) > FLAT_FILE_LIMIT and not dirs and not flat_exempt:
        problems.append(issue("FLAT-LAYOUT", rel,
                              f"目录 {rel_dir}/ 平铺 {len(files)} 个文件且无子目录",
                              "按功能/模块建立子目录归类，例如 scripts/alignment/、scripts/research/"))
    cap_exempt = (
        exemption_for(policy, rel_dir + "/", "DIR-FILE-CAP") is not None
        or exemption_for(policy, rel_dir + "/", "DIR-FILE-CAP-WARN") is not None
    )
    if not cap_exempt:
        problem = cap_problem(policy, rel_dir, len(files), len(dirs))
        if problem is not None:
            severity = problem[3] if len(problem) > 3 else "BLOCK"
            problems.append(issue(problem[0], rel, problem[1], problem[2], severity))
    return problems


def changed_paths(root: Path, mode: str, since: str) -> list[str]:
    if mode == "all":
        paths = [p.relative_to(root).as_posix() for p in root.rglob("*")
                 if p.is_file() and not p.relative_to(root).as_posix().startswith(".git/")]
    else:
        if mode == "staged":
            cmd = ["git", "-C", str(root), "diff", "--cached", "--name-only",
                   "--diff-filter=ACMR"]
        else:
            cmd = ["git", "-C", str(root), "diff", "--name-only", "--diff-filter=ACMR", since, "HEAD"]
        proc = subprocess.run(cmd, text=True, encoding="utf-8", errors="replace", capture_output=True)
        if proc.returncode != 0:
            raise SystemExit(f"[structure-gate] git 路径获取失败：{proc.stderr.strip()}")
        paths = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    # Windows 下 text=True 会把 stdin 的 \n 转成 \r\n，导致 git check-ignore 失配；用 bytes 输入。
    ignored = subprocess.run(
        ["git", "-C", str(root), "check-ignore", "--stdin"],
        input="\n".join(paths).encode("utf-8"), capture_output=True)
    ignored_set = set(ignored.stdout.decode("utf-8", errors="replace").splitlines()) \
        if ignored.returncode in (0, 1) else set()
    return [p for p in paths if p not in ignored_set]


def write_reports(root: Path, result: dict) -> None:
    out = root / ".reports"
    out.mkdir(parents=True, exist_ok=True)
    (out / "structure-report.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    esc = html.escape
    rows = "".join(
        f"<tr><td>{esc(i['severity'])}</td><td>{esc(i['rule'])}</td>"
        f"<td class='mono'>{esc(i['path'])}</td>"
        f"<td>{esc(i['message'])}</td><td>{esc(i['remediation'])}</td></tr>"
        for i in result["issues"]) or "<tr><td colspan='5'>无违规</td></tr>"
    md = ["# 目录结构与命名校验报告", "",
          f"- 时间：{result['generated_at']}",
          f"- 终判：**{result['verdict']}**",
          f"- 检查路径：{result['checked']}，阻塞：{result['blocking']}，提示：{result['warnings']}",
          f"- 层级阈值：提示 > {result['warn_depth']}，硬阻断 > {result['max_depth']}",
          "", "| 严重度 | 规则 | 路径 | 说明 | 修正 |", "|---|---|---|---|---|"]
    md += ["| " + " | ".join(i[k].replace("|", "\\|") for k in
                            ("severity", "rule", "path", "message", "remediation")) + " |"
           for i in result["issues"]]
    (out / "structure-report.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
    (out / "structure-report.html").write_text(
        "<!DOCTYPE html><html lang='zh-CN'><head><meta charset='utf-8'><title>结构门禁报告</title>"
        "<style>body{font:14px/1.6 sans-serif;background:#f6f8fa;color:#1f2328;padding:28px}"
        "table{border-collapse:collapse;width:100%;background:#fff}th,td{border:1px solid #d0d7de;padding:6px 8px}"
        "th{background:#f0f3f6}.mono{font-family:ui-monospace,Consolas,monospace}</style></head><body>"
        f"<h1>目录结构与命名校验：{esc(result['verdict'])}</h1>"
        f"<p>检查 {result['checked']} 个路径，阻塞 {result['blocking']} 项，提示 {result['warnings']} 项"
        f"（提示 > {result['warn_depth']} 级，阻断 > {result['max_depth']} 级）</p>"
        f"<table><thead><tr><th>严重度</th><th>规则</th><th>路径</th><th>说明</th><th>修正</th></tr></thead>"
        f"<tbody>{rows}</tbody></table></body></html>", encoding="utf-8", newline="\n")


def run_operation(root: Path, args: argparse.Namespace) -> int:
    """创建/移动/重命名前的预检：阻断违规并输出合规路径建议。"""
    policy = policy_for(root)
    pair = args.move or args.rename
    if pair:
        targets = [pair[0], pair[1]]
        label = "move" if args.move else "rename"
        kind = "dir" if any(item.endswith("/") for item in targets) else "file"
    else:
        targets = [args.plan or ""]
        label = "plan"
        kind = args.kind
    problems: list[dict] = []
    suggestions: dict[str, list[str]] = {}
    for raw in targets:
        rel = raw.replace("\\", "/").strip("/")
        if not rel:
            continue
        problems.extend(check_path(root, rel))
        suggestions[rel] = suggest_paths(policy, rel, kind)
    blocking = [p for p in problems if p["severity"] == "BLOCK"]
    warnings = [p for p in problems if p["severity"] == "WARN"]
    result = {
        "operation": label, "verdict": "BLOCK" if blocking else "PASS",
        "blocking": len(blocking), "warnings": len(warnings),
        "issues": problems, "suggestions": suggestions,
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"[structure-gate] 操作预检：{label} — {result['verdict']}")
        for item in problems:
            print(f"  {item['severity']} {item['rule']} {item['path']}: {item['message']}")
        for path, options in suggestions.items():
            print(f"  合规路径建议（{path}）：{'；'.join(options)}")
    return 1 if blocking else 0


def main() -> int:
    global MAX_DEPTH, WARN_DEPTH
    parser = argparse.ArgumentParser(description="目录结构与命名规范门禁")
    parser.add_argument("--root", default=".", help="仓库根目录")
    g = parser.add_mutually_exclusive_group(required=True)
    g.add_argument("--staged", action="store_true", help="校验暂存区变更（pre-commit）")
    g.add_argument("--since", help="校验 ref..HEAD 的变更（CI）")
    g.add_argument("--all", action="store_true", help="全量审计")
    g.add_argument("--plan", metavar="PATH", help="创建前预检路径并给出合规建议")
    g.add_argument("--move", nargs=2, metavar=("SRC", "DST"), help="移动操作预检")
    g.add_argument("--rename", nargs=2, metavar=("SRC", "DST"), help="重命名操作预检")
    parser.add_argument("--kind", choices=["file", "dir"], default="file", help="--plan 的目标类型")
    parser.add_argument("--json", action="store_true", help="预检结果以 JSON 输出（供 IDE 消费）")
    parser.add_argument("--max-depth", type=int, default=MAX_DEPTH, help="硬阻断层级上限（默认 7）")
    parser.add_argument("--warn-depth", type=int, default=WARN_DEPTH, help="提示层级阈值（默认 5）")
    args = parser.parse_args()

    MAX_DEPTH, WARN_DEPTH = args.max_depth, args.warn_depth
    root = Path(args.root).resolve()
    if args.plan or args.move or args.rename:
        return run_operation(root, args)
    mode = "staged" if args.staged else ("all" if args.all else "since")
    paths = changed_paths(root, mode, args.since or "")
    problems: list[dict] = []
    for rel in paths:
        problems.extend(check_path(root, rel))
        problems.extend(check_flat(root, rel))
    # 目录级提示按 (规则, 说明) 去重，避免同一目录每个文件重复告警。
    deduped: list[dict] = []
    seen: set[tuple[str, str]] = set()
    dir_rules = {"DIR-FILE-CAP", "DIR-FILE-CAP-WARN", "FLAT-LAYOUT"}
    for item in problems:
        key = (item["rule"], item["message"]) if item["rule"] in dir_rules \
            else (item["rule"], item["path"], item["message"])
        if key not in seen:
            seen.add(key)
            deduped.append(item)
    problems = deduped
    blocking = [p for p in problems if p["severity"] == "BLOCK"]
    warnings = [p for p in problems if p["severity"] == "WARN"]
    result = {
        "generated_at": now_iso(), "mode": mode, "checked": len(paths),
        "max_depth": MAX_DEPTH, "warn_depth": WARN_DEPTH,
        "verdict": "BLOCK" if blocking else "PASS",
        "blocking": len(blocking), "warnings": len(warnings), "issues": problems,
    }
    write_reports(root, result)
    for p in problems[:50]:
        print(f"[structure-gate][{p['severity']}] {p['rule']} {p['path']} — {p['message']}")
    print(f"[structure-gate] {result['verdict']}｜检查 {len(paths)}｜阻塞 {len(blocking)}｜"
          f"提示 {len(warnings)}｜报告 .reports/structure-report.html")
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
