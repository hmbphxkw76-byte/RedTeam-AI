#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""design_guard 全场景自测：临时工作区运行，不触碰真实 design 文档。"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
GUARD = HERE / "design_guard.py"
CONFIG_SRC = HERE.parent.parent.parent.parent.parent / "docs/design/approval/config.json"
DESIGN_REL = "docs/design/skill-layer.md"
BASE_TEXT = "# Design\n\n## 5.10 MCP\n\n原始内容，不应被修改。\n\n## 6. 规范\n\n原有条款。\n"


def run_guard(root: Path, *args: str) -> tuple[int, str]:
    proc = subprocess.run([sys.executable, str(GUARD), "--root", str(root), *args],
                          text=True, encoding="utf-8", errors="replace", capture_output=True)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def run_git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True,
                   text=True, encoding="utf-8", errors="replace", capture_output=True)


def write_plan(root: Path, name: str, content: str) -> Path:
    path = root / name
    path.write_text(json.dumps({
        "source": "selftest", "reason": "验证审批分支",
        "changes": [{"op": "append_block", "path": DESIGN_REL,
                     "section": "5.10", "content": content}],
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def main() -> int:
    root = Path(tempfile.mkdtemp(prefix="design-guard-selftest-"))
    try:
        (root / "docs/design/approval").mkdir(parents=True)
        shutil.copy(CONFIG_SRC, root / "docs/design/approval/config.json")
        design = root / DESIGN_REL
        design.write_text(BASE_TEXT, encoding="utf-8")
        run_git(root, "init", "-q")
        run_git(root, "config", "user.email", "test@example.com")
        run_git(root, "config", "user.name", "test")
        run_git(root, "add", ".")
        run_git(root, "commit", "-q", "-m", "init")

        def req_id(out: str) -> str:
            m = re.search(r"审批请求已挂起：(\S+)", out)
            assert m, out
            return m.group(1)

        # 1. 架构变更触发并挂起
        plan = write_plan(root, "arch-plan.json", "架构调整为新增治理层")
        rc, out = run_guard(root, "submit", "--plan", str(plan), "--source", "selftest")
        assert rc == 0 and "审批请求已挂起" in out, out
        rid = req_id(out)
        assert design.read_text(encoding="utf-8") == BASE_TEXT, "挂起期间不应写入"
        print(f"[PASS] 架构变更触发并挂起：{rid}")

        # 2. 拒绝 → 零写入 + 拒绝日志
        rc, out = run_guard(root, "reject", rid, "--approver", "开发者本人", "--reason", "不同意")
        assert rc == 0 and "已拒绝" in out, out
        assert design.read_text(encoding="utf-8") == BASE_TEXT, "拒绝后不应写入"
        state = json.loads((root / f"docs/design/approval/requests/{rid}.json").read_text(encoding="utf-8"))
        assert state["status"] == "rejected" and state["reject_reason"] == "不同意"
        print("[PASS] 拒绝分支：零文档变更，状态 rejected")

        # 3. 批准 → 执行 → 完成
        plan2 = write_plan(root, "arch-plan2.json", "权限模型调整为零信任边界")
        rc, out = run_guard(root, "submit", "--plan", str(plan2), "--source", "selftest")
        rid2 = req_id(out)
        assert design.read_text(encoding="utf-8") == BASE_TEXT
        rc, out = run_guard(root, "approve", rid2, "--approver", "开发者本人", "--note", "确认")
        assert rc == 0 and "已批准" in out, out
        rc, out = run_guard(root, "execute", rid2)
        assert rc == 0 and "完成" in out, out
        assert "权限模型调整为零信任边界" in design.read_text(encoding="utf-8")
        state2 = json.loads((root / f"docs/design/approval/requests/{rid2}.json").read_text(encoding="utf-8"))
        assert state2["status"] == "completed"
        print("[PASS] 批准分支：执行写入，状态 completed")

        # 4. 超时 → 自动终止，execute 被阻断
        plan3 = write_plan(root, "arch-plan3.json", "职责边界调整")
        rc, out = run_guard(root, "submit", "--plan", str(plan3), "--source", "selftest")
        rid3 = req_id(out)
        before_timeout = design.read_text(encoding="utf-8")
        req_path = root / f"docs/design/approval/requests/{rid3}.json"
        stale = json.loads(req_path.read_text(encoding="utf-8"))
        stale["expires_at"] = (datetime.now(timezone(timedelta(hours=8))) - timedelta(seconds=10)).isoformat()
        req_path.write_text(json.dumps(stale, ensure_ascii=False, indent=2), encoding="utf-8")
        rc, out = run_guard(root, "status", rid3)
        assert "expired" in out, out
        rc, out = run_guard(root, "execute", rid3)
        assert rc == 1 and "BLOCK" in out, out
        assert design.read_text(encoding="utf-8") == before_timeout
        print("[PASS] 超时分支：自动 expired，execute 被阻断")

        # 5. 强制拦截：无凭证的 design 变更禁止提交
        design.write_text(before_timeout + "\n未经审批的修改\n", encoding="utf-8")
        run_git(root, "add", DESIGN_REL)
        rc, out = run_guard(root, "enforce")
        assert rc == 1 and "BLOCK" in out, out
        print("[PASS] 强制拦截：无凭证变更被 enforce 阻断")

        # 6. 增强类自动放行
        run_git(root, "reset", "-q", "HEAD", DESIGN_REL)
        design.write_text(BASE_TEXT, encoding="utf-8")
        plan4 = write_plan(root, "enh-plan.json", "补充 RAG 重叠参数说明")
        rc, out = run_guard(root, "submit", "--plan", str(plan4), "--source", "selftest")
        assert rc == 0 and "功能增强自动放行" in out, out
        rid4 = re.search(r"功能增强自动放行：(\d{14}-[0-9a-f]{6})", out).group(1)
        rc, out = run_guard(root, "execute", rid4)
        assert rc == 0 and "补充 RAG 重叠参数说明" in design.read_text(encoding="utf-8"), (
            f"rc={rc} out={out} text={design.read_text(encoding='utf-8')[:400]}")
        print(f"[PASS] 增强分支：自动放行并执行：{rid4}")

        # 7. 日志完整性
        log = (root / "docs/design/approval/approval.jsonl").read_text(encoding="utf-8")
        required = ["TRIGGER", "SUSPEND", "REJECT", "APPROVE", "RECEIPT_ISSUED",
                    "EXECUTE_START", "EXECUTE_DONE", "TIMEOUT_EXPIRE",
                    "EXECUTE_BLOCKED", "ENFORCE_BLOCK", "AUTO_APPROVE"]
        missing = [e for e in required if f'"event": "{e}"' not in log]
        assert not missing, f"日志缺少事件：{missing}"
        print(f"[PASS] 全链路日志：{len(log.splitlines())} 条，必需事件齐全")

        print("\nALL GUARD SELFTESTS PASSED")
        return 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
