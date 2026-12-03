# -*- coding: utf-8 -*-
"""统一的目录/文件创建、移动、重命名入口：先预检，后执行。

默认只做预检（不写盘）；确认合规后加 --apply 才真正执行。
所有操作复用 structure_gate 的同一套规则，确保 IDE、脚手架与 CI 判定一致。

示例：
  python scripts/scaffold/new_path.py --file docs/general/new-guide.md
  python scripts/scaffold/new_path.py --move docs/Old_Name.md docs/general/old-name.md --apply
  python scripts/scaffold/new_path.py --rename tests/test_old.py tests/test_new.py --apply
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

TEMPLATES = {
    ".py": "python_module.py.tmpl",
    ".md": "markdown_doc.md.tmpl",
    ".yml": "yaml_config.yaml.tmpl",
    ".yaml": "yaml_config.yaml.tmpl",
    ".sh": "shell_script.sh.tmpl",
}


def find_root() -> Path:
    """从脚本位置定位仓库根，不依赖当前工作目录。"""
    return Path(__file__).resolve().parents[2]


def preflight(root: Path, args: argparse.Namespace) -> int:
    """调用结构门禁进行预检，输出规则判定与合规路径建议。"""
    gate = root / "scripts/quality/structure_gate.py"
    command = [sys.executable, str(gate), "--root", str(root)]
    if args.file:
        command += ["--plan", args.file, "--kind", "file"]
    elif args.dir:
        command += ["--plan", args.dir, "--kind", "dir"]
    elif args.move:
        command += ["--move", args.move[0], args.move[1]]
    else:
        command += ["--rename", args.rename[0], args.rename[1]]
    if args.json:
        command.append("--json")
    proc = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", check=False)
    if proc.stdout:
        print(proc.stdout.rstrip())
    if proc.stderr:
        print(proc.stderr.rstrip(), file=sys.stderr)
    return proc.returncode


def render_template(root: Path, target: Path, template: str | None) -> bool:
    """按扩展名选取模板并写入目标；返回是否写入了模板内容。"""
    chosen = template or TEMPLATES.get(target.suffix.lower())
    if not chosen:
        return False
    source = root / "scripts/scaffold/templates" / chosen
    if not source.is_file():
        return False
    content = source.read_text(encoding="utf-8").replace("{{NAME}}", target.stem)
    target.write_text(content, encoding="utf-8")
    return True


def apply(root: Path, args: argparse.Namespace) -> int:
    """执行经预检通过的文件/目录操作，拒绝覆盖已有目标。"""
    if args.move or args.rename:
        pair = args.move or args.rename
        source = root / pair[0]
        target = root / pair[1]
        if not source.exists():
            print(f"[new-path] 源路径不存在：{pair[0]}", file=sys.stderr)
            return 1
        if target.exists():
            print(f"[new-path] 目标已存在，拒绝覆盖：{pair[1]}", file=sys.stderr)
            return 1
        target.parent.mkdir(parents=True, exist_ok=True)
        source.rename(target)
        print(f"[new-path] 已移动/重命名：{pair[0]} -> {pair[1]}")
        return 0
    rel = args.file or args.dir or ""
    target = root / rel
    if target.exists():
        print(f"[new-path] 目标已存在，拒绝覆盖：{rel}", file=sys.stderr)
        return 1
    if args.dir:
        target.mkdir(parents=True, exist_ok=False)
        print(f"[new-path] 已创建目录：{rel}")
        return 0
    target.parent.mkdir(parents=True, exist_ok=True)
    if not render_template(root, target, args.template):
        target.touch()
    print(f"[new-path] 已创建文件：{rel}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="目录规范内建的文件/目录操作入口")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--file", help="新建文件（相对仓库根）")
    group.add_argument("--dir", help="新建目录（相对仓库根）")
    group.add_argument("--move", nargs=2, metavar=("SRC", "DST"), help="移动路径")
    group.add_argument("--rename", nargs=2, metavar=("SRC", "DST"), help="重命名路径")
    parser.add_argument("--template", help="显式指定模板文件名（位于 scripts/scaffold/templates/）")
    parser.add_argument("--apply", action="store_true", help="预检通过后真正执行（默认仅预检）")
    parser.add_argument("--json", action="store_true", help="预检输出 JSON（供 IDE 消费）")
    args = parser.parse_args()
    root = find_root()
    code = preflight(root, args)
    if code != 0:
        print("[new-path] 预检未通过，未执行任何写操作；请按上方合规路径建议调整。", file=sys.stderr)
        return code
    if not args.apply:
        print("[new-path] 预检通过。确认无误后追加 --apply 执行。")
        return 0
    return apply(root, args)


if __name__ == "__main__":
    raise SystemExit(main())
