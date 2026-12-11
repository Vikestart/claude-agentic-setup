# Prompt audit, 2026-12-11

Run with `/doctor prompt-audit`. **Applied 2026-12-11 (owner approved):** findings 1, 2, 3, 4, 6, and 5
resolved by keeping the global rule (the audit skill now says medium changes run the gate).
**Refused:** 7, report word limits stay. The text below is the audit as first written.
**Later the same day (`/doctor`, owner's choice):** the six third-party skills, `grilling` included, were
never used and were removed from this machine (folders in the Recycle Bin; sources `mattpocock/skills`
and, for `find-skills`, `vercel-labs/skills`).

## Assumptions

- **Scope:** the Claude Code configuration that loads in `claude-agentic-setup`: `~/.claude/CLAUDE.md`
  and its imports (`CLAUDE.shared.md`, `CLAUDE.personal.md`), 8 `asdev-*` skills, 15 agent definitions,
  6 user skills under `~/.claude/skills` (junctions into `~/.agents`, followed because that is how they
  load), 2 archived `CLAUDE.md`/`AGENTS.md` templates. Report only: 13 app-synced skills
  (`~/.claude/skills/synced`) and 7 `chrome-devtools-mcp` plugin skills. No rules, commands, output
  styles or managed-policy file exist.
- **Not covered:** `.docs/brain/` (not in the request's list). `asdev-blueprints/SKILL.md` was searched
  for the audit's signals but not re-read line by line. Skill reference files were only checked to exist.
  Vendor skills were searched, not read. `asdev-orchestrator` and `asdev-planner` were judged from the
  copies loaded earlier in this session plus searches.
- **Target model:** Sonnet 5.5 (this session). Agent files that pin `opus` or `fable` were checked
  against those.
- **Git history:** used for one conflict (finding 5) only.
- .env files, credential files, private keys, and a coding agent's settings and MCP files are outside this audit, so a prompt or model ID kept in one may not have been checked.

## Summary

The configuration is in good shape: I found no pressure wording, "think step by step" scaffolding or
retired model names worth changing in the setup's own files. What matters is a few statements that are
**wrong today**:

1. Seven executor agents point at `quiet.py` in a "same folder" they never name, so an agent has to
   hunt for it or runs suites loudly.
2. The orchestrator skill says the Agent tool cannot set model or effort, and that no agent definition
   has web tools. Both are false, and the first contradicts the same file.
3. Two rules disagree on whether a medium change runs the audit gate.

Counts: Group 1 (dated text) 2. Group 2 (stale or contradictory) 5. Group 3: 0. Group 4: not applicable
(no API code); agent roster checked, no finding. Low-confidence notes: 3.

This audit did not run your code or prompts, so it has not measured what any change does on your project. Test each change before you rely on it.

Every file under `~/.claude` loads in **all your projects**, so every change below affects all of them.

## Findings

### 1. High: dangling "same folder" (change)

- **Where:** line 23 of `agents/{opus-medium,opus-high,sonnet-medium,sonnet-high,fable-medium,fable-high,fable-xhigh}-executor.md`
- **Text:** "`quiet.py -- <cmd>` (same folder)"
- **Pattern:** Group 2, volatile specifics. Nothing earlier in those files names a folder.

### 2. High: the orchestrator's two false facts (change)

- **Where:** `skills/asdev-orchestrator/SKILL.md:23` and `:36`
- **Text:** "the Agent tool sets neither" · "no definition carries the web tools on purpose"
- **Pattern:** Group 2, contradiction. The Agent tool offers `model` and `effort` in this app, and line
  36 itself says "Set `model` in the call". All `fable-*` executors and reviewers carry `WebFetch` and
  `WebSearch`; `install/test_setup.py:210-213` says that is intended.

### 3. High: "run from anywhere" with a relative path (change)

- **Where:** `skills/asdev-web-audit/SKILL.md:9`
- **Text:** "run `python scripts/audit_all.py --path <project-dir>` from anywhere"
- **Pattern:** Group 2. That path only works inside the skill folder; line 38 gives the full one.

### 4. Medium: a standing order to use sub-agents (change)

- **Where:** `~/.claude/skills/grilling/SKILL.md:26`
- **Text:** "dispatch a sub-agent to find it"
- **Pattern:** Group 1d, delegation mandate: it starts an agent for any fact, however small. It also
  disagrees with your global rule that delegation needs your request (`CLAUDE.shared.md` §6).
- **Note:** this is an installed third-party skill; updating it would undo the edit.

### 5. High: does a medium change run the gate? (your decision, no change proposed)

- `CLAUDE.shared.md:27`: "Before finishing a medium or larger task, run the gate".
- `skills/asdev-web-audit/SKILL.md:19-20`: medium runs only the affected scanners; the gate "only when
  several domains or publication risk justify it".
- I did not date the skill's lines, so which rule is newer is unknown. Either way the fix changes a
  required check, so it is your call. (§0's "verify the affected flows once" for medium work fits
  either reading.)
- **Recommendation:** keep your global rule (medium and larger run `--changed`) and shorten the skill
  to match. The gate is cheap, and one rule is easier to follow than two.

### 6. Medium: project history inside a shared skill (change)

- **Where:** `skills/asdev-conventions/SKILL.md:33-37` and `:88`
- **Text:** "the codebase runs ~18% comment lines" · "split it as nebulingo was"
- **Pattern:** Group 2, history and volatile specifics: an undated figure about an unnamed codebase,
  and a project name the reader cannot use. The rules and their reasons stay.

### 7. Medium by the guide, I advise against: word limits on agent reports

- **Where:** the last lines of all 15 agent files (~900 / ~1,200 / ~600 words) and
  `skills/asdev-orchestrator/SKILL.md:88-89`
- **Pattern:** Group 1f, numeric output ceilings.
- **My advice: refuse it.** A report is re-read on every later turn, so the cap controls cost, and
  nothing here shows it hurting. If you want it anyway, replace each number with "only what the
  orchestrator needs to verify and integrate". No diff is written for it, so that taking all the
  changes below cannot include it by accident.

## Notes (low confidence, no change)

- The three designer agents list a tool called `Artifact`; this app offers the main chat
  `mcp__claude-artifacts__*` tools instead. I cannot tell what a spawned designer gets. The first real
  design canvas will show it (already on the open list).
- `find-skills` installs with `-g -y` (all projects, no prompts) once you say yes. Worth knowing; not a
  prompt-age problem.
- Vendor skills with capital-letter pressure or step-by-step wording (report only): `skill-creator` (4
  lines), `pptx` (2), `pdf`, `a11y-debugging`, `troubleshooting` (1 each).

## Proposed diff

### Finding 1 (same line in all seven executor files)

```diff
-- Run suites and builds through the brief's runner or `quiet.py -- <cmd>` (same folder): full output to a log, the summary
+- Run suites and builds through the brief's runner or `python $HOME/.claude/skills/asdev-web-audit/scripts/quiet.py -- <cmd>`: full output to a log, the summary
```

### Finding 2

```diff
 skills/asdev-orchestrator/SKILL.md:23
-Each definition fixes model and effort; the Agent tool sets neither, and a built-in type inherits the
+Each definition fixes model and effort; set neither in the Agent call. A built-in type inherits the

 skills/asdev-orchestrator/SKILL.md:36
-no definition carries the web tools on purpose (`test_setup.py`).
+only the `fable-*` definitions carry the web tools, on purpose (`test_setup.py`).
```

The `general-purpose` row keeps "Set `model` in the call", which is the one exception and says so.

### Finding 3

```diff
 skills/asdev-web-audit/SKILL.md:9
-run `python scripts/audit_all.py --path <project-dir>` from anywhere.
+run `python $HOME/.claude/skills/asdev-web-audit/scripts/audit_all.py --path <project-dir>` from anywhere.
```

### Finding 4

```diff
 ~/.claude/skills/grilling/SKILL.md:26
-dispatch a sub-agent to find it; don't ask the user for anything you could look up yourself.
+look it up yourself; hand it to a sub-agent only when the search is wide enough to repay one. Don't ask the user for anything you could look up.
```

The sentence after it ("Don't block on it: a running…") assumes an agent is running; read it when
applying and trim what no longer fits.

### Finding 6

```diff
 skills/asdev-conventions/SKILL.md:33-37
-  place "match the surrounding code" actively misleads: the codebase runs ~18% comment lines, and
-  its longest file headers earn every line, because each records something that went wrong once —
+  place "match the surrounding code" actively misleads: the longest file headers earn every line,
+  because each records something that went wrong once —

 skills/asdev-conventions/SKILL.md:88
-When it outgrows that, split it as nebulingo was: a short core
+When it outgrows that, split it: a short core
```

## Before applying

Run `install/test_setup.py` afterwards (it holds size budgets for skills and agents). Chats already
running keep the old text, so they need a short FYI.
