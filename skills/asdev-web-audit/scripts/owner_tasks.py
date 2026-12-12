#!/usr/bin/env python3
"""The owner's list, `.docs/owner-task.md`: nothing leaves it without the owner's word.

Every `- [ ]` item (with the lines indented under it) stays until the owner confirms it done or says
to drop it, and then moves, word for word, to .docs/reference/archive/<YYYY-MM>/owner-task.md. Its
words are never changed; an update is added after them. `--check` (and the audit gate) reads git
history, so an item that vanished in a commit is still found. The asdev mod refuses the same edits
as they are made; keep its reading of an item the same as this one.

    python $HOME/.claude/skills/asdev-web-audit/scripts/owner_tasks.py --path . --done "words"
    ... --drop "words"      the owner said to drop it
    ... --ticked            move what the owner ticked in their editor
    ... --reworded "words"  the owner changed an item's wording themselves; records the old words
    ... --check             every item ever committed is still listed or archived

Exit 0 ok, 1 nothing matched / several did / an item is missing, 2 operational.
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from _common import Report  # noqa: E402

REL = ".docs/owner-task.md"
ITEM = re.compile(r"^(\s*)[-*] \[([ xX])\] (.*)$")
HEADINGS = {"done": "done, confirmed by the owner", "drop": "dropped by the owner",
            "reworded": "reworded by the owner, old wording"}
END_MARKS = ".!?;:,"


def depth(line: str) -> int:
    return len(line) - len(line.lstrip())


def block_end(lines: list[str], start: int, indent: int, stop_at_item: bool) -> int:
    """The line after an item: its deeper-indented lines, blank lines between them included."""
    j = start + 1
    while j < len(lines):
        k = j
        while k < len(lines) and not lines[k].strip():
            k += 1
        if k == len(lines) or depth(lines[k]) <= indent or (stop_at_item and ITEM.match(lines[k])):
            break
        j = k + 1
    return j


def items(lines: list[str]) -> list[tuple[int, bool, str]]:
    """(line index, ticked, the item's words with spacing collapsed); a sub-item is its own item."""
    found = []
    for i, line in enumerate(lines):
        m = ITEM.match(line)
        if m:
            body = lines[i + 1:block_end(lines, i, len(m.group(1)), True)]
            found.append((i, m.group(2) != " ", " ".join(" ".join([m.group(3), *body]).split())))
    return found


def extended(text: str, longer: str) -> bool:
    """`longer` is `text` with more added after it; the full stop it ended on may have given way."""
    stem = text.rstrip(END_MARKS)
    return longer.startswith(stem) and (len(longer) == len(stem) or longer[len(stem)] in " (" + END_MARKS)


def lost(old: list[str], new: list[str]) -> list[str]:
    """The old items with no counterpart: the same words, or those words with more added after."""
    free = Counter(new)
    rest = []
    for text in old:
        if free[text] > 0:
            free[text] -= 1
        else:
            rest.append(text)
    gone = []
    for text in sorted(rest, key=len, reverse=True):
        longer = next((n for n in free if free[n] > 0 and extended(text, n)), None)
        if longer is None:
            gone.append(text)
        else:
            free[longer] -= 1
    return gone


def words(path: Path) -> list[str]:
    if not path.is_file():
        return []
    return [t for _, _, t in items(path.read_text(encoding="utf-8-sig", errors="replace").splitlines())]


def committed(root: Path) -> list[list[str]]:
    """The items of every committed version of the list; [] outside git."""
    def git(*args: str, feed: bytes = b"") -> bytes:
        try:
            done = subprocess.run(["git", "-C", str(root), *args], input=feed, capture_output=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            return b""
        return done.stdout if done.returncode == 0 else b""

    commits = git("log", "--format=%H", "--", REL).split()
    if not commits:
        return []
    raw = git("cat-file", "--batch", feed=b"".join(c + b":./" + REL.encode() + b"\n" for c in commits))
    versions, at = [], 0
    while at < len(raw):
        end = raw.index(b"\n", at)
        head = raw[at:end].split()
        at = end + 1
        if len(head) == 3 and head[1] == b"blob":
            size = int(head[2])
            text = raw[at:at + size].decode("utf-8-sig", errors="replace")
            versions.append([t for _, _, t in items(text.splitlines())])
            at += size + 1
    return versions


def missing(root: Path) -> list[str]:
    """Items that were committed and are now neither in the list nor in the archive."""
    present = words(root / REL)
    for path in sorted(root.glob(".docs/reference/archive/*/owner-task.md")):
        present += words(path)
    gone: list[str] = []
    for version in committed(root):
        gone += [t for t in lost(version, present) if t not in gone]
    return [t for t in gone if not any(len(o) > len(t) and extended(t, o) for o in gone)]


def archive(root: Path, verdict: str, block: list[str], newline: str) -> Path:
    today = datetime.date.today()
    path = root / ".docs" / "reference" / "archive" / today.strftime("%Y-%m") / "owner-task.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    head = [f"# Owner items closed, {today:%Y-%m}"]
    if path.is_file():
        head, newline = [], "\r\n" if b"\r\n" in path.read_bytes() else "\n"
    lines = [*head, "", f"## {today.isoformat()} — {HEADINGS[verdict]}", "",
             *(ln[depth(block[0]):] for ln in block)]
    with path.open("ab") as fh:
        fh.write((newline.join(lines) + newline).encode("utf-8"))
    return path


def close(root: Path, at: int, verdict: str) -> str:
    """Move the item on line `at` to the archive; "" when done, else why not."""
    path = root / REL
    text = path.read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    end = block_end(lines, at, depth(lines[at]), False)
    block = lines[at:end]
    if any((m := ITEM.match(ln)) and m.group(2) == " " for ln in block[1:]):
        return "it still has open sub-items: close those first"
    if verdict == "done":
        block[0] = block[0].replace("[ ]", "[x]", 1)
    # Archived first: a failure between the two leaves the item listed twice, never nowhere.
    archive(root, verdict, block, newline)
    keep = lines[:at] + lines[end:]
    if 0 < at < len(keep) and not keep[at - 1].strip() and not keep[at].strip():
        del keep[at]
    while keep and not keep[-1].strip():
        del keep[-1]
    path.write_bytes((newline.join(keep) + newline).encode("utf-8"))
    return ""


def plain(text: str) -> str:
    return " ".join(text.split()).lower().rstrip(END_MARKS)


def pick(found: list[tuple[int, str]], want: str) -> list[tuple[int, str]]:
    """The items the words name: an item whose whole text they are wins over those containing them."""
    exact = [(i, t) for i, t in found if plain(t) == want]
    return exact[:1] or [(i, t) for i, t in found if want in t.lower()]


def resolve(root: Path, fragment: str, verdict: str) -> int:
    want = plain(fragment)
    path = root / REL
    text = path.read_bytes().decode("utf-8") if path.is_file() else ""
    newline = "\r\n" if "\r\n" in text else "\n"
    # A rewording is recorded only for words that already left the list.
    hits = [] if verdict == "reworded" else pick([(i, t) for i, _, t in items(text.splitlines())], want)
    # An item already gone from the file (the owner deleted it, or a loss the gate found).
    gone = [] if hits else pick([(-1, t) for t in missing(root)], want)
    found = hits or gone
    if not want or len(found) != 1:
        print(f"owner_tasks: {len(found)} items match {fragment!r}; nothing moved")
        for _, t in found:
            print(f"  - {t[:150]}")
        return 1
    at, item = found[0]
    if gone:
        archive(root, verdict, [f"- [{'x' if verdict == 'done' else ' '}] {item}"], newline)
    else:
        why = close(root, at, verdict)
        if why:
            print(f"owner_tasks: not moved, {why}")
            return 1
    print(f"owner_tasks: {HEADINGS[verdict]}: {item[:120]}")
    return 0


def ticked(root: Path) -> int:
    path = root / REL
    moved = 0
    # From the bottom up, so a ticked sub-item leaves before its parent is judged.
    for at, is_ticked, text in reversed(items(path.read_text(encoding="utf-8").splitlines())):
        if not is_ticked:
            continue
        why = close(root, at, "done")
        if why:
            print(f"owner_tasks: ticked but not moved, {why}: {text[:120]}")
        else:
            moved += 1
    print(f"owner_tasks: moved {moved} ticked item(s) to the archive")
    return 0


def run(args) -> Report:
    """The audit gate's part: blocking, whatever the scope, because a loss is rarely in the delta."""
    report = Report("owner_tasks")
    root = Path(args.path)
    report.scanned = int((root / REL).is_file())
    for text in missing(root):
        report.add(REL, None, "OWNER_ITEM_LOST",
                   f"\"{text[:100]}\" left the list without being archived: put it back, or on the owner's "
                   "word run owner_tasks.py --done, --drop or --reworded")
    return report


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Close items on the owner's list, or check none went missing.")
    ap.add_argument("--path", default=".", help="project root (default: .)")
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--done", metavar="WORDS", help="the owner confirmed this item is done")
    what.add_argument("--drop", metavar="WORDS", help="the owner said to drop this item")
    what.add_argument("--reworded", metavar="WORDS", help="the owner changed this item's wording themselves")
    what.add_argument("--ticked", action="store_true", help="move the items the owner ticked")
    what.add_argument("--check", action="store_true", help="report missing items; exit 1 if any")
    args = ap.parse_args(argv)
    root = Path(args.path)
    try:
        if args.check:
            gone = missing(root)
            for t in gone:
                print(f"MISSING  {t[:150]}")
            print(f"owner_tasks: {len(gone)} item(s) missing" if gone else "owner_tasks: ok - nothing missing")
            return 1 if gone else 0
        if args.ticked:
            return ticked(root)
        verdict = next(v for v in HEADINGS if getattr(args, v) is not None)
        return resolve(root, getattr(args, verdict), verdict)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
