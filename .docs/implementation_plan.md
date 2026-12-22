# Implementation plan — cut the setup down

**Status:** waiting for the owner's approval (2026-12-23). Nothing has been changed yet.

**Goal:** Opus 5.6 and Sonnet 5.6 decide how to work; the setup keeps only what they cannot know or
must not get wrong. Cut as much as possible (owner, 2026-12-23).

## What the investigation found

Sources: the owner's two articles, the best-practices article both link to, Anthropic's prompt-audit
checklist, and the transcripts changed since 2026-11-22 (1,588 of 3,041 files, 29% of the bytes, so
real totals are higher).

| Finding | Evidence | What it means |
|---|---|---|
| The skills are hardly opened | In a month: orchestrator 7, planner 6, handover 5, brain 4, blueprints 2, release 1, conventions 1, web-audit 0 | 84 kB of instructions does almost nothing; the chats manage without |
| Heavy agent use, spread over many near-copies | ~2,290 agents started; three executor types did 1,700 of them; 371 reviews | 15 definitions are 3 roles copied across models and efforts |
| Checking has become a ritual | ~3,160 commands ran or named `falsify.py`, ~1,110 the audit gate | The articles measured +23% cost for such rituals and +89% for a reviewer on every step |
| Our own guards block the chats | ~2,730 refused heredocs, 365 refused pipes, ~200 stops at 280k until docs were written, ~45 document-size refusals (over those files' whole life) | Each refusal costs a turn; backslashes now arrive intact in shell arguments, so the largest guard may patch a bug that is gone |
| Rules contradict each other | Shared: sensitive code goes to `opus-medium-executor`. Personal (2026-12-19): never use it | A chat has to guess |
| Little depends on the setup's inner parts | Projects' instruction files and hooks name only `audit_all.py`, `audit_delta.py`, `crlf.py` and one reviewer | Most of it can go without breaking a project |

## The cut

| Part | Now | After |
|---|---|---|
| Loaded in every chat (rules, skill and agent descriptions) | 17 kB | ~6 kB |
| `CLAUDE.shared.md` | 7.4 kB, 7 sections | ~2.5 kB (text below) |
| Agents | 15 | 3, all at `high` |
| Skills | 8, 84 kB | 4, ~20 kB |
| Audit scripts, tests included | ~40 | ~20 |
| Mod | guards, notes, compaction, usage bar | usage bar, brain start, 3 small helpers |

**Agents.** `builder` (Sonnet, the owner's rule of 2026-12-19), `reviewer` (Opus, read-only),
`designer` (Opus). One effort level. A Fable run stays possible on the owner's word through the model
setting of the call, so its six definitions go. Claude decides when an agent pays; the cap of 10 at
once stays.

**Skills.** Go: `asdev-orchestrator`, `asdev-planner`, `asdev-handover`, `asdev-brain`; what matters
in them is in the rules below. Stay, shortened: `asdev-release` (a real procedure), `asdev-conventions`
(only the traps code cannot show), `asdev-web-audit` (how to run it), `asdev-blueprints` (index
shortened; its reference files stay untouched, they hold legal and platform knowledge).

**Scripts.** Stay: the scanners and `audit_all.py`, `audit_delta.py`, `crlf.py`, `owner_tasks.py`
(the dashboard uses it), `brain.py` (the mod uses it), `falsify.py` as an optional tool. Go:
`code_map`, `code_show`, `quiet`, `patch`, `agent_audit`, `session_cost`, `prices`, `token_analyzer`,
`doc_caps`, `doc_hygiene`, `handover`, `tasks_done`, `gemini`, `share_bundle`, `sync_agents_md`,
`harness_parity`, with their tests and specs. Checked for callers first; one with a caller stays.

**Mod.** Stay: usage bar and band, brain start, the owner-list protection, and the two helpers that
fix silently (exit code kept through a pipe, line endings kept). Go: heredoc refusals (after one test
that backslashes survive), the 280k block, document caps, compaction and context-size notes, usage
notes, rule-change notes, the "pushed" check, the wait-loop and model-override refusals. The app's own
automatic compaction takes over; the note on what to keep in a summary stays.

**Settings.** Stay: the credentials deny rule and its hook, the agent cap. Go: the shipped allow rules
(auto mode judges commands now).

**Not touched:** the dashboard, project folders, `CLAUDE.personal.md` except its "Executors" line.

## New `CLAUDE.shared.md`

```markdown
# Working with me
- Do what I asked and finish it. You choose the method, the tools and how deep to go. If you notice
  other work worth doing, list it at the end and leave it alone.
- Show me a short plan and wait for my yes before a large change, or one to the database schema, live
  data, sign-in, payments or deletion of user data (`.docs/implementation_plan.md`). My yes covers the
  whole plan, staging and production included, unless it says otherwise. A new framework, package or
  build step is also my decision.
- New or redesigned UI: show me 2–4 drawn directions with your recommendation before you build. Opus
  does the design work.
- Run the tests for what you changed, once, and the full suite once at the end. For a risky change or
  a bug that is hard to reproduce, check as much as you need.
- Write to me in plain language and say what a finding means for me. When you give me options, end
  with your recommendation and why.

# Agents
- Use them when work splits into independent pieces or a wide search would flood this chat; otherwise
  do it yourself. Mine are `builder`, `reviewer` and `designer`. Fable and `max` effort only when I ask.
- A significant change to sign-in, payments, personal data, deletion or schema gets one review by a
  fresh `reviewer` before production. Fix what holds up; a new round only if the fix was significant.

# Git and release
- `main` is production and `staging` is development; merging into `main` deploys at once. Never push
  straight to `main` (the setup repo excepted), and make no other branches unless I ask. Releases
  follow the `asdev-release` skill.

# Project files
- `.docs/` holds the plan, `roadmap.md`, `reference/` (decisions with their reasons) and `brain/`
  (your memory). Keep them short and current: a compaction falls back on them.
- What waits on me goes in the main folder's `.docs/owner-task.md`, never only in chat. Items leave it
  only on my word (`owner_tasks.py`), and `You (` lines are mine to write.
- Web projects are plain PHP, JS and CSS with no build step; house style is in `asdev-conventions`.
```

## Steps

1. Tag the current state `before-simplify`, so everything can be brought back with one command.
2. Rules, agents and skills, with the matching checks in `install/test_setup.py`.
3. Scripts, mod and settings, each caller checked before a file goes.
4. Setup docs: a short handover, architecture and traps cut to what still applies.
5. All setup checks once, one fresh review, commit, push. A paste-ready note for running chats and one
   for the owner's partner, whose machine gets this on her next pull.

Removed files are deleted from the folder, not moved to the archive: the tag and git keep every version.

## Verification

- `install/verify.py` passes; a fresh chat starts with no error and lists 3 agents and 4 skills.
- The gate runs in each project that calls it, read-only.
- After two weeks, the same transcript count again: refusals, agents, tokens per chat, and any mistake
  an old rule would have caught. A rule comes back only for a mistake that really happened.

## Subagents

One `opus-high-reviewer` at the end (step 5). The cut itself is one connected text, so one writer.

## Residual risks

- A dropped rule may have prevented a mistake we no longer remember. The two-week check covers it.
- Chats already running keep the old rules until their next compaction, and old agent names in
  Nebulingo's plans stop working; the note covers both.
- Automatic compaction can cut in mid-step, which the checkpoint notes avoided. If work gets lost, that
  one part comes back.

## Decisions for the owner

1. May Claude start agents without asking? Recommended: yes, within the cap of 10.
2. Falsification becomes optional instead of required. Recommended: yes.
3. Checkpoint compaction ("ready to compact") goes. Recommended: yes, the app compacts by itself.
