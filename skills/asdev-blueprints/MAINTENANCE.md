# Maintaining asdev-blueprints: the trigger probe

*Moved here from SKILL.md §8 on 2026-12-10 to keep SKILL.md inside its size budget. Tracked and
shared, like SKILL.md; read it before editing the frontmatter description.*

- **Editing the frontmatter description:** keep it under ~1,500 characters — the harness truncates
  the skills listing at roughly 1,535, and anything past the cut (measured 2026-08-23, when the
  exclusions fell off the end) is invisible to triggering. Re-measure after an edit that changes
  what the description **claims** — its scope, its trigger conditions, its exclusions or the
  capability list. A pure wording or tone change does not earn a 63-run probe. When it does, run
  `python scripts/trigger_probe.py local/evals/trigger-eval.json --skill asdev-blueprints --runs 3`
  (threads, sandboxed `claude -p`, only the Skill tool allowed — the runs can decide but not act).
  The probe is generic and takes any query file; the query set itself lives in the `local/` overlay,
  so point it at your own file if you do not have that overlay installed.
  Baseline to beat: **21/21** (measured 2026-08-27, 3 runs/query, fable-5) — every should-trigger
  query at 100%, and every should-not query either using no skill or correctly deferring to
  `asdev-conventions` / `asdev-web-audit`, which the probe reports per row. ⚠️ A score only means something
  if the runs reached the model: an expired CLI session turned every run into a 7-second auth error
  and the probe published **10/21**, which reads exactly like a description regression and invites a
  "fix" to something that was never broken. `trigger_probe.py` now detects an errored run and
  **aborts with exit 2** rather than scoring it — if it aborts, sign in again and re-run. Three
  measurement traps, all
  paid for: skill-creator's `run_loop.py` is useless on Windows (it waits on pipes with `select()`
  and scores every run not-triggered), and a detector that asks "was *a* skill used and does this
  skill's name appear in the output" is wrong in both halves — the name is in every run's
  available-skills list, and another skill's invocation reads as this one's. Compare the actual
  `input.skill` of the `Skill` tool call, as `trigger_probe.py` now does.
