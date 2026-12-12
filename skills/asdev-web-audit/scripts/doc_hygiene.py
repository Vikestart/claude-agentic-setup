"""Keep working/tracking docs lean and correctly located.

Advisory by design - these are judgement calls about your own notes, never
defects in shipped code. It exists because a bloated plan is re-read on almost
every turn: a 28KB implementation_plan.md read 15 times in one session is
~450KB of context spent on stale content that already shipped.

Checks:
  * working docs sitting in the project root instead of .docs/
  * .docs/ that is neither ignored nor intentionally tracked
  * working files over their size BUDGET (plan, task, roadmap, changelog, handover, backlog, the
    project's AGENTS.md / CLAUDE.md, its memory index, a brain note, any other .docs file) - a file
    over its cap cannot grow (`cap_kb`: the asdev mod and doc_caps.py); the after-compact hook names them too
  * reference files over REFERENCE_KB (archive/ exempt) - split by topic on the next edit
  * stray .md files directly in .docs/
  * shipped/done sections still present in the plan (delete-on-ship drift)
  * changelog entries that have grown from "1-2 concise lines" into paragraphs

.docs/reference/ is deliberately exempt from the budget and shipped-marker
checks: reference docs are durable project knowledge, updated but never
pruned. Applying delete-on-ship to them would destroy knowledge.

Run from a project root. Supports --changed / --since like the other tools.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import brain  # noqa: E402
from _common import (  # noqa: E402
    Report, ReadError, cli, git_ignored, git_tracked, in_scope, read_text,
    scope_active, scope_contains_prefix,
)

# Trackers: pruned on ship, so they should stay small.
TRACKERS = {"implementation_plan.md", "task.md"}
# Any working doc that belongs in .docs/ rather than the project root.
WORKING = TRACKERS | {"changelog.md", "roadmap.md", "backlog.md"}
# What may sit directly in .docs/.
IN_DOCS = WORKING | {"handover.md", "owner-task.md"}
WORKING_RE = re.compile(r"^(?:project_audit|.*_design|.*_audit)[\w-]*\.md$", re.I)

# Size budgets, the one source for this check and the after-compact hook. Measured 2026-10-01:
# Tilspire's roadmap 101 kB and plan 47 kB, Nebulingo's changelog 112 kB and task 70 kB, xampp-pulse's
# walkthrough 57 kB — each re-read again and again by the main chat and every agent, though the
# lifecycle rules already said to prune them; nothing checked.
BUDGET_KB = {
    ".docs/implementation_plan.md": 30,  # one phase; cleared at completion
    ".docs/task.md": 15,                  # that phase's tasks only
    ".docs/roadmap.md": 25,               # outcomes, never tasks or implementation detail
    ".docs/changelog.md": 25,             # one line per phase; older blocks rotate out
    ".docs/handover.md": 10,              # rewritten whole (2026-12: one project's had reached 315 kB)
    ".docs/backlog.md": 20,               # small fixes, deleted when done
    ".docs/owner-task.md": 20,            # advisory only: refusing an addition would lose a task
    "AGENTS.md": 20,                      # re-read on every turn (asdev-conventions)
    "CLAUDE.md": 20,
}
BUDGET_LINES = {".docs/changelog.md": 100, "AGENTS.md": 100, "CLAUDE.md": 100}
TRIM_HOW = {
    ".docs/implementation_plan.md": "keep only the active phase; durable facts go to .docs/reference/",
    ".docs/task.md": "keep only the current phase's tasks; open follow-ups become roadmap outcomes, "
                     "what waits on the owner goes to owner-task.md",
    ".docs/roadmap.md": "delete shipped items, merge duplicates, move detail into the plan when promoted",
    ".docs/handover.md": "rewrite it whole, linking rather than repeating (asdev-handover); git keeps the old one",
    ".docs/backlog.md": "delete what is done; anything phase-sized becomes a roadmap outcome",
    ".docs/owner-task.md": "close only what the owner confirmed (owner_tasks.py); never trim it otherwise",
    ".docs/changelog.md": "rotate the oldest block into a dated .docs/reference/ archive",
    "AGENTS.md": "move occasional detail to .docs/reference/ and leave a one-line pointer",
    "CLAUDE.md": "move occasional detail to .docs/reference/ and leave a one-line pointer",
}


def over_budget(root: str) -> list:
    """(relative path, what is over, how to trim) for each working file past its budget."""
    found = []
    for rel in sorted(set(BUDGET_KB) | set(BUDGET_LINES)):
        full = os.path.join(root, *rel.split("/"))
        if not os.path.isfile(full):
            continue
        kb = os.path.getsize(full) / 1024.0
        over = []
        if rel in BUDGET_KB and kb > BUDGET_KB[rel]:
            over.append(f"{kb:.0f} kB of {BUDGET_KB[rel]}")
        if rel in BUDGET_LINES:
            with open(full, encoding="utf-8", errors="replace") as fh:
                n = sum(1 for _ in fh)
            if n > BUDGET_LINES[rel]:
                over.append(f"{n} lines of {BUDGET_LINES[rel]}")
        if over:
            found.append((rel, ", ".join(over), TRIM_HOW[rel]))
    memory = memory_index(root)
    if memory and os.path.getsize(memory) / 1024.0 > MEMORY_KB:
        found.append((memory.replace(os.sep, "/"), f"{os.path.getsize(memory) / 1024.0:.0f} kB of {MEMORY_KB}",
                      "one short line per memory; detail belongs in the memory file it points to"))
    return found


# Any other .md under .docs/ (notes, proofs, loose plans).
OTHER_KB = 30
# A brain note is one fact, a hub a list of them (owner, 2026-12-12: one note had grown into a 626 kB log).
BRAIN_KB = 5


def cap_kb(rel: str) -> int | None:
    """The size a project file (path from its root, `/`) cannot grow past; None: no cap."""
    low = rel.lower()
    name = low.rsplit("/", 1)[-1]
    if not name.endswith(".md") or low == ".docs/owner-task.md" or low.startswith(".docs/reference/archive/"):
        return None
    if name in ("agents.md", "claude.md"):
        return BUDGET_KB["AGENTS.md"]
    if not low.startswith(".docs/"):
        return None
    if low == ".docs/brain/memory.md":
        return MEMORY_KB
    known = {k.lower(): v for k, v in BUDGET_KB.items()}
    if low in known:
        return known[low]
    if low.startswith(".docs/brain/"):
        return BRAIN_KB
    return REFERENCE_KB if low.startswith(".docs/reference/") else OTHER_KB


# The project's memory index is loaded into the main chat and every agent, like AGENTS.md
# (2026-10-01: Nebulingo's 14 kB index against Tilspire's 4.6 kB).
MEMORY_KB = 6


def memory_index(root: str) -> str:
    """The MEMORY.md Claude Code loads for this project, or "" when there is none."""
    brain_index = os.path.join(root, ".docs", "brain", "MEMORY.md")
    if os.path.isfile(brain_index):
        return brain_index
    config = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    slug = re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(root))
    path = os.path.join(config, "projects", slug, "memory", "MEMORY.md")
    return path if os.path.isfile(path) else ""
CHANGELOG_LINE_MAX = 400          # chars; a "1-2 line summary" is well under this
# Agents grep a big reference file and read slices, so size costs less than it seems (2026-10-01:
# Nebulingo's 320 kB external-llm-api.md, 36 calls, ~0.5M weighted); past this, finding the right
# slice takes extra probes.
REFERENCE_KB = 60
SHIPPED = re.compile(
    r"^\s{0,3}#{1,6}.*(?:\bshipped\b|\bcomplete[d]?\b|\bdone\b|✅)|^\s*status:\s*(?:shipped|done|complete)",
    re.I | re.M,
)


def _is_working_doc(name: str) -> bool:
    return name in WORKING or bool(WORKING_RE.match(name))


def run(args) -> Report:
    report = Report("doc_hygiene", advisory=True)
    root = args.path
    docs = os.path.join(root, ".docs")

    # 1. Working docs stranded in the project root.
    try:
        entries = sorted(os.listdir(root))
    except OSError:
        return report
    for name in entries:
        if not name.lower().endswith(".md"):
            continue
        # Agent-instruction files live in the project root by convention;
        # README ships with the code.
        if name in ("GEMINI.md", "AGENTS.md", "README.md"):
            continue
        if (os.path.isfile(os.path.join(root, name)) and _is_working_doc(name)
                and (not scope_active() or in_scope(name))):
            report.add(name, None, "DOC_NOT_IN_DOCS",
                       "working doc in the project root - move it to .docs/ "
                       "(one gitignore rule covers the whole folder)")

    for rel, over, how in over_budget(root):
        if not scope_active() or in_scope(rel):
            report.add(rel, None, "OVER_BUDGET", f"{over} - {how}")

    if not os.path.isdir(docs):
        return report

    for name in sorted(os.listdir(docs)):
        rel = f".docs/{name}"
        if (name.lower().endswith(".md") and name.lower() not in IN_DOCS
                and os.path.isfile(os.path.join(docs, name)) and (not scope_active() or in_scope(rel))):
            report.add(rel, None, "STRAY_DOC", "not a working document - move what lasts to "
                       ".docs/reference/ and retire the file (git mv to reference/archive/)")

    # 2. .docs/ is ignored by default, but the global policy permits deliberate
    # tracking in a private repository with server-side Markdown/.docs denial.
    # Flag only the ambiguous state: neither ignored nor already tracked.
    docs_relevant = (not scope_active() or scope_contains_prefix(".docs")
                     or in_scope(".gitignore"))
    if docs_relevant:
        ignored = git_ignored(root, ".docs")
        tracked = git_tracked(root, ".docs")
        if ignored is False and tracked is False:
            report.add(
                ".docs", None, "DOCS_POLICY_UNSET",
                ".docs/ is neither ignored nor tracked; add it to .gitignore, "
                "or intentionally track it only after confirming a private "
                "remote and production Markdown/.docs denial",
            )

    # The second brain's rules (brain.py check), so every gate shows a lost note or a committed
    # secret; advisory here like the rest, while `brain.py check` alone exits 1.
    if not scope_active() or scope_contains_prefix(".docs/brain"):
        out, _, skipped = brain.run("check", Path(root))
        for s in out.steps if not skipped else []:
            if not s["ok"]:
                report.add(".docs/brain", None, "BRAIN_" + re.sub(r"\W+", "_", s["step"]).upper(), s["message"])

    # Reference files are kept, never pruned, but one past REFERENCE_KB is split by topic.
    ref = os.path.join(docs, "reference")
    for dirpath, dirnames, filenames in os.walk(ref):
        dirnames[:] = [d for d in dirnames if d != "archive"]
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            kb = os.path.getsize(full) / 1024.0
            if name.lower().endswith(".md") and kb > REFERENCE_KB and (not scope_active() or in_scope(rel)):
                report.add(rel, None, "REFERENCE_TOO_LARGE",
                           f"{kb:.0f} kB of {REFERENCE_KB} - when you next edit it, split it into "
                           ".docs/reference/<topic>/ files with a short index; archive/ is exempt")

    # 3/4/5. Per-file checks. reference/ is exempt from these by design.
    for dirpath, dirnames, filenames in os.walk(docs):
        rel_dir = os.path.relpath(dirpath, root).replace(os.sep, "/")
        if "reference" in rel_dir.split("/"):
            continue
        dirnames[:] = [d for d in dirnames if d != "reference"]
        for name in sorted(filenames):
            if not name.lower().endswith(".md"):
                continue
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            if scope_active() and not in_scope(rel):
                continue
            report.scanned += 1
            cap = cap_kb(rel)
            kb = os.path.getsize(full) / 1024.0
            if cap and rel not in BUDGET_KB and rel != ".docs/brain/MEMORY.md" and kb > cap:
                report.add(rel, None, "OVER_BUDGET",
                           f"{kb:.0f} kB of {cap} - split it, or move finished material to .docs/reference/")
            try:
                text = read_text(full)
            except ReadError as exc:
                report.unread(rel, str(exc))
                continue

            if name in TRACKERS:
                hits = SHIPPED.findall(text)
                if hits:
                    report.add(rel, None, "SHIPPED_STILL_IN_PLAN",
                               f"{len(hits)} section(s) look shipped/done - "
                               "delete them and leave 1-2 lines in changelog.md")

            if name == "changelog.md":
                long_lines = [i for i, ln in enumerate(text.splitlines(), 1)
                              if len(ln) > CHANGELOG_LINE_MAX]
                if long_lines:
                    report.add(rel, long_lines[0], "CHANGELOG_VERBOSE",
                               f"{len(long_lines)} entr(y/ies) over "
                               f"{CHANGELOG_LINE_MAX} chars - the rule is a "
                               "concise 1-2 line summary per shipped phase")
    return report


if __name__ == "__main__":
    cli(run, "Check working/tracking docs are lean and correctly located.")
