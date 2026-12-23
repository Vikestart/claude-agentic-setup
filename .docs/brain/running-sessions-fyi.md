---
name: running-sessions-fyi
description: "After changing the rules, a skill or an agent, send a short FYI to the owner's running project chats yourself: they keep the old rules and agent list."
metadata:
  node_type: memory
  type: feedback
  originSessionId: 4ce5bcc3-263d-4de5-beaf-5c4d42317fda
  modified: 2026-10-28T12:14:44.963Z
---

A running session loads `CLAUDE.md` and the agent list once, at start. It keeps following the old text,
cannot spawn a definition added later ("Agent type '…' not found"), and hands its subagents the OLD
CLAUDE.md. On 2026-09-25 the owner asked for a short summary to paste into their working chats, and
asked for it again each time the setup changed that session.

**Why:** the owner runs several chats in parallel and does not want to restart them all for a rule
change.
From 2026-10-28 to 2026-12-23 the mod told running chats about rule changes itself; that part was cut,
so the FYI covers rule changes again.
On 2026-12-23 the owner asked the setup chat to send the notes itself instead of handing them over to paste.
**How to apply:** whenever a rule, skill or agent change lands, find the running project chats (`list_sessions`) and
send each one message with `SendMessage` and its `local_...` id. State the new rules plainly, with that project's own
points last; say that the owner asked for it, that current work comes first, and that nothing changes in code because
of the note. Check in the transcripts what a chat has already received. Quiet chats of retired projects get none.
Tell the owner which chats got it. See [setup-architecture](../reference/setup-architecture.md),
[[global-claude-setup]].
