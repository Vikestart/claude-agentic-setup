---
name: asdev-planner
description: Write, review and close out a planned phase — the implementation_plan.md template, the subagent roster question, the detached plan review, the roadmap/plan/task rules, and the phase-completion routine (reference docs, changelog, trim). Use when a change is large or risky enough for the Planning Gate, when writing or revising .docs/implementation_plan.md, when promoting roadmap work into a plan, or when a planned phase is complete. Not for small or medium changes that need no plan, and not for a handover (that is the asdev-handover skill).
---

# Planning

CLAUDE.md §1 holds the gate itself: when a plan is required, that you halt for approval, and what an
approval covers. This skill is how to do the work around it.

## When a plan is needed

- **Large or risky** work (CLAUDE.md §0): always.
- **Medium** work: only when the project's convention or the value of a handoff warrants it.
- **Never** for a small fix that strictly tightens a boundary — that is done directly and reported.
- If a plan is already active and the new work is not part of its phase, it goes to the roadmap.

## Working documents (`.docs/`)

| File | Holds |
|---|---|
| `roadmap.md` | Future outcomes, their order and dependencies — never tasks or implementation detail. Always exists, even if it only says it is empty. |
| `implementation_plan.md` | ONE phase: the active one, or the ready-next one. |
| `task.md` | That phase's tasks, and only those. |
| `owner-task.md` | What waits on the owner: jobs, questions, screens to check, before going commercial. One `- [ ]` each, details indented. Permanent, never trimmed; only `owner_tasks.py` closes one (`--done`, `--drop` on the owner's word; `--ticked`). Main folder's copy: live, committed. |

| `backlog.md` | Small fixes with no phase of their own, one line each, deleted when done. |

Each has a size cap (`doc_hygiene.py`): a file over it cannot grow, so trim before adding.

While a plan is active, future work goes to the roadmap. **Promote, never duplicate:** when a
roadmap item becomes the next phase, move it into the plan and delete it from the roadmap. With no
plan active, a ready phase may go straight into `implementation_plan.md`.

## Writing the plan

Size the plan to the phase — a short phase gets a short plan. Don't restate CLAUDE.md; state what is
specific to this work.

```markdown
# Implementation plan — <phase name>

**Goal:** <the outcome, and why it matters, in one or two sentences>

**Decided:** <choices already made with the owner, dated>

## Scope
- In: …
- Out: … (→ roadmap, if it is still wanted)

## Steps
1. <what changes, in which files>
   ⟲ checkpoint — <after a step that leaves a clean break: committed, or docs and code agree>

## Verification
- <check> — <what it proves>. Expected values derived from the source of truth, never hardcoded.
- Every new behaviour guard falsified (`falsify.py`; an advisory check needs only a unit test), its
  mutations kept as a file (`scripts/falsify/<phase>.json`) so a reviewer re-runs every proof at once.
- Gate: `audit_all.py --changed`, or `--since main` for release scope.

## Subagents
None — <why one writer is right> | a table: role · agent definition · exact model release · files and functions owned, each share sized to fit one agent (`asdev-orchestrator`) · checks it runs

## Release
local → staging → production (or which stage is excluded, and why)

## Residual risks
- <risk> — <what it costs if it happens>

## Open decisions
- <question for the owner, with a recommended answer>
```

## The roster question

Put the roster to the owner in chat **as its own question**, separate from pointing at the plan: one
line per agent (definition, exact model release with its version, task, files owned), for a large
phase how many continuation or correction agents it expects (`asdev-orchestrator`), or "No
subagents" with the one-line reason. Approving the roster IS the owner's request to spawn it; they may override any of it.

## Plan review — only for an intricate, sensitive or complex plan

Most plans skip this, however long. For one that qualifies, spawn a detached reviewer
(`opus-medium-reviewer`; `opus-high-reviewer` for a sensitive plan) — a standing request from the
owner, no separate ask. Give it the plan's path, its goal and the output of any mechanical sweep you
ran first, never your reasoning. Ask it to find a legitimate user flow the plan would break, a claim
with no check or a check that cannot fail, an irreversible step with no rollback, and a step in the
wrong order. Fix what holds up, say why for what you reject, and tell the owner in two to four lines.

## Presenting the plan

Point to the file in a sentence or two — don't summarize it in chat — ask the roster question, then
halt until the owner approves (what approval covers: CLAUDE.md §1).

## During the phase

- Track tasks in `task.md`.
- **Compaction checkpoints (⟲)** mark the clean breaks between steps. Once the chat is ~100k past its start, the `asdev` mod's
  note says how to compact at the next ⟲ or phase end (the work carries on after it, under `/goal`
  too). Never end a reply with `ready to compact` before the mod has said so.
- If the scope changes materially, update the plan and ask again.
- Anything discovered for later goes to the roadmap, not into the running phase.

## Completing a phase

1. **Verify** against the plan's verification section — evidence, not claims.
2. **Reference docs:** record durable architecture, decisions *with their reason*, invariants and
   caveats in `.docs/reference/`, in the file that owns the subject; a smaller lesson is a brain
   note (`asdev-brain`). Correct or remove only what has gone stale. Generated files
   (`platform-manifest.md`, dated audit reports) change only through the tool or skill that owns them. If this touches
   `CLAUDE.md` / `AGENTS.md`, keep it within its budget in `asdev-conventions`.
3. **Clear** the phase from `implementation_plan.md` and its tasks from `task.md` (`tasks_done.py`). If the approved
   plan listed another phase, promote it; otherwise the plan says no plan is active.
4. **`changelog.md`:** append one line, `Phase N — …`, linking the reference doc if there is one.
   Near ~100 lines or at a major release or year boundary, rotate the oldest block into a dated
   reference archive. Never delete release or audit history.
5. **Trim.** Run `python $HOME/.claude/skills/asdev-web-audit/scripts/doc_hygiene.py` from the project
   root and fix every `OVER_BUDGET` line (each names the file, its budget and how to trim it).
   Shipped roadmap items are deleted (the changelog keeps the history), open follow-ups move from
   `task.md` to the roadmap, and occasional detail in `AGENTS.md` moves to `.docs/reference/` behind a
   one-line pointer. Never delete a decision, an open question or unshipped work — move it.
6. **Carry on.** No fresh-chat question: the docs just updated are what a compaction falls back
   on (CLAUDE.md §1, "Compaction, not fresh chats"). Start the next
   approved phase, if any — but after the mod's note, the phase end is a
   checkpoint: compact first ("During the phase"), and the next phase starts after it.
