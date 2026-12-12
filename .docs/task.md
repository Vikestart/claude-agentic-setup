# Tasks

## Active: owner list, document rules and dashboard (approved 2026-12-12: "Yes to all. Agreed on all.")

- [x] Owner list, guard and gate check (5fef817), then the `opus-high-reviewer` findings: whole-text match
  wins, no placeholder item in the skeleton, a full stop may give way to more words, ticks compared item by
  item, `--reworded` for the owner's own rewording, archive named `owner-task.md`.
- [x] Document rules and caps, built and checked (why: [setup-architecture](reference/setup-architecture.md));
  FYI for running chats given in the final report. `setup-audit.md` stays where it is while the owner's
  list links to it, so the audit names it as stray (advisory).
- [ ] Dashboard for owner lists: layouts drawn (canvas link on the owner's list), **waiting on the pick**
  (A inbox, recommended; B overview; C check runner; A would borrow B's table and C's progress strip). Then
  plan and build: stdlib Python server on 127.0.0.1, vanilla page, reads and writes each project's
  `owner-task.md` (tick `[x]`, comment and "drop it" as indented lines); refuses other sites' writes
  (Host and Origin check). No second copy. Designer's defaults unless the owner says otherwise: a commented
  item no longer counts as waiting on the owner; a ticked one waits to be archived; "Before going
  commercial" collapsed.

## Also open

- Tilspire's privacy summary (2026-12-11) is dealt with: three shared rules fixed; its gaps are in its
  1.22.1, its age check stays its own choice, and the old skill name in its manifest header is its to
  fix. Agent routing changed the same day ([why](reference/setup-architecture.md)).
- The TSWDB chat is fixing Disqus (classic, new and, per the owner, live themes). Nothing to do here.
- The owner's standing instruction: change nothing in any project folder.
