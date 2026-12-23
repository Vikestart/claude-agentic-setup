---
name: running-sessions-fyi
description: "After changing the rules, a skill or an agent, give the owner a short paste-able FYI for chats already running: they keep the old rules and agent list."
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
**How to apply:** whenever a rule, skill or agent change lands, end with a fenced, paste-ready FYI that
states the new rules plainly (information, not a task list), including what a session that cannot see
new definitions should do instead. Replace it rather than stacking a second one when the setup changes
again in the same session. See [setup-architecture](../reference/setup-architecture.md), [[global-claude-setup]].
