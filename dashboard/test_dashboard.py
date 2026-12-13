"""Tests for the owner's dashboard (lists.py, server.py) and its round trips with owner_tasks.py.

Each check holds one promise: a click changes only its item, byte for byte (LF, CRLF, BOM, no final
line break); it never overwrites a write that came in meanwhile (fresh re-read, the byte check before
the swap and again before every retry, the lock); a moved or twinned item refuses the click; the
gate stays clean through every round trip; the server refuses a wrong Host, Origin or token, big
bodies and path tricks; a click overwritten later is reported and can be put back.
Everything runs in temporary folders, never the real lists or ~/.claude/asdev-dashboard/.
Prints one line per check and `N/N ok` last; exit 1 on any failure.
"""
from __future__ import annotations

import datetime
import http.client
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent / "skills" / "asdev-web-audit" / "scripts"
DATA = Path(tempfile.mkdtemp(prefix="dash-data-"))
os.environ["ASDEV_DASHBOARD_DIR"] = str(DATA)  # owner_tasks.py in subprocesses locks here too
sys.path.insert(0, str(HERE))

import lists  # noqa: E402
import server  # noqa: E402

ot = lists.ot
TODAY = datetime.date.today().isoformat()
results: list = []

LIST = """# Owner tasks

Intro line. With an odd break.

## Jobs only you can do

- [ ] Sign the pane out of admin.
- [ ] Clear the rows on the dev database. Without
      `--delete` it only counts.

```powershell
& run.ps1 --delete
```

- [ ] Parent job
  with more words.
  - [ ] the open child
- [ ] Holds a fence:
  ```text
  - [ ] not a real item
  ```
- [ ] Renew the domain.
- [ ] Renew the domain.

## Questions waiting for you

- [ ] Which colour?

## Screens to check

**How to check:** sign in yourself.

### 1.22.1

#### Signed out

- [ ] The menu does not jump.
- [x] Ticked already.

#### Not ready yet (do not check)

- The new editor.

## Before going commercial

- [ ] A lawyer's read.
"""


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append(bool(ok))
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f": {str(detail)[:600]}"))


def run(*cmd: str) -> tuple:
    p = subprocess.run(list(cmd), capture_output=True)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def git(root: Path, *args: str) -> None:
    code, out = run("git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", "-c",
                    "core.autocrlf=false", *args)
    assert code == 0, out


def tool(root: Path, *args: str) -> tuple:
    return run(sys.executable, str(TOOLS / "owner_tasks.py"), "--path", str(root), *args)


def project(text: str = LIST, newline: str = "\n", bom: bool = False, commit: bool = True) -> Path:
    root = Path(tempfile.mkdtemp(prefix="dash-proj-"))
    (root / ".docs").mkdir()
    write(root, (b"\xef\xbb\xbf" if bom else b"") + text.replace("\n", newline).encode("utf-8"))
    if commit:
        git(root, "init", "-q")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "list")
    return root


def listfile(root: Path) -> Path:
    return root / ".docs" / "owner-task.md"


def write(root: Path, data: bytes) -> None:
    listfile(root).write_bytes(data)


def read(root: Path) -> bytes:
    return listfile(root).read_bytes()


def board(*roots: Path) -> lists.Dashboard:
    return lists.Dashboard(list(roots), DATA)


def doc(b: lists.Dashboard, root: Path) -> dict:
    return next(p for p in b.model()["projects"] if p["name"] == root.name)


def item(b: lists.Dashboard, root: Path, title: str, nth: int = 0) -> dict:
    return [it for it in doc(b, root)["items"] if it["title"].startswith(title)][nth]


def act(b: lists.Dashboard, root: Path, title: str, action: str, text=None, nth: int = 0):
    pid = next(p.id for p in b.projects() if p.root == root)
    try:
        return b.act(pid, item(b, root, title, nth)["id"], action, text)
    except lists.Refused as exc:
        return exc


def added_only(old: bytes, new: bytes, line: bytes) -> bool:
    """`new` is `old` with exactly `line` added once, nothing else changed."""
    at = new.find(line)
    return at >= 0 and new[:at] + new[at + len(line):] == old


def removed_last(old: bytes, new: bytes, line: bytes) -> bool:
    """`new` is `old` with the last copy of `line` taken out, nothing else changed."""
    at = old.rfind(line)
    return at >= 0 and old[:at] + old[at + len(line):] == new


# ------------------------------------------------------------------ the model
root = project()
b = board(root)
d = doc(b, root)
kinds = [s["kind"] for s in d["sections"]]
check("sections are read with their kinds", kinds == ["jobs", "questions", "screens", "later"], kinds)
scr = d["sections"][2]
check("the text under a heading before its first item is kept (How to check)",
      scr["intro"] == ["**How to check:** sign in yourself."], scr["intro"])
groups = [(g["release"], g["area"], g["skip"]) for g in scr["groups"]]
check("### and #### become release and area groups; do-not-check is greyed",
      ("1.22.1", "Signed out", False) in groups and ("1.22.1", "Not ready yet (do not check)", True) in groups
      and scr["groups"][-1]["intro"] == ["- The new editor."], groups)
check("Before going commercial is not counted, ticked items are",
      d["counts"]["later"] == 1 and d["counts"]["ticked"] == 1
      and not item(b, root, "A lawyer")["counted"], d["counts"])
clear = item(b, root, "Clear the rows")
check("a continuation line belongs to the title; a fence at column 0 after an item is kept with it",
      clear["title"] == "Clear the rows on the dev database. Without `--delete` it only counts."
      and clear["after"] == ["```powershell", "& run.ps1 --delete", "```"], clear)
child = item(b, root, "the open child")
check("a sub-item is its own item under its parent",
      child["level"] == 1 and child["parent"] == item(b, root, "Parent job")["n"], child)
fence = item(b, root, "Holds a fence")
inner = item(b, root, "not a real item")
check("a checkbox inside a fence and the item holding it are read-only",
      "code block" in fence["readonly"] and "code block" in inner["readonly"], (fence["readonly"], inner["readonly"]))
r = act(b, root, "Holds a fence", "tick")
check("a read-only item refuses a click", isinstance(r, lists.Refused) and read(root) == LIST.encode(), r)
twins = [it["id"] for it in d["items"] if it["title"] == "Renew the domain."]
check("identical items carry their position and count", [(t["nth"], t["of"]) for t in twins] == [(0, 2), (1, 2)], twins)

# ------------------------------------------------------------------ byte-exact actions
for name, newline, bom in (("LF", "\n", False), ("CRLF", "\r\n", False), ("BOM", "\n", True)):
    root = project(newline=newline, bom=bom)
    b = board(root)
    before = read(root)
    act(b, root, "Sign the pane", "tick")
    after = read(root)
    check(f"{name}: a tick changes one character",
          after == before.replace(b"- [ ] Sign the pane", b"- [x] Sign the pane", 1), after[:120])
    act(b, root, "Sign the pane", "untick")
    check(f"{name}: an untick puts it back byte for byte", read(root) == before)
    act(b, root, "Clear the rows", "comment", "Run it twice\x0cplease\r\nnow.")
    line = f"      You ({TODAY}): Run it twice please now.{newline}".encode()
    check(f"{name}: a comment adds one line, joined over every line break, indented like the body",
          added_only(before, read(root), line), read(root)[:400])
    mid = read(root)
    act(b, root, "Parent job", "drop")
    line = f"  You ({TODAY}): drop it.{newline}".encode()
    check(f"{name}: a drop goes after the item's own body, before its sub-item",
          added_only(mid, read(root), line)
          and read(root).find(line) < read(root).find(b"- [ ] the open child"), read(root)[:600])
    check(f"{name}: the BOM is kept or left out as it was", read(root).startswith(b"\xef\xbb\xbf") == bom)

root = project(LIST.rstrip("\n"))
b = board(root)
before = read(root)
act(b, root, "A lawyer", "comment", "Later.")
check("the last item, with no final line break: the comment goes after, still with none",
      read(root) == before + f"\n  You ({TODAY}): Later.".encode(), read(root)[-80:])
act(b, root, "A lawyer", "uncomment")
check("taking back that comment restores the bytes", read(root) == before, read(root)[-80:])

root = project()
b = board(root)
before = read(root)
refused = [act(b, root, "Which colour", "comment", t) for t in ("bell\x07", "<!-- hide", "x" * 2001, " \n ")]
check("control characters, <!--, over 2000 characters and empty comments are refused",
      all(isinstance(r, lists.Refused) and not r.reload for r in refused) and read(root) == before, refused)

# ------------------------------------------------------------------ states
root = project()
b = board(root)
act(b, root, "Which colour", "comment", "Blue.")
check("a comment puts the item with the agent", item(b, root, "Which colour")["state"] == "agent")
note = item(b, root, "Which colour")["notes"]
check("the comment shows as a note", note == [{"line": 0, "date": TODAY, "text": "Blue.", "drop": False}], note)
write(root, read(root).replace(f"  You ({TODAY}): Blue.\n".encode(), f"  You ({TODAY}): Blue.\n  Done, blue.\n".encode()))
check("a reply beneath puts it back with the owner", item(b, root, "Which colour")["state"] == "open")
act(b, root, "Which colour", "drop")
check("a drop as the last You line makes it dropped", item(b, root, "Which colour")["state"] == "dropped")
act(b, root, "Which colour", "undrop")
check("an uncommitted drop is taken back by removing it", item(b, root, "Which colour")["state"] == "open"
      and b"drop it." not in read(root))

# ------------------------------------------------------------------ a moved item refuses
root = project()
b = board(root)
stale = item(b, root, "Sign the pane")["id"]
pid = b.projects()[0].id
write(root, read(root).replace(b"- [ ] Sign the pane out of admin.\n", b""))
before = read(root)
try:
    b.act(pid, stale, "tick")
    r = None
except lists.Refused as exc:
    r = exc
check("a removed item refuses the click and asks for a reload", r is not None and r.reload and read(root) == before, r)
root = project()
b = board(root)
stale = item(b, root, "Sign the pane")["id"]
write(root, read(root).replace(b"out of admin", b"out of the admin"))
try:
    b.act(pid, stale, "tick")
    r = None
except lists.Refused as exc:
    r = exc
check("a reworded item refuses the click", r is not None and r.reload, r)
root = project()
b = board(root)
stale = item(b, root, "Renew the domain", 1)["id"]
write(root, read(root).replace(b"## Questions", b"- [ ] Renew the domain.\n\n## Questions"))
before = read(root)
try:
    b.act(pid, stale, "tick")
    r = None
except lists.Refused as exc:
    r = exc
check("a new identical twin refuses the click", r is not None and r.reload and read(root) == before, r)

# ------------------------------------------------------------------ writes that race a click
root = project()
b = board(root)
target = item(b, root, "Sign the pane")["id"]
write(root, read(root) + b"- [ ] Added by a chat.\n")
try:
    r = b.act(b.projects()[0].id, target, "tick")
except lists.Refused as exc:
    r = exc
check("a click re-reads the list: a write since the page loaded survives",
      b"Added by a chat." in read(root) and item(b, root, "Sign the pane")["state"] == "ticked", r)


def once(fn):
    def hook():
        lists.PAUSE = None
        fn()
    return hook


root = project()
b = board(root)
lists.PAUSE = once(lambda: write(root, read(root) + b"- [ ] Written during the pause.\n"))
try:
    r = b.act(b.projects()[0].id, item(b, root, "Sign the pane")["id"], "tick")
except lists.Refused as exc:
    r = exc
lists.PAUSE = None
check("a write during the pause survives and the click is re-done",
      b"Written during the pause." in read(root) and item(b, root, "Sign the pane")["state"] == "ticked", r)

if os.name == "nt":
    root = project()
    b = board(root)
    path = listfile(root)

    def hold_then_write() -> None:
        fh = open(path, "r+b")  # an open handle makes Windows refuse the swap

        def later():
            time.sleep(0.4)
            fh.seek(0, 2)
            fh.write(b"- [ ] Written while the swap was retrying.\n")
            fh.flush()
            fh.close()
        threading.Thread(target=later).start()

    lists.PAUSE = once(hold_then_write)
    try:
        r = b.act(b.projects()[0].id, item(b, root, "Sign the pane")["id"], "tick")
    except lists.Refused as exc:
        r = exc
    lists.PAUSE = None
    time.sleep(0.2)
    check("a retried swap checks the bytes again: the other program's write survives",
          b"Written while the swap was retrying." in read(root), r)

HOLD = 1.5
root = project()
b = board(root)
code = (f"import sys, time; sys.path.insert(0, {str(TOOLS)!r}); import owner_tasks\n"
        f"with owner_tasks.lock():\n    print('held', flush=True); time.sleep({HOLD})")
holder = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True)
assert holder.stdout.readline().strip() == "held"
start = time.monotonic()
b.act(b.projects()[0].id, item(b, root, "Sign the pane")["id"], "tick")
waited = time.monotonic() - start
holder.wait()
check("a click waits while another process holds the lock",
      waited >= HOLD * 0.7 and item(b, root, "Sign the pane")["state"] == "ticked", f"{waited:.2f}s")

# ------------------------------------------------------------------ round trips with the chat's tool
root = project()
b = board(root)
act(b, root, "Sign the pane", "tick")
code, out = tool(root, "--ticked")
check("tick, then --ticked, then a clean --check",
      code == 0 and b"Sign the pane" not in read(root) and tool(root, "--check")[0] == 0, out)

root = project()
b = board(root)
act(b, root, "Which colour", "drop")
code, out = tool(root, "--inbox")
check("drop, and --inbox asks to drop it", "DROP     Which colour?" in out, out)
code, out = tool(root, "--drop", "Which colour")
check("then --drop, then a clean --check",
      code == 0 and b"Which colour" not in read(root) and tool(root, "--check")[0] == 0, out)

root = project()
b = board(root)
act(b, root, "Which colour", "drop")
git(root, "commit", "-qam", "a drop")
act(b, root, "Which colour", "undrop")
code, out = tool(root, "--inbox")
check("drop, commit, undo: a line is added, --inbox no longer asks to drop it, --check is clean",
      f"You ({TODAY}): {lists.KEEP_TEXT}".encode() in read(root) and "DROP " not in out
      and "ANSWER   Which colour?" in out and tool(root, "--check")[0] == 0, out)

# Same-day drop lines read alike: whether one is committed is decided from its own item only.
root = project()
b = board(root)
act(b, root, "Sign the pane", "drop")
git(root, "commit", "-qam", "drop A")
act(b, root, "Which colour", "drop")
committed_drop = read(root)
r = act(b, root, "Sign the pane", "undrop")
check("a committed drop is kept when another item has the same uncommitted line: undo adds a line",
      added_only(committed_drop, read(root), f"  You ({TODAY}): {lists.KEEP_TEXT}\n".encode())
      and tool(root, "--check")[0] == 0, (r, read(root)[:300]))
root = project()
b = board(root)
act(b, root, "Sign the pane", "comment", "OK.")
git(root, "commit", "-qam", "comment A")
act(b, root, "Which colour", "comment", "OK.")
before = read(root)
r = act(b, root, "Sign the pane", "uncomment")
check("a committed comment is not taken back when another item has the same uncommitted line",
      isinstance(r, lists.Refused) and read(root) == before and tool(root, "--check")[0] == 0, r)
r = act(b, root, "Which colour", "uncomment")
check("while that other item's own uncommitted twin line is taken back",
      not isinstance(r, lists.Refused) and removed_last(before, read(root), f"  You ({TODAY}): OK.\n".encode())
      and tool(root, "--check")[0] == 0, r)
root = project()
b = board(root)
act(b, root, "Which colour", "drop")
git(root, "commit", "-qam", "a drop")
act(b, root, "Which colour", "undrop")
act(b, root, "Which colour", "drop")
again = read(root)
r = act(b, root, "Which colour", "undrop")
check("a drop identical to the item's committed one, added since the commit, is taken back",
      not isinstance(r, lists.Refused) and removed_last(again, read(root), f"  You ({TODAY}): drop it.\n".encode())
      and tool(root, "--check")[0] == 0, r)
root = project(LIST.replace("- [ ] Renew the domain.\n- [ ] Renew the domain.\n", "- [ ] Renew the domain.\n"))
write(root, LIST.encode())  # a twin added since the commit
b = board(root)
act(b, root, "Renew the domain", "drop", nth=1)
before = read(root)
r = act(b, root, "Renew the domain", "undrop", nth=1)
check("an item with an identical twin cannot be told for sure: undo adds a line",
      added_only(before, read(root), f"  You ({TODAY}): {lists.KEEP_TEXT}\n".encode()), r)
root = project(commit=False)
(root / ".git").write_text("gitdir: nowhere-at-all\n", encoding="utf-8")
b = board(root)
act(b, root, "Which colour", "drop")
before = read(root)
r = act(b, root, "Which colour", "undrop")
check("when git cannot tell what is committed, undo adds a line",
      added_only(before, read(root), f"  You ({TODAY}): {lists.KEEP_TEXT}\n".encode()), r)
root = project(commit=False)
b = board(root)
act(b, root, "Which colour", "drop")
act(b, root, "Which colour", "undrop")
check("outside git nothing is committed: undo removes the drop", read(root) == LIST.encode(), read(root)[:200])
# Linked worktrees: every committed version on any ref, and each worktree's working copy, is judged.
DROP_LINE = f"  You ({TODAY}): drop it.\n".encode()
KEEP_LINE = f"  You ({TODAY}): {lists.KEEP_TEXT}\n".encode()
root = project()
wt = Path(tempfile.mkdtemp(prefix="dash-wt-")) / "wt"
git(root, "worktree", "add", "-q", "-b", "work", str(wt))
b = board(root)
act(b, root, "Which colour", "drop")
before = read(root)
r = act(b, root, "Which colour", "undrop")
check("with linked worktrees, a drop in no commit and no worktree copy is taken back",
      not isinstance(r, lists.Refused) and removed_last(before, read(root), DROP_LINE), r)
act(b, root, "Which colour", "drop")
write(wt, read(root))  # a synced copy in the worktree, not committed
before = read(root)
r = act(b, root, "Which colour", "undrop")
check("a drop a worktree's working copy holds is kept: undo adds a line", added_only(before, read(root), KEEP_LINE), r)
root = project()
wt = Path(tempfile.mkdtemp(prefix="dash-wt-")) / "wt"
git(root, "worktree", "add", "-q", "--detach", str(wt))
b = board(root)
act(b, root, "Which colour", "drop")
write(wt, read(root))
git(wt, "commit", "-qam", "snapshot on a detached worktree HEAD")
write(wt, LIST.encode())  # its working copy no longer has the drop: only the commit does
before = read(root)
r = act(b, root, "Which colour", "undrop")
check("a drop committed only on a worktree's detached HEAD is kept: undo adds a line",
      added_only(before, read(root), KEEP_LINE), r)
root = project()
git(root, "checkout", "-q", "-b", "twice")
write(root, LIST.replace("- [ ] Which colour?\n", "- [ ] Which colour?\n- [ ] Which colour?\n").encode())
git(root, "commit", "-qam", "two of it on another branch")
git(root, "checkout", "-q", "-")
b = board(root)
act(b, root, "Which colour", "drop")
before = read(root)
r = act(b, root, "Which colour", "undrop")
check("two matching items in one version on another branch keep the line: undo adds a line",
      added_only(before, read(root), KEEP_LINE), r)
root = project()
write(root, read(root).replace(b"- [ ] Which colour?\n", b"- [ ] Which colour?\n- [ ] Brand new.\n"))
b = board(root)
act(b, root, "Brand new", "drop")
before = read(root)
r = act(b, root, "Brand new", "undrop")
check("versions exist but none holds the item: undo adds a line", added_only(before, read(root), KEEP_LINE), r)

# The default rail: htdocs main checkouts with a list; a linked worktree's snapshot is not one.
htdocs = Path(tempfile.mkdtemp(prefix="dash-htdocs-"))
main_root = htdocs / "alpha"
(main_root / ".docs").mkdir(parents=True)
listfile(main_root).write_bytes(LIST.encode("utf-8"))
git(main_root, "init", "-q")
git(main_root, "add", "-A")
git(main_root, "commit", "-qm", "list")
git(main_root, "worktree", "add", "-q", "-b", "work", str(htdocs / "alpha-wt"))
(htdocs / "bare-docs" / ".docs").mkdir(parents=True)
(htdocs / "no-docs").mkdir()
saved = lists.HTDOCS
lists.HTDOCS = htdocs
try:
    roots = lists.default_roots()
    names = lists.Dashboard(None, Path(tempfile.mkdtemp(prefix="dash-data2-"))).no_list()
finally:
    lists.HTDOCS = saved
check("the default roots skip an htdocs folder that is a linked worktree",
      [p.name for p in roots[1:]] == ["alpha"] and listfile(htdocs / "alpha-wt").is_file(), roots)
check("htdocs main checkouts with .docs/ but no list are named once, quietly", names == ["bare-docs"], names)
check("a board with its own roots names none", board(root).model()["no_list"] == [], board(root).model().get("no_list"))

root = project()
b = board(root)
act(b, root, "Which colour", "comment", "Blue, please.")
write(root, read(root).replace(b"Blue, please.\n", b"Blue, please.\n  Done: blue.\n"))
reports = b.model()["reports"]
check("comment, chat reply, reload: no report and a clean --check",
      reports == [] and tool(root, "--check")[0] == 0 and item(b, root, "Which colour")["state"] == "open", reports)

# ------------------------------------------------------------------ the click log
root = project()
b = board(root)
before = read(root)
act(b, root, "Sign the pane", "tick")
write(root, before)  # an editor saves its old buffer over the tick
reports = b.model()["reports"]
check("overwriting the file after a click raises the report",
      len(reports) == 1 and reports[0]["action"] == "tick" and "Sign the pane" in reports[0]["words"], reports)
if reports:
    b.resolve_report(reports[0]["key"], "restore")
check("Put it back restores it, and the report goes",
      item(b, root, "Sign the pane")["state"] == "ticked" and b.model()["reports"] == [], read(root)[:200])
act(b, root, "Which colour", "comment", "Red.")
write(root, read(root).replace(f"  You ({TODAY}): Red.\n".encode(), b""))
reports = b.model()["reports"]
if reports:
    b.resolve_report(reports[0]["key"], "dismiss")
check("Dismiss drops a report", len(reports) == 1 and b.model()["reports"] == [], reports)
act(b, root, "Sign the pane", "untick")
act(b, root, "Sign the pane", "tick")
tool(root, "--ticked")
keys = [e["key"] for e in b.entries()]
b.model()
check("entries for archived items are pruned", len(keys) > len(b.entries()) and b.model()["reports"] == [],
      (keys, b.entries()))
backups = list((DATA / "backups").rglob("*.bak"))
folders = {p.parent for p in backups}
check("at most 10 backups per list", backups and all(len(list(f.glob("*.bak"))) <= 10 for f in folders),
      len(backups))
for n in range(12):
    act(b, root, "Which colour", "comment", f"More {n}.")
kept = sorted((DATA / "backups").glob(f"{root.name}-*/*.bak"))
check("and the 10 kept are the newest, the last holding the list before the last click",
      len(kept) == 10 and b"More 10." in kept[-1].read_bytes() and b"More 11." not in kept[-1].read_bytes(),
      len(kept))

# The prune of the log and a Dismiss both run under the lock: a Dismiss coming in while prune rewrites
# the log from its read waits for it, so it is not lost.
root = project()
b = board(root)
act(b, root, "Which colour", "comment", "Green.")
write(root, read(root).replace(f"  You ({TODAY}): Green.\n".encode(), b""))
report_key = b.model()["reports"][0]["key"]
act(b, root, "Sign the pane", "tick")
tool(root, "--ticked")
real_write = ot.atomic_write


dismisser = threading.Thread(target=lambda: b.resolve_report(report_key, "dismiss"))


def dismiss_meanwhile(path, data):
    ot.atomic_write = real_write
    dismisser.start()
    dismisser.join(1.0)  # without the lock the Dismiss is appended now, before prune's write
    real_write(path, data)


ot.atomic_write = dismiss_meanwhile
try:
    b.model()
finally:
    ot.atomic_write = real_write
dismisser.join(30)
check("a Dismiss that comes in while prune rewrites the log is kept",
      any(e["key"] == report_key and e.get("dismiss") for e in b.entries()) and b.model()["reports"] == [],
      b.entries())

# A failure after the swap is never "nothing changed"; a retried comment or drop is not written twice.
root = project()
b = board(root)
before = read(root)


def no_log(entry):
    raise OSError("disk full")


b.log = no_log
try:
    r = act(b, root, "Which colour", "comment", "Yellow.")
except OSError as exc:  # what the server answered with "Nothing changed"
    r = exc
del b.log
check("the click log failing after the swap answers saved, with a warning",
      isinstance(r, dict) and r["ok"] and "click log" in r.get("warning", "")
      and added_only(before, read(root), f"  You ({TODAY}): Yellow.\n".encode()), r)
once_saved = read(root)
r = act(b, root, "Which colour", "comment", "Yellow.")
check("a comment retried after a lost answer answers saved and is not written twice",
      isinstance(r, dict) and r["ok"] and read(root) == once_saved, r)
act(b, root, "Sign the pane", "drop")
once_saved = read(root)
r = act(b, root, "Sign the pane", "drop")
check("a drop retried after a lost answer answers saved and is not written twice",
      isinstance(r, dict) and r["ok"] and read(root) == once_saved, r)
write(root, read(root).replace(f"  You ({TODAY}): Yellow.\n".encode(), f"  You ({TODAY}): Yellow.\n  Noted.\n".encode()))
before = read(root)
act(b, root, "Which colour", "comment", "Yellow.")
check("the same comment after a reply is a new comment",
      read(root) == before.replace(b"  Noted.\n", f"  Noted.\n  You ({TODAY}): Yellow.\n".encode()), read(root)[:300])

# ------------------------------------------------------------------ unreadable lists
root = project(commit=False)
write(root, b"# Owner tasks\n\n- [ ] caf\xe9\n")
b = board(root)
d = doc(b, root)
check("a list that is not UTF-8 is shown unreadable", not d["ok"] and "UTF-8" in d["error"], d)
root = project(commit=False)
write(root, b"- [ ] big\n" + b"x" * (1024 * 1024))
check("a list over 1 MB is shown unreadable", "1 MB" in doc(board(root), root)["error"])
if os.name == "nt":
    import _winapi
    outside = project(commit=False)
    root = Path(tempfile.mkdtemp(prefix="dash-proj-"))
    _winapi.CreateJunction(str(outside / ".docs"), str(root / ".docs"))
    d = doc(board(root), root)
    check("a list that resolves outside its root is shown unreadable", not d["ok"] and "outside" in d["error"], d)
config = Path(tempfile.mkdtemp(prefix="dash-cfg-"))
a, c = project(commit=False), project(commit=False)
(config / "config.json").write_text(json.dumps({"roots": [str(a), str(c)]}), encoding="utf-8")
check("config.json replaces the default project list",
      [p.root for p in lists.Dashboard(None, config).projects()] == [a, c])

# ------------------------------------------------------------------ the server
static = Path(tempfile.mkdtemp(prefix="dash-static-"))
(static / "index.html").write_bytes(b'<meta name="dashboard-token" content="__DASHBOARD_TOKEN__">')
server.STATIC = static
root = project()
httpd = server.make_server(0, [root], DATA)
port = httpd.server_address[1]
threading.Thread(target=httpd.serve_forever, daemon=True).start()
HOST = f"127.0.0.1:{port}"
TOKEN = httpd.token


def request(method: str, path: str, headers: dict, body: bytes = b"") -> tuple[int, dict, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    conn.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
    for k, v in headers.items():
        conn.putheader(k, v)
    if method == "POST":
        conn.putheader("Content-Length", str(len(body)))
    conn.endheaders(body or None)
    resp = conn.getresponse()
    data = resp.read()
    conn.close()
    return resp.status, dict(resp.getheaders()), data


def post(path: str, data: dict, **over) -> tuple[int, dict, bytes]:
    headers = {"Host": HOST, "Origin": f"http://{HOST}", "X-Dashboard-Token": TOKEN,
               "Content-Type": "application/json", **over}
    return request("POST", path, {k: v for k, v in headers.items() if v is not None},
                   json.dumps(data).encode("utf-8"))


status, headers, body = request("GET", "/", {"Host": HOST})
check("the page gets the token in its meta tag, with the security headers",
      status == 200 and TOKEN.encode() in body and b"__DASHBOARD_TOKEN__" not in body
      and "default-src 'none'" in headers.get("Content-Security-Policy", "")
      and headers.get("X-Content-Type-Options") == "nosniff" and headers.get("Referrer-Policy") == "no-referrer"
      and headers.get("X-Frame-Options") == "DENY", (status, headers))
status, _, body = request("GET", "/api/lists", {"Host": f"localhost:{port}", "X-Dashboard-Token": TOKEN})
model = json.loads(body) if status == 200 else {}
check("GET /api/lists serves the model", status == 200 and model["projects"][0]["ok"], body[:200])
status, _, _ = request("GET", "/api/lists", {"Host": f"evil.example:{port}", "X-Dashboard-Token": TOKEN})
check("a wrong Host is refused", status == 403, status)
status, _, _ = request("GET", "/api/lists", {"Host": HOST})
check("a read without the token is refused", status == 403, status)
target = next(it for it in model["projects"][0]["items"] if it["title"].startswith("Sign the pane"))
act_body = {"project": model["projects"][0]["id"], "item": target["id"], "action": "tick", "text": None}
before = read(root)
status, _, _ = post("/api/act", act_body, Host=f"evil.example:{port}")
check("a write with a wrong Host is refused", status == 403 and read(root) == before, status)
status, _, _ = post("/api/act", act_body, Origin=None)
check("a write without Origin is refused", status == 403 and read(root) == before, status)
status, _, _ = post("/api/act", act_body, Origin="http://evil.example")
check("a write from a foreign Origin is refused", status == 403 and read(root) == before, status)
status, _, _ = post("/api/act", act_body, **{"X-Dashboard-Token": None})
check("a write without the token is refused", status == 403 and read(root) == before, status)
status, _, _ = post("/api/act", act_body, **{"X-Dashboard-Token": "wrong"})
check("a write with a wrong token is refused", status == 403 and read(root) == before, status)
status, _, _ = post("/api/act", act_body, **{"Content-Type": "text/plain"})
check("a write that is not JSON is refused", status == 400 and read(root) == before, status)
status, _, _ = post("/api/act", {**act_body, "text": "x" * 17000})
check("an oversize body is refused", status == 413 and read(root) == before, status)
status, _, body = post("/api/act", {**act_body, "project": "../../etc"})
check("an unknown project is refused", status == 404 and read(root) == before, (status, body))
tricks = ["/../lists.py", "/static/../server.py", "/%2e%2e/server.py", "/app.js/../../lists.py",
          "//lists.py", "/index.html", "/static/index.html", "/server.py", "/app.js%00.html", "/..\\lists.py"]
statuses = [request("GET", t, {"Host": HOST})[0] for t in tricks]
check("path tricks are refused", all(s == 404 for s in statuses), list(zip(tricks, statuses)))
status, _, body = post("/api/act", act_body)
check("a proper write goes through", status == 200 and json.loads(body)["ok"]
      and read(root) == before.replace(b"- [ ] Sign the pane", b"- [x] Sign the pane", 1), body[:300])
status, _, body = post("/api/act", act_body)
check("a repeated click answers 409 with reload", status == 409 and json.loads(body)["reload"], body)
real_act = httpd.board.act


def broken_act(*args):
    raise ValueError("after the swap")


httpd.board.act = broken_act
try:
    status, _, body = post("/api/act", act_body)
except (OSError, http.client.HTTPException) as exc:  # no answer at all
    status, body = None, str(exc).encode()
httpd.board.act = real_act
check("an unexpected failure is not reported as nothing changed: 500, reload",
      status == 500 and json.loads(body)["reload"] and b"Nothing changed" not in body, (status, body))
status, _, body = request("GET", "/health", {"Host": HOST})
check("/health names the app for a second start", status == 200 and server.ours(port), body)
try:
    server.make_server(port, [root], DATA).server_close()
    second = "bound"
except OSError:
    second = "refused"
check("a second server cannot take the same port", second == "refused", second)
check("a second start finds the first and exits 0", server.main(["--port", str(port)]) == 0)
import socket  # noqa: E402
foreign = socket.socket()
foreign.bind(("127.0.0.1", 0))
foreign.listen(1)
check("a port held by another program is reported", server.main(["--port", str(foreign.getsockname()[1])]) == 2)
shown: list = []
real_alert = server.alert
server.alert = shown.append
code_alert = server.main(["--port", str(foreign.getsockname()[1]), "--alert"])
code_quiet = server.main(["--port", str(foreign.getsockname()[1])])
server.alert = real_alert
check("with --alert, a held port is also said in a message box; without it, nothing waits for a click",
      code_alert == 2 and code_quiet == 2 and len(shown) == 1 and "did not start" in shown[0], shown)
launcher = (HERE / "owner-dashboard.cmd").read_text(encoding="utf-8")
check("the shortcut's launcher asks for the message box, and tests (OWNER_DASHBOARD_NO_OPEN) do not",
      'set "OPEN=--open --alert"' in launcher and 'if defined OWNER_DASHBOARD_NO_OPEN set "OPEN="' in launcher
      and "pause" not in launcher.lower(), launcher)
foreign.close()
httpd.shutdown()
httpd.server_close()

print(f"{sum(results)}/{len(results)} ok")
sys.exit(0 if all(results) else 1)
