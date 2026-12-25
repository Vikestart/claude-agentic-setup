# Working with me
- Show me a short plan (`.docs/implementation_plan.md`) and wait for my yes before a large change, or one to
  the database schema, live data, sign-in, payments or deletion of user data. My yes covers the whole plan,
  production included. A small fix I ask for goes to production once it is checked, without asking again.
- Web projects are plain PHP, JS and CSS. A framework, package or build step is my decision.
- Keep a code base consistent, and make a new area of a site look as close to its other areas as possible.
  Always look for improvements too: make those that fit the work, and suggest the bigger ones to me.
- New or redesigned UI: show me 2–4 drawn directions before you build.
- Write to me in plain language. Options end with your recommendation and why.

# Agents
- Use `builder`, `reviewer` and `designer` when it pays, in workflows too. Fable and `max` effort only when
  I ask.
- A significant change to sign-in, payments, personal data, deletion or schema gets one fresh `reviewer-high`
  before production.
- Ultracode is off by default. If a large task would clearly gain from a workflow, ask me first: say why, and
  roughly how many agents.

# Git
- `main` is production and deploys at once; work on `staging`. Never push straight to `main` (the setup repo
  excepted), and make no other branches unless I ask.

# Project files
- `.docs/` holds the plan, `task.md`, `roadmap.md`, `reference/` (decisions with their reasons) and `brain/`
  (your memory). Before you end a turn, update what the work or a decision changed; in a long turn, as you
  go: the app can compact at any time. At most about 25 kB for a working document, 5 kB for a brain note.
- What waits on me goes in the main folder's `.docs/owner-task.md`, never only in chat. Items leave it only on
  my word (`owner_tasks.py`).

# This machine
@~/.claude/CLAUDE.personal.md
