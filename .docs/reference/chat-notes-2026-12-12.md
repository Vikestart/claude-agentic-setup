# Notes for the project chats (2026-12-12)

Paste each block into the chats it names.

## Every project chat: the dashboard (skip if already pasted)

```text
FYI from the setup chat (2026-12-12): the owner now has a dashboard over every project's .docs/owner-task.md.
- The owner may tick items or add "You (date): ..." lines in your list. From the project root, run
  python $HOME/.claude/skills/asdev-web-audit/scripts/owner_tasks.py --inbox to see them and what to do.
- Reply on an indented line beneath. Never write "You (date):" lines yourself, and never use the dashboard.
- owner_tasks.py now locks the list while it writes. You call it as before.
```

## Every project chat: the brain rules

```text
FYI from the setup chat (2026-12-12): new rules for .docs/brain/, in force now (asdev-brain skill).
- A note is at most 5 kB, hubs too. One over it cannot grow: Edit and Write refuse, and the audit gate
  fails if one grows or is added over it. The index keeps 6 kB and 40 lines.
- A hub lists at most 20 notes, then splits into sub-hubs, to any depth.
- No logs in the brain: where the work stands goes in .docs/task.md, rewritten in place.
- A new lesson gets its own note.
- Split an oversize note when you next touch it; no tidy day.
```

## Nebulingo only

```text
For Nebulingo (the setup chat read your brain's file sizes, 2026-12-12):
- Your brain is not committed yet. Before its first commit, split these three, or the gate fails:
  audit-harness-gotchas (8.8 kB), powershell-native-arg-quoting (5.9 kB), held-work-wip-branches (5.6 kB).
- hub-tooling-traps lists 26 notes (limit 20): split it into sub-hubs.
- Remove your brain-notes-short-clustered note and its index line: the shared rule covers it now. It is
  uncommitted, so git has no copy: move anything extra it says into another note first.
```
