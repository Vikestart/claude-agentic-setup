# Tasks

## Active: owner list, document rules and dashboard (approved 2026-12-12: "Yes to all. Agreed on all.")

- [x] Owner list, guard and gate check (5fef817), then the `opus-high-reviewer` findings: whole-text match
  wins, no placeholder item in the skeleton, a full stop may give way to more words, ticks compared item by
  item, `--reworded` for the owner's own rewording, archive named `owner-task.md`.
- [ ] `handover.md`: rewritten, never appended to (git has the old one); 10 kB cap; take it out of the
  after-compaction re-read (`mods/asdev/hooks/compaction.ts` `DOCS`; keep it counting as a working doc).
- [ ] Retire `walkthrough.md` (planner and handover skills, blueprints skeleton and self_test, doc_hygiene);
  `git mv` this repo's copy to the archive.
- [ ] Make `backlog.md` official (small fixes; 20 kB cap) in the planner table and doc_hygiene.
- [ ] Audit flags stray `.md` files directly in `.docs/` (advisory).
- [ ] **Caps that cannot be passed** ("make sure handover.md and the other .md files can't ever grow to such a
  size"). Mod refuses an Edit or Write that leaves a doc over its cap **and** bigger than before, so
  trimming always passes. kB: plan 30, task 15, roadmap 25, changelog 25, handover 10, backlog 20,
  AGENTS/CLAUDE 20, memory index 6, a reference file 60, any other `.docs` .md 30. Exempt:
  `reference/archive/` and `owner-task.md` (refusing there would lose a task; advise at 20 kB). Gate
  blocks a tracked doc over its cap that grew since HEAD (shell and patch.py edits go around the mod),
  else advisory as now. `doc_hygiene.py` is the source; a test holds the mod's copy equal. Falsify.
- [ ] Dashboard for owner lists: `opus-high-designer` is drawing layouts; the owner picks, then plan and build.
  Local page from a stdlib Python server on 127.0.0.1, reads and writes each project's `owner-task.md`
  (tick `[x]`, comment and "drop it" as indented lines); refuses other sites' writes. No second copy.
- [ ] Final report: FYI for running chats (guard, caps, list). Ask about the partner's pronoun (setup list).

## Also open

- Tilspire's privacy summary (2026-12-11) is dealt with: three shared rules fixed; its gaps are in its
  1.22.1, its age check stays its own choice, and the old skill name in its manifest header is its to
  fix. Agent routing changed the same day ([why](reference/setup-architecture.md)).
- The TSWDB chat is fixing Disqus (classic, new and, per the owner, live themes). Nothing to do here.
- The owner's standing instruction: change nothing in any project folder.
