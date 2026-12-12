# Tasks

## Active: owner list, document rules and dashboard (approved 2026-12-12: "Yes to all. Agreed on all.")

- [x] Owner list, guard and gate check (5fef817), then the `opus-high-reviewer` findings: whole-text match
  wins, no placeholder item in the skeleton, a full stop may give way to more words, ticks compared item by
  item, `--reworded` for the owner's own rewording, archive named `owner-task.md`.
- [x] Document rules and caps, built and checked (why: [setup-architecture](reference/setup-architecture.md));
  FYI for running chats given in the final report. `setup-audit.md` stays where it is while the owner's
  list links to it, so the audit names it as stray (advisory).
- [ ] Dashboard for owner lists (canvas link on the owner's list). Layout **A, Inbox** ("probably best"), with
  B's table as "All projects" and C's progress strip. Owner 2026-12-12: "a slightly more visual appealing
  design ... more modern and stylized, but also quiet and balanced." `opus-high-designer` is restyling A;
  **the owner picks the look**. Then plan and build: stdlib Python server on 127.0.0.1, vanilla page, reads and writes each project's
  `owner-task.md` (tick `[x]`, comment and "drop it" as indented lines); refuses other sites' writes
  (Host and Origin check). No second copy. Designer's defaults unless the owner says otherwise: a commented
  item no longer counts as waiting on the owner; a ticked one waits to be archived; "Before going
  commercial" collapsed.
  Told the owner 2026-12-12, so the plan keeps it: this PC only; a tick, comment or drop can be undone until a
  chat has acted on it; a save never overwrites a change a chat made meanwhile; tested on throwaway copies, not
  real project files. Open (on the owner's list): how it starts.
  No-overwrite design (owner asked 2026-12-12, "most curious"): a click sends one action, never the file; the
  server re-reads and changes only that item, refuses if it is gone or reworded; atomic replace; one lock shared
  with `owner_tasks.py` (which then writes atomically too); a click log, checked on each load, that reports a
  lost tick or comment and offers to restore it (recommended; covers shell or script rewrites, git restore and
  the last-millisecond write, which neither the guard nor the gate sees). Tests change the file between page
  load and click; each protection falsified.
  **Click log approved** (owner 2026-12-12: "Sounds good. Let's do it"). Order: the owner picks the look, then
  `implementation_plan.md` with an `opus-high-reviewer` plan review (it writes into project files), the owner
  approves, build. Start method still open: the plan assumes the shortcut.
  Looks drawn 2026-12-12 (canvas "Round 2"): 1 Sheet (recommended), 2 Panels, 3 Ledger; **waiting on the
  owner's pick**. For the build: the j/k/x/c/d keys and the Copy button work (the canvas only shows them); the
  list panes narrow between 861 and 1120 px; system fonts only. Designer's generator is in the scratchpad
  `gen/`, so the canvas file is the durable copy.
  **Picked 2026-12-12: 1 Sheet**, with more air and a slim custom scrollbar. `opus-high-designer` is drawing that
  and writing `reference/owner-dashboard-design.md` + `owner-dashboard-sheet.css`. The plan is written
  ([implementation_plan.md](implementation_plan.md)) and carries the plan review's 12 findings (2026-12-12).
  Design files written and checked against the plan (the plan wins where they differ).
  **Approved 2026-12-12. Building:**
  - [x] Engine and server (plan steps 1–4): committed locally, **not pushed** (push after the review). Re-run
    2026-12-12: owner tests 30/30, dashboard 73/73, mod 136/0; builder's `verify.py` 0 of 43 failed. API
    contract: the docstring of `dashboard/server.py`. `owner_tasks.py` and the guard are live in every chat.
    Commit 8a4b477 (origin is at c11d98e); it also lets `install/precommit.py` accept `dashboard/`'s code and
    page files. At close: tell the owner that, give the FYI block for running chats (`--inbox`, the guard), and
    add their screen check of the real page.
  - [x] Page and launcher (step 5), committed locally 2026-12-12. The house-style gate failed on the builder's
    page (media queries, file links, inline SVG); fixed here, then gate 0 blocking and dashboard tests 73/73.
  - [ ] `opus-high-reviewer` on `c11d98e..HEAD`, running since 2026-12-12; then fixes, step 6, commit, push.

## Under discussion (not part of the phase; no setup change until agreed)

- Brain note rules, from the Nebulingo chat's FYI (pasted by the owner 2026-12-12): a brain note grew to a
  626 kB log. Its suggestions: a ~4 kB note limit in `brain.py check`; sub-hubs at ~15 entries; no logs in
  the brain; lessons become notes at once; decide how to tidy existing brains. Sizes measured the same day:
  over 4 kB: nebulingo 5 of 75 notes, tilspire 1 of 79, framvis, tilspire-d7x and the setup none.

## Also open

- Tilspire's privacy summary (2026-12-11) is dealt with: three shared rules fixed; its gaps are in its
  1.22.1, its age check stays its own choice, and the old skill name in its manifest header is its to
  fix. Agent routing changed the same day ([why](reference/setup-architecture.md)).
- The TSWDB chat is fixing Disqus (classic, new and, per the owner, live themes). Nothing to do here.
- The owner's standing instruction: change nothing in any project folder.
