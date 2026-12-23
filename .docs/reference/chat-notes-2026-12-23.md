# Notes for the partner and the running chats, 2026-12-23

## The partner, before she pulls the setup

```text
Before you next pull the shared Claude setup, look in the folder ~/.claude/agents for files of your own named
builder.md, reviewer.md or designer.md. If you have one, rename it first: the pull replaces it without asking.
Those three names now belong to the shared setup.

What changes: Claude decides more by itself. The rules went from about 7 to 3 kB, 15 agents became 3, and 8
skills became 4. It still asks for a yes before large or sensitive changes and never pushes a project straight
to main. The pull installs it by itself, or run: python install/install.py
Restart the app afterwards. The version before is the git tag before-simplify, if you miss something.
```

## Every running project chat

```text
FYI from the setup chat (2026-12-23): the owner had the setup cut down. This holds from now on, whatever older
rules in your context say.
- You decide how to work. Stop for the owner's yes only before a large change, or one to the database schema,
  live data, sign-in, payments or deletion of user data. A yes to a plan covers staging and production.
- A small fix the owner asks for goes on to production once it is checked, without asking again.
- Agents: `builder`, `reviewer` and `designer`, all on Opus; `builder` goes back to Sonnet about 2026-12-28. Start
  them yourself when it pays, 10 at once at most. The old names (opus-..., sonnet-..., fable-...) are gone: use the
  role instead. This chat keeps the agent list it started with until the app restarts, so until then start
  `builder` with `model: opus`; if a role is not offered, use general-purpose with that model. A workflow
  (Ultracode) uses the same three roles, by name.
- One `reviewer` before production for a significant change to sign-in, payments, personal data, deletion or
  schema. Falsification runs and repeated review rounds are optional.
- Gone: the skills asdev-planner, -orchestrator, -handover and -brain, and the scripts quiet.py, doc_hygiene.py,
  doc_caps.py, session_cost.py, agent_audit.py, code_map.py, code_show.py, handover.py, tasks_done.py and
  gemini.py. Run test suites directly.
- The audit gate, crlf.py and owner_tasks.py work as before. New: the gate blocks on a password in a
  .docs/brain/ note.
- "Ready to compact" is over: the app compacts by itself, so keep .docs/ current as you go.
- Where a live plan or AGENTS.md names something that is gone, correct it when you next edit that file.
```

## Nebulingo, in addition

```text
Also for Nebulingo:
- AGENTS.md section 4c and the author-lessons skill require `opus-medium-reviewer`, which is gone. Change both to
  `reviewer` now: every new chat reads them. The same name is in .docs/reference/external-llm-clients.md and
  .docs/reference/academy/language-packs.md.
- The runner scripts in .tmp/held-runners/ call the deleted quiet.py, so every suite in them fails at once. Call
  the suite directly if you use one again.
```

## Tilspire, in addition

```text
Also for Tilspire:
- The live plan's gate line asks for doc_hygiene.py, which is gone; audit_all.py alone is the gate now.
- tests/.shard-5396-0.php (2.5 MB, 2026-12-23 00:22, not in git) looks left over from a parallel test run and gives
  the audit 130 false findings. Remove it if no test run is using it.
```

## Framvis, in addition

```text
Also for Framvis:
- .docs/reference/compliance_principles.md requires `opus-high-reviewer`, which is gone. Change it to `reviewer`.
```

# Second notes, later the same day

## Every running project chat, second note

```text
Second FYI from the setup chat (2026-12-23):
- The skill asdev-conventions is gone, and with it the house-style rules. Instead: keep the code base consistent,
  and make a new area of a site look as close to its other areas as possible. Always look for improvements too:
  make those that fit the work, and suggest the bigger ones to the owner.
- The gate no longer blocks on CSS spacing, short CSS rules on several lines, or SVG drawn in the page
  (CSS_SPACE_COLON, CSS_SPACE_SEMI, CSS_MULTILINE, INLINE_SVG). Entries for these in .audit-baseline.json do
  nothing now: take them out when you next edit that file.
- Before you end a turn, update whichever .docs/ files the work or a decision changed; in a long turn, as you go.
  At most about 25 kB for a working document and 5 kB for a brain note.
```

## Nebulingo, second note

```text
Also for Nebulingo: AGENTS.md is 20 kB and every chat here reads all of it. Please bring it down to about 7 kB
without losing a fact.
- Keep what a chat would get wrong without it: environments, deploy, the gate, the pointers to .docs/reference/,
  and the rules whose breach costs users or data.
- Move reasoning and detail about one system to that system's file in .docs/reference/, unless it is there already.
- Drop general coding advice and whatever the code itself shows. Line 3 names global web-dev rules (single-line
  CSS and so on) that no longer exist.
- Run the tests that read AGENTS.md. Show the owner the result, with what moved where and what went, before you
  commit.
```

## Framvis, second note

```text
Also for Framvis: AGENTS.md is 19 kB and every chat here reads all of it. Please bring it down to about 7 kB
without losing a fact.
- Keep what a chat would get wrong without it: environments, deploy, the gate, the pointers to .docs/reference/,
  and the rules whose breach costs users or data.
- Move reasoning and detail about one system to that system's file in .docs/reference/, unless it is there already.
- Drop general coding advice and whatever the code itself shows. Line 5 names global rules (the planning gate,
  multi-agent orchestration, house web conventions) that no longer exist in that form.
- Run tests/doc_pointers.php, which checks this file. Show the owner the result, with what moved where and what
  went, before you commit.
```

# Third notes, 2026-12-23: the blueprints

The setup chat sent the second and third notes itself, in one message per chat, to the two Tilspire chats, Framvis
and Nebulingo (owner, 2026-12-23).

## Every running project chat, third note

```text
Third FYI from the setup chat (2026-12-23): the skill asdev-blueprints was cut to half its size. If you read it
earlier in this chat, read it again before you rely on it.
- Every capability id is the same, and every invariant that is left kept its number. Section numbers inside the
  reference pages can have changed.
- Four owner decisions are new. Nobody acts on a user of equal or higher rank. New admins are made in the panel, at
  most at one's own rank. No cookie banner where only necessary cookies are set; the cookie page explains them.
  Email about tickets and notifications is on, with an unsubscribe link in each; marketing is off until chosen.
- Account deletions that are due are carried out by a scheduled job, not only when the person signs in. That job has a
  switch of its own (DELETION_APPLY_ENABLED), set after one supervised dry run, without waiting for a lawyer.
- Referral credit is saved while the referrer already has paid access, and starts when that access ends.
- In a support mailbox view, Delete moves the message to Trash.
- If this project sells subscriptions to UK buyers: new reminder and notice duties apply to contracts made from
  1 January 2027 (billing.md 2.8 and 5).
Change no code because of this note. Put any gap on this project's roadmap and tell the owner.
```

## Tilspire, third note

```text
Also for Tilspire: the admin panel lets an account act on another of the same rank ($canManageRole in
core/actions/adm/ajax-users.php, and the rank checks in ajax-roles.php). The rule is now strictly lower rank for
editing, locking and deleting; handing out a role at one's own rank stays allowed. Put it on the roadmap and check
first that the owner cannot be locked out: the Administrator role stays built in, and resetting an equal
administrator happens from the server.
```

## Nebulingo, third note

```text
Also for Nebulingo, in .docs/reference/platform-manifest.md:
- privacy.deletion says the 14-day grace is enforced at login and on requests "rather than by cron". Someone who
  never returns is then never erased, so the row is partial until a scheduled job does it. Put that on the roadmap.
- Old section numbers: privacy-legal.md §6 G2 is now §2.2, §3.12 is now §2.4, and billing.md §6 G1/G2 is §2.7.
- billing.referrals: comp_pro_until is counted from today even for a referrer who pays (GREATEST(...) in
  includes/entitlements.php), so the free month passes unused. The new rule saves the days until paid access ends.
```

## Framvis, third note

```text
Also for Framvis: the support mailbox view has no Delete. The rule for all projects is now that Delete moves the
message to Trash, and nothing is erased for good outside a separate "Empty Trash". Put it on the roadmap.
```
