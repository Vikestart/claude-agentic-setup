---
name: asdev-handover
description: Hand a project over to a fresh chat — bring every .docs working document up to date, review stray docs, sweep the reference library, write handover.md, and give a short paste-ready message for the new chat. Use ONLY when the user asks for a handover or to wrap up for a new chat (another machine, their partner, a long break) — sessions never propose one; compaction handles context size. Not for ordinary phase completion, a changelog line, or a status summary.
---

# Handover

**The goal:** a new chat that reads only files can carry on without the old transcript. Whatever is
not written down is lost, and `handover.md` is rewritten whole next time, never appended to (10 kB
cap; git keeps the old one) — so durable material belongs in `.docs/reference/`, and the handover only points at it. Work through the steps in
order: each one feeds the next.

## Before you start

- **Only when the owner asks** (CLAUDE.md §1): another machine, their partner, a long break.
- **List every repo this session touched.** Each one whose state changed gets steps 0–3 in its own
  `.docs/`; the handover itself goes where the work continues.
- **A global-setup session** (`~/.claude`) hands over in `~/.claude/.docs/`, part of the shared repo
  `~/.claude/claude-agentic-setup`: commit there and push to `main` (`git pull --rebase` first).

## 0. Establish the true state — from the source, not memory

- **Nothing half-done:** finish or back out any edit in progress; if a phase is mid-flight, note
  what is done, what is not and which files are uncommitted. Never start the next phase "to save time".
- **Facts, checked now — never copied from the old handover** (it only gives the last handover's
  date): `git status`, the branch and its sync state, the commits since then, and the deployment
  state of local, staging and production. "Pushed" that was only committed and "deployed" that was
  only pushed are the usual errors; a deploy is verified by the running version (`asdev-release`).
- **Let the script gather them:** `python $HOME/.claude/skills/asdev-web-audit/scripts/handover.py
  --path . --stdout` prints the factual half from git and leaves decisions and next steps to you
  (it never overwrites a `handover.md`). Outside a git repository, run the project's own checks and
  record their results.

## 1. Working documents

Bring each in line with what actually shipped, by `asdev-planner`'s rules ("Working documents",
"Completing a phase"): `implementation_plan.md` holds the one active or ready-next phase (or says no
plan is active), `task.md` only that phase's open tasks, `roadmap.md` the remaining outcomes in order
(created if missing), `owner-task.md` every item still open (only `owner_tasks.py` closes one),
`changelog.md` one line per phase since the last handover, `backlog.md` only what
is still to fix. Then trim until `doc_hygiene.py` is clean — move, never delete,
anything still open.

## 2. Any other `.md` directly in `.docs/`

For each besides those above and `handover.md`: **still needed** → update it; **durable material**
→ move it into the reference file that owns the subject, then retire the file; **obsolete** → retire
it. Retire means delete only when git tracks it; otherwise move it to `.docs/reference/archive/`.
Report each decision in one line.

## 3. Sweep `.docs/reference/`

Collect what changed since the last handover (commits, changelog lines, this session's decisions and
traps) and record it as in `asdev-planner` step 2: decisions *with their reason*, in the file that
owns the subject; stale facts corrected; generated files only through their tool; history never
removed. Put first what a new session would otherwise rediscover the hard way. **Test it:** could a
new session act correctly from `reference/` alone? If it would have to ask "why did we…?", the answer
belongs there.

## 3b. The brain — what this session learned

Each lesson gets one home, never two (the `asdev-brain` table): a whole subject → `reference/`; a
decision with its reason, a trap or an owner correction about this project → a note in
`.docs/brain/` (update an existing one); the owner as a person or a rule for every project → one line
in `~/.claude/CLAUDE.personal.md`; already in code, git history or an instruction file → nowhere.
Correct or delete a note this session proved wrong, then run `brain.py check` until clean. Notes
reach another device only through git: commit them, and list any uncommitted in State.

## 4. Write `.docs/handover.md`

Short, and linking rather than repeating — anything written only here is lost next time:

```markdown
# Handover — <project> — <YYYY-MM-DD>

## State
- Branch: <branch>, <in sync with origin | ahead/behind>; uncommitted: <none | files, `.docs/brain/` included>
- Deployment: local <…> · staging <…> · production <…> (how each was verified)

## Since the last handover
- <one line per shipped phase or fix, linking changelog/reference>

## Decisions
- <decision> — <why> (→ `reference/<file>.md`)

## Next
1. <the immediate next step>

## Open questions for the owner
- <or "none">

## Read first
- `implementation_plan.md`, `reference/<file>.md`, …
```

## 5. The paste-ready message

End with about five lines in a fenced markdown block: the project and its path, "read
`.docs/handover.md` first", the immediate next step, and any question waiting on the owner.
Everything else belongs in the files.

## Finish

- Check that every path `handover.md` links to exists.
- If the project commits `.docs/`, commit the documentation as one docs-only commit by the project's
  branch rules, and report the true commit and push state.
- If this session changed the global `CLAUDE.md`, a skill or `~/.claude/agents`, add a second fenced
  block, an FYI for the owner's other running chats: they loaded the old instructions at start, keep
  following them and may not be offered a new agent definition. State the new rules plainly, as
  information rather than tasks.
- Report one line per step, then the paste-ready block.
- **Start the successor** so the owner need not paste: if `mcp__ccd_session__hand_off_to_session`
  loads (`ToolSearch`), hand off with a fresh context and the paste-ready message as the prompt and say
  where it started. Otherwise, outside a git repository, offer a `spawn_task` chip titled "Continue:
  <project> handover" (it starts as a side session, so tell the owner to "Detach to top level" or not
  to archive this chat meanwhile). In a git project the paste-ready block is the hand-off: a chip
  there starts in a new worktree branch, which breaks the branch rule.
