---
name: asdev-orchestrator
description: How to run subagents and reviews in the owner's setup — the agent definitions and what each is for, how to put a roster to the owner, spawn mechanics and effort checks, briefs, file ownership, supervision, verifying agent reports, and which reviewer runs when (including the one review that ends sensitive work). Read it before spawning any subagent, proposing a roster, or starting a detached review — including the detached review that ends sensitive work done directly.
---

# Orchestration

CLAUDE.md §6 holds the rules; this skill carries them out. Their evidence:
`~/.claude/claude-agentic-setup/.docs/reference/setup-architecture.md` ("Evidence behind the rules").

**You are the orchestrator.** Synthesis, scope, integration and release stay with you. Use the
smallest useful roster, each agent's work checkable on its own.

## Is it worth an agent?

Work directly unless the pieces need independent judgement or real parallelism: unrelated
subsystems, an exploratory read too wide for one pass, concurrent workstreams. One kind of change
across many files is still direct, and a mechanical sweep is a script. An agent costs ~40–50k tokens
to start, plus a brief, its result and your verification. Never spawn one for a single small task.

## The agent definitions (`~/.claude/agents/`)

Each definition fixes model and effort; set neither in the Agent call (a guard refuses `model`). A built-in type inherits the
session's. Name each agent's definition and the **exact model release, version included** (Opus 5.5)
when you propose a roster: outside a plan in one line (§6), at the Planning Gate in `asdev-planner`.

| Definition | Use it for |
|---|---|
| `sonnet-medium-executor` | Any job the brief can state exactly: docs and changelog from given facts, browser checks, strings from a list, exact-spec changes, run-and-report jobs (suites, gates, falsify runs, sweeps). Never sensitive code or judgement. |
| `sonnet-high-executor` | **The default builder for non-sensitive work:** features, fixes and tests with a clear goal; exact-spec work a `sonnet-medium-executor` attempt got wrong. Never sensitive code (§6's list). |
| `opus-medium-executor` | **Sensitive code**, and judgement work: vague tasks, debugging, discovery, plans, Sonnet misses. |
| `opus-high-executor` | Only what an `opus-medium-executor` attempt could not crack: stubborn debugging. |
| `opus-high-designer` | **Design, always:** canvases, artifacts, the look of new front-end (the only definition with the `Artifact` tool). Draws 2–4 directions, one recommended; the owner picks in the main chat; then it writes the build brief. Spawning it is a standing request. Brief it with the project's context and look: it sees no conversation. `opus-xhigh-designer` or `fable-high-designer` only when the owner asks. |
| `opus-medium-reviewer` | Small and routine review: a round or fix, a quick plan attack, challenging work that is not sensitive, high-impact or cross-cutting. |
| `opus-high-reviewer` | **The usual reviewer for sensitive, high-impact or cross-cutting work** and a sensitive plan's attack; ends sensitive work (see Reviews), except the next row's. |
| `opus-xhigh-reviewer` | The review that ends work on auth, payments, deleting user data or schema migrations; otherwise only when the owner asks. |
| `general-purpose` | **Web research only** (a page to read, a market check): only the `fable-*` definitions carry the web tools. It runs at the session's model and effort. Everything else uses a definition. |
| Gemini, `gemini.py` | Outside Claude, asked for like an agent: a second-opinion review beside the Claude one, or exact-brief work. Nothing sensitive. |
| `fable-*` | **Only when the owner names them**, never proposed. |

Sensitive code, vague work and review never run below Opus: volume is not triviality. Design (canvases, artifacts,
the look of new front-end) is Opus's: the main chat on Opus draws it, a Sonnet chat spawns the designer. If a session was opened before a definition existed it may not be offered (`traps.md`):
say so, and never count a `general-purpose` or `Plan` fallback (inherits the session's model) as the
final sensitive review; a `fork` inherits the session, so it is never a detached review.

## Keeping contexts small

Cost ≈ context size × turns, plus a full re-cache after any pause longer than the cache lives (5 minutes
for agents, an hour for the main chat).

- **One role per agent.** Planner, plan attacker and builder are separate fresh agents. A builder
  gets the plan's path and a compact brief, never the planner's thread.
- **Size every brief against the two limits:** an executor stops at ~125k with nothing written and
  hands back at ~250k. A brief that will not fit — more than ~2 steps across large files (over ~1,000
  lines, test files too), or roughly 150 tool calls — is split up front into sequential builders with
  disjoint files, each starting from the previous one's hand-back. Building and proving are two steps:
  for significant sensitive work a second agent writes guards, falsify runs and gate from the diff.
- **A hand-back starts a fresh agent** for the rest, and so does a correction, briefed with only the
  findings and the relevant diff (a fix you can make and verify at a glance, you make). Resume by
  message only for a tiny clarification, under ~150k and before the cache expires.
- **An approved roster covers its continuation and correction agents** (same definition, same
  files); say one line when you start one. The `settings.json` cap of 10 running at once refuses an
  eleventh, so a wave above 10 needs it raised first.
- **Keep an agent's waits short.** A full battery or long falsify run that could outlast the cache is
  yours or a small fresh agent's, never a large builder's. A long run is started once in the
  background, then the turn ends; the completion notification wakes whoever started it.
- **In a planned phase you stay the orchestrator.** Write the brief from the plan and the reference
  docs (reading the code first means it is read twice); edits beyond a glance-sized correction go to
  a fresh agent. Your own checks stay small: the diff stat, one targeted read, a run's summary line.

## Splitting the work

Split by domain with a disjoint file list each; prefer one writer, and parallelize only disjoint work
with a real integration benefit. Shared files, live services and mutable databases stay single-writer;
where two workstreams reach one file, name an owner and apply the other's change yourself. Never run
suites that share a disposable database concurrently: two agents resetting one instance corrupt both.

## The brief

Objective and acceptance criteria, the steps in order, mandatory pre-reading, environment constraints,
files owned vs forbidden, invariants, "do not commit", and the verification to run and quote.

- **Hand over what you already know** — exact paths, function names, excerpts, a diff or a hash —
  rather than setting a search. A reference several agents need is read once by you and excerpted; a
  canvas as the file an `Artifact` read saves (agents lack that tool). Paste the plan section and
  task lines the agent needs.
- **For large files, hand over names, not ranges,** and `code_map.py` / `code_show.py` (audit suite).
- **Never "keep working"** without naming the independent work to do meanwhile.
- **Always include** the project's quiet runner (or `quiet.py`), a report cap (executors ~900 words,
  reviewers ~1,200), and for any run longer than a few minutes "start it in the background and end
  your turn".

## Verifying what comes back

- **Don't trust the report.** Agents have reported vacuous assertions, order-dependence that did not
  exist, and clean audits that were not. Recheck the load-bearing claims with the cheapest evidence
  that settles them: `git diff --stat`, the gate's summary line, the changed lines in slices; anything
  deeper goes to a fresh reviewer.
- **Check its effort too,** which an agent cannot see: `agent_audit.py --agent <id>` reads model and
  effort from the transcript.
- **After a planned phase with agents,** note the spend in its changelog line (`session_cost.py
  --agents`), so drift shows up.
- **You own** the `APP_VERSION`/`CACHE_NAME` bump, the commit, the docs, and any cross-cutting fix an
  agent reported but did not own.

## Reviews

- **Small work:** check it yourself. **Challenging, routine work:** `opus-medium-reviewer`.
- **Sensitive, high-impact or cross-cutting work** ends with a **detached review**: a fresh read-only
  `opus-high-reviewer` (`opus-xhigh-reviewer` for its table row's four) given only the commits and the claimed properties, never your reasoning, told
  to break the claims and above all to find a legitimate user flow the change breaks. Run it when the
  wave's work is built, and always before production; routine rounds in between get
  `opus-medium-reviewer`.
- **Run the mechanical sweeps first and give the reviewer their output** — a grep finds a whole class
  in seconds that a review can miss.
- Act on the findings; if one is wrong, say so with evidence. Plan reviews are in `asdev-planner`.
