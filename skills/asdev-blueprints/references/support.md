# Support
*Covers `support.public`, `support.user`, `support.admin`, `support.attachments` (Tier 2) and `support.email`
(Tier 3: only once a `support@` address gets real mail).*

## 2. The contract

**`support.public`.** Captcha and the limits per IP and per email address run before anything is stored. The request
then waits in a staging table until the visitor confirms it through a one-time emailed link; only that turns it into
a ticket. Afterwards a signed token lets the guest return to that one thread.

**`support.user`.** Every status or assignment change is a row in the same thread as the messages, so the thread is
the history. Quotas (open tickets, tickets per day, messages per hour, a cooldown) differ per tier, and the UI can
read them before the user hits one.

**`support.admin`.** The queue puts open tickets that need a reply first. Staff are exempt from the quotas. Only staff
can delete a ticket.

**`support.attachments`.** See section 7. Only raster images, PDF and plain text may open inline; every other type
downloads, with `nosniff`, because its content cannot be checked.

## 3. Invariants

*Gaps in the numbers are items cut on 2026-12-23.*

1. **A guest's token never stays in a URL.** It is delivered once, moved to session storage and sent only in POST
   bodies: a lasting query parameter ends up in history, `Referer` headers and screenshots.
2. **Unverified requests live in their own table,** not behind a status flag. The admin queue never reads that table,
   so there is no flag to forget.
7. **Account deletion keeps the ticket text, pseudonymised, and deletes the attachments.** The text may be needed in a
   billing dispute or an abuse claim; the attachments are the most personal part and are not.
8. **Attachment files go through the durable purge queue, after the commit** (privacy-legal.md, the deletion order).
9. **Guests get limits of their own, tighter than a free account's:** an anonymous submitter costs nothing to create.
11. **A closed ticket is read-only for the customer.** Staff can still reply, and only a staff reply reopens it.
12. **The panel and the public form read each setting through one shared function.** The panel once saved the captcha
    setting under one key name while the form read another, so captcha never engaged though it looked configured.

## 5. Decision points

2. **Attachment directory:** set in `.env`, outside the document root. Blank means attachments are off; never guess a
   path.
5. **Canned replies and ratings:** not until ticket volume makes staff time the bottleneck.

## 6. The support mailbox (`support.email`)

**A view of the mailbox, not ticket conversion** (owner decision).
- The panel reads IMAP live and stores nothing. Stored mail would need erasure, export, a retention row and a policy
  entry.
- It can read, reply, mark as read, archive and delete. **Delete moves the message to Trash** (owner, 2026-12-23), so
  any mail client can undo it. Without `MOVE` on the server, refuse: `COPY` plus `EXPUNGE` destroys the original.
- Erasing for good is only ever a separate "Empty Trash", if the project has one. It takes the `UIDVALIDITY` and highest
  UID the list showed and uses `UID EXPUNGE`; a plain `EXPUNGE` also removes what another mail client had marked.
- If two queues prove annoying, the fallback is inbound mail as tickets. That is the owner's choice.

**Measure the host first:** can the app server reach the IMAP and SMTP ports, is `ext-imap` loaded (then it may be the
better start), and does `disable_functions` allow TLS sockets? Otherwise it is a small IMAP and SMTP client over TLS
sockets, without packages.

**IMAP traps, all met on real servers:**
- **Find folders, never name them.** Hosting panels often prefix names (`INBOX.Archive`), so a hardcoded `Archive`
  failed every time. Use `LIST` and the RFC 6154 flags (`\Archive`, `\Sent`, `\Drafts`, `\Junk`, `\Trash`), matched
  case-insensitively. Fall back to the last path segment, and skip `\Noselect`.
- **Validate every fragment before the first byte is written.** Folder names and search terms go out as literals
  (`{n}\r\n…`). One refused halfway leaves an open command on the wire, and the next command is read as its
  continuation. If a guard trips after the tag is out, mark the session unusable.
- **Parse folder names in all three astring forms** (atom, quoted, literal) and the delimiter as an nstring. A regex
  such as `(.+)$` silently loses folders sent as literals, and a raw delimiter breaks path splitting on servers that
  use a backslash.

**Replying:**
- It needs its own SMTP client: `AUTH` as the mailbox, with `In-Reply-To` and `References`, or the reply does not
  thread. It bypasses `mail.transport`, so **this client adds the email footer itself**
  ([notifications.md](notifications.md)).
- Answer `Reply-To` before `From`. Contact forms send from a no-reply address, so an answer to `From` is lost.
- SMTP leaves no copy in Sent; that takes an IMAP `APPEND`. Without one, say in the panel that no copy is kept.
- Set `\Answered` after sending, or two admins answer the same message.

**Reading:**
- Show the `text/plain` part. For an HTML-only message, convert to text and escape it; never try to sanitise the HTML.
  This is a stranger's markup in an administrator's session. Load nothing remote.
- The activity log records that a message was opened (mailbox, message id, admin, time), never its content.

**Credentials** are set in the panel and stored encrypted in the database, with the `SUPPORT_*` values in `.env` as
field-by-field fallback (SKILL.md invariant 18). No response returns them or the mail server's raw error.

**Tests** run against a scripted fake socket. The live mailbox is never in the test battery: it is a real credential
and an outside dependency. Check it by hand on staging.

## 7. Manifest rows

| id | tier | done means |
|---|---|---|
| `support.public` | 2 | an unauthenticated visitor can submit a request, gated by captcha and rate limits, verified before staff sees it, with a signed way to return to that one thread |
| `support.user` | 2 | a logged-in account can create/reply/close tickets under explicit per-tier quotas, with the thread itself as the state-change history |
| `support.admin` | 2 | staff can queue, assign, reply, and transition status/priority, reading the same settings the public/user surfaces read |
| `support.attachments` | 2 | uploads validated by extension allowlist + content sniff, stored outside the web root under opaque names, served only through an auth-scoped endpoint, unlinked at every relevant delete |
| `support.email` | 3 | an admin can read, reply to (with correct threading, from the real address), mark-read, archive, and delete to Trash in a support mailbox from the same panel, storing nothing |
