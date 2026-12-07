# Setup audit — what earns its place (2026-11-27, owner's request)

The owner asked for an adversarial audit: every part of the setup must justify itself, given how
capable Opus 5.5 and Fable 5.2 are.

## Approved 2026-11-27 (owner: "Agreed. Let's do those things")

**A. The clear cuts, now** — every CUT and TRIM below, never a DECIDE row. In this order, each step
tested, committed and pushed on its own:
- [x] 1. `CLAUDE.shared.md`: the CUT and TRIM rows of §1 (house specifics to `asdev-conventions`).
  Done 2026-11-29: 11.3 → 7.2 kB (budget 7.25); section numbers kept, so references still hold.
- [x] 2. Mod guards: heredoc refusal only when the heredoc holds a backslash; piped runner rewritten
  silently with `set -o pipefail;`; wait-loop refusal cut once the harness's own block is confirmed;
  whole-read refusal kept only for `cat`/`type`/`Get-Content`. Tests and `mod-asdev.spec` follow.
  Done 2026-12-02, live after the next app restart. **The wait-loop guard stays:** the audit's
  assumption was wrong; plain `sleep 2` and `sleep 12` ran unblocked, so nothing else stops a
  foreground wait. PowerShell here-strings are no longer refused either (the harness recommends them;
  no backslash fault there). Mod tests 127 green, spec 153/153 anchors, changed guards falsified 14/14.
- [x] 3. Agents: the CUT rows of §2 move to `archive/agents/` (git keeps them); orchestrator, §6,
  `setup-architecture.md` and the setup tests follow. `fable-xhigh-executor` stays (DECIDE).
  Done 2026-12-02: 9 definitions archived to `.docs/reference/archive/agents/` (20 → 11 live), where
  the earlier archived agents already sit. The owner's routing applied: §6's models, effort and
  sensitive bullets rewritten (no effort floor; sensitive code at Opus `medium` or Sonnet `high`, ended by
  an `opus-high-reviewer` review), orchestrator roster and Reviews, agent descriptions, setup tests,
  `agent-tools.spec`. CLAUDE.shared.md 7.0 kB, orchestrator 9.7 kB. Setup tests, verify (34 checks) and
  mod tests green. Full orchestrator trim comes with step 5.
- [x] 4. Scripts: the CUT list of §6 moves to an archive folder after a caller sweep (self_test,
  install, settings allow rules, skills); `token_analyzer` only if the gate does not need it.
  Done 2026-12-02. Archived to `.docs/reference/archive/scripts/`: `automation_mine`, `repos`,
  `hygiene`, `optimize_images`, `docs_init` (with its test and `templates/docs`), `context_override`
  (with its falsify spec; `brain.py` took the two JSON helpers it borrowed) and `run_audit.ps1`
  (the gate is `python audit_all.py`; `run_audit.sh` stays, the pre-commit template calls it). Their
  self-tests, SKILL.md bullets, the planner's step-7 clause and the handover's step 4b went with them.
  **Kept after the sweep, against the audit's list:** `token_analyzer` (the gate runs it),
  `harness_parity` (the installer and `verify` run it; it guards the one-copy rule, and its test and
  falsify case pin the home it looks in) and `sync_agents_md` (`expand_imports` is used by
  `share_bundle`, `harness_parity` and the setup tests). `gemini.py` and `share_bundle` stay (DECIDE).
  `verify` 32 checks green (was 34: the cut test file and spec).
- [x] 5. Skill trims: orchestrator, web-audit, handover (4b goes with `context_override.py`).
  Done 2026-12-02, no behaviour rule dropped: web-audit 19.7 -> 12.5 kB (tool bullets cut to what
  `--help` does not say; the CRLF `--fix` warning, the SQL_INJECTION note and the falsify spec format
  stay; "Maintaining the setup" shrank to a pointer, the Compress-Archive trap lives in `traps.md`),
  orchestrator 9.7 -> 8.2 (fork and stale-definition fallbacks merged into one sentence, the "Spawning"
  and "Proposing a roster" sections folded in), handover 8.9 -> 6.6, planner 7.7 -> 7.0. Budgets in
  `RuleBudgets` lowered to 13 / 8.5 / 7 / 7.25 kB. Short of the ~50% / ~40% targets on purpose: the rest
  was rules the owner's workflow uses.
- [x] 6. Find out why `general-purpose` ran 422 times instead of a definition.
  Done 2026-12-02 (mined every main-chat transcript: 12,259 Agent calls, 459 `general-purpose` or no
  type). **It is history, not a habit:** 451 of them are July to September, before the definitions
  were in use (first `opus-medium-executor` call 2026-10-08), 325 of them in Nebulingo; skill-creator
  eval runs and early review runs account for most of the rest. Since October there are 8 calls, all
  research (competitor research, Tilspire databases research) or a context probe. No definition
  carries WebFetch/WebSearch on purpose, so web research is the one honest use left; the orchestrator
  roster now says so in one row. No further roster change follows from it.
- [x] 7. FYI for running chats (skills and agents changed); the owner restarts the app for the mod.
  FYI handed to the owner 2026-12-02 (paste-ready block in the chat). Part A is complete; the app
  restart (mod guards) and `mdsched` stay the owner's. Next: part B, the lean trial.

**Added 2026-12-02 (owner): designer agents.** Design is always Opus (`CLAUDE.shared.md` §1, §6). The
owner asked whether an Opus subagent could draw the canvases, so a Sonnet main chat need not switch:
define `opus-high-designer` (the default) and `opus-xhigh-designer` (only when the owner overrides).
**Built 2026-12-02:** `agents/opus-high-designer.md`, `agents/opus-xhigh-designer.md`, a designer case in
`test_setup.py`, two falsified mutations in `agent-tools.spec` (RED for the right reason), roster row,
`CLAUDE.shared.md` §1 wording, orchestrator budget raised to 9 kB. Not yet exercised by a real
canvas; the first use shows whether a subagent can publish an Artifact (watch for a refusal).
Originally needed: the `Artifact` tool and the design skills in the definition; a designer case in
`install/test_setup.py` (the `never` set bans `Artifact`; non-executors must not carry Edit/Write);
a roster row and §6 wording (the designer's spawn is a standing request, like plan review); the
brief carries project context because the designer sees no conversation; the owner still picks the
direction in the main chat. Falsify case for the agent-tools spec.

**Added 2026-12-02 (owner, after moving from the Ultra to the Max plan; limits now bind, not dollars).**
The main chat made ~92% of cached input and ~90% of output in the six weeks mined (211 B vs 16 B cache
reads; 1.1 M turns vs 138 k), so the session model matters more than agent routing.
- **Session model:** Sonnet 5.5 for routine chats (mechanical work, exact-spec edits, docs, fixes inside a
  planned project); Opus 5.5 for planning, design decisions, orchestrating a phase and sensitive work.
  Main chat at `medium`. Measure with `get_usage` (5-hour % per hour of work) before making it a rule.
- **Executors:** Sonnet `high` or Opus `medium` is enough. `sonnet-high-executor` is therefore KEPT
  (it was a CUT row in §2); `opus-high-executor` shrinks to debugging a `medium` attempt could not
  crack. Sensitive code is built at Opus `medium` (or Sonnet `high` where the brief is exact) and
  caught by the review: this settles DECIDE row 1 (the effort floor) in the owner's favour.
- **Reviewers:** Opus, and more often at `high`: `opus-high-reviewer` becomes the usual reviewer for
  sensitive, high-impact or cross-cutting work, no longer one per release; `opus-medium-reviewer` stays
  for small and routine review.
- Applied with step 3 (agents), step 5 (orchestrator) and a rewrite of `CLAUDE.shared.md` §6's effort
  and sensitive bullets, so the rules change once and agree.

**B. The lean trial, one week** — DECIDE rows 1–4 (sensitive work at `medium` with the one `high`
review per release; falsify only for sensitive guards; the simpler compaction; `task.md` into the
plan, no walkthrough). Ask the owner which project, or all of them; take the week before as the
baseline (`session_cost.py`, owner corrections); then the owner decides what stays.

**B, chosen 2026-12-02 (owner took the recommendation): Tilspire only, one week from the day the owner
pastes the block below into its chat.** Row 1 (effort floor) is already settled by the routing decision.
- **Rules for the week** (Tilspire's chat, overriding the skills where they differ): (1) falsify only
  guards on sensitive behaviour (§6's list); any other new guard gets a unit test seen red once;
  (2) no `walkthrough.md` and no separate `task.md`: the plan's steps carry the checkboxes; the
  changelog line, commit messages and reference docs are the record; (3) when the gate (`audit_all`
  or `audit_delta`) reports NEW findings that lead to a fix, say `gate: fixed N` in that commit
  message, so we can count whether the gate still earns its time (DECIDE §5).
- **Not trialled per project:** the compaction routine (row 3) is the global mod, so it cannot be
  switched for one project; it is decided on the hold counts instead (this session had 26
  compactions in 9 days).
- **Baseline snapshot, 2026-12-02 22:03 UTC** (`session_cost.py --project tilspire`, the one long
  session `b036992d`, started 2026-11-23): total $531.95 at list prices, main 32% ($169.43, 2,647
  turns, peak 287k), 99 agents, 26 compactions, agents' cost 15% fixed / 33% growth / 27% writes /
  25% output. Rerun at the end of the week and subtract: that difference is the trial week; compare it
  with the 9.3 days before (about $57 a day, about 3 compactions a day).
- **At the end:** the owner's corrections in that chat (what it got wrong or had to be told twice),
  the `gate: fixed` count, the figures above; then the owner decides what stays.

**Verdicts:** KEEP (earns it) · TRIM (keep, shorter) · CUT · DECIDE (the owner's call; my
recommendation given).

**Evidence:** transcripts of 6 weeks, 2026-10-15 to 2026-11-27: 103 main chats and ~1,700 agent
transcripts (26.9 GB), each tool call counted once by its id (a resumed or forked chat copies its
history into a new file; counting copies had inflated a first pass 4–5×). 297,066 tool calls,
2,227 agent runs.

## What it costs, in short

- **Always loaded, every turn, main chat and every agent:** `CLAUDE.shared.md` 11.3 kB,
  `CLAUDE.personal.md` 1.2 kB, `MEMORY.md` 1 kB, skill and agent descriptions 9.5 kB: ~23 kB,
  ~6k tokens. Small beside the harness's own prompt, but paid on every turn of every chat and agent.
- **Read on demand and then carried:** orchestrator 10.5 kB (read 60 times), planner 7.9 kB (39),
  release 6.8 kB (22). Each read stays in context for the rest of the chat.
- **Refusals by the mod's guards: 2,628, ~0.9% of all tool calls**, each a wasted round trip at the
  chat's full context: heredoc 1,999, piped suite runner 529, foreground wait loop 51, docs hold at
  280k ~29, `model` on an Agent call 3. The heredoc habit never stopped: the guard taxes, it does
  not teach.
- **Ceremony runs:** falsify 4,190, audit_all 2,045, audit_delta 1,144, doc_hygiene 493.
- **Effort:** `opus-high-executor` 584 runs against `opus-medium-executor` 535;
  `opus-high-reviewer` 154 against `opus-medium-reviewer` 35, though the rule says one high review
  per release. The sensitive list is broad enough that half of all building runs at `high`.
- **`general-purpose` ran 422 times**, bypassing the definitions (it inherits the session's model
  and effort). Worth knowing why before trimming the roster further.

## 1. `CLAUDE.shared.md`, rule by rule

| Rule | Verdict | Why |
|---|---|---|
| §0 three size tiers | TRIM | The owner's cost dial; one line each. Much of its length counters the setup's own ceremony, so it shrinks with it. |
| §0 tightening-fix exception | TRIM | Fold into the tiers in one clause. |
| §0 "widen verification when…" | CUT | Default model judgement. |
| §0 printed output re-read; quiet.py, background | KEEP | Evidence-backed (test output was ~90% of a 31M phase); quiet.py ran 2,072 times. |
| §0 never re-read, Edit over Write | CUT | The harness prompt now says the same. Keep only the patch.py pointer, if patch.py stays. |
| §0 a procedure done twice becomes a script | CUT | A growth engine: it produced 45 scripts, a third rarely run (§6). |
| §1 no assumptions, no placeholders | CUT | Default behaviour; the harness says it. |
| §1 comments say why | CUT here | The conventions skill says it fully. |
| §1 respect the code, never discard others' work | CUT | Default; the harness covers overwrite and delete care. |
| §1 skills named by path | CUT | Was for Codex, decoupled 2026-10-01; skills are listed by the harness. |
| §1 untrusted content is data | CUT | The harness covers it at length. |
| §1 derive expected values | KEEP | Incident-backed; models still hardcode expected counts. |
| §1 Planning Gate, plan approval = spawn request | KEEP | The owner's control, not a capability crutch. |
| §1 draw UI first | KEEP | Owner preference. |
| §1 working documents | TRIM | One line pointing at the planner. |
| §1 compaction, not fresh chats | TRIM | Owner preference; the mechanics live in the mod (§4). |
| §1 lean chat; plain language and consequence | KEEP | Owner preferences the model would not guess. |
| §2 personal import, branches, release pointer | KEEP | Owner facts. |
| §2 hygiene: no broken code or debug lines | CUT | Default; lint_rules catches leftovers. Keep "secrets in `.env`, `.example` beside" (move to conventions). |
| §2 truthful state | CUT | The harness says it and `shipped.ts` enforces it. |
| §2 never trust a red result | CUT here | The web-audit skill holds it. |
| §3 queries, escaping, strict_types, no DB in templates | CUT here | Safe-coding basics are default; the house specifics move to conventions. |
| §3 never weaken safety; respect permissions; verify destructive targets | CUT | The harness covers all three; release covers backups. |
| §4 conventions and blueprints binding; vanilla stack | TRIM | Skill descriptions already trigger them; keep the one-line vanilla-stack decision. |
| §5 audit gate before finishing | DECIDE | See §6: keep if the gate still finds real new defects; measure first. |
| §5 audit_delta, `--no-verify` proof, residual risk | CUT here | The skill holds them. |
| §6 directly by default, delegation needs a request | KEEP | Owner preference. |
| §6 model routing | TRIM | Haiku routing is dead in practice (8 helper runs); one line for Opus and Sonnet. |
| §6 effort default and main-chat effort | KEEP | Short. |
| §6 sensitive list and the `high` floor | DECIDE | Recommend: build at `medium`, keep the one `high` review per release. Halves agent effort cost; a session no longer hands sensitive edits to a fresh `high` agent (~50k start each). |
| §6 10-agent cap | CUT text | `settings.json` enforces it. |
| §6 falsify behaviour guards | DECIDE | Recommend: only guards on sensitive behaviour; others a unit test seen red once. 4,190 runs, each a full suite per mutation. |
| §6 verify reports; review proportionally | KEEP | Agents still over-claim; short. |
| §6 defaults are not a veto | CUT | Self-evident. |

Estimated result: ~11 kB → ~5 kB, about 1.5k tokens less on every turn of every chat and agent.

## 2. Agent definitions (20)

| Definition | Runs | Verdict |
|---|---|---|
| opus-high-executor | 584 | KEEP (fewer runs if the floor changes) |
| opus-medium-executor | 535 | KEEP |
| sonnet-medium-executor | 192 | KEEP |
| opus-high-reviewer | 154 | KEEP |
| opus-medium-reviewer | 35 | KEEP |
| fable-high-executor, fable-xhigh-reviewer, fable-high-reviewer, fable-medium-executor | 156, 32, 11, 11 | KEEP (owner uses them by name) |
| fable-xhigh-executor | 2 | DECIDE: fable-high-executor took its place |
| haiku-high-helper | 8 | CUT: its routing never took |
| Explore override (Haiku high) | 13 | CUT: the built-in Explore does the job |
| sonnet-high-executor | 0 | KEEP (owner, 2026-12-02: Sonnet `high` is a main executor now) |
| sonnet-medium-reviewer, opus-xhigh-executor, opus-max-executor, fable-max-executor | 0 | CUT |
| opus-xhigh-reviewer, opus-max-reviewer, fable-max-reviewer | 6, 2, 1 | CUT, unless the owner wants them (`opus-xhigh-reviewer` restored 2026-12-07) |

Cutting 10 saves ~2 kB of descriptions on every turn and a share of budget tests and parity checks.

## 3. Skills

| Skill | Loads | Verdict | What changes |
|---|---|---|---|
| asdev-orchestrator 10.5 kB | 60 | TRIM ~40% | Drop rows for cut agents, the fork and stale-definition fallbacks, the cap text, the Gemini row; keep "is it worth an agent", context sizing, briefs, verifying, reviews. |
| asdev-planner 7.9 kB | 39 | TRIM | Keep the template and gate; completion routine shrinks with the walkthrough (§5). |
| asdev-release 6.8 kB | 22 | KEEP | Owner's process; lean already. |
| asdev-web-audit 21.5 kB | 21 | TRIM ~50% | A script manual: drop cut scripts; move "Maintaining the setup" and the archiving trap to the setup's own docs. |
| asdev-conventions 7.2 kB | ~22 | KEEP, small trim | House knowledge a model cannot infer. |
| asdev-blueprints 27.5 kB + 320 kB refs | ~67 | KEEP | The owner's capability standard, on demand only; size review later. |
| asdev-handover 10.5 kB | ~10 | TRIM | Rare; step 4b (context override) goes if `context_override.py` does. |
| asdev-brain 5.6 kB | new | KEEP | Just built, owner decision. |

## 4. The mod

| Part | Evidence | Verdict | Why |
|---|---|---|---|
| Heredoc refusal | 1,999 refusals | CUT, or narrow to heredocs holding a backslash | The one real fault (halved backslashes) is rare; the refusal fires on every habit and turns one call into two. |
| Piped suite runner refusal | 529 | CHANGE to a silent rewrite | Prefix `set -o pipefail;` instead of refusing: the same protection, no retry. |
| Foreground wait loop refusal | 51 | CUT after a check | The harness now blocks a foreground sleep itself. |
| Whole read over 1,000 lines | ? | TRIM | The Read tool now limits size itself; keep only `cat`/`type`/`Get-Content`. |
| `model` on an Agent call | 3 | KEEP | Cheap; keeps routing in definitions (owner, 2026-10-28). |
| CRLF kept on Write | — | KEEP | A real Windows fault class. |
| Unpushed claim sent back (`shipped.ts`) | — | KEEP | Cheap enforcement; lets the prose rule go. |
| Agent context notes, repeated-read refusal | — | KEEP | Cheap, evidence-backed for 2,227 agent runs. |
| Compaction choreography | ~29 holds | DECIDE | Recommend: keep the compaction instructions and one nudge near 250k to update docs; drop the phrase-triggered `/compact`, the 280k hold, question detection, goal carry-on and the compaction status display. ~56 kB of code and tests, and the most traps. |
| Rule-change notes (`rules.ts`) | — | KEEP | Cheap; running chats learn edits. |
| Usage notes (`limits.ts`) | — | KEEP | Cheap; owner decision. |
| Brain start-up (`brain.ts`) | — | KEEP | Owner decision. |
| Usage band (`band.tsx`) | — | KEEP | No model cost; owner value. Maintenance only. |

## 5. Working documents

| Doc | Verdict | Why |
|---|---|---|
| roadmap, changelog, reference, brain | KEEP | The durable record across devices. |
| implementation_plan + task | DECIDE | Recommend merging: the plan's steps carry the checkboxes. |
| walkthrough | CUT | Duplicates the changelog line, the commit messages and reference; rewritten every phase. |
| handover | KEEP | Only on request. |
| size budgets, `doc_hygiene.py` | KEEP | Evidence: a 101 kB roadmap and a 112 kB changelog before them. |

## 6. Scripts (45)

- **KEEP, used:** falsify 4,190 · patch 3,618 · crlf 2,456 · quiet 2,072 · audit_all 2,045 and the
  scanners it runs · audit_delta 1,144 · doc_hygiene 493 · code_map 314 · self_test 148 (setup's
  own) · code_show 96 · brain 54 · session_cost 39 · agent_audit 31.
- **CUT candidates, under 13 direct runs in 6 weeks or purpose gone:** harness_parity (85 runs,
  but its purpose was Codex parity, decoupled), sync_agents_md (74, same), automation_mine, repos,
  context_override, docs_init, hygiene, optimize_images, token_analyzer (verify the gate does not
  need it), one of `run_audit.ps1` / `run_audit.sh` / `audit_all.py` (three entry points for one
  gate). handover.py 14 and tasks_done 13: TRIM into their skills or keep, low stakes.
- **DECIDE:** gemini.py (owner's second-provider trial), share_bundle (51, partner bundle).

## Open

- Whether the audit gate still finds real new defects: count `audit_delta` NEW results that led to a fix.
- An objective check before cutting ceremony: one project runs lean for a week; compare
  `session_cost.py` per shipped phase and owner corrections against the week before.
