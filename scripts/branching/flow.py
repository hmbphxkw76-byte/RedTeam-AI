#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""三层分支流的本地编排：任务分支（共享）+ wip 临时分支（本地）。

退出码：0=成功；1=规则拦截/操作失败；2=用法错误。

子命令：
  start TYPE/SLUG [--from REF] [--adopt]  创建任务分支与本地 wip 工作分支
  status                                   查看当前任务状态
  finish                                   wip 快进合并回任务分支
  sync                                     wip 同步任务分支最新提交
  abort [--force]                          放弃本地 wip 分支
  adopt TYPE/SLUG                          将公共分支上的未提交改动迁移到 wip
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

POLICY_REL = "docs/agents/branching/branch_policy.json"
SCRIPTS = Path(__file__).resolve().parent


def now_stamp() -> str:
    return datetime.now(timezone(timedelta(hours=8))).strftime("%Y%m%d-%H%M%S")


def load_policy(root: Path) -> dict:
    try:
        return json.loads((root / POLICY_REL).read_text(encoding="utf-8"))
    except Exception as exc:
        raise SystemExit(f"[flow] 策略读取失败：{exc}")


def run(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(["git", "-C", str(root), *args], text=True,
                          encoding="utf-8", errors="replace")
    if check and proc.returncode != 0:
        print(f"[flow] 命令失败：git {' '.join(args)}", file=sys.stderr)
    return proc


def out(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], text=True,
                          encoding="utf-8", errors="replace", capture_output=True).stdout.strip()


def current(root: Path) -> str:
    return out(root, "symbolic-ref", "--quiet", "--short", "HEAD")


def clean(root: Path) -> bool:
    """生成报告目录由门禁自动改写，不作为工作区脏状态。"""
    excludes = [
        ":(exclude)docs/agents/reports/**",
        ":(exclude)docs/research/reports/**",
        ":(exclude)docs/design/alignment/reports/**",
    ]
    return not out(root, "status", "--porcelain", "--", ".", *excludes)


def cfg(root: Path, key: str, value: str | None = None) -> str:
    if value is None:
        return out(root, "config", "--local", "--get", key)
    run(root, "config", "--local", key, value)
    return value


def script(root: Path, name: str, *args: str) -> int:
    """内部预检不写报告，避免污染工作区导致 checkout 失败。"""
    return subprocess.run([sys.executable, str(SCRIPTS / name), "--root", str(root),
                           "--no-report", *args]).returncode


def wip_name(root: Path, task: str) -> str:
    slug = task.split("/", 1)[1] if "/" in task else task
    slug = re.sub(r"[^a-z0-9._-]+", "-", slug).strip("-")
    base = f"wip/{slug}"
    candidate = base
    idx = 2
    while subprocess.run(["git", "-C", str(root), "show-ref", "--verify", "--quiet",
                          f"refs/heads/{candidate}"]).returncode == 0:
        candidate = f"{base}-{idx}"
        idx += 1
    return candidate


def start(root: Path, policy: dict, task: str, base: str | None, adopt: bool) -> int:
    sys.path.insert(0, str(SCRIPTS))
    import branch_guard  # noqa: E402

    errors = branch_guard.branch_errors(task, policy)
    if errors or not branch_guard.is_task(task, policy):
        print("[flow] 任务分支名非法：" + "；".join(errors or ["必须使用 <type>/<slug> 任务前缀"]),
              file=sys.stderr)
        return 1
    if subprocess.run(["git", "-C", str(root), "rev-parse", "--is-bare-repository"],
                     capture_output=True, text=True).stdout.strip() != "false":
        print("[flow] 仓库处于 bare 状态（.git/config core.bare=true）——疑似跨会话配置污染"
              "（GV-2/U-1），已终止。修复：git config --local core.bare false",
              file=sys.stderr)
        return 1
    if not clean(root) and not adopt:
        print("[flow] 工作区不干净；请先提交/暂存，或使用 adopt 迁移未提交改动", file=sys.stderr)
        return 1
    if adopt and current(root) not in policy["protected_branches"]:
        print("[flow] adopt 仅用于从公共分支迁移未提交改动", file=sys.stderr)
        return 1

    origin = base or current(root) or policy["default_branch"]
    if adopt:
        if subprocess.run(["git", "-C", str(root), "show-ref", "--verify", "--quiet",
                           f"refs/heads/{task}"]).returncode == 0:
            print(f"[flow] 任务分支 {task} 已存在", file=sys.stderr)
            return 1
        run(root, "branch", task, "HEAD")
    else:
        if subprocess.run(["git", "-C", str(root), "rev-parse", "--verify",
                           f"{origin}^{{commit}}"]).returncode != 0:
            print(f"[flow] 基线引用不存在：{origin}", file=sys.stderr)
            return 1
        run(root, "checkout", "-b", task, origin)

    wip = wip_name(root, task)
    run(root, "checkout", "-b", wip)
    cfg(root, f"branch.{wip}.taskBranch", task)
    cfg(root, f"branch.{wip}.baseBranch", origin)
    cfg(root, f"branch.{task}.localWorkBranch", wip)
    print(f"[flow] 任务分支：{task}；本地工作分支：{wip}；基线：{origin}")
    print("[flow] 所有代码修改请在 wip 分支提交；完成后执行 finish")
    return 0


def status(root: Path) -> int:
    branch = current(root)
    task = cfg(root, f"branch.{branch}.taskBranch") if branch else ""
    base = cfg(root, f"branch.{branch}.baseBranch") if branch else ""
    print(f"[flow] 当前分支：{branch or '(detached)'}")
    print(f"[flow] 关联任务分支：{task or '(未关联)'}")
    print(f"[flow] 基线：{base or '(未记录)'}")
    print(f"[flow] 工作区：{'干净' if clean(root) else '存在未提交改动'}")
    if task:
        print(out(root, "log", "--oneline", f"{task}..HEAD") or "[flow] wip 暂无新提交")
    return 0


def finish(root: Path, policy: dict) -> int:
    branch = current(root)
    if not branch.startswith("wip/"):
        print("[flow] finish 必须在 wip 工作分支执行", file=sys.stderr)
        return 1
    if not clean(root):
        print("[flow] 工作区不干净，无法 finish", file=sys.stderr)
        return 1
    task = cfg(root, f"branch.{branch}.taskBranch")
    if not task:
        print("[flow] 当前 wip 分支未关联任务分支", file=sys.stderr)
        return 1
    if script(root, "commit_guard.py", "range", "--base", task, "--head", "HEAD") != 0:
        print("[flow] 提交格式校验未通过，finish 中止", file=sys.stderr)
        return 1
    if script(root, "merge_guard.py", "check", "--ours", task, "--theirs", "HEAD",
              "--name", task) != 0:
        print("[flow] 与任务分支存在冲突，请先执行 sync 并解决冲突", file=sys.stderr)
        return 1
    if run(root, "checkout", task).returncode != 0:
        print("[flow] 切换任务分支失败；请先恢复工作区后重试", file=sys.stderr)
        return 1
    if run(root, "merge", "--ff-only", branch).returncode != 0:
        print("[flow] 无法快进合并；请执行 sync 后重试", file=sys.stderr)
        return 1
    run(root, "branch", "-d", branch)
    print(f"[flow] 已快进合并到 {task}；下一步：推送任务分支并创建 PR")
    return 0


def sync(root: Path) -> int:
    branch = current(root)
    if not branch.startswith("wip/"):
        print("[flow] sync 必须在 wip 工作分支执行", file=sys.stderr)
        return 1
    if not clean(root):
        print("[flow] 工作区不干净，无法 sync", file=sys.stderr)
        return 1
    task = cfg(root, f"branch.{branch}.taskBranch")
    if not task:
        print("[flow] 未关联任务分支", file=sys.stderr)
        return 1
    if script(root, "merge_guard.py", "check", "--ours", "HEAD", "--theirs", task,
              "--name", task) != 0:
        print("[flow] 预检发现冲突，rebase 未执行", file=sys.stderr)
        return 1
    if run(root, "rebase", task).returncode != 0:
        print("[flow] rebase 出现冲突；请手动解决后 git rebase --continue", file=sys.stderr)
        return 1
    print("[flow] 已同步任务分支最新提交")
    return 0


def abort(root: Path, policy: dict, force: bool) -> int:
    branch = current(root)
    if not branch.startswith("wip/"):
        print("[flow] abort 必须在 wip 工作分支执行", file=sys.stderr)
        return 1
    task = cfg(root, f"branch.{branch}.taskBranch") or current(root)
    run(root, "checkout", task)
    if subprocess.run(["git", "-C", str(root), "show-ref", "--verify", "--quiet",
                       f"refs/heads/{branch}"]).returncode != 0:
        return 0
    if not force:
        if run(root, "branch", "-d", branch).returncode != 0:
            print("[flow] wip 分支存在未合并提交；确认放弃请加 --force", file=sys.stderr)
            return 1
    else:
        tag = f"{policy['backup_tag_prefix']}{branch.replace('/', '-')}-{now_stamp()}"
        run(root, "tag", "-a", tag, "-m", f"backup before abort {branch}")
        print(f"[flow] 已创建备份标签：{tag}")
        run(root, "branch", "-D", branch)
    print(f"[flow] 已放弃本地工作分支 {branch}，回到 {task}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".", help="仓库根目录")
    sub = ap.add_subparsers(dest="cmd", required=True)

    ps = sub.add_parser("start")
    ps.add_argument("task")
    ps.add_argument("--from", dest="base", default=None)
    ps.add_argument("--adopt", action="store_true")
    sub.add_parser("status")
    sub.add_parser("finish")
    sub.add_parser("sync")
    pa = sub.add_parser("abort")
    pa.add_argument("--force", action="store_true")
    pd = sub.add_parser("adopt")
    pd.add_argument("task")

    args = ap.parse_args()
    root = Path(args.root).resolve()
    policy = load_policy(root)

    if args.cmd == "start":
        return start(root, policy, args.task, args.base, args.adopt)
    if args.cmd == "adopt":
        return start(root, policy, args.task, None, True)
    if args.cmd == "status":
        return status(root)
    if args.cmd == "finish":
        return finish(root, policy)
    if args.cmd == "sync":
        return sync(root)
    return abort(root, policy, args.force)


if __name__ == "__main__":
    raise SystemExit(main())
