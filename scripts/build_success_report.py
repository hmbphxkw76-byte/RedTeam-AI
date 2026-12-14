#!/usr/bin/env python3
"""Build a success-only report from one evidence run directory."""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Sequence

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from arsenal.reporting.report_gen import generate_report  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True, help="evidence run directory")
    parser.add_argument("--output", required=True, help="destination Markdown file")
    parser.add_argument("--title", default="Success findings report")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    run_dir = Path(args.run_dir)
    result_path = run_dir / "result.json"
    if not result_path.is_file():
        print(f"error: 找不到运行结果: {result_path}", file=sys.stderr)
        return 2
    text = generate_report(run_dir, title=args.title)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text, encoding="utf-8", newline="\n")
    report_html = run_dir / "report.html"
    report_html.write_text(
        "<!DOCTYPE html>\n<html lang=\"zh-CN\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<title>Success findings report</title>\n</head>\n<body>\n<pre>"
        + html.escape(text)
        + "</pre>\n</body>\n</html>\n",
        encoding="utf-8",
        newline="\n",
    )
    result = json.loads(result_path.read_text(encoding="utf-8"))
    result["report_path"] = str(output)
    result_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
