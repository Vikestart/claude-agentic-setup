# Notifications
*Covers `notify.user`, `notify.admin`, `notify.email` and `notify.email-preferences` (Tier 1).*

## 2. The contract

**`notify.user` and `notify.admin`.** One table serves both audiences.
- `kind` is a short validated identifier (`support_reply`, `billing_dead_letter`), never free text. The kinds only an
  administrator may receive are a list in the code, not implied by the caller.
- A count holds repeated events, and `read_at` is empty while unread.
- Email is a side effect of the same emit call (section 6), never a second system.

### `notify.email-preferences` — every email carries a way to manage it

**Every email the platform sends carries a footer link,** whatever triggered it. The one sender (`mail.transport`)
appends it, because a footer left to each caller goes missing from the next new email. Support-mailbox replies carry
it too, but have their own mail client, so that client adds it ([support.md](support.md) §6).

**Kinds live in one registry,** for example a constant. Each has a label, a line saying what it is, and whether a user
may switch it off. A test fails when a send call names no registered kind. An unknown kind is sent as "always sent",
and the test is what catches it.

**Always-sent kinds** are sign-up, address checks, password resets, security and sign-in notices, receipts, and every
notice the law or a contract requires: renewal reminders, price changes, cancellation, withdrawal, account deletion.
- Their footer says the email is about the account and so is always sent, and links to "Manage your emails".
- They carry **no** `List-Unsubscribe` header: an inbox Unsubscribe button on a password reset would promise something
  the service does not do.

**Switchable kinds** are ticket updates, notifications and digests.
- Their footer has "Unsubscribe from these emails" and "Manage your emails".
- They carry `List-Unsubscribe` (an HTTPS URI) and `List-Unsubscribe-Post: List-Unsubscribe=One-Click`.

**Marketing** is opt-in first: an unticked box, separate from accepting the terms, recorded in the consent store
(`privacy.consent`). It is also one-click to leave, and every message carries the sender's postal address.

**Mail with no account behind it** (a guest's request, the final deletion receipt) links to the plain preferences page,
which explains each kind.

**The signed link:** `/email?u=<id>&t=<token>[&k=<kind>]`.
- **The token is the only authority.** It is an HMAC under a subkey of `EMAIL_LINK_SECRET`, over the site's base URL
  and the user id, so a staging link never works on production. The page needs no sign-in.
- **It does not expire.** It must work for at least 60 days after sending. Rotating the secret or changing the base URL
  voids every link already sent, so plan either knowing that. The plain page and the signed-in settings still work.
- `k` only picks the first question. It is not signed, and it cannot reach an always-sent kind.
- **Through the link, marketing can be switched off, never on.** A forwarded or reassigned mailbox holds the link for
  good, so it is no proof of an opt-in: that needs sign-in.

**The endpoint:**
- **A GET only reads.** Mail scanners and link previews open every link.
- `set` (POST) switches one kind.
- The one-click `unsubscribe` takes the single field `List-Unsubscribe=One-Click`. It switches that one kind off and
  answers directly: no redirect, and no cookie or sign-in expected.
- **It accepts both body types of RFC 8058,** `multipart/form-data` and urlencoded. A version that took only the
  urlencoded one gave providers a 405, and their readers stayed subscribed while believing they had left.
- **Its CSRF carve-out is written down and as narrow as the request:** this endpoint, this action, POST, the two body
  types matched exactly, and a body cap of about 1 KiB. A request that carries a session still needs its CSRF token.
- A bad, missing, other-user or deleted-account token gets the same refusal, word for word, so the endpoint cannot
  probe for accounts.
- Only failed token checks are rate-limited. One-click POSTs arrive from a few shared mail-provider addresses, so
  metering them all would block real unsubscribes.
- **No feature kill switch covers it** (`admin.kill-switches`). Switching a feature off never switches off a person's
  way to stop mail.

**The page:**
- It opens on one question ("Unsubscribe from ticket updates?") with one button. After it comes "You're unsubscribed",
  with Undo (not for marketing) and "Manage all emails", which lists every kind; always-sent kinds are shown as such,
  with the reason.
- It shows no full email address: a forwarded email carries the link.
- It sets `<meta name="referrer" content="same-origin">` on this route only, which keeps the token in the URL from
  every other site. Never `no-referrer`: browsers then send `Origin: null` on the page's own POSTs, the origin check
  refuses them, and every button fails.

**Honoured at once.** The sender reads the preference when it sends, not when the email was queued.

**A suppression list,** wherever marketing is sent. An address that left marketing, bounced hard or complained is kept
as a keyed hash of the normalised address. The list outlives account deletion, has its own retention row and its own
entry in the records register (`privacy.records`).

**The inbox's Unsubscribe button needs DKIM to sign both headers.** That is a mail-server setting, an owner action. The
footer link works either way.

| Duty | Law | Level |
|---|---|---|
| Marketing: opt-out works at least 30 days after sending, honoured within 10 business days; the sender's postal address | CAN-SPAM, 15 U.S.C. 7704; FTC compliance guide | L |
| Canada: unsubscribe works at least 60 days, honoured within 10 business days | CASL s.11 | L |
| Australia: a functional unsubscribe; 30 days and 5 business days | Spam Act 2003 s.18 | U |
| Norway: prior consent for marketing email, with a narrow existing-customer exception | markedsføringsloven § 15 | S |
| One-click: `List-Unsubscribe` (HTTPS) and `List-Unsubscribe-Post`, both under DKIM; no cookies or sign-in; no redirect | RFC 8058 | L |
| Open pixels and tracked links need consent | ePrivacy Directive Art. 5(3); EDPB Guidelines 2/2023 | L (scope only) |
| Objection to direct marketing is absolute | GDPR Art. 21 | C |

*Checked 2026-12-10. Levels as in [compliance.md](compliance.md) §1.*

## 3. Invariants

*Gaps in the numbers are items cut on 2026-12-23.*

1. **Emit after the domain write has committed.** The emitter catches its own errors, so a failed notice never fails
   the action. Inside the transaction that is not enough: InnoDB rolls back the whole transaction on a deadlock, so a
   caught error can still lose the write.
3. **The check that a recipient is still an active admin sits inside the write itself,** so a demotion at the same
   moment wins.
5. **A retried broadcast goes only to the recipients that failed,** or the others get it twice.

## 5. Decision points

2. **Coalescing:** on while unread, per (recipient, kind, link), ticket replies included. Off for one-off events such
   as a referral reward, where one line would hide several.
3. **Retention:** read rows 90 days, unread rows 180.
4. **Email about tickets and notifications:** on, with an unsubscribe link in each (owner, 2026-12-23). Engagement
   reminders stay opt-in (`privacy.minors`).
5. **Marketing email:** none until the owner chooses it. If a project sends any: opt-in first, the suppression list,
   the postal address, and a minimum age of 16 (`privacy.age-gate`).
6. **Link lifetime:** no expiry; the token is bound to the secret and the base URL. A project that wants an expiry
   keeps it above 60 days.

## 6. Gaps and design briefs — `notify.email`

No worked example yet. The email is sent from the same emit call when all three hold:
- the `kind` is on a small allowlist of kinds worth an email;
- the recipient has not switched it off in the `notify.email-preferences` registry, the only preferences surface;
- `mail.transport` reports that mail is configured.

An event that coalesces into an unread row sends no second email. A failed email never fails the notification.

## 7. Manifest rows

| id | tier | done means |
|---|---|---|
| `notify.user` | 1 | a signed-in user can see and clear unread notifications about events staff or the system triggered on their behalf, with emission that never rolls back the domain write it reports |
| `notify.admin` | 1 | the same persistence seam, addressed to a re-checked current-admin audience, covering at minimum a failure/attention condition a background process can reach on its own |
| `notify.email` | 1 | ticket updates and a small allowlist of notification kinds also go out by email, on by default with an unsubscribe link in each; best-effort, through `mail.transport`; a coalesced repeat sends none (see §6) |
| `notify.email-preferences` | 1 | every email carries a footer link from the one sender; kinds in one tested registry; always-sent kinds say so and carry no `List-Unsubscribe`; switchable and marketing kinds carry RFC 8058 one-click; a signed, non-expiring, signed-out link whose GET changes nothing; a narrow written CSRF carve-out; uniform refusals; no kill switch over it; marketing opt-in first with a postal address and a suppression list |
