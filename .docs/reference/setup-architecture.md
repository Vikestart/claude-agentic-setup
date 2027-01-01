# Global setup: what it is, and why

Shortened on 2026-12-23 to what still applies. Every earlier decision and its measurements are in git, at
the tag `before-simplify` (`git show before-simplify:.docs/reference/setup-architecture.md`). Traps are in
[`traps.md`](traps.md); the shared repo, its links and the installer in [`setup-repo.md`](setup-repo.md).

## Layout

| Path in `~/.claude` | What it is |
|---|---|
| `CLAUDE.md` | One line importing `claude-agentic-setup/CLAUDE.shared.md`: the rules every chat starts with |
| `CLAUDE.personal.md` | Each person's machine and hosting; private, imported by the shared file |
| `agents/` | `builder` (Sonnet, high effort), `reviewer` (Opus, medium, read-only), `designer` (Opus, medium), and each with a `-high` twin on Opus (`builder-high` at medium effort, the other two at high), plus `reviewer-ultra` (Fable, high) |
| `skills/asdev-*` | `release`, `web-audit`, `blueprints`; private material in each one's `local/` |
| `hooks/guard_credentials.py` | Refuses shell commands that would print the login tokens |
| `mods/asdev` (in the repo) | Usage bar, brain start, compaction notes, owner-list protection |
| `settings.json` | Private; the installer merges in what the setup owns (`settings/shared-settings.json`) |
| `.docs/` | This setup's own working documents |

## The cut of 2026-12-23 (owner)

Opus 5.6 and Sonnet 5.6 decide how to work; the setup keeps only what they cannot know or must not get
wrong. The rules had grown one good reason at a time to 17 kB in every chat and 84 kB of skills. A month of
transcripts showed what that did:

- The skills were hardly opened: release and conventions once each, web-audit never.
- Checking had become a ritual: about 3,160 commands ran or named `falsify.py`, about 1,110 the gate.
- Our own guards refused about 2,730 commands over one formatting rule; each refusal costs a turn.
- 15 agent definitions were 3 roles copied across models and efforts.

**A rule comes back only for a mistake that really happened,** and replaces another one: sizes are held by
`Instructions` in `install/test_setup.py`. Decided with it: Claude starts agents without asking (at most
10 at once), falsification is optional, and the app compacts by itself instead of at checkpoints. If work
gets lost in a compaction, that last part comes back.

**Second cut, same day (owner):** the shared rules went from 2.5 to 1.7 kB: out went what the models do anyway
and what an agent, a skill or the mod already says. The house-style skill (`asdev-conventions`, 19 kB) went too,
with the scanner rules on CSS formatting and SVG drawn in the page. In its place stands one rule: keep a code
base consistent, make a new area of a site look like its other areas, and always look for improvements. A
scanner blocks only on what breaks something. The documents are brought up to date before a turn ends, because
the app can compact at any time; that was the owner's choice over a reminder in the mod. The mod's animation,
toast and status line during a compaction went the same day (owner); it still says what a summary must keep.

**The blueprints, same day (owner):** `asdev-blueprints` went from 390 to about 200 kB. Out went textbook security,
SQL and PHP practice, reasoning and repetition, which the models bring themselves; what is left is the owner's decisions, the
legal duties, real incidents, and the names and numbers projects share. The plan hoped for 150 kB; the legal
tables, the billing rules and the wire formats could not go lower without losing one of those. Every capability id
and every remaining invariant kept its number, because the projects' manifests and code comments cite them.
Four decisions came with it: nobody acts on a user of equal or higher rank; new admins are made in the panel, at
most at one's own rank; no cookie banner where only necessary cookies are set; email about tickets and
notifications is on with an unsubscribe link in each, and marketing is off until chosen.
Three more followed from the review: an account deletion the user asked for runs without the lawyer step, under a
switch of its own; referral credit is saved while the referrer has paid access; Delete in the support mailbox view
moves the message to Trash.

## Decisions that still hold

**Agents**
- Effort is fixed in the definition: `high` for `builder` (owner, 2026-12-30), `medium` for `reviewer`, `designer` and `builder-high`, `high` for
  `reviewer-high` and `designer-high` (owner, 2026-12-25; `builder-high` 2026-12-30). `reviewer-ultra` is Fable at `high`, for a second frontier model's view, only when the owner asks (2027-01-01). `reviewer-high` does the review before production of sensitive
  changes; `designer-high` runs only when the owner asks; a built-in type inherits the session's. The Agent tool can set
  one per call too (seen 2026-12-23), used only when the owner asks for another. Fable and `max` only on the owner's word.
- The owner will probably run the chats themselves on Opus at `low` or `medium`, as orchestrators (2026-12-25). A built-in
  agent type inherits that; ours keep their own effort.
- Building goes to `builder` on Sonnet at `high` effort (owner, 2026-12-30; Opus at `low` from 2026-12-25), and hard or sensitive work to `builder-high` on Opus at `medium`; one
  Opus review before production is the protection. A review gets the diff and its claims, never the reasoning.
- Each definition lists its tools. Tool definitions are re-read on every turn: an agent with every tool
  started at 46k tokens, with a list at about 27k. None has the Agent tool. Only `designer` has `Artifact`
  (about 14k).
- Design is always Opus, whose taste the owner prefers by far (2026-12-02).
- Cost is context size times turns, so a large job is cheaper as several smaller agents than as one long one.
- Two-level orchestration (phase leads) was tried and rolled back on 2026-09-30: fragile, and no saving.

**Documents and memory**
- `.docs/brain/` in each project is Claude's memory, committed so that every device has it (2026-11-17). The
  app only accepts its path in the git-ignored `settings.local.json`, so the mod runs `brain.py start` at
  every start. Never a secret (the gate blocks on one) or a `type: user` note in it. `autoDreamEnabled` is off, so nothing rewrites
  committed notes unattended.
- Compaction, not fresh chats (2026-09-30): the owner wants no manual steps. The window is 350k,
  so a chat compacts near 317k (owner, 2026-12-23; 330k before, when compacting near 300k measured about 10%
  cheaper than at 368k). After one, the mod points the chat at the
  `.docs/` files its task uses and repeats the message that ended its last finished turn, which can be older than
  the summary.
- A project file never holds a path into `~/.claude`; only its uncommitted `pre-commit` hook does. Repeated
  paths had rotted in two projects.

**The owner's list** (`.docs/owner-task.md`, 2026-12-12 and 12-13)
- What waits on the owner was lost inside `task.md`, which is cleared at each phase end. An item leaves only
  on the owner's word and moves to an archive. The mod refuses an edit that removes, rewords or ticks one,
  and the gate checks git history.
- One live list per repository, the main folder's. A worktree's commands use it too, and only the main folder
  commits it: a worktree commit made git refuse a merge over unsaved clicks. `--sync` copies it into a
  worktree only where the main folder is never committed or pulled.
- The dashboard ([design](owner-dashboard-design.md), API in the docstring of `dashboard/server.py`) sends one
  action per click, never the file, because a chat may be writing the same list. It listens on `127.0.0.1`
  only, with a token per start.

**Skills**
- In-house skills are named `asdev-*`, to stand apart from third-party ones. Each must work without its
  `local/` folder.
- Privacy and legal rules are blueprint contracts for every project, law or no law (2026-12-10): one build to
  the strictest common rule is cheaper than a retrofit. Links to the statutes are in
  [`privacy-legal-sources.md`](privacy-legal-sources.md). Not legal advice.
- `third_party_audit.py` stays advisory until each project has its `hosts:` list; blocking at once would have
  failed every gate.
- One scanner copy, used by every project.

**The mod**
- The usage bar shows context, the 5-hour and weekly windows with their pace, and a cache timer. The account
  figure comes through the app's own calls, so the mod never holds the token. The weekly pace counts only
  09–23.
- It refuses calls (the owner's list) but never changes one. Two helpers that did, `failFast` (exit code
  kept through a pipe) and `keepEndings` (CRLF kept on a Write), went on 2026-12-23: auto mode cannot
  review a call that a hook changes afterwards, so it refused those Writes (owner's yes).

**Dropped, kept only as names** (all at the tag): Codex (`sync_agents_md.py`), Gemini as a second reviewer
(`gemini.py`), the share bundle, cost scripts (`session_cost.py`, `agent_audit.py`), document size caps.

## Credentials

`.credentials.json` in `~/.claude` holds the login tokens. A `Read(...)` deny rule covers the Read, Grep and
Glob tools, the guard hook covers shells. Both stop accidents, not a determined command; the sandbox's
`credentials.files` rule would, at the price of sandboxing every shell command.

The hook matches the real file name or a wildcard that reaches it. Matching every `.cred` refused 24 harmless
commands in two weeks and taught chats to split names to get past it (2026-12-23). On 16,500 past commands the
narrower one blocked nothing new.
