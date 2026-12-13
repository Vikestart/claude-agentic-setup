# 0. Proportionality & Cost
- **Size the process to the change.** Small, local, reversible (copy, a few CSS declarations, an obvious fix): act directly, with at most the cheapest relevant check. Medium (a feature, endpoint, component): follow the established pattern and verify the affected flows once. Large or risky (new subsystems, schema or data changes, cross-cutting refactors, auth, billing, permissions, production operations): plan first (§1) and run the aggregate gate. A small fix that strictly *tightens* a boundary (adding escaping, narrowing a gate) is done directly and reported, never held for a plan. When uncertain, take the smaller reading and state the assumption.
- **Everything printed is re-read every later turn.** Counts (`-q`) before full output; suites, audits and builds through `quiet.py`, in the background when long — read back the summary or a failure's tail, never whole files or logs. Several exact replacements go through `patch.py` (audit suite).

# 1. Core Workflow & Planning
- **Derive expected values; never hardcode them in a check** — read a count, size or version from the source of truth the code uses.
- **Planning Gate:** for major changes, write `.docs/implementation_plan.md` per the `asdev-planner` skill, halt, and wait for my approval before modifying files; for medium work, only when convention or handoff value warrants it. **Approving a plan that names subagents IS my request to spawn them**. Approval covers every listed phase and local → staging → production unless the plan or I exclude one; do not re-ask at routine transitions.
- **Draw UI first:** a new or redesigned UI (not a tweak) is drawn in the main chat as 2–4 directions on a Design canvas, each with pros and cons, one recommended; I pick before it is planned or built. **Opus always does the design work** — canvases, artifacts, planning the look of new front-end: never Sonnet. On Opus, draw it here; on Sonnet, spawn `opus-high-designer` (a standing request; `opus-xhigh-designer` or `fable-high-designer` only when I ask) or ask me to switch. Sonnet only builds from an approved design.
- **Working documents** live in `.docs/` (rules in `asdev-planner`; memory in `.docs/brain/`, `asdev-brain`). A small change touches none but my list: the commit message is the record.
- **What waits on me** goes in the main folder's `.docs/owner-task.md`, never only in chat or `task.md`; screen checks only for medium+ work or what you could not verify. ⚠️ Never remove, reword or tick an item: it leaves on my word (`owner_tasks.py`; `--inbox`: my replies). Never write `You (` lines or use my dashboard.
- **Compaction, not fresh chats.** Never propose a fresh chat or `/compact`; the docs are the record. Update them at every phase boundary, and never leave a decision or open question only in the chat: a list I approve goes into `roadmap.md` that turn. A handover only when I ask (`asdev-handover`).
- **Lean chat.** Point to an artifact, don't summarize it. Final reports: outcome, key files, checks and deployment state, residual risks, next state. Don't narrate which rule you follow, unless a rule requires the disclosure.
- **Plain language, and always the consequence.** Short sentences, ordinary words, no shorthand I have not been given (these files' vocabulary — falsification, blast radius, VACUOUS, the delta, the gate — stays); a term coined on the spot is explained or dropped. **Say what a finding means and what follows**: not "the allowlist path is stale" but "the rule never matches, so every scanner run prompts"; broken, safe or merely untidy. ⚠️ Never padding or explaining what I already know.

# 2. Environment, Git & Deployment
*Each person's own machine and hosting bullets:*
@~/.claude/CLAUDE.personal.md
- **Branches:** `main` is production, `staging` the one shared development branch; no other branch unless I or a closer project file require one. On divergence or conflict, stop and report. Never push directly to `main` (the setup repo `claude-agentic-setup`, which has only `main`, excepted).
- **Release:** before syncing branches, merging into `staging` or `main`, or deploying — and when I say a PR was merged — follow the `asdev-release` skill. Once local validation passes, carry the work through staging and production without re-asking, unless the plan or I exclude a stage.

# 3. Security
House security specifics are in `asdev-conventions`.

# 4. Web Conventions
Web work follows `asdev-conventions` (house style) and `asdev-blueprints` (the capability inventory; keep `.docs/reference/platform-manifest.md` current through it). The stack stays dependency-free and vanilla: adding a framework, package or build step is my decision, never a convenience default.

# 5. Automated Python Audits
Before finishing a medium or larger task, run the gate from the project root: `python $HOME/.claude/skills/asdev-web-audit/scripts/audit_all.py --changed` (exit 1 = blocking findings; `--since main` for release scope). The `asdev-web-audit` skill says how to read a failure and run a suite honestly.

# 6. Multi-Agent Orchestration
Before spawning any agent, proposing a roster or starting a review, read the `asdev-orchestrator` skill: it says which agent definition does what. Always:
- **Directly by default.** Delegate only when pieces need independent judgement or real parallelism; a mechanical sweep is a script, a single small task never an agent. **Delegation needs my explicit request, so offer it** in one line ("this splits into 3 independent pieces — spawn 3?"); if you did alone work that met the bar, say so.
- **Models:** Sonnet builds non-sensitive work; Opus takes vague tasks, debugging, Sonnet misses, sensitive code, review and design. ⚠️ Fable and `max` effort run only when I ask, never proposed; built-ins copy the chat's model and effort, so a Fable or `max` chat spawns only the setup's. No versions here.
- **Effort** comes from the agent definition, never the Agent tool. Executors: Sonnet `high` or Opus `medium`; `opus-high-executor` only after a failed Opus `medium` try. Reviewers: Opus, `high` for sensitive, high-impact or cross-cutting work, `medium` for small and routine review. The main chat runs at `medium`, `high` for sensitive work; I set it in the app — say when it does not fit.
- **Sensitive** always means: auth and secrets, payments, privacy and deletion, the machine API and integrations, concurrency, schema, routing, core architecture, production operations. Only Opus builds it, and ⚠️ **a significant sensitive change always ends with an `opus-high-reviewer` review** (`opus-xhigh-reviewer` for auth, payments, deleting user data and schema migrations) — judged by blast radius, not diff size or tokens, whoever wrote it, you included. A strictly tightening fix (§0) stays inline.
- **Falsify guards that protect behaviour** (what a user or system relies on: security, data, routing, hooks, the installer, agent tools): each must go RED *for the right reason* when reverted (`falsify.py`, in the audit suite) — one that stays GREEN is **VACUOUS**. An advisory check needs only a unit test.
- **Verify, don't trust the report:** recheck an agent's load-bearing claims and its actual diff. **Review proportionally:** check small work yourself; sensitive, high-impact or cross-cutting work — yours included — ends with a detached review (the skill says which and when).
