# Administration — platform contract

*Covers admin.panel, admin.rbac, admin.users, admin.settings, admin.kill-switches, admin.audit-log and
admin.dashboard (all Tier 1). Sign-in, MFA and what users do to their own account are in `identity.md`; the erasure
contract is in `privacy-legal.md`; admin notifications are in `notifications.md`.*

## 2. The contract

All of it exists before the first real user.

- **Operator configuration is edited in the panel, secrets included** (owner, 2026-08-23), as invariant 13
  describes.
- **The switches come early:** they are read near the start of every request (invariant 9), which is hard to add
  later.
- **Admin notifications** go to whoever is an active admin at delivery, not to a list saved when the feature was
  built.

## 3. Invariants

*Gaps in the numbers are items cut on 2026-12-23.*

1. **One `requireAdmin()`, first in every admin operation, and `can('<permission>')` for the rest; never a role
   number.** Four copies of the check in one codebase had already drifted apart. A moderator role granted nothing,
   because every gate compared `role_id` with 1. The optional "admins need a second factor" rule sits inside that
   one function. It closes only the admin area, and it is **off** by default so the owner can enrol first.
4. **Nobody acts on a user whose rank is equal to or above their own:** `target_rank < my_rank`, checked in every
   action on another account, under the row lock (owner, 2026-12-23).
   - New admins are made in the panel. An actor gives a role at most at their own rank.
   - The first admin comes from a command on the server. So does removing an equal, and resetting the password or
     second factor of an admin who is locked out.
   - A machine caller may not provision admins outside local and staging.
5. **Nobody changes their own role, or locks, suspends or deletes themselves, through the admin panel.** With
   invariant 4 this keeps the last admin alive: the panel can never remove one. The server command refuses to
   remove the last one, and so does self-deletion on the account page. Count only admins without a pending deletion,
   and check again under the lock when the deletion is carried out: two who both asked would otherwise both go.
7. **Locking, suspending and removing a role end access at once** (`identity.md` §2 and invariant 3). Unlocking
   bumps nothing: giving access back must not sign anyone out.
8. **Admin deletion uses the one shared erasure function, and a failure says the account still exists.** A
   hand-written table list once missed five tables and still reported success after the anonymising had failed. On
   any error, roll back and answer "the account was NOT deleted and nothing was removed".
9. **A kill switch is read after the transport guards (method, origin, CSRF, body size) and before every domain
   refusal,** the machine API included. With a public catalogue switched off, a category check ahead of the switch
   turned every item address into a 404. Nobody saw it locally, where the switch was on, while staging ships with
   switches off. So test both positions, and let a test assert the *order*.
   - Maintenance is answered before sign-in is required, but admins can still get in. While it is on, the login,
     MFA, logout and session-probe routes keep working, a signed-in admin passes, and everyone else gets the 503, a
     non-admin after their password check (`identity.md` invariant 5). Without this exemption the owner cannot
     switch it off.
   - Unsubscribe links are never behind a switch (`notifications.md`).
10. **Settings are a whitelist in code, with type, bounds and default; an unknown key is an error.** A form saved
    `recaptcha_site_key` while the page read `recaptcha_site`, so captcha never engaged and nothing said so.
11. **Every key declares its own fail direction.** `signups_enabled` defaults on, because a database hiccup must
    not lock people out; `upgrades_enabled` defaults off, because a hiccup must not start selling. Anything that
    must hold while the database is down belongs in code, not in a setting.
12. **A setting that can break every client is checked when it is saved.** A minimum version above the deployed one
    puts every browser behind an update dialog that updating cannot clear.
13. **Operator secrets are stored encrypted in the database, never in plain text** (owner, 2026-08-23). Changing
    `.env` needs file access on the server, once per environment; a field in the panel can be tested on the spot.
    - AES-256-GCM, under a key derived by HMAC from the `.env` master key (`MASTER_KEY`) with a label per purpose;
      never the master key itself, and never the MFA key.
    - The `.env` value is the fallback, field by field.
    - Masked on read, with a Test-connection button beside the field.
    - The setting's name ends in `_password` *and* stands on the exact deny list of the machine API's read policy.
      That policy's pattern catches `password`, not `_pass`.
14. **Check a long value against the column's real width, read from `information_schema`.** Outside strict mode
    MySQL cuts it silently, and half a prompt template then goes into every generation.
15. **Audit references use `ON DELETE SET NULL`, never cascade,** or a deletion event deletes itself. When a
    *thing* is deleted (a recording, a page), the row carries its name in `meta`, not an id. For a deleted person it
    carries neither name nor email.
16. **The audit log holds counts and labels only:** no payload, secret, token, email or before/after copy. More
    people read it than the thing it audits, and it outlives deletion. Emails are joined in at read time, so an
    erased person shows as "a removed account".
18. **Reading the audit log needs a higher permission than the actions in it,** because it shows what happened in
    places the reader cannot open.
20. **Choose the audit log's two retentions when the table is built:** security and proof-of-use rows longer,
    behaviour rows shorter.
21. **Dashboard figures leave out staff and test accounts,** with what they own and the traffic it gets, and the
    page says how many admins were left out. Test accounts carry a planned deletion date, and up to 53 once
    counted as real people who had asked to be deleted.
22. **Admins see metadata, not customers' content.** Support that truly needs content is a separate, audited
    permission.
23. **Logging in as another user is refused by default.**
24. **No schema changes in a request handler.** Migrations own the schema; a handler that misses a column refuses
    with a clear message.
25. **The most dangerous actions re-authenticate, and one check covers the next 15 minutes.** A prompt on every
    click gets answered by reflex.
    - The window runs from the check and is never extended by use.
    - It is server-side session state; the client can only be told about it.
    - It spares the typing only. Rank, role, CSRF, row lock and audit row still apply each time.
    - A named constant lists the actions that always ask (minting a credential, changing a role, deleting an
      account, rotating a key), and a test asserts it.
26. **An irreversible action names its target and scope, needs the typed word `DELETE`, and answers with a
    receipt** of what was erased.
27. **The role editor obeys the same cap.** No role gets a rank above the editor's own, and nobody grants a
    permission they do not hold. Changing an existing role acts on everyone who has it, so that role must rank
    below the editor's. Where this was missing, anyone with `manage_roles` could give themselves the top rank and
    every permission. The Administrator role is built in: top rank, always every permission in the catalogue (computed,
    not stored, so a new permission works on the day it ships), and it can be neither edited nor deleted.

## 5. Decision points

| Decision | Default |
|---|---|
| Role model | ranked roles with named permissions from day one, even with two roles: a constant of permissions, a role-permission table, a rank and `can()` |
| Self-service | a reversible, low-risk grant to yourself is allowed; everything in invariant 5 is not |
| Maintenance mode | the whole site, admins exempt, 503 with `Retry-After`. No blanket `Disallow` in `robots.txt`: a cached one can outlast the maintenance |
| Audit retention | tiered, pruned a little on some writes |
| Dashboard | live while the tables are small, then the snapshot in §6 |
| Admin login | the same login as everyone. A separate one is a second place to get limits, MFA and revocation right, and the reset flow of one such login forgot revocation |

## 6. Gaps and design briefs

- **`admin.dashboard`, caching:** before a figure needs a full table scan, compute one snapshot, store it for a few
  minutes, show when it was computed and offer "refresh now". With no fresh snapshot, compute on the spot.
- **`admin.kill-switches`, inventory:** one constant in code lists every switch with label, what it refuses,
  permission, default and fail direction, and the admin page is drawn from it. No switch is then forgotten.

## 7. Manifest rows

| Capability id | Tier | Done means |
|---|---|---|
| `admin.panel` | 1 | A dedicated admin surface exists whose entry gate checks authority server-side before any work; sections are resolved through a whitelist with a per-section permission; an unauthorised caller gets 403 from every operation and never a partially-rendered section. |
| `admin.rbac` | 1 | Permissions are named keys in a code-level catalogue and every gate reads a permission, never a role integer; roles carry a rank; no actor may act on a target at or above their own rank or on themselves, give a role above their own rank or grant a permission they do not hold, in the role editor too; the last administrator cannot be demoted or deleted. |
| `admin.users` | 1 | List/search, view details, suspend or lock with the revocation in the same transaction, change role, provision, reset a password, grant or revoke a manual entitlement with an expiry, and delete through the shared erasure path with an honest failure message. Every one writes an audit row. |
| `admin.settings` | 1 | A whitelisted key/value store with coded defaults, declared types, validated bounds and a per-key fail direction; unknown keys rejected; operator secrets admin-editable but stored encrypted under a key derived from the `.env` master key (never plaintext), masked on read, `_password`-named and denylisted in the read policy, with `.env` as the fallback; any value that could break every client validated at write time. |
| `admin.kill-switches` | 1 | Maintenance mode and every feature switch are read **before** any domain refusal in the path they govern (transport guards first), have a declared fail direction each, are flippable only with the settings permission, and each has a stated effect on logins, writes and the machine API; admins can still sign in during maintenance. Both positions of every switch have been exercised, not just the developer's. |
| `admin.audit-log` | 1 | An append-only table with a closed action set, actor and subject references that do not cascade on delete, a bounded `meta` of counts and labels and nothing sensitive, non-fatal-but-loud writes, a read gated at least as high as the actions it records, and a decided retention. |
| `admin.dashboard` | 1 | Aggregate figures computed server-side, excluding staff and fixture accounts, exposing metadata only. Cached with a visible computed-at stamp once any figure would otherwise scan a growing table. |
