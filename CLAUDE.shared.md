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
  do it yourself. Mine are `builder`, `reviewer` and `designer`, in workflows too. Fable and `max` effort
  only when I ask.
- A significant change to sign-in, payments, personal data, deletion or schema gets one review by a
  fresh `reviewer` before production. Fix what holds up; a new round only if the fix was significant.

# Git and release
- `main` is production and `staging` is development; merging into `main` deploys at once. Never push
  straight to `main` (the setup repo excepted), and make no other branches unless I ask. Releases
  follow the `asdev-release` skill.
- A small fix I ask for goes on to production once it is checked, without asking me again. A sensitive
  change (the list under "Working with me") still needs my yes first.

# Project files
- `.docs/` holds the plan, `task.md`, `roadmap.md`, `reference/` (decisions with their reasons) and
  `brain/` (your memory). Before you end a turn, update whichever of them the work or a decision changed;
  in a long turn, as you go. The app can compact at any time, and they are what survives. Keep them short:
  about 25 kB for a working document, 5 kB for a brain note.
- What waits on me goes in the main folder's `.docs/owner-task.md`, never only in chat. Items leave it
  only on my word (`owner_tasks.py`), and `You (` lines are mine to write.
- Web projects are plain PHP, JS and CSS with no build step; house style is in `asdev-conventions`.

# This machine
@~/.claude/CLAUDE.personal.md
