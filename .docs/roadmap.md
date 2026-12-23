# Roadmap — `~/.claude` global setup

Outcomes and order only; active work goes in `implementation_plan.md`. Shortened 2026-12-23: older items and
their measurements are at the tag `before-simplify`.

## Next

1. **Two-week check of the cut (about 2027-01-06).** Count the transcripts since 2026-12-23 the same way as
   before it: refused commands, agents started, tokens per chat, work lost in a compaction, and any mistake an
   old rule would have caught. Before: ~2,290 agents, ~3,160 commands with `falsify.py`, ~1,110 with the gate
   and ~2,730 refused heredocs in a month. A rule comes back only for a mistake that really happened.
   Measure the projects' working documents and brain notes too: the script that capped them went in the cut, and
   the rules now only name 25 kB and 5 kB. On 2026-12-23 the largest in active use was 28 kB (Tilspire's plan). If
   they grow again, the automatic limit comes back.

2. **Trim the blueprints** (owner agreed to a proposal of its own, 2026-12-23). The skill is 20 kB with 311 kB of
   reference pages. Keep the owner's decisions, the legal duties and the incidents behind an invariant; cut what
   Opus and Sonnet know. Show the owner what would go before changing anything.

## Waiting on others

- **The projects' own chats:** tidy oversized working documents (Tilspire's handover was 315 kB, Nebulingo has
  loose plans); replace the old agent and script names ([notes](reference/chat-notes-2026-12-23.md)); finish the second brain's
  judgement pass; commit `AGENTS.md` in xampp-pulse.
- **Privacy and legal rules** (shipped 2026-12-11): the owner pastes
  [the audit instruction](reference/privacy-legal-project-pass.md) into each project, and each puts its gaps on
  its own roadmap. Then decide whether `third_party_audit.py` may block. For the lawyer's read, before going
  commercial: the signed-out cancel page applies at the period's end with an undo email, and a monthly plan
  sends its own yearly reminder to California buyers.
- **A chat that starts its own successor** waits on the app's `start_session` tool. Workarounds were tried on
  2026-09-30 and rejected; compaction covers the need meanwhile.

## Later

- **Smaller start-up.** After a compaction about 72k of the ~83k tokens left were fixed start-up text (measured
  2026-10-16: app tools 37k, connector and plugin tools 18.5k, skill list 8k). Switching off plugins and
  connectors the owner does not use is the largest saving left.
- **Transcripts on disk:** 29.6 GB, one chat at 12 GB (2026-12-23). The app writes the same entries many times
  over. It costs disk space, not tokens.
- **The owner's dashboard inside Xampp Pulse**: on hold (owner, 2026-12-12). Recommended then: a tile with each
  project's open count and a button that opens the dashboard; no embed and no rebuild, for security.
- **A code graph beside the brain** (Graphify, owner 2026-11-17): a new package, so the owner's call.
- **The setup in cloud sessions**: parked (owner, 2026-11-02). A cloud session has none of `~/.claude`; it would
  need a setup script that clones this repo.
- **`crlf.py --fix` honours `.gitattributes` `eol` pins.**
- **Usage bar, known gaps:** two chats replying at once can overwrite each other's cache timer in the store, and a
  session in usage overage has a 5-minute cache that the ring counts as an hour.
