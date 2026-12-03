#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""环境无关性检查：保证独立 repo 可迁移到任意 OS / 环境 / 设备。

适用范围（严格，无攻击内容豁免）：
  - 配置文件：.github/workflows/*.yml、根级 *.yaml/*.toml/*.ini/*.cfg、.gitignore
  - 依赖声明：package.json / requirements*.txt / pyproject.toml / go.mod /
              Cargo.toml / *.lock / Dockerfile* / Makefile / tsconfig.json
  - 构建与启动脚本：scripts/**/*.sh|bat、.githooks/*、research 治理脚本
  - 检查/构建豁免规则：legacy-exemptions.json、CI path 过滤器等

阻断规则：
  E-ABS          配置/脚本中出现绝对路径（盘符或本地用户/挂载根）
  E-USER         硬编码本机用户名 / 设备名
  E-LOCALDEP     依赖声明使用 file: / git+file:// / 本机路径依赖
  E-LAUNCHER     sh/bat 启动器未动态解析仓库根（必须 dirname "$0" / %~dp0）
  E-PAIR         启动器缺少跨平台配对（run_*.sh 必须有 run_*.bat）
  E-HARDCODE     Makefile/脚本中 cd 到绝对路径或硬编码 /tmp 路径
提示（不阻断）：
  W-PLATFORM     平台分支 sys.platform / os.name / platform.system()
  W-ENV          直接读取环境变量但无默认值（os.environ["X"]）

用法：
  python check_portability.py [--root .] [--json PATH] [--quiet]
退出码：0=通过；1=存在阻断；2=用法错误。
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

# —— 阻断模式 ——
ABS_WIN = re.compile(r'(?<![A-Za-z0-9_])[A-Za-z]:[\\/](?![\\/])[^\s\'"`<>|,;)]*')
ABS_POSIX = re.compile(r'(?<![\w])/(?:Users|home/|Documents|文档|mnt/|private/|Volumes/)[^\s\'"`<>|,;)]*')
LOCAL_USER = re.compile(r'(?<![\w])(?:liude|USERNAME_HERE|C:\\Users\\[^\\\s]+)[^\s\'"`<>|,;)]*', re.I)
LOCAL_DEP = re.compile(r'(?:"[^\"]+"\s*:\s*)?"(?:file:[\\/]|git\+file://|\.\./[^\"]+)"')
CD_ABS = re.compile(r'\bcd\s+(?:[A-Za-z]:[\\/]|/(?:Users|home|文档|tmp/))')
HARD_TMP = re.compile(r'(?<![\w])/(?:tmp|var/tmp)/[^\s\'"`<>|,;)]+')
# —— 提示模式 ——
PLATFORM = re.compile(r'\b(?:sys\.platform|os\.name|platform\.system\s*\(|%OS%|uname\s+-)')
ENV_NO_DEFAULT = re.compile(r'os\.environ\[["\'][^"\']+["\']\]')

SKIP_DIRS = {'.git', '__pycache__', 'node_modules', '.venv', 'venv',
             'sources', 'derived', 'reports'}
# 规则定义文件自身包含模式样例，由各自 selftest 验证，不参与文本扫描
SELF_REFERENTIAL = {'check_paths.py', 'check_portability.py'}

CONFIG_DIRS = {'.github', '.githooks', 'scripts'}
CONFIG_NAMES = {
    '.gitignore', 'AGENTS.md', 'package.json', 'package-lock.json',
    'pnpm-lock.yaml', 'yarn.lock', 'requirements.txt', 'requirements-dev.txt',
    'pyproject.toml', 'Pipfile', 'Pipfile.lock', 'poetry.lock', 'Cargo.toml',
    'go.mod', 'tsconfig.json', 'Makefile', 'Dockerfile', 'Dockerfile.dev',
    'legacy-exemptions.json',
}
BUILD_EXT = {'.sh', '.bat', '.ps1', '.yml', '.yaml', '.toml', '.cfg', '.ini',
             '.json', '.md', '.py'}
TEMPLATE = re.compile(r'template|example|fixture', re.I)


def is_target(path: Path, root: Path) -> bool:
    rel = path.relative_to(root).as_posix()
    parts = Path(rel).parts
    if any(x in SKIP_DIRS for x in parts):
        return False
    if path.name in SELF_REFERENTIAL:
        return False
    if TEMPLATE.search(path.name):
        return False
    # git 钩子（可能无扩展名）与 CI 配置全部纳入
    if len(parts) >= 2 and parts[0] == '.githooks':
        return True
    if len(parts) >= 2 and parts[0] == '.github':
        return path.suffix in BUILD_EXT
    # 构建/质量脚本（含 Python）
    if len(parts) >= 2 and parts[0] == 'scripts':
        return path.suffix in BUILD_EXT
    if len(parts) >= 3 and parts[0] == '.workbuddy' and parts[1] == 'skills' \
            and parts[-2] == 'scripts':
        return path.suffix in BUILD_EXT
    if path.name in CONFIG_NAMES:
        return True
    if path.suffix == '.lock' or path.name.startswith('requirements'):
        return True
    return False


def launcher_kind(path: Path) -> str | None:
    if path.suffix == '.sh' and path.name.startswith('run_'):
        return 'sh'
    if path.suffix == '.bat' and path.name.startswith('run_'):
        return 'bat'
    return None


def check_file(path: Path, root: Path) -> tuple[list[dict], list[dict]]:
    rel = path.relative_to(root).as_posix()
    try:
        text = path.read_text(encoding='utf-8', errors='replace')
    except Exception:
        return [], []
    blocks, warns = [], []
    lines = text.splitlines()
    # Python 模块级 docstring 是用法说明，其中的示例路径不是可执行配置
    in_docstring = False
    for n, line in enumerate(lines, 1):
        s = line.strip()
        if path.suffix == '.py' and ('"""' in s or "'''" in s):
            in_docstring = not in_docstring
            continue
        if in_docstring:
            continue
        if not s or s.startswith('#'):
            # shell/python 注释跳过；但 bat 的 REM 也跳过
            continue
        if s.startswith('REM ') or s.startswith('@echo off'):
            continue
        checks = [
            ('E-ABS', ABS_WIN), ('E-ABS', ABS_POSIX),
            ('E-USER', LOCAL_USER), ('E-LOCALDEP', LOCAL_DEP),
            ('E-HARDCODE', CD_ABS), ('E-HARDCODE', HARD_TMP),
        ]
        for rule, pat in checks:
            for m in pat.finditer(line):
                blocks.append(dict(rule=rule, file=rel, line=n,
                                   token=m.group(0)[:140], text=s[:180]))
        for rule, pat in [('W-PLATFORM', PLATFORM), ('W-ENV', ENV_NO_DEFAULT)]:
            for m in pat.finditer(line):
                warns.append(dict(rule=rule, file=rel, line=n,
                                  token=m.group(0)[:140], text=s[:180]))
    # 启动器动态根解析
    kind = launcher_kind(path)
    if kind == 'sh':
        if 'dirname -- "$0"' not in text and 'dirname "$0"' not in text:
            blocks.append(dict(rule='E-LAUNCHER', file=rel, line=1,
                               token='missing dirname "$0"',
                               text='POSIX 启动器必须用 dirname "$0" 动态解析仓库根'))
    if kind == 'bat':
        if '%~dp0' not in text:
            blocks.append(dict(rule='E-LAUNCHER', file=rel, line=1,
                               token='missing %~dp0',
                               text='Windows 启动器必须用 %~dp0 动态解析仓库根'))
        elif 'for %%i in (' not in text:
            blocks.append(dict(rule='E-LAUNCHER', file=rel, line=1,
                               token='unresolved %~dp0/..',
                               text='Windows 启动器须用 for %%i 将 %~dp0.. 解析为绝对路径'))
    return blocks, warns


def main() -> int:
    ap = argparse.ArgumentParser(description='环境无关性 / 可移植性检查')
    ap.add_argument('--root', type=Path, default=Path('.'))
    ap.add_argument('--json', type=Path)
    ap.add_argument('--quiet', action='store_true')
    args = ap.parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        print(f'根目录不存在: {root}', file=sys.stderr)
        return 2
    blocks: list[dict] = []
    warns: list[dict] = []
    scanned = 0
    for p in sorted(root.rglob('*')):
        if not p.is_file() or not is_target(p, root):
            continue
        if p.stat().st_size > 2_000_000:
            continue
        scanned += 1
        b, w = check_file(p, root)
        blocks.extend(b)
        warns.extend(w)
    # 跨平台启动器配对
    launchers = {}
    for p in root.rglob('run_*'):
        k = launcher_kind(p)
        if not k:
            continue
        try:
            rel = p.relative_to(root)
        except ValueError:
            continue
        if any(x in SKIP_DIRS for x in rel.parts):
            continue
        launchers.setdefault(p.stem, set()).add(k)
    for stem, kinds in sorted(launchers.items()):
        if len(kinds) < 2:
            blocks.append(dict(rule='E-PAIR', file='scripts/', line=1,
                               token=stem,
                               text=f'启动器 {stem} 缺少配对：需要 .sh 与 .bat 各一份'))
    result = {'verdict': 'PASS' if not blocks else 'BLOCKED',
              'scanned_files': scanned,
              'blocking_issues': blocks, 'warnings': warns,
              'launchers': {k: sorted(v) for k, v in launchers.items()}}
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n',
                             encoding='utf-8')
    if not args.quiet:
        print(f'环境无关性检查: {result["verdict"]} | 扫描 {scanned} 配置/脚本 '
              f'| 阻断 {len(blocks)} | 提示 {len(warns)}')
        for i in blocks:
            print(f"  [BLOCK {i['rule']}] {i['file']}:{i['line']} - {i['token']}")
        for i in warns[:10]:
            print(f"  [WARN {i['rule']}] {i['file']}:{i['line']} - {i['token']}")
    return 0 if not blocks else 1


if __name__ == '__main__':
    sys.exit(main())
