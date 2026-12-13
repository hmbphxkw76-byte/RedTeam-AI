#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分层提交前置门禁编排器（Git Hooks 与 CI 共用）。

配置：docs/agents/quality/commit_gate_policy.json
退出码：0=允许提交；1=拦截；2=用法/配置错误。

模式：
  run --stage pre-commit          校验暂存区（本地 pre-commit 钩子）
  run --range BASE..HEAD          校验提交区间（pre-push 与 CI）
  commit-message --file PATH      校验提交信息（commit-msg 钩子）
  explain --rule RULE             输出规则修复指引
  audit                           查看带审计的跳过记录
"""
from __future__ import annotations

import argparse
import ast
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

POLICY_REL = "docs/agents/quality/commit_gate_policy.json"
REPORT_DIR = ".reports"
SCRIPTS = Path(__file__).resolve().parent
BRANCH_SCRIPTS = SCRIPTS.parent / "branching"


def now_iso() -> str:
    return datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()


def load_policy(root: Path) -> dict:
    try:
        return json.loads((root / POLICY_REL).read_text(encoding="utf-8"))
    except Exception as exc:
        raise SystemExit(f"[commit-gate] 配置读取失败：{exc}")


def git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *args], text=True,
                          encoding="utf-8", errors="replace", capture_output=True)


def matches(path: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatch(path, p) for p in patterns)


def under_paths(path: str, prefixes: list[str]) -> bool:
    return any(path.startswith(p) for p in prefixes)


def is_excluded(path: str, policy: dict) -> bool:
    return matches(path, policy.get("scan_excludes", []))


def classify(path: str, policy: dict) -> set[str]:
    rules: set[str] = set()
    for spec in policy["file_types"].values():
        if matches(path, spec["patterns"]):
            rules.update(spec["rules"])
    return rules


def read_staged(root: Path, path: str) -> bytes:
    proc = git(root, "show", f":{path}")
    return proc.stdout.encode("utf-8", errors="replace") if proc.returncode == 0 else b""


def read_working(root: Path, path: str) -> bytes:
    target = root / path
    return target.read_bytes() if target.is_file() else b""


def decode(data: bytes) -> str:
    return data.decode("utf-8", errors="replace")


# ---------- 可单测的纯规则函数 ----------

def trailing_whitespace(text: str) -> list[int]:
    return [i for i, line in enumerate(text.splitlines(), 1)
            if line != line.rstrip(" \t")]


def conflict_markers(text: str) -> list[int]:
    return [i for i, line in enumerate(text.splitlines(), 1)
            if line.startswith(("<<<<<<<", "=======", ">>>>>>>"))]


def has_final_newline(text: str) -> bool:
    return not text or text.endswith("\n")


def python_syntax(source: str, name: str = "<staged>") -> str | None:
    try:
        compile(source, name, "exec")
    except SyntaxError as exc:
        return f"{exc.lineno or 0}:{exc.offset or 0} {exc.msg}"
    return None


def python_style(text: str, max_len: int) -> list[str]:
    issues: list[str] = []
    for idx, line in enumerate(text.splitlines(), 1):
        if len(line) > max_len:
            issues.append(f"{idx}: 行宽 {len(line)} 超过 {max_len}")
        if line.startswith("\t"):
            issues.append(f"{idx}: Python 禁止使用 Tab 缩进")
    return issues


def json_valid(text: str) -> str | None:
    try:
        json.loads(text)
    except Exception as exc:
        return str(exc)
    return None


def yaml_basic(text: str) -> list[str]:
    issues: list[str] = []
    for idx, line in enumerate(text.splitlines(), 1):
        if line.startswith("\t"):
            issues.append(f"{idx}: YAML 缩进禁止使用 Tab")
        if re.match(r"^\s*-\s+\S", line) and "  -" in line[:2]:
            issues.append(f"{idx}: 列表缩进不一致")
    if re.search(r"^\s*:\s*$", text, re.M):
        issues.append("存在空键映射")
    return issues


def md_fence_balanced(text: str) -> bool:
    return len(re.findall(r"^\s*```", text, re.M)) % 2 == 0


def annotation_coverage(source: str, ignore_private: bool = True) -> tuple[float, int]:
    tree = ast.parse(source)
    total = 0
    annotated = 0
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if ignore_private and node.name.startswith("_"):
            continue
        args = node.args.posonlyargs + node.args.args + node.args.kwonlyargs
        args = [a for a in args if a.arg not in ("self", "cls")]
        if not args and node.returns is None:
            continue
        total += 1
        if node.returns is not None and all(a.annotation is not None for a in args):
            annotated += 1
    return (annotated / total if total else 1.0), total


def normalize_markers(marker: str | list[str]) -> tuple[str, ...]:
    if isinstance(marker, str):
        return (marker,) if marker else ()
    return tuple(m for m in marker if m)


def marked_lines(text: str, markers: str | list[str]) -> list[int]:
    """返回带审计标记的行号；文件头 10 行内的标记视为整文件豁免。"""
    wanted = normalize_markers(markers)
    if not wanted:
        return []
    lines = text.splitlines()
    head = "\n".join(lines[:10])
    if any(m in head for m in wanted):
        return list(range(1, len(lines) + 1))
    return [i for i, line in enumerate(lines, 1) if any(m in line for m in wanted)]


def sensitive_lines(text: str, patterns: list[str], marker: str | list[str]) -> list[int]:
    exempt = set(marked_lines(text, marker))
    hits: list[int] = []
    for idx, line in enumerate(text.splitlines(), 1):
        if idx in exempt:
            continue
        if any(re.search(p, line) for p in patterns):
            hits.append(idx)
    return hits


def branch_scope(branch: str, path: str, scopes: dict) -> str | None:
    spec = None
    for pattern, candidate in scopes.items():
        if fnmatch.fnmatch(branch, pattern):
            spec = candidate
            break
    if not spec:
        return None
    if matches(path, spec.get("deny", [])):
        return f"分支 {branch} 禁止修改 {path}"
    if spec.get("allow") and not matches(path, spec["allow"]):
        return f"分支 {branch} 仅允许修改 {', '.join(spec['allow'])}，实际：{path}"
    return None


def effective_max_skips(cfg: dict, today: date | None = None) -> tuple[int, bool]:
    """返回 (生效跳过上限, 例外是否已到期)。

    R-05 例外到期机制：策略可声明 ``expires_at``（ISO 日期）与 ``expires_to``
    （到期后的上限）。当前日期超过 expires_at 时自动按 expires_to 收紧，
    无需人工记忆；未配置到期字段时恒等 max_skips。``today`` 仅供测试注入。
    """
    limit = int(cfg["max_skips"])
    expires_at = cfg.get("expires_at")
    if not expires_at:
        return limit, False
    try:
        expiry = date.fromisoformat(str(expires_at))
    except ValueError:
        return limit, False
    current = today or date.today()
    if current <= expiry:
        return limit, False
    tightened = int(cfg.get("expires_to", limit))
    return tightened, tightened < limit


def skip_decision(rule: str, requested: set[str], reason: str, policy: dict) -> tuple[bool, str | None]:
    """返回 (是否跳过, 错误)。"""
    cfg = policy["skip"]
    if not cfg.get("enabled") or rule not in requested:
        return False, None
    if any(fnmatch.fnmatch(rule, p) for p in cfg["non_skippable_prefixes"]):
        return False, f"规则 {rule} 属于不可跳过项"
    if rule not in cfg["allowed_rules"]:
        return False, f"规则 {rule} 不在可跳过白名单"
    if len(reason.strip()) < cfg["min_reason_length"]:
        return False, f"跳过 {rule} 必须提供至少 {cfg['min_reason_length']} 字理由"
    return True, None


# ---------- 报告与审计 ----------

def write_report(root: Path, report: dict) -> None:
    out = root / REPORT_DIR
    out.mkdir(parents=True, exist_ok=True)
    (out / "commit-gate-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    lines = ["# 提交前置门禁报告", "", f"- 时间：{report['generated_at']}",
             f"- 模式：{report['mode']}；分支：{report['branch']}",
             f"- 检查文件：{len(report['files'])}；终判：**{report['verdict']}**",
             "", "| 状态 | 规则 | 说明 | 修复指引 |", "|---|---|---|---|"]
    for c in report["checks"]:
        fix = report["fix_hints"].get(c["rule"], "")
        lines.append(f"| {c['status']} | {c['rule']} | {c['detail']} | {fix} |")
    (out / "commit-gate-report.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def audit_target_values(root: Path, path: str, lines: list[int], branch: str) -> None:
    """只审计"观测到目标值"的位置，不把凭据值写入审计文件。"""
    out = root / REPORT_DIR
    out.mkdir(parents=True, exist_ok=True)
    record = {"at": now_iso(), "file": path, "lines": lines, "branch": branch,
              "actor": git(root, "config", "user.name").stdout.strip(),
              "note": "已按 @target-value-observed 标记明文展示；值本身不入审计"}
    with (out / "target-value-observations.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def audit_skip(root: Path, rule: str, reason: str, branch: str) -> None:
    out = root / "docs/agents/reports"  # append-only 台账原位（E5），不随 REPORT_DIR 出库
    out.mkdir(parents=True, exist_ok=True)
    record = {"at": now_iso(), "rule": rule, "reason": reason, "branch": branch,
              "actor": git(root, "config", "user.name").stdout.strip()}
    with (out / "commit-gate-skip.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


# ---------- 规则执行 ----------

def rule_checks(root: Path, path: str, data: bytes, policy: dict, branch: str,
                scope_branch: str, requested: set[str], reason: str,
                results: list[dict]) -> None:
    rules = classify(path, policy) & set(policy["fix_hints"])
    text = decode(data)
    limits = policy["limits"]

    def add(rule: str, ok: bool, detail: str) -> None:
        skipped, err = skip_decision(rule, requested, reason, policy)
        if skipped:
            audit_skip(root, rule, reason, branch)
            results.append({"rule": rule, "file": path, "status": "SKIP", "detail": f"已跳过：{reason}"})
            return
        if err:
            results.append({"rule": rule, "file": path, "status": "FAIL", "detail": err})
            return
        results.append({"rule": rule, "file": path, "status": "PASS" if ok else "FAIL", "detail": detail})

    if "TEXT-TRAILING" in rules:
        hits = trailing_whitespace(text)
        add("TEXT-TRAILING", not hits, f"行尾空格：{hits[:10]}")
    if "TEXT-CONFLICT" in rules:
        hits = conflict_markers(text)
        add("TEXT-CONFLICT", not hits, f"冲突标记行：{hits[:10]}")
    if "TEXT-EOF" in rules:
        add("TEXT-EOF", has_final_newline(text), "文件末尾缺少换行符")
    if "PY-SYNTAX" in rules:
        err = python_syntax(text, path)
        add("PY-SYNTAX", err is None, err or "语法正确")
    if "PY-STYLE" in rules:
        issues = python_style(text, limits["max_line_length"])
        add("PY-STYLE", not issues, "；".join(issues[:8]) or "风格合规")
    if "JSON-PARSE" in rules and not path.endswith(".jsonl"):
        err = json_valid(text)
        add("JSON-PARSE", err is None, err or "JSON 合法")
    if "YAML-BASIC" in rules:
        issues = yaml_basic(text)
        add("YAML-BASIC", not issues, "；".join(issues[:8]) or "基本格式合规")
    if "MD-FENCE" in rules:
        add("MD-FENCE", md_fence_balanced(text), "代码围栏未配对")
    if "PY-ANNOTATIONS" in rules and under_paths(path, policy["code_paths"]):
        try:
            ratio, total = annotation_coverage(text, policy["annotation_policy"]["ignore_private"])
            add("PY-ANNOTATIONS", ratio >= policy["annotation_policy"]["min_coverage"],
                f"类型注解覆盖率 {ratio:.0%}（函数 {total} 个）")
        except SyntaxError as exc:
            add("PY-ANNOTATIONS", False, f"AST 解析失败：{exc}")
    markers = policy.get("allow_markers", [policy["allow_marker"]])
    if "SEC-SECRETS" in rules:
        observed_marks = set(marked_lines(text, policy.get("target_value_marker", "@target-value-observed")))
        observed = [h for h in sensitive_lines(text, policy["secret_patterns"], [])
                    if h in observed_marks]
        if observed:
            audit_target_values(root, path, observed, branch)
        hits = sensitive_lines(text, policy["secret_patterns"], markers)
        add("SEC-SECRETS", not hits, f"疑似明文密钥行：{hits[:10]}")
    if "SEC-DANGEROUS" in rules:
        hits = sensitive_lines(text, policy["dangerous_patterns"], markers)
        add("SEC-DANGEROUS", not hits, f"危险调用行：{hits[:10]}")
    if b"\x00" in data:
        add("SEC-BINARY", False, "检测到 NUL 字节，疑似二进制内容")
    if Path(path).suffix.lower() in limits["forbidden_extensions"]:
        add("SCOPE-FORBIDDEN", False, f"禁止提交扩展名 {Path(path).suffix}")
    err = branch_scope(scope_branch, path, policy["branch_scopes"])
    if err:
        add("SCOPE-BRANCH", False, err)


def run_shell_syntax(root: Path, path: str, data: bytes, results: list[dict]) -> None:
    if not path.endswith(".sh"):
        return
    text = decode(data)
    first = text.splitlines()[0] if text.splitlines() else ""
    shell = "bash" if "bash" in first else "sh"
    with tempfile.NamedTemporaryFile(mode="wb", suffix=".sh", delete=False) as tmp:
        tmp.write(data)
        tmp_path = tmp.name
    try:
        proc = subprocess.run([shell, "-n", tmp_path], capture_output=True, text=True)
        results.append({"rule": "SH-SYNTAX", "file": path,
                        "status": "PASS" if proc.returncode == 0 else "FAIL",
                        "detail": proc.stderr.strip() or f"{shell} -n 语法正确"})
    finally:
        Path(tmp_path).unlink(missing_ok=True)


def run_scope_limits(root: Path, files: list[str], staged: bool, results: list[dict], policy: dict) -> None:
    limits = policy["limits"]
    diff_args = ["diff", "--cached", "--numstat"] if staged else ["diff", "--numstat", "HEAD^", "HEAD"]
    proc = git(root, *diff_args)
    added = 0
    for line in proc.stdout.splitlines():
        parts = line.split("\t")
        excluded = matches(parts[2], policy.get("generated_paths", [])) or matches(
            parts[2], policy.get("scan_excludes", []))
        if len(parts) >= 3 and parts[0].isdigit() and not excluded:
            added += int(parts[0])
    problems = []
    if len(files) > limits["max_staged_files"]:
        problems.append(f"变更文件 {len(files)} 超过上限 {limits['max_staged_files']}")
    if added > limits["max_added_lines"]:
        problems.append(f"新增行 {added} 超过上限 {limits['max_added_lines']}")
    for path in files:
        target = root / path
        if target.is_file() and target.stat().st_size > limits["max_file_bytes"]:
            problems.append(f"{path} 超过单文件上限 {limits['max_file_bytes']}")
    results.append({"rule": "SCOPE-LIMITS", "file": "(所有变更)",
                    "status": "PASS" if not problems else "FAIL",
                    "detail": "；".join(problems) or f"文件 {len(files)} 个，新增 {added} 行"})


def _with_current_python(command: list[str]) -> list[str]:
    """子进程继承门禁自身解释器：策略里的 'python' 字面量替换为 sys.executable。

    钩子由 git 启动的 sh 解释执行，其 PATH 上的 python 可能不是仓库 .venv
    （WorkBuddy 自带解释器缺 PyYAML 等测试依赖）。门禁进程已按 §5.12 运行在
    正确解释器上，把 'python' 统一替换为 sys.executable 后，pytest 与各治理门
    子进程与门禁本体保持同一环境，消除 collection errors 类环境缺陷。
    """
    cmd = list(command)
    if cmd and cmd[0] == "python":
        cmd[0] = sys.executable
    return cmd


def run_unit_tests(root: Path, files: list[str], policy: dict, results: list[dict],
                   requested: set[str] | None = None, reason: str = "",
                   branch: str = "") -> None:
    cfg = policy["unit_test"]
    if not cfg.get("enabled") or not any(under_paths(p, cfg["trigger_paths"]) for p in files):
        results.append({"rule": "UNIT-TESTS", "file": "(代码路径)", "status": "PASS",
                        "detail": "未触及代码路径，跳过单测"})
        return
    proc = subprocess.run(_with_current_python(cfg["command"]), cwd=str(root),
                          capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    tail = "\n".join((proc.stdout + proc.stderr).strip().splitlines()[-8:])
    status = "PASS" if proc.returncode == 0 else "FAIL"
    # 2026-12-13 ST-6 flaky 检测：全套失败时先隔离重跑 1 次（与全套同命令，
    # 隔离由 tests/conftest.py 每用例基线提供）。重跑通过 = 顺序污染 flaky：
    # 标记 FLAKY（不拦截提交、不走 skip 豁免），须建 Issue 整改——堵死
    # "以 skip 绕过 flaky" 的后门（2026-12-13 三次 skip 登记的同型偏差）。
    if status == "FAIL":
        rerun = subprocess.run(_with_current_python(cfg["command"]), cwd=str(root),
                               capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
        rerun_tail = "\n".join((rerun.stdout + rerun.stderr).strip().splitlines()[-8:])
        if rerun.returncode == 0:
            results.append({"rule": "UNIT-TESTS", "file": "(测试套件)",
                            "status": "FLAKY",
                            "detail": f"全套失败但隔离重跑通过（顺序污染 flaky）："
                                      f"禁止 skip 豁免，须建 Issue 整改；"
                                      f"重跑尾部：{rerun_tail}"})
            return
        tail = (tail + "\n" + rerun_tail).strip()
    # 2026-12-12 接通策略既定跳过缝：UNIT-TESTS 在 skip.allowed_rules 白名单
    # （TPL-TESTING「跳过 UNIT-TESTS 须带理由登记」），此前实现未接线；
    # 接线后仍走 skip_decision 全量校验 + audit_skip 台账登记，语义不变。
    # 注：flaky 场景已在上方 FLAKY 分支提前 return，此缝对 flaky 天然不可达。
    if status == "FAIL" and requested is not None:
        skipped, err = skip_decision("UNIT-TESTS", requested, reason, policy)
        if skipped:
            audit_skip(root, "UNIT-TESTS", reason, branch)
            results.append({"rule": "UNIT-TESTS", "file": "(测试套件)",
                            "status": "SKIP", "detail": f"已跳过：{reason}"})
            return
    results.append({"rule": "UNIT-TESTS", "file": "(测试套件)",
                    "status": status,
                    "detail": tail or "单元测试通过"})


def run_optional_type(root: Path, files: list[str], policy: dict, results: list[dict]) -> None:
    py_files = [p for p in files if p.endswith(".py") and not is_excluded(p, policy)]
    if not py_files:
        return
    cfg = policy["optional_tools"]["mypy"]
    if not cfg.get("enabled"):
        return
    if not shutil.which("mypy"):
        results.append({"rule": "PY-TYPE-OPTIONAL", "file": "(可选工具)", "status": "WARN",
                        "detail": "mypy 未安装，已由 PY-ANNOTATIONS 兜底；安装后自动启用"})
        return
    proc = subprocess.run(["mypy", *cfg["args"], *py_files], cwd=str(root),
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    failed_status = "WARN" if cfg.get("warn_only") else "FAIL"
    results.append({"rule": "PY-TYPE-OPTIONAL", "file": "(mypy)",
                    "status": "PASS" if proc.returncode == 0 else failed_status,
                    "detail": (proc.stdout + proc.stderr).strip()[-500:] or "类型检查通过"})


def run_hooks_check(root: Path, results: list[dict]) -> None:
    configured = git(root, "config", "--local", "--get", "core.hooksPath").stdout.strip()
    hooks = [".githooks/pre-commit", ".githooks/commit-msg", ".githooks/pre-push"]
    missing = [h for h in hooks if not (root / h).is_file()]
    ok = configured == ".githooks" and not missing
    results.append({"rule": "CM-HOOKS", "file": "(本地环境)", "status": "PASS" if ok else "FAIL",
                    "detail": f"core.hooksPath={configured or '(未设置)'}；缺失钩子：{missing or '无'}"})


def run_work_branch(root: Path, branch: str, results: list[dict]) -> None:
    sys.path.insert(0, str(BRANCH_SCRIPTS))
    import branch_guard  # noqa: E402

    branch_policy = json.loads(
        (root / "docs/agents/branching/branch_policy.json").read_text(encoding="utf-8"))
    errors = branch_guard.work_branch_errors(branch, branch_policy, False)
    results.append({"rule": "CM-WORK-BRANCH", "file": branch or "(detached)",
                    "status": "PASS" if not errors else "FAIL",
                    "detail": "；".join(errors) or "允许在当前工作分支提交"})


def run_legacy(root: Path, files: list[str], policy: dict, results: list[dict],
               base: str, staged: bool) -> None:
    for spec in policy["legacy_checks"]:
        if not any(matches(p, spec["when"]) for p in files):
            continue
        command = _with_current_python(list(spec["command"]))
        proc = subprocess.run(command, cwd=str(root), capture_output=True, text=True,
                              encoding="utf-8", errors="replace")
        tail = "\n".join((proc.stdout + proc.stderr).strip().splitlines()[-8:])
        status = "PASS" if proc.returncode == 0 else ("ERROR" if proc.returncode == 2 else "FAIL")
        results.append({"rule": spec["id"], "file": "(治理门)",
                        "status": status,
                        "detail": tail or "治理门通过"})


def run_commit_range(root: Path, base: str, head: str, results: list[dict]) -> None:
    sys.path.insert(0, str(BRANCH_SCRIPTS))
    proc = subprocess.run([sys.executable, str(BRANCH_SCRIPTS / "commit_guard.py"),
                           "--root", str(root), "range", "--base", base, "--head", head],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    results.append({"rule": "CM-FORMAT", "file": "(提交区间)",
                    "status": "PASS" if proc.returncode == 0 else "FAIL",
                    "detail": (proc.stdout + proc.stderr).strip()[-500:] or "提交格式合规"})


def validate_message(root: Path, path: str) -> int:
    sys.path.insert(0, str(BRANCH_SCRIPTS))
    import branch_guard  # noqa: E402
    import commit_guard  # noqa: E402

    policy = load_policy(root)
    branch_policy = json.loads((root / "docs/agents/branching/branch_policy.json").read_text(encoding="utf-8"))
    subject = commit_guard.subject_from_file(Path(path))
    errors = commit_guard.check_subject(subject, branch_policy)
    errors += branch_guard.work_branch_errors(
        branch_guard.current_branch(root), branch_policy, False)
    for rule, ok, detail in [("CM-FORMAT", not bool(errors), "；".join(errors) or "格式合规")]:
        print(f"[commit-gate] {rule}: {'PASS' if ok else 'FAIL'} {detail}")
    return 1 if errors else 0


def run(root: Path, mode: str, base: str, head: str, branch: str, policy: dict) -> int:
    staged = mode == "pre-commit"
    if staged:
        proc = git(root, "diff", "--cached", "--name-only", "--diff-filter=ACMR")
        files = [p for p in proc.stdout.splitlines() if p and not is_excluded(p, policy)]
        content = {p: read_staged(root, p) for p in files}
    else:
        spec = f"{base}..{head}"
        proc = git(root, "diff", "--name-only", "--diff-filter=ACMR", spec)
        files = [p for p in proc.stdout.splitlines() if p and not is_excluded(p, policy)]
        content = {p: read_working(root, p) for p in files}

    if not branch:
        branch = git(root, "symbolic-ref", "--quiet", "--short", "HEAD").stdout.strip() or os.environ.get(
            "GITHUB_HEAD_REF", "(detached)")
    # wip 分支上的范围检查应以关联任务分支为准，否则 docs/* 等场景会被绕过。
    scope_branch = branch
    if branch.startswith("wip/"):
        task = git(root, "config", "--local", "--get", f"branch.{branch}.taskBranch").stdout.strip()
        scope_branch = task or branch

    env = policy["skip"]
    requested = {x.strip() for x in os.environ.get(env["env_var"], "").split(",") if x.strip()}
    reason = os.environ.get(env["reason_env_var"], "")
    if not staged:
        # CI 对存量债务使用显式、可审计的跳过；本地提交仍保持严格。
        requested.update(policy.get("ci_skips", []))
        if reason:
            reason += "；"
        reason += policy.get("ci_skip_reason", "CI 存量债务豁免")
    limit, expired = effective_max_skips(env)
    if expired:
        print(f"[commit-gate] 跳过例外已于 {env.get('expires_at')} 到期，"
              f"上限自动恢复为 {limit}（治理不降级：到期即收紧）", file=sys.stderr)
    if len(requested) > limit:
        print(f"[commit-gate] 跳过规则数 {len(requested)} 超过上限 {limit}", file=sys.stderr)
        return 1
    for rule in requested:
        _, err = skip_decision(rule, requested, reason, policy)
        if err:
            print(f"[commit-gate] {err}", file=sys.stderr)
            return 1

    results: list[dict] = []
    run_scope_limits(root, files, staged, results, policy)
    for path, data in content.items():
        rule_checks(root, path, data, policy, branch, scope_branch, requested, reason, results)
        if path.endswith(".sh"):
            run_shell_syntax(root, path, data, results)
    run_optional_type(root, files, policy, results)
    run_unit_tests(root, files, policy, results, requested, reason, branch)
    if staged:
        run_hooks_check(root, results)
        run_work_branch(root, branch, results)
    else:
        results.append({"rule": "CM-HOOKS", "file": "(CI 模式)", "status": "PASS",
                        "detail": "CI 不检查本地 hooksPath"})
        run_commit_range(root, base, head, results)
    run_legacy(root, files, policy, results, base, staged)

    failed = [c for c in results if c["status"] in ("FAIL", "ERROR")]
    report = {"generated_at": now_iso(), "mode": mode, "branch": branch,
              "files": files, "checks": results, "fix_hints": policy["fix_hints"],
              "verdict": "BLOCK" if failed else "PASS"}
    write_report(root, report)
    for c in results:
        if c["status"] in ("FAIL", "ERROR", "WARN", "SKIP", "FLAKY"):
            hint = policy["fix_hints"].get(c["rule"], "")
            print(f"[commit-gate] {c['status']} {c['rule']} ({c.get('file', '')}): {c['detail']}")
            if c["status"] in ("FAIL", "ERROR") and hint:
                print(f"[commit-gate]   修复：{hint}")
    print(f"[commit-gate] 检查 {len(results)} 项，拦截 {len(failed)} 项；报告 "
          f"{REPORT_DIR}/commit-gate-report.md")
    return 1 if failed else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".", help="仓库根目录")
    sub = ap.add_subparsers(dest="cmd", required=True)

    pr = sub.add_parser("run")
    pg = pr.add_mutually_exclusive_group(required=True)
    pg.add_argument("--stage", choices=["pre-commit"])
    pg.add_argument("--range", help="BASE..HEAD 或单 ref（与 HEAD 比较）")
    pr.add_argument("--base", default="", help="range 模式的基线（与 --range 二选一）")
    pr.add_argument("--head", default="HEAD")
    pr.add_argument("--branch", default="")

    pm = sub.add_parser("commit-message")
    pm.add_argument("--file", required=True)

    pe = sub.add_parser("explain")
    pe.add_argument("--rule", required=True)

    sub.add_parser("audit")

    args = ap.parse_args()
    root = Path(args.root).resolve()
    policy = load_policy(root)

    if args.cmd == "commit-message":
        return validate_message(root, args.file)
    if args.cmd == "explain":
        print(policy["fix_hints"].get(args.rule, "未登记规则；请检查规则 ID"))
        return 0
    if args.cmd == "audit":
        path = root / "docs/agents/reports" / "commit-gate-skip.jsonl"
        if not path.exists():
            print("[commit-gate] 暂无跳过记录")
            return 0
        for line in path.read_text(encoding="utf-8").splitlines():
            record = json.loads(line)
            print(f"{record['at']} {record['rule']} {record['branch']} {record['reason']}")
        return 0

    if args.range:
        if ".." in args.range:
            base, head = args.range.split("..", 1)
        elif args.base:
            base, head = args.range, args.base
        else:
            base, head = args.range, "HEAD"
    else:
        base = git(root, "rev-parse", "--verify", "HEAD").stdout.strip()
        head = "HEAD"
    return run(root, args.stage or "range", base, head, args.branch, policy)


if __name__ == "__main__":
    raise SystemExit(main())
