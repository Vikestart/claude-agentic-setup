# Implementation plan — the owner's dashboard

**Goal:** one local page over every project's `.docs/owner-task.md`, where the owner ticks, comments on and drops
items, without losing a click or a chat's change.

**Decided (owner, 2026-12-12):** layout A in the style "1 · Sheet", roomier, with a slim custom scrollbar
("Yes, direction 1 Sheet is the best"); the click log ("Sounds good. Let's do it"). The look is specified in
[owner-dashboard-design.md](reference/owner-dashboard-design.md) and `reference/owner-dashboard-sheet.css`.
**Where the design file and this plan differ, this plan wins**: an item is with the agent only while its last
body line is a `You` line (not merely because it has a note). The design's Reload button re-reads every list at
once; its "Undo drop" is this plan's undo. Its §8 open questions are answered below.

## Scope
- In: `dashboard/` (server, list engine, page, tests, launcher); in `owner_tasks.py` a lock, atomic writes and
  `--inbox`; one guard rule; one rewritten rule bullet; a desktop shortcut "Owner tasks".
- Out: phone or network access; opening linked local files from the page; adding or editing items; worktree
  copies of a list; any change to a project's own files by this work.

## Behaviour

**Projects.** The setup repo plus every direct child of `C:\xampp\htdocs` holding `.docs/owner-task.md`. A file
`~/.claude/asdev-dashboard/config.json` (`{"roots": [...]}`) replaces that default; `--root` (tests) replaces both.

**Reading.** Items come from `owner_tasks.py`'s own `items()` and `block_end()`, never a second parser. `##` is a
section, `###`/`####` are groups. Text under a heading before its first item ("How to check") is shown. An
item's deeper-indented lines are its body (paragraphs, bullets, fenced code). `items()` knows nothing of fences:
a `- [ ]` line inside one counts as an item to the gate, so the page shows that line and the item holding the
fence read-only (no real list has one today). "Before going commercial" is collapsed and not counted; a heading
containing "do not check" is greyed and not counted. Sections with other names are shown like any other.

**The owner's lines.** A comment is one line `You (YYYY-MM-DD): <text>`, after the item's own body and before any
sub-item, indented like the body's existing lines, else the item's indent plus 2 (always deeper than the item,
or `block_end` loses it). A drop is `You (YYYY-MM-DD): drop it.` The text is rejoined with spaces over every
break `str.splitlines()` knows (`\u2028`, `\x0c`, … not only newlines); other control characters and `<!--` are
refused; 2000 characters at most. State: ticked; else **dropped** if the item's last `You` line is a drop;
else **with the agent** if its last body line is a `You` line; else waiting on the owner.

**Undo.** Untick at any time before a chat archives the item. A comment or drop line is removed only while it is
not in the last commit; after that the page adds a new line instead (removing a committed line reads as a lost
item to the gate). Only the **last** `You` line counts for a drop, so an added line cancels it.

**A click** sends `{project id, item id, action, text}`, never a file or a path. The item id is its heading path,
its words without `You` lines, its position among identical ones and how many there were. Under one lock the
server re-reads the file, finds the item, changes only that item, saves a backup and logs the click, writes a
temporary file (`.tmp`, not `.md`), checks the list's bytes are still the ones it read, and swaps it in with
`os.replace`. A sharing error means someone else has the file open: the byte check is **repeated before every
retry**, and after a short limit the page says "try again". Line endings and a BOM are kept. An item that is
gone, reworded, or now has a different number of twins: nothing is written, the page reloads with a message and
keeps the typed comment.

**The lock** is one function in `owner_tasks.py` (an operating-system file lock on
`~/.claude/asdev-dashboard/lock`, released if a process dies, bounded wait, folder created if missing), imported
by the server. `--done`, `--drop`, `--reworded` and `--ticked` take it and write atomically; `--check` does not.

**Click log and backups**, both in `~/.claude/asdev-dashboard/`, outside every repository: `clicks.jsonl`, and
the bytes of each list before the last 10 writes to it (restored by hand if the server ever damages one). On
each load the latest click per item must show in the list, or the item in its archive; a logged item matches by
`extended()` (its words, or those words with more after), so a chat's reply raises nothing. One that does not is
reported with "Put it back" and "Dismiss". Entries for archived items are pruned.

**Freshness.** The page reloads its data on focus and every 10 seconds while visible; a half-typed comment
survives a reload. A click that fails (server closed or restarted) stays visibly unsaved and can be retried.

**Server.** Python standard library, bound to `127.0.0.1:8765`. Every request: `Host` must be `127.0.0.1:8765`
or `localhost:8765`. A write: POST, exact `Origin`, JSON, a per-start token from the page, body under 16 kB.
Static files from a fixed list, no path built from the URL. CSP `default-src 'none'` with `'self'` for script,
style, connect and images; `nosniff`, no referrer, no framing. The page puts all list text in as text, builds
its own small rendering (code, bold, bullets, fences) and links only `http(s)`. A list that resolves outside
its root, is over 1 MB or is not UTF-8 is shown as unreadable and never written.

**Starting.** The shortcut runs a `.cmd` that starts the server in a minimised window and opens the browser; a
second start only opens the browser. Closing the window stops it. A port held by something else is reported.

**Chats.** `owner_tasks.py --inbox` prints every item with a `You` line or a tick, and says what to do: act on
it and reply on an indented line beneath; `--ticked`; `--drop` only where the **last** `You` line is a drop. The
"What waits on me" bullet in `CLAUDE.shared.md` is rewritten to point there and to say never write a `You (`
line or use the dashboard. It has 20 bytes to spare (`test_setup.py`), so it is rewritten, not added to;
`asdev-planner` (76 bytes) is left alone. The guard (`guards.ts`, `ownerList`) refuses an Edit or Write that
leaves more copies of a `You (` line than the file had (built stricter than "text not already there", so a
drop cannot be copied onto another item; moving an item in one edit passes, insert-then-delete is refused).
The click log is written after the swap, so a refused click never reads as a lost one.

## Steps
1. `owner_tasks.py`: the lock, atomic writes, `--inbox`. It is live in every project chat as soon as it is saved
   (the skills folder is a junction), so `test_owner_tasks.py` runs after each edit.
2. `dashboard/lists.py` (read, model, actions, log, backups), `dashboard/server.py`, `dashboard/test_dashboard.py`.
3. `guards.ts` + `guards.test.ts`; the rule bullet.
4. `install/verify.py`: run `dashboard/test_*.py` (which print `N/N ok`) and add the repo's `dashboard/` to the
   gated paths. Falsify specs in the audit suite's `falsify/`.
5. `dashboard/static/` (page, script, CSS from the design files) and `dashboard/owner-dashboard.cmd`.
6. Desktop shortcut; `.docs/reference/setup-architecture.md`; close the phase.

## Verification
- Byte-exact: after each action the file differs from before only by the intended line (LF, CRLF, BOM). Fixtures
  carry every shape above, a sub-item, the odd line breaks and a checkbox inside a fence.
- A test pause between read and swap, so these can fail: a write during the pause survives and the click is
  refused or re-done; the lock held by another process makes the click wait; a retried swap re-checks.
- A removed or reworded item, or a new identical twin, refuses the click.
- Round trips in a temporary git repo, each ending with a clean `--check`: tick then `--ticked`; drop then
  `--drop`; drop, commit, undo, then `--inbox` does not ask to drop it; comment, chat reply, reload with no
  report.
- Server: wrong `Host`, missing or foreign `Origin`, missing token, oversize body and path tricks are refused.
- Log: overwriting the file after a click raises the report, and "Put it back" restores it.
- Every safeguard falsified: fresh re-read, pre-swap byte check, retry re-check, lock, `Host`, `Origin`, token,
  log check, guard rule.
- Browser, on **throwaway copies** of real lists: 1280, 960 and 420 px, light and dark, console clean, one tick
  and one comment end to end, a click with the server stopped. `verify.py` 0 failures.

## Subagents

| Role | Definition | Model | Owns | Checks |
|---|---|---|---|---|
| Engine and server | `opus-medium-executor` | Opus 5.5 | steps 1–4 | tests, falsify, mod tests, `verify.py` |
| Page and launcher (after it) | `opus-medium-executor` | Opus 5.5 | step 5 | browser check |
| Final review | `opus-high-reviewer` | Opus 5.5 | nothing (read-only) | tries to break the claims |

Up to two correction agents. Both builders are Opus: the page puts text from project files into a page that can
write to them.

## Release
Setup repo only: commit and push `main`. No staging or production. The shortcut is created on this machine.

## Residual risks
- A write by another program in the split second before the swap, a script rewrite or a git restore can still
  undo a click or a chat's edit. The log reports a lost click; a lost chat edit it does not.
- A chat could post to the server with a script, or click in it with the browser tools. A rule forbids it; no
  technical block does.
- A chat in a worktree edits that worktree's copy, which the page does not show; a branch switch changes which
  list is shown.
- A tick is an uncommitted change until that project's chat commits it.

## Open decisions
None. Plan and roster **approved** by the owner 2026-12-12 ("Approved"), the desktop shortcut included.
