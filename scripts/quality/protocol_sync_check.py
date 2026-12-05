"""Protocol copy sync gate.

Verifies that the Interaction protocol section (§2) of AGENTS.md is copied
verbatim into the embedded text block of the cross-IDE protocol prompt.

Exit codes: 0 = in sync, 1 = mismatch (with unified diff), 2 = structural error.
"""

from __future__ import annotations

import difflib
import sys
from pathlib import Path

SEC_START = "## 2. Interaction protocol"
SEC_END = "## 3. Wake-word registry"
COPY_PATH = "docs/agents/prompts/wake-words/prompt-polishing-protocol.md"
FENCE_OPEN = "```text\n"
FENCE_CLOSE = "```"


def extract_agents_section(root: Path) -> str:
    """Extract AGENTS.md §2, from its heading up to the next chapter heading."""
    lines: list[str] = (root / "AGENTS.md").read_text(encoding="utf-8").splitlines()
    start: int | None = None
    end: int | None = None
    for index, line in enumerate(lines):
        if line.startswith(SEC_START) and start is None:
            start = index
        elif line.startswith(SEC_END) and start is not None:
            end = index
            break
    if start is None or end is None:
        raise ValueError(f"AGENTS.md missing anchors: {SEC_START!r} / {SEC_END!r}")
    return "\n".join(lines[start:end]).rstrip() + "\n"


def extract_copy_block(root: Path) -> str:
    """Extract the body inside the ```text fence of the protocol copy."""
    text: str = (root / COPY_PATH).read_text(encoding="utf-8")
    if FENCE_OPEN not in text:
        raise ValueError(f"{COPY_PATH} missing ```text fence")
    block: str = text.split(FENCE_OPEN, 1)[1].split(FENCE_CLOSE, 1)[0]
    return block.rstrip() + "\n"


def main() -> int:
    """Run the sync check and return a process exit code."""
    root: Path = Path(__file__).resolve().parent.parent.parent
    try:
        section: str = extract_agents_section(root)
        block: str = extract_copy_block(root)
    except (OSError, ValueError) as exc:
        print(f"protocol-sync: STRUCTURE ERROR: {exc}", file=sys.stderr)
        return 2

    if section == block:
        print(f"protocol-sync: OK ({len(section.splitlines())} lines verbatim)")
        return 0

    print("protocol-sync: MISMATCH - AGENTS.md §2 != protocol copy", file=sys.stderr)
    sys.stdout.writelines(
        difflib.unified_diff(
            section.splitlines(keepends=True),
            block.splitlines(keepends=True),
            fromfile="AGENTS.md §2",
            tofile=COPY_PATH,
        )
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
