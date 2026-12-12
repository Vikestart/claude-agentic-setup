"""Tests for owner_tasks.py, through its command line and the audit gate.

Each check holds one promise: a named item moves word for word to the archive and nothing else
leaves; an unclear name moves nothing; a parent keeps its open sub-item; an item that vanished, even
in a commit, fails --check and the gate; an item with a line added does not; CRLF survives.
Prints one line per check and `N/N ok` last; exit 1 on any failure.
"""
import datetime
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
results: list = []
# The lock lives in a throwaway folder, never the real ~/.claude/asdev-dashboard/.
os.environ["ASDEV_DASHBOARD_DIR"] = tempfile.mkdtemp()

LIST = """# Owner tasks

## Jobs only you can do

- [ ] Sign the pane out of admin.
- [ ] Remove the two analytics hosts
  from the header.

  ```powershell
  & run.ps1
  ```
- [ ] Say which template maps where.
- [ ] Parent job
  - [ ] the open child
"""


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append(bool(ok))
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f": {detail}"))


def run(*cmd: str) -> tuple:
    p = subprocess.run(list(cmd), capture_output=True)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def tool(root: Path, *args: str) -> tuple:
    return run(sys.executable, str(TOOLS / "owner_tasks.py"), "--path", str(root), *args)


def git(root: Path, *args: str) -> None:
    code, out = run("git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", "-c",
                    "core.autocrlf=false", *args)
    assert code == 0, out


def project(text: str = LIST, newline: str = "\n") -> Path:
    root = Path(tempfile.mkdtemp())
    (root / ".docs").mkdir()
    write(root, text, newline)
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "list")
    return root


def write(root: Path, text: str, newline: str = "\n") -> None:
    (root / ".docs" / "owner-task.md").write_bytes(text.replace("\n", newline).encode("utf-8"))


def read(root: Path) -> str:
    return (root / ".docs" / "owner-task.md").read_bytes().decode("utf-8")


archive_rel = Path(".docs", "reference", "archive", f"{datetime.date.today():%Y-%m}", "owner-task.md")

root = project()
code, out = tool(root, "--check")
check("an untouched list has nothing missing", code == 0 and "nothing missing" in out, out)
code, out = tool(root, "--done", "analytics hosts")
kept = read(root)
archived = (root / archive_rel).read_text(encoding="utf-8")
check("--done moves the named item with its code block",
      code == 0 and "analytics" not in kept and "run.ps1" not in kept
      and "- [x] Remove the two analytics hosts\n  from the header." in archived and "& run.ps1" in archived,
      out + kept + archived)
check("--done leaves the others", "Sign the pane" in kept and "which template" in kept and "Parent job" in kept, kept)
code, out = tool(root, "--drop", "which template")
archived = (root / archive_rel).read_text(encoding="utf-8")
check("--drop archives it unticked, under its own heading",
      code == 0 and "dropped by the owner" in archived and "- [ ] Say which template" in archived, out + archived)
code, out = tool(root, "--check")
check("archived items are not missing", code == 0, out)

before = read(root)
code, out = tool(root, "--done", "the")
check("words matching several items move nothing", code == 1 and read(root) == before, out)
code, out = tool(root, "--done", "no such item")
check("words matching none move nothing", code == 1 and read(root) == before, out)
code, out = tool(root, "--done", "Parent job")
check("a parent with an open sub-item stays", code == 1 and read(root) == before and "sub-items" in out, out)

root = project()
write(root, LIST.replace("- [ ] Sign the pane", "- [x] Sign the pane"))
code, out = tool(root, "--ticked")
check("--ticked moves only what is ticked",
      code == 0 and "Sign the pane" not in read(root) and "which template" in read(root), out + read(root))

root = project()
write(root, LIST.replace("- [ ] Sign the pane out of admin.\n", ""))
git(root, "commit", "-qam", "tidy")
code, out = tool(root, "--check")
check("an item deleted in a commit is missing", code == 1 and "Sign the pane" in out, out)
code, out = run(sys.executable, str(TOOLS / "audit_all.py"), "--path", str(root))
check("and the audit gate fails on it", code == 1 and "OWNER_ITEM_LOST" in out, out)
code, out = tool(root, "--drop", "Sign the pane")
check("--drop records an item already gone", code == 0 and tool(root, "--check")[0] == 0, out)

root = project()
write(root, LIST.replace("out of admin.\n", "out of admin.\n  Update: both browsers.\n")
      .replace("  from the header.", "  from\n  the header."))
code, out = tool(root, "--check")
check("a line added under an item, or rewrapping, loses nothing", code == 0, out)
write(root, LIST.replace("out of admin", "out"))
code, out = tool(root, "--check")
check("reworded words are missing", code == 1 and "Sign the pane out of admin." in out, out)
(root / ".docs" / "owner-task.md").unlink()
code, out = tool(root, "--check")
check("a deleted list is missing every item", code == 1 and "which template" in out, out)

root = project(newline="\r\n")
code, out = tool(root, "--done", "Sign the pane")
data = (root / ".docs" / "owner-task.md").read_bytes()
check("CRLF survives a move", code == 0 and b"\r\n" in data and data.count(b"\n") == data.count(b"\r\n"), out)

root = project("# Owner tasks\n\n- [ ] Renew the domain.\n- [ ] beta child open\n- [ ] child open\n"
               "- [ ] Renew the domain.\n")
code, out = tool(root, "--done", "child open")
check("an item's whole text wins over an item containing it",
      code == 0 and "beta child open" in read(root) and "- [ ] child open" not in read(root), out + read(root))
code, out = tool(root, "--drop", "Renew the domain")
check("one of two identical items can be closed",
      code == 0 and read(root).count("Renew the domain") == 1 and not read(root).endswith("\n\n"), out + read(root))

root = project()
write(root, LIST.replace("template maps where.", "template maps where, and the two new ones."))
code, out = tool(root, "--check")
check("a full stop giving way to more words loses nothing", code == 0, out)
write(root, LIST.replace("Say which template maps where.", "Map the templates."))
code, out = tool(root, "--reworded", "Sign the pane")
check("--reworded refuses an item still listed", code == 1 and "Sign the pane" in read(root), out)
code, out = tool(root, "--reworded", "Say which template")
archived = (root / archive_rel).read_text(encoding="utf-8")
check("--reworded records the old words", code == 0 and "reworded by the owner" in archived
      and "Say which template maps where." in archived and tool(root, "--check")[0] == 0, out + archived)

root = project(newline="\r\n")
write(root, LIST.replace("- [ ] Parent job", "- [x] Parent job").replace("- [ ] Sign", "- [x] Sign"), "\r\n")
code, out = tool(root, "--ticked")
data = (root / archive_rel).read_bytes()
check("--ticked says why a ticked parent stays", code == 0 and "ticked but not moved" in out, out)
check("the archive follows the list's line endings", data.count(b"\n") == data.count(b"\r\n") > 0, repr(data))

root = project()
spec = root / "p.spec"
spec.write_text("@@@ .docs/owner-task.md\n<<<<<<< OLD\n- [ ] Sign the pane out of admin.\n======= NEW\n>>>>>>> END\n",
                encoding="utf-8")
code, out = run(sys.executable, str(TOOLS / "patch.py"), str(spec), "--root", str(root))
check("patch.py will not write the list", code == 1 and "Sign the pane" in read(root), out)

# How long --done is watched while the lock is held. Without the lock it finishes well inside this;
# with it, it cannot finish at all until the holder lets go, however slow the machine is.
WATCH = 5.0


def holder() -> subprocess.Popen:
    """Another process holding the dashboard's lock until a line arrives on its stdin."""
    code = (f"import sys; sys.path.insert(0, {str(TOOLS)!r}); import owner_tasks\n"
            f"with owner_tasks.lock(wait=60):\n    print('held', flush=True); sys.stdin.readline()")
    p = subprocess.Popen([sys.executable, "-c", code], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    assert p.stdout.readline().strip() == "held"
    return p


root = project()
p = holder()
code, out = tool(root, "--check")
check("--check does not wait for the lock", code == 0 and p.poll() is None, out)
before = read(root)
done = subprocess.Popen([sys.executable, str(TOOLS / "owner_tasks.py"), "--path", str(root), "--done", "Sign the pane"],
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
end = time.monotonic() + WATCH
while time.monotonic() < end and done.poll() is None and read(root) == before:
    time.sleep(0.05)
blocked = done.poll() is None and read(root) == before
p.stdin.write("go\n")
p.stdin.close()
p.wait()
out = done.communicate(timeout=60)[0].decode("utf-8", "replace")
check("--done waits while another process holds the lock",
      blocked and done.returncode == 0 and "Sign the pane" not in read(root), f"blocked={blocked} {out}")
check("the swap leaves no temporary file behind", not list((root / ".docs").glob("*.tmp")),
      str(list((root / ".docs").glob("*"))))

INBOX_LIST = """# Owner tasks

## Jobs only you can do

- [x] Ticked by the owner.
- [ ] Asked about.
  You (2026-12-12): use the blue one.
- [ ] Answered already.
  You (2026-12-11): which one?
  The blue one, done in 1.2.
- [ ] Dropped one.
  You (2026-12-12): drop it.
- [ ] Drop taken back.
  You (2026-12-12): drop it.
  You (2026-12-12): keep it after all.
- [ ] Untouched.
"""
root = project(INBOX_LIST)
code, out = tool(root, "--inbox")
check("--inbox names each state and what to do",
      code == 0 and "TICKED   Ticked by the owner." in out and "DROP     Dropped one." in out
      and "ANSWER   Asked about." in out and "use the blue one" in out and "ANSWERED Answered already." in out
      and "Untouched" not in out and "--drop" in out, out)
check("--inbox asks to drop only where the last You line is a drop",
      "ANSWER   Drop taken back." in out and "DROP     Drop taken back" not in out, out)
check("--inbox changes nothing", read(root) == INBOX_LIST, read(root))

print(f"{sum(results)}/{len(results)} ok")
sys.exit(0 if all(results) else 1)
