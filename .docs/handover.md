# Handover — `~/.claude` global setup

Work happens in `C:\Users\aleks\.claude\claude-agentic-setup`, on `main` only.

- **State (2026-12-24):** the setup was cut twice, to shared rules of 1.7 kB, 3 agents and 3 skills, and the
  blueprints were then halved to about 200 kB. The version before it all is the tag `before-simplify`. What went, what stayed and why:
  [setup-architecture](reference/setup-architecture.md). Three independent reviews; what held up is fixed.
- **Next** ([roadmap](roadmap.md)): the owner's move to a new laptop, any day now. It starts when they write "I'm moving
  now"; the steps for both sides are in [new-laptop](new-laptop.md). Then the two-week check about 2027-01-06.
- **One commit stays on the owner's PC on purpose:** `builder` on Opus through 2027-01-03. GitHub keeps Sonnet, which is what
  the partner gets, so `main` here is one commit ahead. Push only what is under it. The new laptop clones
  from GitHub, so set it to Opus there again. On 2027-01-04 it goes back to Sonnet.
- **Waits on the owner:** [owner-task](owner-task.md).
- **Before changing the setup:** [traps](reference/traps.md) and [setup-repo](reference/setup-repo.md); run
  `python install/verify.py` afterwards.
