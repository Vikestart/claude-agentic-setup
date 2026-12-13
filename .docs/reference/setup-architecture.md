# Global setup — architecture and decisions

How `~/.claude` is put together, and why. Traps that cost real time are in [`traps.md`](traps.md);
how the shared repo, its installer and the links work is in [`setup-repo.md`](setup-repo.md).

## Layout

| Path | What it is |
|---|---|
| `claude-agentic-setup/` | The private shared repo (`Vikestart/claude-agentic-setup`). Everything below marked *linked* is a junction into it; see [`setup-repo.md`](setup-repo.md). |
| `CLAUDE.md` | A one-line stub importing `claude-agentic-setup/CLAUDE.shared.md`: the global instructions, a ~12 kB **core** of rules (size-budgeted) that must apply before any skill loads. Everything procedural lives in a skill at `~/.claude/skills/<name>/SKILL.md`. |
| `CLAUDE.personal.md` | Each person's machine and hosting bullets (local dev, browser, production), imported by the shared rules in §2. Private; never in the repo. |
| `skills/asdev-*` | The seven in-house skills (below), *linked* one junction each. Every other folder in `skills/` is third-party and stays outside the repo. |
| `agents/*.md` | *Linked.* Fifteen subagent definitions (`opus-*`, `fable-*`, `sonnet-*`), each fixing model AND effort in its frontmatter; none keeps the Agent tool, which a setup test guards. The dormant phase leads and `opus-low-executor` are archived in `archive/agents/` (see the decisions below). A person's own agents sit in the same folder, untracked. |
| `hooks/guard_credentials.py` | `PreToolUse` guard for Bash and PowerShell (see Credentials); tests in `hooks/test_guard_credentials.py`. |
| `mods/asdev` (`compaction.ts`) | Graceful compaction (2026-10-02, replaced `hooks/after_compact.py` and `hooks/context_guard.py`, archived in `reference/archive/hooks/`): once the context is 100k past where the chat started (its first reply after a start, `/clear` or compaction, kept per chat in the store so a restart keeps it; never later than 230k; 150k when no start was seen; owner, 2026-10-30: a fixed 150k compacted chats that start big with knowledge or tools early, and again soon after) a note arms the plan's ⟲ compaction checkpoints (`asdev-planner`), then every +50k a nudge asks for the next clean break; either way the main chat updates its docs and ends that reply with `ready to compact`. Never in a reply that asks the owner something (2026-10-24: a Tilspire compaction cut in before the owner could pick canvas directions): the mod holds that compaction, the next tool call repeats the nudge, and a reply that writes the line anyway is sent back once to say the compaction is held (2026-11-06: a Nebulingo chat promised one under four questions, and nothing showed why it never came). That line (from the same point) queues `/compact` with the "keep / drop" instructions, which every main-chat compaction without its own also gets. While it runs, a status line, a toast and the band say so, since the app shows nothing. After it, the notice names the working docs present (plus any over budget, from `doc_hygiene.py`) and restores the last reply verbatim (capped at 6,000 characters). Under `/goal` the goal's blocked stop is let through for it and the goal's check sent on afterwards. Subagents, by context per loop (each step's usage): at 125k with nothing written (read-only types excepted) a note to hand back findings and a split; from 250k, every +50k, a note to finish the step, commit a `wip` commit (builders only) and hand back; a second whole Read of a file the agent already read and has not changed is refused (2026-10-25: a Tilspire builder reread two large docs, about 35k tokens, and stopped at 250k with nothing committed; reset when the agent compacts); their compactions get instructions that keep the brief. Tests in `mods/asdev/hooks/*.test.ts*`; the budget list's own in `test_doc_budget.py`. |
| `mods/asdev` (`band.tsx`) | The usage band above the prompt is the work setup's (back-ported 2026-10-30 from u4 af7af91, owner: "all of those changes to the bar"): a Context ring with the first compaction mark, the 5-hour and weekly windows with their pace, hover cards, and a collapsed form for narrow windows. With extra usage on the account, Today and Month rows show spend against a working-day allowance (Today's pace counts weekdays 08–16, the work setup's hours). A plan with a weekly window but no 5-hour one (Ultra, owner 2026-11-02) gets a Today row in the 5-hour row's place, not a limit but a track to keep: today's use of the week against 95% of what the week had left this morning over the days to its reset, every day counted, with a 09–23 pace (owner, same day: personal use, not the work hours), the morning figure kept as `weekDay` in the store. The Week bar's pace counts only the 09–23 hours of its window (owner, 2026-12-06: the line stands still at night; the 5-hour bar stays on plain elapsed time). The account figure comes through `$.session.authorize()` and `$.http.fetch`, so the mod never holds the token. Taken with it in `compaction.ts`: a trigger while the mod's own `/compact` waits queues no second one (work setup, 2026-10-27: a queued reply compacted the fresh summary again); the Compacting counter stops after 10 minutes if the end is never seen; a question is a closing `?` or `？` (an aside after it allowed) or `Y/N`, never inside code. Tests run on the app's engine (traps.md, Mods). |
| `mods/asdev` (`limits.ts`) | **Usage notes** (owner, 2026-10-31): the band shows the owner the 5-hour and weekly windows, but the model never sees it. So from the newest kept figure the main chat is told once per window and line, at 90% and 95% (5-hour) or 98% and 99% (weekly), to bring all the docs up to date as if preparing a handover, the second time with everything since, so nothing is lost when work stops at the limit. Notes only, never a block (the owner turned blocking down), and never to agents, which own no docs (a first version also told the chat to spend carefully and agents to hand back; the owner narrowed it to the docs the same day). It rides on `rules.ts`'s prompt hook and `compaction.ts`'s tool hook; a compaction clears what was noted, so the note comes back. |
| `mods/asdev` (`guards.ts`, `shipped.ts`) | **Rules a machine can check live in the mod, not the rules text** (2026-10-02): each guard deleted its prose. Narrowed 2026-12-02 (setup audit step A2; 2,628 refusals in six weeks, ~0.9% of tool calls, each a wasted round trip): a Bash heredoc is refused only when its text holds a backslash (the one real fault, halved backslashes; PowerShell here-strings are no longer checked, being the harness's own recommendation and free of that fault); a suite runner piped into a filter or `tee` in Bash is no longer refused but run with `set -o pipefail;` put in front and a one-line note (`failFast`; PowerShell keeps the refusal, having no such switch; judged by the program actually run — past wrappers, `timeout`, `uv run`, variables and `cmd /c`, inside loops and blocks — so not `grep` naming a test file, `pip show`, `--version`, `--collect-only` or `-c` code; `set -o pipefail` exempts; back-ported from the work setup 2026-10-28); a foreground wait loop stays refused (a `while`/`until` whose body sleeps, a `for` that sleeps and breaks; not `while read`): the audit assumed the harness blocks a foreground sleep, but plain `sleep 2` and `sleep 12` both ran here (2026-12-02), so the guard is still the only block; bare `cat`/`type`/`Get-Content` of a 1,000+ line file is refused (Git Bash `/c/…` paths converted), the Read tool no longer is; a `model` on any Agent call, so the model always comes from a definition (owner, 2026-10-28). A Write over a CRLF file gets CRLF content, and is told so (the tool saves LF); `.sh`/`.sql` are left LF. Known gaps (review 2026-10-02, accepted as cheap to recover or rare): a loop inside `bash -c "…"`, `{ runner; } | tail`, a relative `cat` after a `cd` (resolved from the session's folder); the shipped check runs only where the session started in a repo with an upstream, and "merged the two helpers" in a reply with unpushed commits costs one turn. A stop whose reply claims pushed, merged or deployed while the branch is ahead of its upstream is sent back once. All run through `compaction.ts`'s one `tool.call` and `classic.Stop` hook (the validator allows one unmatched hook per event per plugin; a live call carries its arguments on the event itself, not `input`). Not built: a push-to-`main` guard (cannot tell a release from a direct push). Falsified by `falsify/mod-asdev.spec`. |
| `settings.json` | Private. The installer merges into it what the setup owns (`settings/shared-settings.json` in the repo): subagent caps, `workflowSizeGuideline`, the scanner allow rules, the credentials deny rule, and both hooks. `setup-state.json` records what it last applied. |
| `~/.codex/AGENTS.md` | **Decoupled** (owner, 2026-10-01): no longer generated or checked; the file was deleted the same day. |
| `.docs/` | *Linked.* This setup's own working documents, shared by both maintainers. `backups/` (private) holds what each install replaced. |
| `proposals/` | Private drafts not yet approved. |

## The in-house skills

| Skill | Holds | CLAUDE.md sends a session there when… |
|---|---|---|
| `asdev-planner` | Plan template, roster question, plan review, roadmap/plan/task rules, phase completion | a change reaches the Planning Gate, or a planned phase completes |
| `asdev-handover` | The handover steps, where each lesson goes, the paste-ready message and FYI, failures seen before | the owner approves a handover |
| `asdev-brain` | Where a learned fact goes, the note and index rules, what never goes in, `brain.py` | saving or pruning a memory note, or a brain's set-up, migration or check |
| `asdev-orchestrator` | Agent definitions table, rosters, spawning, briefs, verification, reviewers | before spawning an agent, proposing a roster, or a detached review |
| `asdev-release` | Release shape per project, pre-flight, branch sync, staging and production validation, rollback, when to pause | a merge into `staging` or `main`, a deploy, or a PR merged on GitHub |
| `asdev-web-audit` | The one scanner suite, falsification, archiving, the setup's own tooling scripts | the audit gate, and any guard or tooling work |
| `asdev-conventions` | House style, and the size budget for a project's CLAUDE.md / AGENTS.md | web work, or editing a project's instruction file |
| `asdev-blueprints` | The capability inventory and reference implementations | scaffolding, gap audits, adding a platform capability |

Each skill's private material lives in its `local/` overlay, which the share bundle excludes; every
skill must still work without it.

## Decisions, with their reasons

- **A second brain in each project's `.docs/brain/`** (owner, 2026-11-17; plan in git history).
  Memory sat in hidden folders under `~/.claude/projects/`, outside git (14 folders, 193 notes), so
  what one device learned never reached another. The harness's `autoMemoryDirectory` now points it
  at the committed brain. The harness honours it only in the git-ignored `settings.local.json`, as
  an absolute path, read once per session from the session's own folder: so `brain.py setup` runs
  per folder, and points worktrees at the main repo's brain. The mod's start-up hook runs
  `brain.py start` at every start, so no device or project is set up by hand, and tells the session
  that set it up to write notes there itself, since the harness switches only at the next start.
  Never a `type: user` note (the harness treats those as private) or a secret. The index merges
  with `merge=union`, since two devices append lines to it. `autoDreamEnabled: false`, so no
  background job rewrites committed notes unattended. Obsidian is only a viewer.

- **Gemini as a second provider, through `gemini.py`** (owner, 2026-10-27; Google AI Pro). The
  bridge is Antigravity CLI's headless `agy -p`: Gemini CLI stopped serving AI Pro accounts on
  2026-06-18, and the Antigravity desktop app takes no task from outside. Runs draw on the plan's
  quota, not the AI Credits (overage only). Gemini works in a git worktree, so only committed files
  reach Google and `.env` never does. Headless agy refuses shell commands unless allowed in its
  settings, and they stay refused: a command could read files outside the worktree, the login
  tokens included. So Gemini reads and edits, and Claude runs the checks. Uses: a second-opinion
  review from another model family (it has other blind spots) beside the Claude reviewer, never
  instead of it; and exact-brief work. Nothing sensitive goes to it until the owner decides (roadmap).

- **Compaction, not fresh chats** (owner, 2026-09-30). Sessions never propose a handover or ask the
  owner to `/compact`: the owner wants no manual steps, and a session cannot start its successor
  (`traps.md`, "A cleared session wakes only on a message"; the relay was tried and rolled back).
  Automatic compaction at 92% of the 400k window costs about the same per turn as handing over at
  ~250k once the handover's own turns are counted; what it loses is fidelity, so the docs carry the
  state (updated at every phase boundary), CLAUDE.md §1 tells the summary what to keep, and
  the asdev mod sends the session back to the docs. Owner-requested handovers remain (another
  machine, the partner, a long break). Revisit when `start_session` ships.
  Window lowered 400k → 330k (owner, 2026-10-01): replaying four main chats, compacting near 300k
  instead of 368k cost ~10% less, compaction calls included (each ~0.15–0.25M, paid back in 6–9
  turns). Not lower: agents obey the same window (`traps.md`) and work up to ~275k after the 250k
  hand-back notice, so the window stays ~50k above that ceiling.

- **CLAUDE.md is a core; procedures are skills** (2026-09-29). CLAUDE.md is re-read every turn, so
  every line costs in every session. It went from 30 kB to 15 kB. Skills are named **by path**,
  because Codex cannot see `~/.claude/skills` but can open a file.
- **In-house skills are `asdev-*`** (2026-09-29), to separate them from third-party skills. A skill's
  identity is its folder name, so the rename moved folders (see `traps.md`).
- **Project files never repeat a path into `~/.claude`.** Only the local, uncommitted
  `.git/hooks/pre-commit` holds the scanner path; committed files name the tool and point at the
  global instructions. Repeated paths had already rotted in two projects.
- **Design is always Opus** (owner, 2026-12-02): canvases, artifacts and planning the look of new
  front-end on sites and software, because Opus's taste is far better. An Opus chat draws it itself; a
  Sonnet chat spawns `opus-high-designer` (default; `opus-xhigh-designer` only on the owner's word), a
  standing request, or asks the owner to switch. The designers are the only definitions carrying the
  `Artifact` tool (~14k tokens a turn), have Edit/Write for scratchpad files only, and write the build
  brief once the owner picks a direction. Sonnet builds only from an approved design.
  `fable-high-designer` (owner, 2026-12-07) is the same definition on Fable, run only when the owner
  names it.
- **Routing settled 2026-12-02 (owner; setup audit step 3), superseding the effort floor, the "one
  `high` review per release" and the Haiku, `xhigh` and `max` entries below.** The owner moved from the
  Ultra to the Max plan, so limits bind. The main chat made ~92% of cached input in six weeks, agents
  ~8%, so the session model matters more than agent routing (Sonnet 5.5 for routine chats, Opus 5.5
  to plan, design, orchestrate and for sensitive work; measure with `get_usage` before it becomes a
  rule). Executors: Opus `medium` or Sonnet `high` (`sonnet-high-executor` kept, `opus-high-executor`
  only for what a `medium` attempt could not crack). Sensitive code is built at Opus `medium` or Sonnet
  `high` on an exact brief and caught by `opus-high-reviewer`, now the usual reviewer for sensitive,
  high-impact or cross-cutting work; `opus-medium-reviewer` keeps small and routine review. Nine
  definitions were archived to `reference/archive/agents/` (git keeps them): `haiku-high-helper`
  (8 runs in six weeks; its routing never took), the `Explore` override (the built-in does the job),
  `sonnet-medium-reviewer`, the Opus and Fable `max` and the Opus `xhigh` agents (0 to 6 runs each).
  Run-and-report jobs go to `sonnet-medium-executor`. To bring one back: `git mv` it into `agents/`.
  `opus-xhigh-reviewer` came back on 2026-12-07 (owner), run only when the owner asks.
- **Routing changed 2026-12-11 (owner), over the entry above where they differ.** `sonnet-high-executor`
  is the default builder for non-sensitive work (half Opus's price, and limits bind); Opus `medium` for
  vague work, debugging, Sonnet's misses and all sensitive code, which Sonnet no longer builds. Builders
  stay at `medium`: the independent review is the protection. `opus-xhigh-reviewer` now ends work where
  a miss cannot be undone (auth, payments, deleting user data, schema migrations); nothing measured says
  `xhigh` catches more, hence only those. `max` and Fable only on the owner's word. Refused: a
  `sonnet-high-reviewer` (a browser check is `sonnet-medium-executor`'s; review needs Opus) and a Haiku
  `max` helper (a suite is a background script; the Haiku helper ran 8 times in six weeks).
- **The owner's list, `.docs/owner-task.md`, in every project (2026-12-12, owner; started in Tilspire).**
  What waits on the owner was mixed into `task.md`, which is cleared at each phase end and trimmed when
  long. An item leaves only on the owner's word (done, or drop it: without the second, obsolete jobs stay
  and the list stops being trusted), and moves to the archive, never deleted. Screen checks only for
  medium and larger work or what the agent could not verify, so it stays short enough to work through.
  Enforced, since it would be broken while tidying: the mod refuses an Edit or Write that removes,
  rewords or ticks an item, `patch.py` refuses the file, and the gate reads git history
  (`owner_tasks.py`). None can tell whether the owner really said so; the dated archive shows it. A
  shell command can still rewrite the file, which the gate then catches. Each project's list is its
  owner's alone.
- **One live list per repository, the main folder's (2026-12-13, owner; from Nebulingo, whose list the
  dashboard could not see).** A linked worktree's commands, and the gate, use the main folder's list and
  archive; the mod refuses a worktree's own copy. The main folder commits it: a worktree commit of the
  list made git refuse the merge into a main folder with unsaved clicks (reproduced by the closing
  review). `--sync` copies it into a worktree only where the main folder is never committed or pulled.
  `--check` reads this checkout's history, and counts an item archived on any branch, so an old worktree
  reports no false loss. The dashboard's undo judges "committed" against every branch and worktree copy.
- **The dashboard over those lists, `dashboard/` (2026-12-12, owner).** Ticks, comments and drops in a
  local page, instead of opening one file per project; the files stay the only copy. Design:
  [owner-dashboard-design](owner-dashboard-design.md); API: the docstring of `dashboard/server.py`. A click
  sends one action, never the file, because a chat may write the same list: the server re-reads under the
  lock `owner_tasks.py` also takes, changes only that item, and checks the bytes again before each swap. A
  click log reports what a shell rewrite or git restore undid. A committed line is never removed (the gate
  would read it as lost): when in doubt the page adds "keep it". `You (` lines are the owner's; the guard
  stops a chat writing them. Standard library, `127.0.0.1` only, `Host`, `Origin` and a per-start token.
  Not blocked: a chat posting to the server by script (a rule only), and a write by another program in the
  instant before the swap. A chat in a worktree edits a copy the page does not show.
- **A working document cannot grow past its cap (2026-12-12, owner).** Advisory budgets did not hold: one
  project's handover reached 315 kB, another kept 40 loose files. `doc_hygiene.cap_kb` holds the numbers;
  the mod refuses an Edit or Write that leaves a file over its cap **and** bigger, so trimming always
  passes, and `doc_caps.py` blocks the same growth a shell made (tracked or staged files, against HEAD).
  The owner's list is exempt: refusing an addition there would lose a task. With it: `handover.md` is
  rewritten whole and no longer re-read after a compaction (the chat still has its summary),
  `walkthrough.md` is gone (changelog, commits and reference said the same), `backlog.md` is official.
- **A brain note is capped at 5 kB, a hub at 20 entries (2026-12-12, owner).** A project's note had grown
  into a 626 kB log: only the 30 kB "other document" cap limited it. The note cap is `BRAIN_KB`, enforced as
  above, hubs included; `brain.py check` splits a hub past 20 entries (sub-hubs to any depth). The index
  keeps 6 kB and 40 lines. No logs in the brain: where work stands goes in `task.md`. Notes already over are
  split when next touched, so a first commit of an oversize note does block the gate.
- **`xhigh` is the highest effort proposed, for Opus and Fable** (2026-09-28; superseded 2026-12-02: no
  `max` agent remains, and the Opus `xhigh` designer and reviewer run only on the owner's word). `max`
  spent more than twice the tokens of `xhigh` for next to no gain.
- **Fable runs at `xhigh`** (confirmed 2026-09-30 with `agent_audit.py`: the first `fable-xhigh-reviewer` recorded `xhigh`), so the `fable-xhigh-*` definitions are labelled truthfully. `fable-high-executor`, `fable-medium-executor` and `fable-high-reviewer` were added at the owner's request (2026-11-19), for a named Fable run below `xhigh`.
- **Effort is fixed by the agent definition**, because the Agent tool takes no effort and built-in
  types inherit the session's. (The floor for a significant sensitive change was `high`, `max` until
  2026-09-25; removed 2026-12-02, see the routing entry above.)
- **Context is the main cost, not effort** (2026-09-30). Measured in Nebulingo, Framvis and Tilspire:
  cost ≈ context size × turns plus re-caches after pauses. Hence a ~250k context ceiling (agents hand
  back; the main chat compacts instead since 2026-09-30, see "Compaction, not fresh chats"), fresh agents for corrections, one role per agent, split
  builds, quiet tools, and the 5-minute agent cache (the 1-hour `subagentPromptCacheTtl` broke even
  over 75 agents on 2026-10-01, 96.16M against 95.93M; by 2026-10-21 long runs had left the
  builders and it cost 2.6M more in one Tilspire day than the 5-minute cache, so it was removed —
  `traps.md`). Approved lists go into the roadmap the turn they are approved (2026-10-21: a Tilspire
  chat ran 12 transcript searches to rebuild a release list approved two days earlier). The
  `opus-high-reviewer` close runs once per release, not per phase (2026-10-21: five ran in one
  release, 3.6M), and a plan sizes each builder's share so no "finish it" successor is needed (one
  wave there took three agents). Rules in
  `asdev-orchestrator`; how the figures were measured is below.
- **Executors and reviewers carry an explicit `tools:` list** (2026-10-01). Start-up context is
  re-read on every turn, and tool definitions were most of it: 46.3k with every tool, 26.8k for an
  executor and 26.0k for a reviewer after (CLI, `claude -p --agent`); desktop agents started at
  52–55k before. Kept by 30 days of use: core tools, the built-in browser (1,039 agent uses, reviewers
  too), Chrome DevTools (131; ~1k), WebFetch/WebSearch (~0.1k). Dropped: computer use, Claude in
  Chrome, docs, visualize, Artifact (6 uses), workflows, scheduled tasks, session management.
  Reviewers have no Edit/Write. `test_setup.py` enforces both; the dormant leads are untouched.
  An agent that needs a dropped group says so, and the group goes back into that definition.
  Large files are read through `code_map.py` / `code_show.py` (audit suite) rather than dumps.
- **Working files have size budgets, enforced, not only stated** (2026-10-01). The lifecycle rules
  already said to prune, yet Tilspire's roadmap reached 101 kB and Nebulingo's changelog 112 kB,
  re-read again and again by every agent; the old 15 kB check was advisory and unread. Now one
  table in `doc_hygiene.py` (`BUDGET_KB`, `BUDGET_LINES`), a Trim step that ends every phase
  completion and handover until it is clean, and the after-compact hook naming over-budget files.
- **The main chat runs at `medium`, `high` for sensitive work, never `max`** (2026-09-30); the owner
  sets it in the app.
- **Reviews** (2026-12-02: `opus-high-reviewer` is now the usual reviewer for sensitive, high-impact
  or cross-cutting work, `opus-medium-reviewer` small and routine review): a sensitive review runs
  when the work is built and always **before production release**, so its findings never
  land on live code. A plan review only for a genuinely intricate, sensitive or complex plan.
- **Opus medium for most work, Fable only when the owner names it** (owner, 2026-10-21). The owner
  asked that most executors and reviewers run at Opus medium: reviews and design decisions moved
  from `high` to `medium`; `high` stays for significant sensitive code, stubborn debugging and the
  review that ends sensitive work. Fable left every roster, the escalation ladder ends at
  `opus-xhigh-executor`, and `opus-xhigh-reviewer` runs only when named. `Explore` is overridden by
  `agents/haiku-high-explore.md` (Haiku, `high`): a user agent with the built-in's name replaces it.
- **Sonnet takes every job the brief can state exactly** (owner, 2026-10-21). Measured: the
  long-running Tilspire session spawned 759 agents, only 31 of them Sonnet; browser checks, docs-only
  jobs and strings went to Opus, because Sonnet's definition ended "when in doubt use
  opus-medium-executor" and code jobs bundled their docs. Now: report-only browser checks, docs from
  facts, strings and exact-spec changes go to Sonnet, split out of a code job once its code lands.
  Canvases are drawn in the main chat only (owner, 2026-10-31): no agent definition lists the
  Artifact tool, whose schema alone is ~14k tokens (55k characters, measured 2026-10-31; Sonnet
  agents start at ~35k without it), so an executor building a canvas's design is handed the file an
  `Artifact` read saves. Agents before the tool lists (2026-09-30) were offered it. The same count showed 44% of spawns at
  `opus-high-executor` for non-sensitive pages and dashboards, so §6's effort bullet and the
  orchestrator's `opus-high-executor` row say `high` is never for those.
- **Each rule lives in one place** (owner, 2026-10-21: "simplify … without losing any real
  quality"). §6 keeps only the guardrails (delegation, model families, effort, the floor, cap,
  falsify, verify, review); which definition does which job lives only in the orchestrator's table.
  Roster and approval wording live in §1 and `asdev-planner`, each pointing at the other instead of
  repeating it. §0's five token-cost bullets became two. Nothing was dropped; budgets lowered to
  hold the gain (CLAUDE.shared.md 11.75 → 11 kB, orchestrator 10.5 → 10.25, planner 8 → 7.75).
- **One scanner copy, never one per harness.** Codex and Claude call the same suite;
  `harness_parity.py` asserts it.
- **Codex is decoupled** (owner, 2026-10-01: "We won't use it"). `~/.codex/AGENTS.md` was generated
  from CLAUDE.md by `sync_agents_md.py` and checked by the installer and the gate; both calls are
  gone. The script stays (its import expander is still used, and the model mapping is there to resume
  from). Project `AGENTS.md` files are unaffected: they remain each project's canonical instructions.
- **Shareable by default:** all in-house skills go in the bundle; private content stays in `local/`.
- **A shared private repo, reached through links** (2026-09-30). The owner and their partner
  co-maintain the setup; links rather than copies mean every edit a session makes is already a git
  change, and the repo sits in its own folder so the login tokens, memory and transcripts are never
  inside a git working tree at all. Junctions and a CLAUDE.md import stub need no admin rights or
  Developer Mode on Windows. Details in [`setup-repo.md`](setup-repo.md).
- **Back-ported from the work setup** (owner, 2026-10-28; plan in git history): the guards' three
  review rounds, a `model` on any Agent call refused (the definition picks the model), the compaction
  stages (careful from 230k, docs hold from 280k), rule-change notes (`hooks/rules.ts`: an edited
  CLAUDE.md rule reaches a running chat on its next prompt), `tasks_done.py` (and `docs_init.py`, archived 2026-12-02).
  Left out: `ship.py`, which ships through a feature branch against our `staging` → `main` rule, and
  `notes.ts`, needed only for managed plugins. This engine refuses `$` passed to an imported function
  and a second `session.start`/`session.compact` hook per plugin, so `compaction.ts` clears the
  stored rules and the next prompt re-baselines.
- **Privacy and legal rules are blueprint contracts for every project, law or no law** (owner,
  2026-12-10): building once to the strictest common rule costs less than a variant per country or a
  retrofit. Duties sit in tables with the statute and how well it was checked; the links stay in
  [`privacy-legal-sources.md`](privacy-legal-sources.md), since the skill cites no URLs. The scanner
  `third_party_audit.py` is advisory until each project has its `hosts:` list: blocking at once would
  have failed every project's gate. Not legal advice; the projects change only through their own chats.

## Agent policy — the owner's reasons (2026-09-25 to 09-30)

The roster is in CLAUDE.md §6 and `agents/`; these are the reasons behind it, so no session drifts back.

- **Nothing below Opus, except Sonnet for trivial work.** Sonnet and Haiku were retired on 2026-09-25
  (Opus 5.5 better and cheaper). On 2026-10-01 the owner brought Sonnet back for one role:
  `sonnet-medium-executor` takes the trivial work `opus-low-executor` did (suite runs, doc edits,
  well-specified mechanical fixes). The Opus `low` file stays but is no longer proposed. Nothing
  sensitive or needing judgement goes below Opus.
- **Haiku back for run-and-report only** (owner, 2026-10-08). Haiku 5.5 costs $0.10 / $0.50 / $0.01
  per MTok in / out / cache read up to a 100k prompt (5× above), against Sonnet 5.5's $2 / $10 / $0.10,
  but trails it on agentic coding (Terminal-Bench 39% vs 71%) and its cyber safeguards are stricter.
  So `haiku-high-helper` runs suites, gates, falsify batches and fact sweeps and edits nothing;
  since 2026-10-21 (owner, a trial) also yes/no browser checks — a URL loads, console errors, a
  named element present — while checks that judge how a page looks stay on Sonnet, since a false
  "looks fine" costs more than the tokens saved;
  Sonnet keeps writing from an exact spec or given facts and takes any job Haiku declines. The gain
  is modest: most mechanical work here is already a script. Effort `high`, not the default `medium`
  (owner, 2026-10-08): its thinking costs next to nothing, and the weakest model in the roster misreading
  a verdict is the risk; not `xhigh`, which adds latency and context for a job that needs little
  reasoning — the next step if it ever misreports.
- **`medium` is the default effort:** on the benchmarks Opus at `medium` keeps very high intelligence at
  low cost. `high` for very complex work; trivial work goes to Sonnet at `medium` (above).
- **Effort by role, not by phase** (owner, 2026-10-01): "Opus 5.5 is now really powerful even on
  Medium and High, so xHigh is overkill in most cases." In a Tilspire session 12 of 13 agents ran
  at `high`/`xhigh` because the phase was sensitive, and hidden reasoning (output, then re-read every
  turn) was ~30% of 26.5M. Now: `medium` for implementation, plans, tests and fixes even in a
  sensitive phase; `high` only for the agent writing the sensitive code, stubborn debugging and real
  design decisions; every review at `high`; `xhigh` only as a fallback (an executor after `high`
  failed, the final sensitive review when Fable is unavailable). Sonnet at `medium` takes mechanical
  work: suite and gate runs, fact collection, doc updates from given facts, exact-spec changes.
- **The sensitive floor is `high`, not `max`** (superseded 2026-12-02: there is no floor; sensitive code is
  built at `medium` and the `high` review catches what it missed): the models are strong enough, and
  sessions kept stopping to ask the owner to raise the effort. Interruptions are a cost to the owner.
- **At most 10 subagents running at once** (owner, 2026-10-01). It was 10 in total per task or
  phase, which was never the intent: long phases stopped to ask for more. The setting enforces the
  concurrent limit; the total is not capped.
- **Phase leads: built, trialled, rolled back (owner, 2026-09-30).** Each phase of a multi-phase run
  would go to a lead, so the main session keeps ~4k per phase instead of ~100k. The trial measured a
  lead's start-up at ~53k and ~4k per hand-back, with break-even under two phases, but only against
  a ~100k-per-phase baseline recorded before that day's context rules. Rolled back because the 400k
  cap and the handover cadence already bound a long session, and most sessions run one phase. Depth
  2 also removed the harness's own stop on nesting for every agent, and the nested mechanics are
  undocumented and fragile (`traps.md`, Nested agents). The definitions stay, dormant. Revive them
  only if the re-measure (roadmap) shows main sessions still keeping ~100k per phase. Revert the
  rollback commit and set the depth to 2.

- **One in, one out** (owner, 2026-10-01). Every incident had added a rule (four in one night),
  and the always-loaded files are re-read on every turn: the global rules alone cost ~3M on one
  measured window. So they have size budgets (`RuleBudgets` in `install/test_setup.py`): a new rule
  replaces or shortens one, and evidence lives below, not in the rule. The same pass archived the
  phase leads and `opus-low-executor`, and limited falsification to behaviour guards. It also
  dropped the Skill tool from agents (358 of 400 runs never used it); the owner restored it the
  same night: losing the house-style and browser skills was not worth the ~6.7k listing per request.

## Evidence behind the rules

Moved out of `CLAUDE.shared.md` and the orchestrator skill on 2026-10-01 (budgets: 12 kB each,
`install/test_setup.py`), so the always-loaded files carry rules and this file carries why.

- **CLAUDE.md §0** (its re-read and `Edit` rules were cut 2026-11-29; the harness prompt says them now): CLAUDE.md was once re-read 7× at ~4.9k tokens each; `Write` averaged ~1,283
  output tokens a call against `Edit` ~236; 7% of edits failed on "String to replace not found"
  (wrapping, whitespace or quotes drifted). §1: a hardcoded "expect 24 cached entries" failed a
  healthy service worker that also held runtime-cached files.
- **Building and proving split** (Tilspire 1.20.0, reported 2026-11-01): four `sonnet-high-executor`
  builders in a row, each briefed to build a sensitive lane across large files and also prove it
  (guards in a ~150k-line `tests/run.php`, falsify, slices, gate), each hit the 250k hand-back; a
  continuation agent finished each, at one extra start (~40–50k) per lane. "Build" and "prove" read
  as one step, so the orchestrator skill now names them two, and counts a test file as a large file.
- **Agent start-up:** over 271 runs (`agent_audit.py`) an agent cost ~50k to cold-start (~27k
  after explicit tool lists, ~40–51k measured in the app 2026-10-01) and a median ~285k of fresh
  input before it could work. A mechanical sweep as a script: 31 path fixes across 17 files, exact
  and re-runnable.
- **Effort:** a roster approved at `max` and `medium` once spawned five built-in agents, all at the
  session's `high`. Agents report their own effort wrongly ("low", "10", "15" while running at
  `medium`/`high`/`max`). `max` spent more than twice the tokens of `xhigh` for next to no gain
  (September 2026). Effort by role: a sensitive Tilspire session put 12 of 13 agents at `high`, and
  hidden reasoning was ~30% of its 26.5M; Opus 5.5 is strong at `medium` and `high`.
- **Context cost, 2026-09-30** (cache read 0.1, write 2, output 5): a Nebulingo builder, 533 turns
  at an average 523k, cost 31M of 44M, ~90% re-reading its own history; a Tilspire builder grew to
  ~720k over 265 steps, 41M of 61.5M, ~30M of it cache writes during waits; Framvis main chats were
  ~72% of 292M (one ran 904 turns at an average 464k). In 200 agent runs, 61% of agent cache writes
  (119M of 194M) followed a pause over 5 minutes — hence the 1-hour agent cache. A ~220k Tilspire
  builder woke every ~10 minutes through a 14-run falsify batch. ~65% of output is reasoning, ~29%
  tool-call JSON, ~6% prose.
- **Briefs:** agents made 2.7× the primary's tool calls re-finding what it had; 73% of agent reads
  repeated another agent's; agents re-read the plan 20–39 times a night and file dumps were 39–47%
  of what they read (2026-10-01). One detached review cost 829k fresh tokens for four findings and
  missed a whole class a grep then found in seconds.
- **2026-10-01 night:** Nebulingo's main chat edited code and tests itself (44% of the session);
  a Nebulingo executor briefed with six steps over ~13 large files spent its whole 250k context
  reading for every step before step 1 and wrote nothing (1.57M) — hence step-at-a-time, the ~125k
  early stop and splitting large briefs up front.

- **Audit suite tools** (moved out of the `asdev-web-audit` skill, 2026-10-21): `--changed` once
  reported 93 blocking findings for a change that introduced none (old declarations in a touched
  stylesheet, 2026-08-21) — hence `audit_delta.py`; an isolated copy of the ref scored 95 blocking /
  116 advisory where the real worktree scores a fraction, and keying on the message alone collapsed
  76 identical `CSS_SPACE_COLON` findings into one; its ref-side scan takes ~19 s on 594 files.
  `quiet.py`: test output filling a builder's context was ~90% of a 31M-token phase. `code_map.py`:
  agents spent 39–47% of their tool-result cost dumping 10–27k-line files, and plans, roadmaps and
  reference docs were a third of their reads (Tilspire, 2026-10-01); run.php maps in 0.7 s.
  `patch.py`: ~4,300 hand-written patch scripts in one month cost ~2.4M output tokens and failed
  ~120 times. `token_analyzer.py`: only ~1.3% of comment lines were mechanically removable.
  `agent_audit.py`: written after a reviewer read a forbidden `local/` overlay via `cat`; `fnmatch`
  is case-insensitive on Windows. The `~/.claude/scripts/` launcher stubs were retired 2026-08-30.

## How the cost figures were measured

Regenerate rather than trusting old numbers: `agent_audit.py --summary` (it dedupes transcript `usage`
by `requestId`; see `traps.md`, Measurement). On 2026-09-01, of one main session's ~1M output tokens,
~65% was reasoning (only effort moves it), ~29% tool-call JSON (`Write` ~1,283 tokens a call against
`Edit` ~236 — hence "emit only what changes") and ~6% prose. Output is the small part of the bill:
context size × turns dominates, as measured on 2026-09-30 (figures in `asdev-orchestrator`).

## Credentials

`.credentials.json` in `~/.claude` holds the Claude login tokens. A `Read(...)` deny rule covers the
Read, Grep and Glob tools; the guard hook covers shells. Both, and their limits, are in `traps.md`
(Windows and shell). The guard is a heuristic against accidents; the sandbox's `credentials.files`
deny would be the airtight option, at the cost of sandboxing every shell command.

## Deferred by decision

- **Astra remap:** when Astra ships, `CANONICAL` re-ranks to `Fable→Astra, Opus→Sol` — a re-ranking,
  not an append, since Sol moves from Fable to Opus. Recorded in `sync_agents_md.py`.
- **No further coordination tooling:** the remaining output-token levers are already rules (effort;
  emit only what changes), and each new tool costs a review round.
