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
    ... --inbox             what the owner ticked, commented on or dropped on the dashboard
    ... --sync              only where the main folder is never committed or pulled (see below)

One live list per repository: the MAIN folder's (as `.docs/brain/` is). Run from a linked worktree,
every command works on the main folder's list and archive. The main folder commits the list and its
archive as it commits any doc; a worktree's commits leave them alone. Were a worktree to commit the
list, a later merge or pull into a main folder whose list has uncommitted changes (the owner's ticks
and `You (` lines) would abort. `--sync` copies the live list and archive into a worktree, and is ONLY
for a project whose main folder is never committed or pulled, so that abort cannot happen there.
`--check` reads this checkout's history and every committed version of the archive on any ref (an
item archived on another branch is not lost), and never counts this checkout's stale copy of the list
(a real loss from the live list would hide behind it) — except until the project has moved: the main
folder has no list but this checkout has one. Then `--check` and `--inbox` read this checkout's copy,
and the other commands change nothing and say how to move the list to the main folder (exit 2).

The owner's own lines read `You (YYYY-MM-DD): <text>` under an item; `You (...): drop it.` as the
last of them asks to drop it. Only the owner (through the dashboard) writes them. The four moving
commands take the dashboard's lock (`lock()`) and swap the list in whole; `--check` and `--inbox`
only read.

Exit 0 ok, 1 nothing matched / several did / an item is missing, 2 operational (the lock included).
"""

from __future__ import annotations

import argparse
import contextlib
import datetime
import os
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from _common import Report  # noqa: E402

REL = ".docs/owner-task.md"
ITEM = re.compile(r"^(\s*)[-*] \[([ xX])\] (.*)$")
HEADINGS = {"done": "done, confirmed by the owner", "drop": "dropped by the owner",
            "reworded": "reworded by the owner, old wording"}
END_MARKS = ".!?;:,"
YOU = re.compile(r"^\s*You \((\d{4}-\d{2}-\d{2})\): (.*)$")
DATA_ENV = "ASDEV_DASHBOARD_DIR"


def depth(line: str) -> int:
    return len(line) - len(line.lstrip())


def is_drop(text: str) -> bool:
    """A `You` line's text that asks to drop the item."""
    return text.strip().lower().rstrip(END_MARKS) == "drop it"


def data_dir() -> Path:
    """The dashboard's own folder (lock, click log, backups), outside every repository."""
    return Path(os.environ.get(DATA_ENV) or Path.home() / ".claude" / "asdev-dashboard")


if os.name == "nt":
    import msvcrt

    def _grab(fh) -> None:
        fh.seek(0)
        msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)

    def _release(fh) -> None:
        fh.seek(0)
        msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
else:
    import fcntl

    def _grab(fh) -> None:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

    def _release(fh) -> None:
        fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


@contextlib.contextmanager
def lock(wait: float = 15.0, folder: Path | None = None):
    """One writer of any owner list at a time, this tool and the dashboard alike. An operating-system
    lock: the system drops it when its process dies, so a crash never leaves it held."""
    folder = folder or data_dir()
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "lock", "a+b") as fh:
        deadline = time.monotonic() + wait
        while True:
            try:
                _grab(fh)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"another writer still holds {folder / 'lock'} after {wait:.0f} s") from None
                time.sleep(0.05)
        try:
            yield
        finally:
            _release(fh)


def swap(tmp: Path, path: Path, unchanged=None, limit: float = 3.0) -> None:
    """Put `tmp` in place of `path` in one step. Another program holding the file open makes Windows
    refuse; then wait and retry, asking `unchanged()` again before every try, since that program may
    have written in between. Raises ChangedError when it has, TimeoutError past `limit` seconds."""
    deadline = time.monotonic() + limit
    while True:
        if unchanged is not None and not unchanged():
            raise ChangedError(f"{path} changed while it was being written")
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if time.monotonic() >= deadline:
                raise TimeoutError(f"{path} is held open by another program") from None
            time.sleep(0.1)


class ChangedError(OSError):
    """The file changed on disk between reading it and swapping in the new version."""


def atomic_write(path: Path, data: bytes) -> None:
    """Write through a temporary file (`.tmp`, never `.md`) swapped in whole: a crash leaves the old file."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    try:
        swap(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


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


def own_end(lines: list[str], at: int) -> int:
    """The line after the item's own body: before its first sub-item, trailing blank lines left out."""
    return block_end(lines, at, depth(lines[at]), True)


def state(lines: list[str], at: int) -> str:
    """"ticked"; else "dropped" when its last `You` line is a drop; else "agent" when its last body
    line is a `You` line (the owner spoke last); else "open", waiting on the owner."""
    if ITEM.match(lines[at]).group(2) != " ":
        return "ticked"
    body = [ln for ln in lines[at + 1:own_end(lines, at)] if ln.strip()]
    yours = [m.group(2) for ln in body if (m := YOU.match(ln))]
    if yours and is_drop(yours[-1]):
        return "dropped"
    return "agent" if body and YOU.match(body[-1]) else "open"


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


class Place:
    """Where one run's list lives. `here` is the checkout given (its git history is what --check reads);
    `live` the same folder in the repository's main checkout, whose list and archive are the live ones.
    Outside git, or in the main checkout, the two are one folder."""

    def __init__(self, root: Path):
        self.here = Path(os.path.abspath(root))
        self.live = self.here
        try:
            found = subprocess.run(["git", "-C", str(self.here), "rev-parse", "--path-format=absolute",
                                    "--show-toplevel", "--git-common-dir"], capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=30)
        except (OSError, subprocess.TimeoutExpired):
            found = None
        lines = found.stdout.splitlines() if found is not None and found.returncode == 0 else []
        if len(lines) >= 2:
            top, common = Path(lines[0]).resolve(), Path(lines[1]).resolve()
            # A linked worktree's common dir is the main checkout's `.git`.
            main = common.parent if common.name == ".git" else top
            if main != top:
                try:
                    self.live = main / self.here.resolve().relative_to(top)
                except ValueError:
                    self.live = main
        self.linked = self.live != self.here and self.live.resolve() != self.here.resolve()
        # Not moved yet: only this checkout has a list. It stays the one counted until it is copied over.
        self.unmoved = self.linked and not (self.live / REL).is_file() and (self.here / REL).is_file()

    def move_first(self) -> str:
        return (f"owner_tasks: the owner list is not in the main folder yet; nothing changed. The main "
                f"folder's list ({self.live / REL}) is the live one for every chat and the dashboard. If the "
                "main folder's branch (or its upstream) already has the list, update the main folder (pull "
                "or merge) instead of copying. Otherwise create its `.docs` (mkdir -p) and copy "
                f"{self.here / REL} AND this checkout's {ARCHIVE_GLOB} files there, keeping their paths. A "
                "copied, untracked list must be moved aside before the main folder later pulls a branch "
                "that tracks it (git refuses to overwrite it). Then run this again.")


ARCHIVE_GLOB = ".docs/reference/archive/*/owner-task.md"


def words(path: Path) -> list[str]:
    if not path.is_file():
        return []
    return [t for _, _, t in items(path.read_text(encoding="utf-8-sig", errors="replace").splitlines())]


def git_out(root: Path, *args: str, feed: bytes = b"") -> bytes:
    """A git command's output in `root`; b"" outside git, on an error or a timeout."""
    try:
        done = subprocess.run(["git", "-C", str(root), *args], input=feed, capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return b""
    return done.stdout if done.returncode == 0 else b""


def blobs(root: Path, specs: list[bytes]) -> list[str | None]:
    """The text of each `<commit>:<path>` in one `git cat-file --batch`; None where it has none."""
    if not specs:
        return []
    raw = git_out(root, "cat-file", "--batch", feed=b"".join(s + b"\n" for s in specs))
    found: list[str | None] = []
    at = 0
    while at < len(raw) and len(found) < len(specs):
        end = raw.index(b"\n", at)
        head = raw[at:end].split()
        at = end + 1
        if len(head) == 3 and head[1] == b"blob":
            size = int(head[2])
            found.append(raw[at:at + size].decode("utf-8-sig", errors="replace"))
            at += size + 1
        else:
            found.append(None)
    return found


def committed(root: Path) -> list[list[str]]:
    """The items of every committed version of the list; [] outside git."""
    commits = git_out(root, "log", "--format=%H", "--", REL).split()
    return [[t for _, _, t in items(text.splitlines())]
            for text in blobs(root, [c + b":./" + REL.encode() for c in commits]) if text is not None]


def archived(root: Path) -> dict[str, Counter]:
    """Per archive file (its path under `root`), each item text at the highest number it has in any
    one committed version of that file, on any ref (`git log --all`); {} outside git. Unfetched
    commits cannot be seen."""
    out = git_out(root, "-c", "core.quotePath=false", "log", "--all", "--format=%x01%H", "--name-only",
                  "--relative", "--", ARCHIVE_GLOB)
    specs: list[tuple[str, bytes]] = []
    commit = b""
    for line in out.splitlines():
        if line.startswith(b"\x01"):
            commit = line[1:].strip()
        elif line.strip() and commit:
            specs.append((line.strip().decode("utf-8", errors="replace"), commit + b":./" + line.strip()))
    best: dict[str, Counter] = {}
    for (rel, _), text in zip(specs, blobs(root, [s for _, s in specs])):
        if text is not None:
            have = best.setdefault(rel, Counter())
            for t, n in Counter(t for _, _, t in items(text.splitlines())).items():
                have[t] = max(have[t], n)
    return best


def present(place: Place) -> list[str]:
    """The item texts that count as kept: the live list (and, before the move, this checkout's), and
    the archive. Each archive file counts each text at its highest number in any one version of it —
    the live file, this checkout's, or any committed one on any ref — never the sum across versions, so
    a copy of an archived item cannot hide the loss of a second, live one."""
    kept = words(place.live / REL)
    if place.unmoved:
        kept += words(place.here / REL)
    files = archived(place.here)
    # A worktree may sit inside the main folder, so each file is named against the folder it was found in.
    for base in dict.fromkeys([place.live, place.here]):
        for path in sorted(base.glob(ARCHIVE_GLOB)):
            have = files.setdefault(path.relative_to(base).as_posix(), Counter())
            for t, n in Counter(words(path)).items():
                have[t] = max(have[t], n)
    for have in files.values():
        kept += list(have.elements())
    return kept


def missing(root: Path) -> list[str]:
    """Items committed in this checkout and now neither in the live list nor in an archive (`present`).
    A linked worktree's own copy of the list never counts, unless the project has not moved yet
    (`Place.unmoved`)."""
    place = Place(root)
    present_now = present(place)
    gone: list[str] = []
    for version in committed(place.here):
        gone += [t for t in lost(version, present_now) if t not in gone]
    return [t for t in gone if not any(len(o) > len(t) and extended(t, o) for o in gone)]


def archive(root: Path, verdict: str, block: list[str], newline: str) -> Path:
    today = datetime.date.today()
    path = root / ".docs" / "reference" / "archive" / today.strftime("%Y-%m") / "owner-task.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    head, was = [f"# Owner items closed, {today:%Y-%m}"], b""
    if path.is_file():
        was = path.read_bytes()
        head, newline = [], "\r\n" if b"\r\n" in was else "\n"
    lines = [*head, "", f"## {today.isoformat()} — {HEADINGS[verdict]}", "",
             *(ln[depth(block[0]):] for ln in block)]
    atomic_write(path, was + (newline.join(lines) + newline).encode("utf-8"))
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
    atomic_write(path, (newline.join(keep) + newline).encode("utf-8"))
    return ""


def plain(text: str) -> str:
    return " ".join(text.split()).lower().rstrip(END_MARKS)


def pick(found: list[tuple[int, str]], want: str) -> list[tuple[int, str]]:
    """The items the words name: an item whose whole text they are wins over those containing them."""
    exact = [(i, t) for i, t in found if plain(t) == want]
    return exact[:1] or [(i, t) for i, t in found if want in t.lower()]


def resolve(place: Place, fragment: str, verdict: str) -> int:
    want = plain(fragment)
    root = place.live
    path = root / REL
    text = path.read_bytes().decode("utf-8") if path.is_file() else ""
    newline = "\r\n" if "\r\n" in text else "\n"
    # A rewording is recorded only for words that already left the list.
    hits = [] if verdict == "reworded" else pick([(i, t) for i, _, t in items(text.splitlines())], want)
    # An item already gone from the file (the owner deleted it, or a loss the gate found).
    gone = [] if hits else pick([(-1, t) for t in missing(place.here)], want)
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


INBOX = {
    "ticked": ("TICKED", "the owner ticked it: `--ticked` moves every ticked item to the archive"),
    "dropped": ("DROP", "the owner's last line says drop it: `--drop \"<words>\"`"),
    "agent": ("ANSWER", "act on the owner's last line, then reply on a line beneath it, indented like it"),
    "open": ("ANSWERED", "the agent replied last: nothing to do until the owner writes again"),
}


def inbox(root: Path) -> int:
    """Every item with a tick or a `You` line, and what a chat does about each. Reads only."""
    path = root / REL
    lines = path.read_text(encoding="utf-8-sig").splitlines() if path.is_file() else []
    found: dict[str, list[str]] = {k: [] for k in INBOX}
    for at, _, text in items(lines):
        yours = [m for ln in lines[at + 1:own_end(lines, at)] if (m := YOU.match(ln))]
        st = state(lines, at)
        if st == "ticked" or yours:
            words = text.split(" You (")[0]
            last = f"  (last: You ({yours[-1].group(1)}): {yours[-1].group(2)[:200]})" if yours and st == "agent" else ""
            found[st].append(f"{INBOX[st][0]:9}{words[:150]}{last}")
    shown = [ln for k in INBOX for ln in found[k]]
    if not shown:
        print("owner_tasks: inbox empty - nothing ticked, commented on or dropped")
        return 0
    print("\n".join(shown))
    print("\nWhat to do (never write a `You (` line yourself, nor use the dashboard):")
    for k, (word, what) in INBOX.items():
        if found[k]:
            print(f"  {word}: {what}")
    print(f"owner_tasks: inbox - {len(found['ticked'])} ticked, {len(found['dropped'])} to drop, "
          f"{len(found['agent'])} to answer, {len(found['open'])} answered")
    return 0


def in_endings(data: bytes, like: Path) -> bytes:
    """`data` with the line endings `like` has (CRLF or LF); as it is when `like` does not exist."""
    if not like.is_file():
        return data
    lf = data.replace(b"\r\n", b"\n")
    return lf.replace(b"\n", b"\r\n") if b"\r\n" in like.read_bytes() else lf


def sections(text: str) -> list[str]:
    """An archive file's `## ` sections, each with line endings and trailing blank lines left out."""
    found: list[list[str]] = []
    for line in text.splitlines():
        if line.startswith("## "):
            found.append([])
        if found:
            found[-1].append(line)
    return ["\n".join(trim_end(s)) for s in found]


def trim_end(lines: list[str]) -> list[str]:
    while lines and not lines[-1].strip():
        lines = lines[:-1]
    return lines


def sync(place: Place) -> int:
    """Copy the live list and archive into this worktree, one way: the list in whole, the archive only
    added to (a stale main folder may lack sections this checkout already committed). Only for a
    project whose main folder is never committed or pulled: elsewhere the main folder commits the list,
    and a worktree commit of it would make a later merge or pull into the main folder abort whenever
    its list has uncommitted changes."""
    if not place.linked:
        print("owner_tasks: this is the main folder, whose list is the live one: nothing to sync")
        return 0
    if place.unmoved:
        print(place.move_first())
        return 2
    source = place.live / REL
    if not source.is_file():
        print(f"owner_tasks: there is no {source}: nothing to sync")
        return 0
    gone = lost(words(place.here / REL), present(place))
    if gone:
        print(f"owner_tasks: not synced, nothing written: {len(gone)} item(s) in {place.here / REL} are in "
              f"neither {source} nor an archive. Put them on the live list (or close them there), then sync:")
        for t in gone:
            print(f"  - {t[:150]}")
        return 1
    copied = 0
    target = place.here / REL
    data = in_endings(source.read_bytes(), target)
    if not target.is_file() or target.read_bytes() != data:
        target.parent.mkdir(parents=True, exist_ok=True)
        atomic_write(target, data)
        copied += 1
    added = 0
    for live_file in sorted(place.live.glob(ARCHIVE_GLOB)):
        mine = place.here / live_file.relative_to(place.live)
        raw = live_file.read_bytes()
        if not mine.is_file():
            mine.parent.mkdir(parents=True, exist_ok=True)
            atomic_write(mine, raw)
            added += len(sections(raw.decode("utf-8-sig", errors="replace")))
            continue
        was = mine.read_bytes()
        have = Counter(sections(was.decode("utf-8-sig", errors="replace")))
        new = []
        for s in sections(raw.decode("utf-8-sig", errors="replace")):
            if have[s] > 0:
                have[s] -= 1
            else:
                new.append(s)
        if not new:
            continue
        newline = "\r\n" if b"\r\n" in was else "\n"
        body = was.rstrip(b"\r\n") + (newline * 2).encode() if was.strip() else b""
        atomic_write(mine, body + (newline * 2).join(s.replace("\n", newline) for s in new).encode("utf-8")
                     + newline.encode())
        added += len(new)
    print(f"owner_tasks: synced from {place.live}: list {'copied' if copied else 'already the same'}, "
          f"{added} archive section(s) added. Only for a project whose main folder is never committed or "
          "pulled: elsewhere leave the list and archive out of worktree commits (the main folder commits "
          "them), or a later merge or pull into a main folder with uncommitted list changes aborts")
    return 0


def run(args) -> Report:
    """The audit gate's part: blocking, whatever the scope, because a loss is rarely in the delta."""
    report = Report("owner_tasks")
    root = Path(args.path)
    place = Place(root)
    report.scanned = int((place.live / REL).is_file() or (place.unmoved and (place.here / REL).is_file()))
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
    what.add_argument("--inbox", action="store_true", help="what the owner ticked, commented on or dropped")
    what.add_argument("--sync", action="store_true",
                      help="from a worktree: copy the main folder's live list and archive into it. ONLY "
                           "for a project whose main folder is never committed or pulled: elsewhere the "
                           "main folder commits the list, and a worktree commit of it makes a later merge "
                           "or pull into a main folder with uncommitted list changes abort")
    args = ap.parse_args(argv)
    root = Path(args.path)
    try:
        if args.check:
            gone = missing(root)
            for t in gone:
                print(f"MISSING  {t[:150]}")
            print(f"owner_tasks: {len(gone)} item(s) missing" if gone else "owner_tasks: ok - nothing missing")
            return 1 if gone else 0
        place = Place(root)
        if args.sync:
            with lock():
                return sync(place)
        if args.inbox:
            if place.unmoved:
                print(f"owner_tasks: the main folder has no list yet; reading this checkout's copy, "
                      f"{place.here / REL}")
                return inbox(place.here)
            return inbox(place.live)
        if place.unmoved:
            print(place.move_first())
            return 2
        with lock():
            if args.ticked:
                return ticked(place.live)
            verdict = next(v for v in HEADINGS if getattr(args, v) is not None)
            return resolve(place, getattr(args, verdict), verdict)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
