# Owner tasks — the setup repo

Everything here that waits on you. An item leaves only when you confirm it done or say to drop it: tick it
yourself, or just say so. Some were gathered on 2026-12-12 from older notes and may already be done.

## Jobs only you can do

- [ ] Paste the [privacy audit instruction](reference/privacy-legal-project-pass.md) into each project chat that
  has not had it.
- [ ] Run Windows Memory Diagnostic (`mdsched`): the PC froze twice in sleep in early December.
- [ ] The PC blue-screens (8 times since 2026-11-08, twice on 2026-12-13, five different stop codes: memory or a
  driver). Copy `C:\Windows\Minidump` to `Documents\crashdumps` from an administrator PowerShell so the chat can
  read it, and run the memory test above on Extended overnight.
- [ ] Restart the Claude app once, so every open chat runs the smaller mod.
- [ ] Restart the dashboard so it runs the new code: close the minimised "Owner tasks" window, then open the
  shortcut again.
- [ ] Put `builder` back on Sonnet after this week (from 2026-12-28): change `model: opus` to `model: sonnet` in
  `agents/builder.md`, or tell the setup chat to do it. Open chats follow after an app restart.
  **New date (owner, 2026-12-23): 2027-01-04**, because the double usage lasts through 2027-01-03.
- [ ] Correct the `autoMode` part of `~/.claude/settings.json`: `Vikestart/nebulingo` is now `Nebulingo-App/nebulingo`, and
  `Framvis/framvis` and `Tilspire/tilspire` are missing. Keep the rule about pushes to `main`. It decides what auto mode
  trusts, so it is yours to change.
- [ ] Move to the new laptop with [the moving list](new-laptop.md). Start by telling the setup chat "I'm moving now".
- [ ] Restart the PC once the chats have finished their runs: Windows' memory file on disk had grown to 18 GB (2026-12-24) and
  shrinks only at a restart.

## Questions waiting for you

## Screens to check

- [ ] Dashboard: the "No list here" line under the projects names the ones without a list (8 folders on
  2026-12-13). Say if you want it narrower.
- [ ] Dashboard: the "Owner tasks" desktop shortcut opens the page in your browser; it looks like the design
  you picked; tick something and untick it; write a comment and take it back.
- [ ] Usage bar: the heat colours and arrows draw, the row wraps cleanly when narrow, and the cache ring counts
  down and turns red under 10 minutes.
- [ ] Usage bar: each hover card reads cleanly, the cache ring's grows leftwards, and the limits read
  "used / pace".
- [ ] Clawd: each trick paints over the band and roughly meets its meter; the vacuum animation does not restart
  every second during a compaction.

## Before going commercial

- [ ] A lawyer's read, a US DMCA agent, an EU DSA representative, and whether CSAM reporting applies.
- [ ] A lawyer's read of two billing defaults you agreed to: the signed-out cancel page applies at the period's end
  with an undo email, and a monthly plan sends its own yearly reminder to California buyers.
- [ ] A representative in the UK (UK GDPR Art. 27), for each project that offers its service to people there. Norway
  needs none for the EU.
