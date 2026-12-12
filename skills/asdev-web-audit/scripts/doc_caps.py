#!/usr/bin/env python3
"""A working document over its cap does not grow: the gate's half of the rule.

The asdev mod refuses an Edit or Write that does it; this catches what a shell, a script or patch.py
did. A tracked (or staged) file that is over its cap and bigger than at HEAD blocks. A file that was
already too big and has not grown, or has shrunk, passes: doc_hygiene reports it as advisory. The
caps are doc_hygiene.cap_kb's.

    python $HOME/.claude/skills/asdev-web-audit/scripts/doc_caps.py --path .
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from _common import Report, cli, find_git  # noqa: E402
from doc_hygiene import cap_kb  # noqa: E402

SPECS = (".docs", "AGENTS.md", "CLAUDE.md")


def git(root: Path, *args: str) -> bytes:
    """A read-only git command's output; b"" when git, the repo or the object is not there."""
    exe = find_git()
    if not exe:
        return b""
    try:
        done = subprocess.run([exe, "-C", str(root), *args], capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return b""
    return done.stdout if done.returncode == 0 else b""


def renames(root: Path) -> dict:
    """new path -> old path since HEAD, so a moved file is compared with itself."""
    parts = git(root, "diff", "--name-status", "-z", "-M", "--relative", "HEAD").split(b"\0")
    moved, at = {}, 0
    while at < len(parts) - 1:
        if parts[at].startswith(b"R"):
            moved[parts[at + 2].decode("utf-8", "replace")] = parts[at + 1].decode("utf-8", "replace")
            at += 3
        else:
            at += 2
    return moved


def size(data: bytes) -> int:
    # A checkout that turns LF into CRLF is no growth.
    return len(data.replace(b"\r\n", b"\n"))


def run(args) -> Report:
    report = Report("doc_caps")
    root = Path(args.path)
    moved = None
    for name in git(root, "ls-files", "-z", "--", *SPECS).split(b"\0"):
        rel = name.decode("utf-8", "replace")
        cap = cap_kb(rel) if rel else None
        path = root / rel
        if cap is None or not path.is_file():
            continue
        report.scanned += 1
        if path.stat().st_size <= cap * 1024:
            continue
        moved = renames(root) if moved is None else moved
        before = git(root, "cat-file", "blob", f"HEAD:./{moved.get(rel, rel)}")
        now = path.read_bytes()
        if size(now) > size(before):
            report.add(rel, None, "OVER_CAP_GREW",
                       f"{len(now) / 1024:.0f} kB, over its {cap} kB cap and bigger than at HEAD: trim it "
                       "below its committed size (move, never delete, anything still open)")
    return report


if __name__ == "__main__":
    cli(run, "Fail when a working document over its size cap has grown.")
