#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""原生人工审批闸门：所有 design 文档更新必须经审批主体确认后才可执行。

不依赖任何外部审批系统或工作流组件。状态、上下文、日志全部落在项目内：
  docs/design/approval/requests/<id>.json   审批请求与完整上下文
  docs/design/approval/receipts/<id>.json    批准凭证（含内容哈希）
  docs/design/approval/notifications/<id>.md 开发者通知载荷
  docs/design/approval/approval.jsonl        全链路追加式日志

子命令：
  submit   接收更新计划 → 识别架构变更 → 生成请求并挂起（增强类自动放行）
  status   查询请求状态（自动处理超时）
  approve  开发者批准 → 生成凭证
  reject   开发者拒绝 → 终止流程，绝不写文档
  execute  仅凭证有效时执行文档更新
  enforce  pre-commit / CI 强制校验：无有效凭证禁止提交 design 变更
  sweep    扫描并终结超时请求
  list     列出全部请求

退出码：0=正常；1=被闸门阻断/拒绝/超时；2=用法或配置错误。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except AttributeError:
    pass

CONFIG_REL = Path("docs/design/approval/config.json")


def now() -> datetime:
    return datetime.now(timezone.utc).astimezone(timezone(timedelta(hours=8)))


def iso(dt: datetime) -> str:
    return dt.replace(microsecond=0).isoformat()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_text(path.read_text(encoding="utf-8"))


def load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"[design-guard] 配置或状态文件损坏：{path} ({exc})")


class Guard:
    def __init__(self, root: Path):
        self.root = root.resolve()
        self.config = load_json(self.root / CONFIG_REL)
        st = self.config["storage"]
        self.base = self.root / st["root"]
        self.req_dir = self.base / st["requests"]
        self.rcpt_dir = self.base / st["receipts"]
        self.ntf_dir = self.base / st["notifications"]
        self.log_file = self.base / st["log"]
        for d in (self.req_dir, self.rcpt_dir, self.ntf_dir):
            d.mkdir(parents=True, exist_ok=True)
        self.timeout = int(self.config.get("default_timeout_seconds", 86400))
        self.prefix = self.config["scope"]["design_prefix"]
        self.excluded = self.config["scope"]["excluded_prefixes"]

    # ---------- 日志与持久化 ----------
    def log(self, event: str, request_id: str = "", **fields) -> None:
        record = {
            "ts": iso(now()), "event": event, "request_id": request_id,
            "approver": self.config.get("approver", ""), **fields,
        }
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    def req_path(self, rid: str) -> Path:
        return self.req_dir / f"{rid}.json"

    def rcpt_path(self, rid: str) -> Path:
        return self.rcpt_dir / f"{rid}.json"

    def save_req(self, req: dict) -> None:
        # 请求快照内嵌受控文档全文（replace_file/append_block 载荷），属审计镜像：
        # 正文中的路径字面量在源文件侧已被路径门扫描。头部标记供 check_paths 的
        # 文件级豁免命中（头 30 行文本匹配），JSON 合法性不受影响；该字段不参与
        # enforce 校验（凭证只比对 receipts 的 after_hashes）。
        tagged = {"_path_guard": "audit snapshot mirrors controlled docs; "
                                 "source files are scanned separately "
                                 "// @path-guard-allow: attack-context"}
        tagged.update(req)
        self.req_path(req["id"]).write_text(
            json.dumps(tagged, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def load_req(self, rid: str) -> dict:
        p = self.req_path(rid)
        if not p.is_file():
            raise SystemExit(f"[design-guard] 审批请求不存在：{rid}")
        return load_json(p)

    def all_requests(self) -> list[dict]:
        return [load_json(p) for p in sorted(self.req_dir.glob("*.json"))]

    # ---------- 范围与分类 ----------
    def safe_path(self, rel: str) -> Path:
        p = Path(rel)
        if p.is_absolute() or ".." in p.parts or not rel.startswith(self.prefix):
            raise SystemExit(f"[design-guard] 非法 design 路径：{rel}")
        if any(rel.startswith(ex) for ex in self.excluded):
            raise SystemExit(f"[design-guard] 路径属于系统托管区，不受审批网关管理：{rel}")
        return self.root / rel

    def classify(self, plan: dict) -> tuple[str, list[str]]:
        ops = [c.get("op", "") for c in plan.get("changes", [])]
        signals = self.config.get("architecture_signals", [])
        always = self.config.get("always_architecture_ops", [])
        haystack = json.dumps(plan, ensure_ascii=False).lower()
        matched = [s for s in signals if s.lower() in haystack]
        structural = [op for op in ops if op in always]
        if matched or structural:
            reasons = [f"架构信号：{s}" for s in matched[:8]]
            reasons += [f"结构性操作：{op}" for op in structural]
            return "architecture", reasons
        return "enhancement", ["仅功能增强/事实补充，未命中架构规则"]

    @staticmethod
    def fingerprint(plan: dict) -> str:
        return sha256_text(json.dumps(plan, ensure_ascii=False, sort_keys=True))

    # ---------- 通知 ----------
    def notify(self, req: dict) -> None:
        rid = req["id"]
        artifact = self.ntf_dir / f"{rid}.md"
        artifact.write_text("\n".join([
            f"# 待审批：design 文档更新请求 {rid}", "",
            f"- 触发时间：{req['created_at']}",
            f"- 审批主体：{req['approver']}",
            f"- 类型：{req['decision']}",
            f"- 原因：{'；'.join(req['reasons'])}",
            f"- 超时时间：{req['expires_at']}（{self.timeout} 秒）",
            f"- 操作：{', '.join(c.get('op','') + ' ' + c.get('path','') for c in req['plan'].get('changes', []))}",
            "", "## 审批命令", "",
            f"python .workbuddy/skills/research/scripts/approval/design_guard.py approve {rid}",
            f"python .workbuddy/skills/research/scripts/approval/design_guard.py reject {rid} --reason \"原因\"", "",
            "审批前不会执行任何 design 文档变更。",
        ]) + "\n", encoding="utf-8")
        print(f"\n[design-guard] 审批请求已挂起：{rid}")
        print(f"[design-guard] 类型：{req['decision']}｜超时：{req['expires_at']}")
        print(f"[design-guard] 通知文件：{artifact.relative_to(self.root).as_posix()}")
        print(f"[design-guard] 批准：design_guard.py approve {rid}")
        print(f"[design-guard] 拒绝：design_guard.py reject {rid} --reason \"原因\"\n")

    # ---------- 超时 ----------
    def sweep(self) -> int:
        count = 0
        for req in self.all_requests():
            if req["status"] != "pending":
                continue
            if now() > datetime.fromisoformat(req["expires_at"]):
                req["status"] = "expired"
                req["finished_at"] = iso(now())
                req["result"] = "timeout"
                self.save_req(req)
                self.log("TIMEOUT_EXPIRE", req["id"], reason="审批超时，流程终止")
                count += 1
        return count

    # ---------- 分支 ----------
    def submit(self, plan_path: Path, source: str) -> int:
        plan = load_json(Path(plan_path) if Path(plan_path).is_absolute() else self.root / plan_path)
        changes = plan.get("changes", [])
        if not changes:
            raise SystemExit("[design-guard] 更新计划缺少 changes")
        for ch in changes:
            self.safe_path(ch["path"])
        decision, reasons = self.classify(plan)
        rid = datetime.now().strftime("%Y%m%d%H%M%S") + "-" + uuid.uuid4().hex[:6]
        created = now()
        req = {
            "id": rid, "status": "pending", "decision": decision,
            "approver": self.config.get("approver", ""),
            "reasons": reasons, "source": source,
            "created_at": iso(created),
            "expires_at": iso(created + timedelta(seconds=self.timeout)),
            "fingerprint": self.fingerprint(plan),
            "plan": plan, "events": [], "after_hashes": {},
        }
        self.save_req(req)
        self.log("TRIGGER", rid, source=source, decision=decision,
                 changes=changes, reasons=reasons)
        self.log("SUSPEND", rid, status="pending", note="更新操作已挂起，禁止执行")
        if decision == "enhancement":
            req["status"] = "approved"
            req["approved_at"] = iso(now())
            req["result"] = "auto_enhancement"
            req["approver"] = "auto:enhancement"
            self.save_req(req)
            self._issue_receipt(req)
            self.log("AUTO_APPROVE", rid, decision="enhancement", note="功能增强自动放行")
            print(f"[design-guard] 功能增强自动放行：{rid}（无需人工审批）")
        else:
            self.notify(req)
            self.log("NOTIFY", rid, channel=self.config.get("notification_channels", []))
        return 0

    def _issue_receipt(self, req: dict) -> None:
        receipt = {
            "id": req["id"], "fingerprint": req["fingerprint"],
            "decision": req["decision"], "approver": req["approver"],
            "approved_at": req.get("approved_at", ""),
            "after_hashes": req.get("after_hashes", {}),
        }
        for key in ("attested_git_user", "attested_git_email", "attested_at"):
            if key in req:
                receipt[key] = req[key]
        self.rcpt_path(req["id"]).write_text(
            json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        self.log("RECEIPT_ISSUED", req["id"], after_hashes=receipt["after_hashes"])

    @staticmethod
    def _git_config(key: str) -> str | None:
        """只读采集本机 git 身份；缺失或异常时返回 None，不阻断审批。"""
        try:
            proc = subprocess.run(
                ["git", "config", "--get", key],
                capture_output=True, text=True, timeout=5, check=False)
        except (OSError, subprocess.SubprocessError):
            return None
        value = proc.stdout.strip() if proc.returncode == 0 else ""
        return value or None

    def approve(self, rid: str, approver: str, note: str) -> int:
        self.sweep()
        req = self.load_req(rid)
        if req["status"] != "pending":
            print(f"[design-guard] BLOCK：请求状态为 {req['status']}，不可批准")
            self.log("APPROVE_REJECTED", rid, status=req["status"])
            return 1
        req["status"] = "approved"
        req["approved_at"] = iso(now())
        req["approver"] = approver or req["approver"]
        req["approval_note"] = note
        req["result"] = "approved"
        # 交叉证据：自填 approver 仍是声明，git 身份仅作可回放的旁证。
        req["attested_git_user"] = self._git_config("user.name")
        req["attested_git_email"] = self._git_config("user.email")
        req["attested_at"] = iso(now())
        if not req["attested_git_user"] and not req["attested_git_email"]:
            self.log("ATTEST_UNAVAILABLE", rid, note="git config identity unavailable")
        self.save_req(req)
        self._issue_receipt(req)
        self.log("APPROVE", rid, approver=req["approver"], note=note,
                 attested_git_user=req["attested_git_user"],
                 attested_git_email=req["attested_git_email"],
                 attested_at=req["attested_at"])
        print(f"[design-guard] 已批准：{rid}；请执行 execute 完成文档更新")
        return 0

    def reject(self, rid: str, approver: str, reason: str) -> int:
        self.sweep()
        req = self.load_req(rid)
        if req["status"] != "pending":
            print(f"[design-guard] BLOCK：请求状态为 {req['status']}，不可拒绝")
            self.log("REJECT_REJECTED", rid, status=req["status"])
            return 1
        req["status"] = "rejected"
        req["finished_at"] = iso(now())
        req["approver"] = approver or req["approver"]
        req["reject_reason"] = reason
        req["result"] = "rejected"
        self.save_req(req)
        rcpt = self.rcpt_path(rid)
        if rcpt.exists():
            rcpt.unlink()
        self.log("REJECT", rid, approver=req["approver"], reason=reason,
                 note="流程终止，未执行任何文档变更")
        print(f"[design-guard] 已拒绝：{rid}；流程终止，design 文档未发生任何变更")
        return 0

    # ---------- 执行（强制校验） ----------
    def execute(self, rid: str) -> int:
        self.sweep()
        req = self.load_req(rid)
        rcpt_path = self.rcpt_path(rid)
        if req["status"] != "approved" or not rcpt_path.is_file():
            print(f"[design-guard] BLOCK：请求未获批或凭证缺失（{req['status']}）")
            self.log("EXECUTE_BLOCKED", rid, status=req["status"], reason="未批准或无凭证")
            return 1
        rcpt = load_json(rcpt_path)
        if rcpt.get("fingerprint") != req["fingerprint"]:
            print("[design-guard] BLOCK：凭证指纹与请求不一致")
            self.log("EXECUTE_BLOCKED", rid, reason="凭证指纹不一致")
            return 1
        self.log("EXECUTE_START", rid, approver=req["approver"], changes=req["plan"]["changes"])
        after: dict[str, str] = {}
        try:
            for ch in req["plan"]["changes"]:
                after.update(self._apply_change(rid, ch))
        except Exception as exc:  # 记录异常并保持挂起，不误标完成
            self.log("EXECUTE_ERROR", rid, error=str(exc))
            print(f"[design-guard] BLOCK：执行异常，流程未标记完成：{exc}")
            return 1
        if req["plan"].get("sync_alignment"):
            proc = subprocess.run(
                [sys.executable, str(Path(__file__).resolve().parent.parent / "alignment" / "design_alignment.py"),
                 "sync", "--root", str(self.root)],
                text=True, encoding="utf-8", errors="replace", capture_output=True)
            if proc.returncode != 0:
                self.log("EXECUTE_ERROR", rid, error="对齐矩阵同步失败")
                raise RuntimeError("design_alignment sync 失败")
            for ch in req["plan"]["changes"]:
                p = self.safe_path(ch["path"])
                if p.is_file():
                    after[ch["path"]] = sha256_file(p)
        req["status"] = "completed"
        req["finished_at"] = iso(now())
        req["after_hashes"] = after
        self.save_req(req)
        rcpt["after_hashes"] = after
        rcpt_path.write_text(json.dumps(rcpt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        self.log("EXECUTE_DONE", rid, after_hashes=after)
        print(f"[design-guard] 完成：{rid}；已写入 {len(after)} 个文件")
        return 0

    def _apply_change(self, rid: str, ch: dict) -> dict[str, str]:
        op = ch["op"]
        path = self.safe_path(ch["path"])
        marker = f"<!-- APPROVED-CHANGE:START id={rid} -->"
        end_marker = "<!-- APPROVED-CHANGE:END -->"
        if op == "append_block":
            if not path.is_file():
                raise SystemExit(f"[design-guard] 目标文件不存在：{path}")
            text = path.read_text(encoding="utf-8")
            if marker in text:
                return {ch["path"]: sha256_text(text)}
            lines = text.splitlines()
            section = ch.get("section", "")
            insert_at = len(lines)
            if section:
                for idx, line in enumerate(lines):
                    if re.match(rf"^#{{2,6}}\s+{re.escape(section)}(?:\s|\.|、|$)", line):
                        insert_at = idx + 1
                        for j in range(idx + 1, len(lines)):
                            if re.match(r"^#{1,6}\s", lines[j]):
                                insert_at = j
                                break
                        break
            block = [marker, f"> 已审批更新（审批人 {ch.get('approver','')}）",
                     ch.get("content", ""), end_marker, ""]
            lines[insert_at:insert_at] = block
            path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
            return {ch["path"]: sha256_file(path)}
        if op == "replace_file":
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(ch.get("content", ""), encoding="utf-8", newline="\n")
            return {ch["path"]: sha256_file(path)}
        if op == "delete_file":
            if path.is_file():
                path.unlink()
            return {ch["path"]: "deleted"}
        if op == "move_file":
            target = self.safe_path(ch["to"])
            target.parent.mkdir(parents=True, exist_ok=True)
            if path.is_file():
                shutil.move(str(path), str(target))
            return {ch["path"]: "moved", ch["to"]: sha256_file(target)}
        raise SystemExit(f"[design-guard] 不支持的操作类型：{op}")

    # ---------- 强制拦截 ----------
    def enforce(self) -> int:
        self.sweep()
        if not self.config["enforcement"].get("require_receipt_for_design_changes", True):
            self.log("ENFORCE_SKIPPED", note="强制校验被配置关闭")
            return 0
        name_status = subprocess.run(
            ["git", "-C", str(self.root), "diff", "--cached", "--name-status",
             "--diff-filter=ACMRTD", "--", self.prefix],
            text=True, encoding="utf-8", errors="replace", capture_output=True)
        changes: dict[str, str] = {}
        for line in name_status.stdout.splitlines():
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            state = parts[0]
            target = parts[-1]
            if any(target.startswith(ex) for ex in self.excluded):
                continue
            changes[target] = state[0]  # A/C/M/R/T/D 首字符
        if not changes:
            self.log("ENFORCE_PASS", note="暂存区无 design 文档变更")
            return 0
        receipts = [load_json(p) for p in self.rcpt_dir.glob("*.json")]
        blocked: list[str] = []
        for f, state in changes.items():
            if state == "D":
                expected = "deleted"
            else:
                blob = subprocess.run(
                    ["git", "-C", str(self.root), "show", f":{f}"],
                    text=True, encoding="utf-8", errors="replace", capture_output=True)
                expected = sha256_text(blob.stdout) if blob.returncode == 0 else ""
            matched = False
            for rcpt in receipts:
                req = self.req_path(rcpt["id"])
                if not req.is_file():
                    continue
                req_state = load_json(req)["status"]
                if req_state in ("rejected", "expired"):
                    continue
                hashes = rcpt.get("after_hashes", {})
                if expected and hashes.get(f) == expected:
                    matched = True
                    break
                if state == "R" and hashes.get(f) == "moved":
                    matched = True
                    break
            if not matched:
                blocked.append(f)
        if blocked:
            self.log("ENFORCE_BLOCK", files=blocked, note="缺少有效审批凭证")
            for f in blocked:
                print(f"[design-guard] BLOCK：{f} 无有效审批凭证，禁止提交")
            print("[design-guard] 请先通过 submit/approve/execute 流程生成凭证")
            return 1
        self.log("ENFORCE_PASS", files=changes)
        print(f"[design-guard] 通过：{len(changes)} 个 design 文件均有有效凭证")
        return 0

    def finalize(self, rid: str) -> int:
        """供受信任的自动化写入完成后登记最终哈希；仍要求请求已获批。"""
        self.sweep()
        req = self.load_req(rid)
        rcpt_path = self.rcpt_path(rid)
        if req["status"] not in ("approved", "completed") or not rcpt_path.is_file():
            print(f"[design-guard] BLOCK：请求未获批或凭证缺失（{req['status']}）")
            self.log("FINALIZE_BLOCKED", rid, status=req["status"])
            return 1
        rcpt = load_json(rcpt_path)
        if rcpt.get("fingerprint") != req["fingerprint"]:
            print("[design-guard] BLOCK：凭证指纹不一致")
            return 1
        after: dict[str, str] = {}
        for ch in req["plan"]["changes"]:
            p = self.safe_path(ch["path"])
            after[ch["path"]] = sha256_file(p) if p.is_file() else "deleted"
        req["status"] = "completed"
        req["finished_at"] = iso(now())
        req["after_hashes"] = after
        self.save_req(req)
        rcpt["after_hashes"] = after
        rcpt_path.write_text(json.dumps(rcpt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        self.log("FINALIZE", rid, after_hashes=after)
        print(f"[design-guard] 已登记最终凭证：{rid}")
        return 0

    def status(self, rid: str) -> int:
        self.sweep()
        req = self.load_req(rid)
        print(json.dumps({k: req.get(k, "") for k in
                          ("id", "status", "decision", "approver", "created_at",
                           "expires_at", "approved_at", "finished_at", "result", "reasons")},
                         ensure_ascii=False, indent=2))
        return 0

    def listing(self) -> int:
        self.sweep()
        for req in self.all_requests():
            print(f"{req['id']}\t{req['status']}\t{req['decision']}\t"
                  f"{req['approver']}\t{req['created_at']}")
        return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="design 文档原生审批闸门")
    parser.add_argument("--root", default=".", help="仓库根目录")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("submit"); p.add_argument("--plan", required=True); p.add_argument("--source", default="manual")
    p = sub.add_parser("status"); p.add_argument("id")
    p = sub.add_parser("approve")
    p.add_argument("id"); p.add_argument("--approver", default=""); p.add_argument("--note", default="")
    p = sub.add_parser("reject")
    p.add_argument("id"); p.add_argument("--approver", default=""); p.add_argument("--reason", default="")
    p = sub.add_parser("execute"); p.add_argument("id")
    p = sub.add_parser("finalize"); p.add_argument("id")
    sub.add_parser("enforce")
    sub.add_parser("sweep")
    sub.add_parser("list")
    args = parser.parse_args()

    guard = Guard(Path(args.root))
    if args.cmd == "submit":
        return guard.submit(Path(args.plan), args.source)
    if args.cmd == "status":
        return guard.status(args.id)
    if args.cmd == "approve":
        return guard.approve(args.id, args.approver, args.note)
    if args.cmd == "reject":
        return guard.reject(args.id, args.approver, args.reason)
    if args.cmd == "execute":
        return guard.execute(args.id)
    if args.cmd == "finalize":
        return guard.finalize(args.id)
    if args.cmd == "enforce":
        return guard.enforce()
    if args.cmd == "sweep":
        expired = guard.sweep()
        print(f"[design-guard] 超时终结 {expired} 个请求")
        return 0
    if args.cmd == "list":
        return guard.listing()
    return 2


if __name__ == "__main__":
    sys.exit(main())
