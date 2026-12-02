# Handover — `~/.claude` global setup — 2026-12-02

**Work continues in `C:\Users\aleks\.claude\claude-agentic-setup`** (the repo root). The ledger of the
current work is [`setup-audit.md`](setup-audit.md); decisions with reasons are in
[`reference/setup-architecture.md`](reference/setup-architecture.md).

## State
- Branch `main`, in sync with origin after the design-rule commit; uncommitted: only this docs update.
- Setup tests and `install/verify.py` (32 checks) green at the last code commit.
- **The narrower guards (audit step 2) are not live until the owner restarts the app.** Until then the
  old guards refuse a shell heredoc holding a backslash and piped suite runners: use the Write tool,
  `patch.py` specs, `git commit -F <file>` and `quiet.py -- <cmd>`.
- Owner-side, not done: app restart, `mdsched` (BIOS is updated, no crash since 2026-11-27).

## Since the last handover (one line each in [`changelog.md`](changelog.md) where a phase)
- **Setup audit, part A done (A1 to A7):** rules cut 11.3 to 7.2 kB, narrower guards, 9 agent
  definitions and 7 scripts archived (`.docs/reference/archive/`), four skills trimmed, budgets lowered,
  `general-purpose` explained (history, not a habit; web research is its one use).
- **Routing settled 2026-12-02:** executors Opus `medium` or Sonnet `high`; `opus-high-executor` only
  after a `medium` failure; reviewers Opus, `high` for sensitive, high-impact or cross-cutting work;
  no effort floor; main chat at `medium`.
- **Design is always Opus** (canvases, artifacts, planning the look of new front-end); Sonnet only builds
  from an approved design. In `CLAUDE.shared.md` §1 and §6, the roster, setup-architecture, brain note.

## Decisions
- Moved from Ultra to Max plan, so limits bind: Sonnet 5.5 for routine chats is the direction, but not a
  written rule until `get_usage` shows it (compare a Sonnet week with an Opus week).
- Kept against the audit's list after a caller sweep: `token_analyzer`, `harness_parity`, `sync_agents_md`.

## Next
1. **Designer agents (owner proposed, awaiting build):** `opus-high-designer` (default) and
   `opus-xhigh-designer` (owner override) so a Sonnet main chat can have canvases drawn without
   switching. They need the `Artifact` tool, which `test_setup.py` currently bans for every agent
   (`never` set) and the reviewer branch forbids Edit/Write: the test needs a designer case, and the
   brief must carry the project context and the design skills. Spawning one counts as a standing
   request for design work (like plan review), by the owner's wish "Opus always does design".
   Open question for the owner: should the designer also hand back the picked direction's build brief?
2. **Part B, the lean trial:** ask the owner which project (recommended: Tilspire only). Rows:
   falsify only for sensitive guards, the simpler compaction routine, `task.md` merged into the plan
   with no walkthrough. Baseline: the week before (`session_cost.py`, owner corrections).
3. **Session-model measurement** with `get_usage`, then decide the Sonnet-for-routine-chats rule.
4. **Second-brain phase** (plan and tasks in this folder): FYI to the Nebulingo, Tilspire and Framvis
   chats, worktree live check, completion routine.

## Open questions for the owner
- Part B project (Tilspire recommended).
- Designer agents: go ahead as proposed? (Recommended: yes, `high` default, `xhigh` on request.)

## Read first
- [`setup-audit.md`](setup-audit.md), [`reference/setup-architecture.md`](reference/setup-architecture.md),
  [`reference/traps.md`](reference/traps.md), [`implementation_plan.md`](implementation_plan.md).
