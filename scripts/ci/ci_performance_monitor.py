#!/usr/bin/env python3
"""CI performance budget monitor — 性能预算闭环的 L1(采集)/L2(统计)/L3(告警) 件。

设计（与 docs 设计一致）：
- SLI：各 workflow 在 main 上的运行耗时（run 级，updatedAt-startedAt）。
- 基线：滚动窗口（近 30 次）计算 μ/σ/中位数/MAD；有效样本 <20 时 σ 规则停用
  （σ 小样本不稳定），只做采集。
- 预算线：μ + 2σ（n>=20）；或冻结硬上限 2×μ0（首次成功运行固化，ADR 基线）。
  单点超限 = warning（L1 响应：开 issue）；连续 3 次 warning = breach（升级）。
- L2/L3 自愈措施（触及质量门禁的优化）不在本脚本自动执行，须人工确认。

用法：
  python scripts/ci/ci_performance_monitor.py [--repo OWNER/REPO] [--branch main]
      [--workflow gates.yml skill-alignment-gate.yml]
      [--record-as ci-perf-injection.yml:gates ...]   # 注入实验用
      [--data-dir .reports/ci-performance] [--no-issue]

数据（可再生区，不入库）：runs.jsonl（追加）、baseline-stats.json（滚动统计+
冻结基线+去重状态）、latest-verdict.json（机读结论）。
退出码：0=正常/已告警；2=用法错误。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import subprocess
import sys
from pathlib import Path

DEFAULT_WORKFLOWS = ["gates.yml", "skill-alignment-gate.yml"]
WINDOW = 30
MIN_SAMPLES = 20
K_SIGMA = 2.0
CONSECUTIVE_FOR_BREACH = 3
TRIAGE_LABELS = ["needs-triage"]


def gh_api(repo: str, path: str, params: str = "") -> dict:
    url = f"repos/{repo}/actions/{path}"
    if params:
        url += "?" + params
    out = subprocess.run(
        ["gh", "api", url], capture_output=True, text=True, encoding="utf-8"
    )
    if out.returncode != 0:
        raise RuntimeError(f"gh api {url} failed: {out.stderr.strip()[:200]}")
    return json.loads(out.stdout)


def workflow_id(repo: str, file: str) -> int:
    meta = gh_api(repo, f"workflows/{file}")
    return int(meta["id"])


def collect_runs(repo: str, file: str, limit: int = 60, branch: str = "main") -> list[dict]:
    """采集该 workflow 在指定分支上的完成运行（排除 cancelled/in_progress）。
    注：gh api 会丢弃 URL 查询串，故取全量分页后在客户端按 workflow_id 过滤。"""
    wid = workflow_id(repo, file)
    runs, page = [], 1
    while len(runs) < limit and page <= 3:
        chunk = gh_api(repo, "runs", f"branch={branch}&per_page=30&page={page}")
        if not chunk.get("workflow_runs"):
            break
        runs.extend(chunk["workflow_runs"])
        page += 1
    runs = [r for r in runs if r.get("workflow_id") == wid]
    out = []
    for r in runs:
        if r.get("status") != "completed":
            continue
        try:
            s = dt.datetime.fromisoformat(r["run_started_at"].replace("Z", "+00:00"))
            e = dt.datetime.fromisoformat(r["updated_at"].replace("Z", "+00:00"))
            dur = (e - s).total_seconds()
        except Exception:
            continue
        if dur <= 0:
            continue
        out.append(
            {
                "ts": r["created_at"],
                "workflow": file,
                "run_id": r["id"],
                "event": r["event"],
                "conclusion": r["conclusion"],
                "duration_s": round(dur, 1),
            }
        )
    return sorted(out, key=lambda x: x["ts"])[-limit:]


def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def stats(window: list[float]) -> dict:
    n = len(window)
    mu = sum(window) / n if n else 0.0
    sigma = (
        math.sqrt(sum((x - mu) ** 2 for x in window) / n) if n >= 2 else 0.0
    )
    s = sorted(window)
    median = s[n // 2] if n else 0.0
    mad = (
        sum(abs(x - median) for x in s) / n if n else 0.0
    )
    return {"n": n, "mu": round(mu, 2), "sigma": round(sigma, 2),
            "median": round(median, 2), "mad": round(mad, 2)}


def open_issue(repo: str, title: str, body: str) -> str | None:
    if os.environ.get("CI_PERF_NO_ISSUE") or "--no-issue" in sys.argv:
        return None
    out = subprocess.run(
        ["gh", "issue", "create", "--repo", repo, "--title", title,
         "--label", ",".join(TRIAGE_LABELS), "--body", body],
        capture_output=True, text=True, encoding="utf-8",
    )
    if out.returncode != 0:
        return f"issue create failed: {out.stderr.strip()[:200]}"
    # gh issue create 成功时输出纯文本 URL（非 JSON）；失败时退出码非 0。
    url = out.stdout.strip().splitlines()[0] if out.stdout.strip() else "created"
    return url


def main() -> int:
    ap = argparse.ArgumentParser(description="CI performance budget monitor")
    ap.add_argument("--repo", default="hmbphxkw76-byte/RedTeam-AI")
    ap.add_argument("--branch", default="main",
                    help="采集分支（默认 main；注入实验用临时分支）")
    ap.add_argument("--workflow", nargs="+", default=DEFAULT_WORKFLOWS)
    ap.add_argument("--record-as", nargs="*", default=[],
                    help="SOURCE:BUCKET 映射（注入实验：注入运行计入目标桶）")
    ap.add_argument("--data-dir", default=".reports/ci-performance")
    ap.add_argument("--no-issue", action="store_true",
                    help="只判定不开 issue（演练/注入实验复核）")
    args = ap.parse_args()

    data = Path(args.data_dir)
    data.mkdir(parents=True, exist_ok=True)
    runs_path = data / "runs.jsonl"
    baseline_path = data / "baseline-stats.json"
    verdict_path = data / "latest-verdict.json"

    alias = dict(p.split(":", 1) for p in args.record_as if ":" in p)
    known = set(args.workflow) | set(alias.values())

    # 1) 采集（去重后追加）
    existing = load_jsonl(runs_path)
    seen = {(r["workflow"], r["run_id"]) for r in existing}
    fresh = []
    for wf in args.workflow:
        for rec in collect_runs(args.repo, wf, branch=args.branch):
            if (rec["workflow"], rec["run_id"]) not in seen:
                fresh.append(rec)
                seen.add((rec["workflow"], rec["run_id"]))
    if fresh:
        with runs_path.open("a", encoding="utf-8") as f:
            for rec in fresh:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # 2) 统计与判定（按桶）
    baseline = json.loads(baseline_path.read_text(encoding="utf-8")) \
        if baseline_path.exists() else {"frozen": {}, "last_status": {},
                                       "issue_open": {}}
    verdict = {}
    for bucket in sorted(known):
        bucket_recs = [
            r for r in load_jsonl(runs_path)
            if (alias.get(r["workflow"], r["workflow"]) == bucket)
        ]
        window = [r["duration_s"] for r in bucket_recs[-WINDOW:]]
        st = stats(window)
        frozen = baseline["frozen"].get(bucket)
        cap = round(frozen["mu"] * 2, 1) if frozen else None
        line = round(st["mu"] + K_SIGMA * st["sigma"], 1) \
            if st["n"] >= MIN_SAMPLES else cap
        last = bucket_recs[-1] if bucket_recs else None
        budget = line
        trailing = 0
        for r in reversed(bucket_recs[-WINDOW:]):
            if budget is None or r["duration_s"] <= budget:
                break
            trailing += 1
        is_warning = bool(last) and line is not None and last["duration_s"] > line
        status = "breach" if trailing >= CONSECUTIVE_FOR_BREACH else \
                 ("warning" if is_warning else "ok")
        if st["n"] >= MIN_SAMPLES and frozen is None:
            baseline["frozen"][bucket] = {"mu": st["mu"], "ts": last["ts"] if last else None}
        verdict[bucket] = {"status": status, "stats": st, "budget_line": line,
                           "hard_cap": cap, "last_run": last,
                           "consecutive_warnings": trailing}
        print(f"[{bucket}] {status.upper()} n={st['n']} mu={st['mu']}s "
              f"sigma={st['sigma']}s line={line}s cap={cap}s "
              f"last={last['duration_s'] if last else '-'}s")

    # 3) 告警（L1）：warning/breach 开 issue；同状态去重防刷
    for bucket, v in verdict.items():
        if v["status"] == "ok":
            continue
        prev = baseline["last_status"].get(bucket)
        if prev == v["status"] and baseline["issue_open"].get(bucket):
            print(f"[{bucket}] {v['status']} 已登记（issue 去重），不重复开单")
            continue
        lvl = "BREACH" if v["status"] == "breach" else "warning"
        title = f"[ci-perf] {bucket} {lvl}: 耗时超预算线 {v['budget_line']}s"
        body = (
            f"## CI 性能预算{lvl}\n\n"
            f"- workflow: `{bucket}`\n"
            f"- 判定: {v['status']}（连续 {v['consecutive_warnings']} 次超线）\n"
            f"- 预算线: {v['budget_line']}s（μ+{K_SIGMA}σ）"
            + (f"；冻结硬上限: {v['hard_cap']}s\n" if v["hard_cap"] else "；硬上限未固化\n")
            + f"- 统计: n={v['stats']['n']} μ={v['stats']['mu']}s "
              f"σ={v['stats']['sigma']}s 中位数={v['stats']['median']}s "
              f"MAD={v['stats']['mad']}s\n"
            + (f"- 最近运行: {v['last_run']['run_id']} "
               f"{v['last_run']['duration_s']}s（{v['last_run']['event']}）\n" if v["last_run"] else "")
            + "\n## 处置分级\n- L1（已完成）：本 issue 自动登记。\n"
              "- L2：缓存/并发等安全措施可自动开 PR（须人工合并）。\n"
              "- L3：触及质量门禁的优化须人工确认后执行。\n"
        )
        url = open_issue(args.repo, title, body)
        baseline["last_status"][bucket] = v["status"]
        baseline["issue_open"][bucket] = bool(url)
        print(f"[{bucket}] issue: {url}")

    baseline["updated"] = dt.datetime.now(dt.timezone.utc).isoformat()
    baseline_path.write_text(
        json.dumps(baseline, ensure_ascii=False, indent=2), encoding="utf-8")
    verdict_path.write_text(
        json.dumps(verdict, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"data: {runs_path} | baseline: {baseline_path} | verdict: {verdict_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
