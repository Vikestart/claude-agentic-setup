"""Tests for the document caps: doc_caps.py (the gate), doc_hygiene's stray and size findings, and
the mod's copy of the numbers.

Prints one line per check and `N/N ok` last; exit 1 on any failure.
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import doc_hygiene as hygiene  # noqa: E402

results: list = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append(bool(ok))
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f": {detail}"))


def run(*cmd: str) -> tuple:
    p = subprocess.run(list(cmd), capture_output=True)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def git(root: Path, *args: str) -> None:
    code, out = run("git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", "-c",
                    "core.autocrlf=false", *args)
    assert code == 0, out


def put(root: Path, rel: str, kb: float, newline: str = "\n") -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    line = "x" * 63 + newline
    path.write_bytes((line * int(kb * 16)).encode("utf-8"))


def project(files: dict) -> Path:
    root = Path(tempfile.mkdtemp())
    for rel, kb in files.items():
        put(root, rel, kb)
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "docs", "--allow-empty")
    return root


def caps(root: Path) -> tuple:
    return run(sys.executable, str(TOOLS / "doc_caps.py"), "--path", str(root))


root = project({".docs/handover.md": 20, ".docs/roadmap.md": 5})
code, out = caps(root)
check("an oversized file that has not grown passes", code == 0, out)
put(root, ".docs/handover.md", 15)
code, out = caps(root)
check("trimming passes, still over or not", code == 0, out)
put(root, ".docs/handover.md", 20, "\r\n")
code, out = caps(root)
check("a change of line endings is no growth", code == 0, out)
put(root, ".docs/handover.md", 21)
code, out = caps(root)
check("an oversized file that grew blocks", code == 1 and "OVER_CAP_GREW" in out and "handover" in out, out)
code, out = run(sys.executable, str(TOOLS / "audit_all.py"), "--path", str(root))
check("and the audit gate fails on it", code == 1 and "OVER_CAP_GREW" in out, out)

root = project({})
put(root, ".docs/notes.md", 40)
code, out = caps(root)
check("an untracked file is left to the advisory check", code == 0, out)
git(root, "add", "-A")
code, out = caps(root)
check("a new oversized file blocks once staged", code == 1 and "notes.md" in out, out)

root = project({".docs/big.md": 70})
(root / ".docs" / "reference").mkdir()
git(root, "mv", ".docs/big.md", ".docs/reference/big.md")
put(root, ".docs/owner-task.md", 30)
put(root, ".docs/reference/archive/old.md", 90)
git(root, "add", "-A")
code, out = caps(root)
check("a move, the owner's list and the archive never block", code == 0, out)

expected = {".docs/implementation_plan.md": 30, ".docs/task.md": 15, ".docs/handover.md": 10,
            ".docs/backlog.md": 20, ".docs/brain/MEMORY.md": 6, ".docs/brain/note.md": 5,
            ".docs/brain/traps/deep.md": 5,
            ".docs/reference/a.md": 60, "AGENTS.md": 20, "sub/CLAUDE.md": 20, "README.md": None,
            ".docs/owner-task.md": None, ".docs/reference/archive/x.md": None, ".docs/data.json": None}
got = {rel: hygiene.cap_kb(rel) for rel in expected}
check("each kind of file has its cap", got == expected, str({k: v for k, v in got.items() if expected[k] != v}))

root = project({".docs/walkthrough.md": 1, ".docs/handover.md": 1, ".docs/backlog.md": 1,
                ".docs/owner-task.md": 1, ".docs/audits/run.md": 40})
code, out = run(sys.executable, str(TOOLS / "doc_hygiene.py"), "--path", str(root))
check("only a stray file directly in .docs is named",
      out.count("[STRAY_DOC] 1") == 1 and ".docs/walkthrough.md" in out, out)
check("any other oversized .docs file is named", "[OVER_BUDGET] 1" in out and ".docs/audits/run.md" in out, out)

guards = (TOOLS.parents[2] / "mods" / "asdev" / "hooks" / "guards.ts").read_text(encoding="utf-8")


def table(name: str) -> dict:
    body = re.search(rf"const {name}[^=]*= \{{(.*?)\}}", guards, re.S).group(1)
    return {key: int(value) for key, value in re.findall(r"'?([\w./-]+)'?: (\d+)", body)}


ours = {k.lower(): v for k, v in hygiene.BUDGET_KB.items()
        if k.startswith(".docs/") and k != ".docs/owner-task.md"}
ours[".docs/brain/memory.md"] = hygiene.MEMORY_KB
rest = {"instructions": hygiene.BUDGET_KB["AGENTS.md"], "memory": hygiene.MEMORY_KB, "brain": hygiene.BRAIN_KB,
        "reference": hygiene.REFERENCE_KB, "other": hygiene.OTHER_KB}
check("the mod's caps are these caps", table("CAPS_KB") == ours and table("REST_KB") == rest,
      f"{table('CAPS_KB')} {table('REST_KB')}")

print(f"{sum(results)}/{len(results)} ok")
sys.exit(0 if all(results) else 1)
