#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""路径引用约束检查：禁止项目内代码/配置/脚本引用仓库外路径。

检查范围：仓库内全部文本文件（含研究台账、manifest、脚本、配置、Markdown）。
来源快照目录 `**/sources/**` 与 `**/derived/**` 中被研究的原始material只做统计，
不作为项目自身引用阻断（它们是证据，不是项目调用）。

工作区记忆豁免：
  `.workbuddy/memory/**` 是本地工作日志，可能按原样记录负面测试中的违规字面量，
  不属于项目代码/配置/文档，不参与路径扫描；豁免文件数写入报告，可审计。

攻击上下文豁免（本次新增）：
  攻击载荷、目标系统路径、漏洞利用代码中的外部路径属于"攻击相关内容"，
  不受本规则限制。豁免必须是可声明、可审计的：
    1) 文件级：文件头部 30 行内含 `@path-guard-allow: attack-context`
       （代码用 `#`，Markdown/HTML 用 `<!-- -->`）
    2) 行级：该行含 `@attack-path` 或 `@path-guard-allow: attack-context`
    3) 目录级：路径段命中 attack_ / attack- / payloads / exploits / c2 /
       malware（启发式，只作用于非 manifest 文件）
  豁免统计写入 JSON 报告，避免静默放行。

不可豁免：manifest.source_root 永远受 P-SRCROOT 约束——它决定项目能否
跨机复现，与内容是否为攻击代码无关。

阻断规则：
  P-ABS-WIN   Windows 盘符绝对路径（C:\\..., D:/...），但有目标系统白名单
  P-ABS-POSIX POSIX 绝对路径指向本地用户/项目根（/Users/...、/文档/...）
  P-CROSS     明确的跨项目/外部语料标记（Gitee/references、osai ai300 等）
  P-ESCAPE    相对路径回溯越过仓库根（../ 超出根）
  P-SRCROOT   manifest.source_root 指向仓库外（不可豁免）
  P-IMPORT    代码/脚本中 import/open/Path/调用使用绝对路径

目标系统路径（如 C:\\Windows\\System32、/etc/passwd）无需标记即自动放行：
它们是文档内容，不是项目对外部文件的调用。

用法：
  python check_paths.py [--root .] [--json PATH] [--quiet]
退出码：0=通过；1=存在违规；2=用法错误。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except AttributeError:
    pass

# 明确的跨项目标记（大小写不敏感）
CROSS = re.compile(
    r"(?:Gitee[/\\]references|Gitee[/\\]Repos|osai[ _-]?ai300|GitHub[/\\]osai|"
    r"文档[/\\]Gitee|文档[/\\]GitHub|视频[/\\]OffSec|AppData[/\\]Local[/\\]Temp)",
    re.I,
)
# Windows 盘符绝对路径（排除 URL scheme 的 //）
WIN_ABS = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]:[\\/](?![\\/])[^\s`'\"<>|]*")
# POSIX 本地根（通用系统路径由白名单处理）
POSIX_ABS = re.compile(r"(?<![\w])/(?:Users|home/liude|Documents|文档|mnt/c|mnt/d|opt)[^\s`'\"<>|]*")
# 回溯上级
PARENT = re.compile(r"(?:\.\./){2,}")
# 代码中的绝对路径调用
CODE_CALL = re.compile(
    r"\b(?:open|Path|subprocess\.(?:run|Popen|call)|os\.system|include|require|source|"
    r"from\s+\w+\s+import)\s*\(\s*['\"]([A-Za-z]:[\\/]|/)[^'\"]+['\"]",
    re.I,
)
# 目标系统路径白名单：这些是被评估对象上的路径，属于文档内容
ALLOWED = re.compile(
    r"^(?:"
    r"[A-Za-z]:[\\/](?:Windows|Users[\\/](?:Public|Administrator)|Program Files|SalesAgent|Users[\\/]dave)|"
    r"/(?:etc|tmp|var|root|usr|proc|sys|dev|mnt/data|opt/ridgeline|home/(?!liude))"
    r")",
    re.I,
)
# 攻击上下文显式标记
ATTACK_FILE_MARKER = re.compile(r"@path-guard-allow\s*:\s*attack-context", re.I)
# 标记必须位于注释中（#、//、<!-- -->、/* */），避免文档描述自身被计入豁免
ATTACK_LINE_MARKER = re.compile(
    r"(?:#|//|<!--|/\*).*?(?:@attack-path|@path-guard-allow\s*:\s*attack-context)", re.I)
# 攻击上下文目录启发式（路径段）
ATTACK_DIR = re.compile(
    r"(?:^|/)(?:attack[_/-][^/]*|payloads?|exploits?|c2|malware|red[_/-]?team)(?:/|$)",
    re.I,
)
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv",
             # 2026-12-04 F1 重构批次：门禁报告出库区与规划产物隔离区均为 gitignore 本地目录，
             # 不属于入库内容，不参与路径扫描（E5 报告出库配套）。
             ".reports", ".planning"}
TEXT_EXT = {".md", ".txt", ".py", ".sh", ".bat", ".yml", ".yaml", ".json",
            ".toml", ".cfg", ".ini", ".js", ".ts", ".html", ".css", ".xml", ".csv"}


def is_allowed(token: str) -> bool:
    t = token.replace("\\", "/").lstrip()
    return bool(ALLOWED.match(t))


def attack_context(rel: str, text: str) -> str | None:
    """返回豁免来源标记（用于审计），非攻击上下文返回 None。"""
    if ATTACK_DIR.search(rel):
        return "attack-directory"
    head = "\n".join(text.splitlines()[:30])
    if re.search(r"(?:#|//|<!--|/\*).*?@path-guard-allow\s*:\s*attack-context", head, re.I):
        return "attack-file-marker"
    return None


def check_file(path: Path, root: Path) -> tuple[list[dict], dict]:
    """返回 (违规列表, 豁免统计)。"""
    rel = path.relative_to(root).as_posix()
    parts = set(Path(rel).parts)
    stats = {"file": None, "lines": 0}
    # 被研究的原始资料快照：只记录，不阻断；它们是证据内容，不是项目对外部路径的调用
    if "sources" in parts or "derived" in parts:
        stats["file"] = "source-snapshot"
        return [], stats
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return [], stats
    file_exempt = attack_context(rel, text)
    if file_exempt:
        stats["file"] = file_exempt
    issues = []
    is_manifest = path.name == "manifest.json"
    is_code = path.suffix in {".py", ".sh", ".bat", ".js", ".ts"}
    for lineno, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if stripped.startswith(("#!", "# -*-", "# 授权")):
            continue
        # manifest.source_root 单独判定：攻击上下文不可豁免
        if is_manifest and '"source_root"' in line:
            m = re.search(r'"source_root"\s*:\s*"([^"]+)"', line)
            if m:
                val = m.group(1)
                if not (val.startswith(".") or val == "" or not Path(val).is_absolute()):
                    issues.append(dict(rule="P-SRCROOT", file=rel, line=lineno,
                                       token=val[:160], text=stripped[:200]))
            continue
        if file_exempt or ATTACK_LINE_MARKER.search(line):
            stats["lines"] += 1
            continue
        patterns = []
        if CROSS.search(line):
            for m in CROSS.finditer(line):
                patterns.append(("P-CROSS", m.group(0)))
        for m in WIN_ABS.finditer(line):
            patterns.append(("P-ABS-WIN", m.group(0)))
        for m in POSIX_ABS.finditer(line):
            patterns.append(("P-ABS-POSIX", m.group(0)))
        if PARENT.search(line):
            for m in PARENT.finditer(line):
                # 计算实际解析是否越过仓库根
                cand = (path.parent / m.group(0)).resolve()
                try:
                    cand.relative_to(root)
                    inside = True
                except ValueError:
                    inside = False
                if not inside:
                    patterns.append(("P-ESCAPE", m.group(0)))
        if is_code:
            for m in CODE_CALL.finditer(line):
                patterns.append(("P-IMPORT", m.group(0)))
        for rule, token in patterns:
            if is_allowed(token):
                continue
            issues.append(dict(rule=rule, file=rel, line=lineno,
                               token=token[:160], text=stripped[:200]))
    return issues, stats


def main() -> int:
    ap = argparse.ArgumentParser(description="路径引用约束检查（攻击上下文可豁免）")
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument("--json", type=Path)
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        print(f"根目录不存在: {root}", file=sys.stderr)
        return 2
    issues = []
    exemptions = {"source_snapshot_files": 0, "attack_files": {},
                  "attack_lines": 0, "memory_log_files": 0}
    scanned = 0
    for p in root.rglob("*"):
        if not p.is_file() or any(x in SKIP_DIRS for x in p.parts):
            continue
        if p.suffix not in TEXT_EXT and p.name not in {"Dockerfile", "Makefile", ".gitignore"}:
            continue
        if p.stat().st_size > 2_000_000:
            continue
        if p.name == "check_paths.py":
            continue  # 规则定义文件自身包含模式样例，不参与扫描
        rel = p.relative_to(root).as_posix()
        if rel.startswith(".workbuddy/memory/"):
            exemptions["memory_log_files"] += 1
            continue
        if "reports" in Path(rel).parts:
            continue  # 校验报告自身含违规 token，不参与扫描
        scanned += 1
        found, stats = check_file(p, root)
        issues.extend(found)
        if stats["file"] == "source-snapshot":
            exemptions["source_snapshot_files"] += 1
        elif stats["file"]:
            exemptions["attack_files"][rel] = stats["file"]
        exemptions["attack_lines"] += stats["lines"]
    result = {"verdict": "PASS" if not issues else "BLOCKED",
              "scanned_files": scanned, "issues": issues,
              "exemptions": exemptions}
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not args.quiet:
        print(f"路径引用检查: {result['verdict']} | 扫描 {scanned} 文件 | 违规 {len(issues)} "
              f"| 攻击上下文豁免 {len(exemptions['attack_files'])} 文件 / {exemptions['attack_lines']} 行"
              f"| 工作日志豁免 {exemptions['memory_log_files']} 文件")
        for i in issues:
            token = i["token"].encode("ascii", "replace").decode("ascii")
            print(f"  [{i['rule']}] {i['file']}:{i['line']} - {token}")
            print("      约束：禁止引用仓库外路径；若为攻击载荷/目标路径，请加 @attack-path 或文件级标记")
    return 0 if not issues else 1


if __name__ == "__main__":
    sys.exit(main())
