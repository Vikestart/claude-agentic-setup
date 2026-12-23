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
- Agents: `builder` (Sonnet), `reviewer` and `designer` (both Opus). Start them yourself when it pays, 10 at
  once at most. The old names (opus-..., sonnet-..., fable-...) are gone: use the role instead. If a role is not
  offered in this chat yet, use general-purpose with that model.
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
