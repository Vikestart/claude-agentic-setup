# Identity and accounts — platform contract

*Covers auth.core, auth.verify-email, auth.password-reset, auth.password-policy, auth.remember-me, auth.mfa,
auth.captcha, auth.rate-limits, account.profile, account.management and account.settings (Tier 1), and auth.sso
(Tier 3). Export and deletion are in `privacy-legal.md`; admin authority is in `admin.md`.*

## 2. The contract

All of Tier 1 exists before the first real user. §7 says what each flow must do. Two things are easily left out:

- **Every password re-authentication prompt is metered** (export, deletion, change email, change password). They
  sit behind a session and feel protected, but an unmetered one gives a hijacked session unlimited password
  guesses.
- **The account row carries a revocation counter** (`session_epoch`), stamped into the session at login. Password
  change, password reset, email change, enabling or disabling MFA, lock and suspension bump it and delete the
  account's remember-me tokens, in the same transaction as the change.

## 3. Invariants

*Gaps in the numbers are items cut on 2026-12-23.*

2. **A database error fails open; a missing user row fails closed.** An outage must not sign everyone out, and a
   deleted user's session must not reach a controller. So the reader returns "unknown" and "gone" as different
   answers.
3. **The counter, the account status and the role are re-read from the database on every request.** Otherwise
   "locked" is only a label: login refused locked accounts while their open tabs kept working.
4. **Check the result of the revocation, and roll back if it failed.** A password reset whose token wipe had failed
   still answered "you are signed in", with the old devices still valid.
5. **No refusal about the account comes before the password check;** only rate limits and captcha do. Locked,
   suspended or address not allowed: all are answered after `password_verify`, in wording that does not say which
   applied, and before any session, token or MFA challenge exists. Every attempt is recorded. "This account is locked"
   ahead of the check tells anyone which accounts exist, without a limit.
6. **Whether an email address has an account is never disclosed; whether a username is taken is.** Registering a
   known address gives the same "check your email" answer and mails the owner, at most once per address per hour.
   Forgot password always gives the same 200, also when throttled or when a suspended account gets no link.
7. **Tokens are hashed in the database and never logged.** A mailer that logs whole messages outside production
   leaves live reset links in staging's error log. Log a link only on the local machine.
8. **One clock: an expiry is written and read by the database.** The production host ran PHP in UTC and MariaDB in
   local time, and the two-hour gap made every one-hour reset link expired at birth. The 24-hour token just ran two
   hours short, and nothing reported it. The other way round, reading a deletion date with `strtotime` could erase
   someone still inside their grace period.
   - It cannot be seen on a dev machine, where both clocks share one timezone. Do not fix it with `date.timezone`:
     that drifts again on the next server.
   - Mixing is the bug: a window that PHP both writes and reads is not broken, but new code uses the database. Search
     for the write and the read of every window together, lockouts and verification windows included.
9. **A single-use credential is claimed by one conditional write, judged on affected rows, under the account row
   lock.** Two requests with the same reset link both once set a password and both signed in. The shape to search
   for is backup codes in a JSON array that is decoded, spliced and written back: one leaked code then gives as
   many logins as someone can send in parallel.
10. **A login waiting for its second factor grants nothing.** It has its own session key, never `user_id`. The
    challenge carries the counter and role it was made under and rechecks both under the row lock, so a password
    reset, lock or role change within its five minutes ends it.
11. **A correct password must not clear the second-factor budget,** and the budget is stored in the database, not
    the session. Otherwise whoever has the password drops the cookies, signs in again and gets five new guesses,
    forever. Check it before a challenge is made.
12. **Two login limits: (ip, identifier), and a higher cap per ip.** The first alone lets one address try many
    accounts; per ip alone at a low number locks out a whole school; per identifier alone lets anyone lock a victim
    out.
    - The bucket's name goes in the `ip` column, never in `identifier`. That column holds what the visitor typed,
      so a name there can be forged, and a stranger could lock someone else's second factor.
13. **The limiter counts and records under one named lock per bucket, and refuses when the lock times out.** Count,
    then insert, let parallel requests all read a number below the limit, on every limited surface at once. Lock
    names carry the schema (`foundation.md` invariant 8).
14. **An email change is verified before it takes effect.** The address is also the recovery address, so writing it
    directly gives a hijacked session the account.
    - Ask for the password (and the second factor when enrolled; a backup code used here is spent), then park the
      new address behind a single-use token.
    - Warn the *old* address at request time, the only moment the warning helps, and again after the switch.
    - The switch revokes everything (§2).
15. **The TOTP seed is encrypted under `MFA_KEY`, and that key belongs to the database, not the environment.** A
    restored or cloned database needs the key it was written with, or every enrolled user is locked out of the
    copy. The restore checklist and `.env.example` say so. Keep it separate from every other key, so a leaked
    integration key is not a step towards everyone's second factor.
16. **Every MFA action asks for the password again, and turning MFA off also needs a current code.** A recovery code
    counts as one, or someone who lost the phone can sign in but never enrol a new one. Enabling and disabling both
    revoke every device.
17. **After a bump, the acting session gets its counter from a fresh read.** The auth row cached for the request
    was loaded before the bump; stamping it into the session signs out the very person who just changed their
    password.
18. **Remember-me is a split token: plain selector, `sha256(validator)`. If the validator rotates, accept the
    previous one for 30 seconds.** Pages send parallel requests, and without that window people are signed out at
    random. After it, a known selector with an old validator means theft: delete every token of that user *and*
    bump the counter, or the session already made from the stolen cookie survives.
19. **Remember-me skips the MFA challenge.** That is safe only because password and MFA changes revoke every token
    (§2).
20. **Captcha is off unless fully configured, and only a definite visitor fault blocks** (token missing, invalid or
    already used). An unreachable provider, a bad secret or an unknown error lets the visitor through and is
    logged; the rate limits are the real protection.
21. **Credential attempts are metered before the check; authored content after validation.** The attempt itself is
    what a login limit counts, but a typo in a form must not use up someone's daily quota.
22. **One password policy function at every place a password is written:** registration, reset, profile, admin
    reset, provisioning. It refuses more than 72 *bytes*, because bcrypt ignores the rest and different passwords
    would match.
23. **Booleans from a client are read strictly:** real booleans, `1`/`0` and the four strings; anything else is a
    400. `!empty("false")` is true, and it once opened signups, started sales and locked every admin without MFA
    out of the admin area.

## 5. Decision points

| Decision | Default |
|---|---|
| Registration | open, behind an admin switch that fails **open** on a database error |
| Unverified user | can sign in, restricted on the server; someone who cannot get in cannot ask for a new link |
| Login identifier | email only. Accepting a username too needs a check across both columns wherever either is written, or one user's name can equal another's email |
| Password policy | at least 12 characters, at most 72 bytes, no composition rules |
| Breach check | none. If added: a k-anonymity range API, advisory, failing open |
| Remember-me | rotating with the grace window, 30 days absolute. Non-rotating with a rolling window is acceptable where the grace window cannot work |
| MFA | offered to everyone; an optional setting requires it for admins and closes only the admin area (`admin.md` invariant 1) |
| "Remember this device" for MFA | remember-me does that job; no second store of trusted devices |
| Captcha provider | Cloudflare Turnstile, loaded only on its form. reCAPTCHA v3 wants to run on every page and needs consent first (`privacy.third-party`) |
| Captcha surfaces | register, forgot password, support, and login after 3 failures; one switch each |
| Login limit | 10 failures per (ip, identifier) and 100 failures per ip, each per 15 minutes |

## 6. Gaps and design briefs

### auth.sso — design brief only

A search hit for "oauth" proves nothing: service-account credentials for a cloud API are the usual false hit. Mark
the capability anything but `todo` only once a real sign-in flow exists.

- **Data:** an `identities` table with `UNIQUE (provider, subject)`. The subject is the identifier, never the
  email.
- **Linking is where accounts are taken over.** Never link on a matching email alone. Two ways only: the user is
  signed in and links explicitly; or the provider asserts `email_verified`, the address matches *and* the user
  confirms on a page that names the existing account. Otherwise it is a new account.
- **Sign-in** ends in the same login function the password uses, so counter, tokens and login stamp are handled
  once.
- **An account without a password:** "change password" becomes "set a password" and still bumps the counter.
  "Forgot password" gives the usual neutral answer and mails "you sign in with <provider>". Whether local MFA
  applies on top of the provider's is decided up front, because it is a branch in the login path.
- **Redirect addresses are registered per environment.** Google accepts plain `localhost`, but probably not
  `https://<project>.localhost`; check before building.
- **Apple:** the name comes only at the first consent, so store it then; the email normally stays in the ID token
  (check this when building). Relay addresses can change. The client secret expires and must be renewed. The
  developer membership is paid, so this waits until the project goes commercial.
- **Provider tokens** are not stored unless a feature calls that provider's API.

### account.settings — timezone

An IANA timezone on the account, guessed by the browser at registration and editable. Every "today" shown to the
user is computed in it; storage stays on the database clock. It must exist before streaks, daily goals or daily
reports (`engagement.md`): on the server's date, people lose streaks at the wrong hour, and old rows cannot be
repaired later.

### account.management — signed-in devices

The remember-me table already holds the rows. List them and let the user revoke one (delete the row) or all (delete
all *and* bump the counter). An admin gets the same "sign out everywhere" without having to lock the account.

## 7. Manifest rows

| Capability id | Tier | Done means |
|---|---|---|
| `auth.core` | 1 | Register, login, logout and a session probe exist; sessions rotate on every privilege change; a revocation counter is stamped at login and checked on every authenticated request; the account status gate fails closed on a missing row and open on a DB error. |
| `auth.verify-email` | 1 | Hashed, expiring, single-slot token issued at registration and resendable under a throttle; the gate on unverified accounts is enforced server-side; the token's expiry is written and read by one clock (invariant 8). |
| `auth.password-reset` | 1 | Neutral response regardless of account existence; hashed 1-hour single-use token claimed under a row lock inside a transaction; success writes the password, burns every outstanding token for that user, revokes all devices and bumps the counter — or rolls back entirely. |
| `auth.password-policy` | 1 | One server-side policy function called at every password write site, enforcing a length floor and the 72-byte bcrypt ceiling. Any client-side meter is cosmetic. |
| `auth.remember-me` | 1 | Split selector/validator token, validator stored hashed and compared with `hash_equals`, capped per user, expired rows collected, revoked on logout and on every password/email/MFA change; theft (or the chosen non-rotating equivalent) is handled explicitly. |
| `auth.mfa` | 1 | TOTP enrolment that activates only on a confirmed live code; seed encrypted under an environment-held key; replay guarded by the last accepted step; hashed single-use recovery codes spent by a conditional write; a durable attempt budget the correct password cannot clear; re-authentication on every management action. |
| `auth.captcha` | 1 | Per-surface toggles, inert unless both keys are present, verified server-side, failing open on provider/our-side faults and closed only on a definite visitor fault; login challenges only above a failure threshold. |
| `auth.rate-limits` | 1 | One shared limiter whose decision is atomic and fails closed; login keyed on (ip, identifier) plus a higher cap per ip; registration, reset-mail, MFA and every password re-authentication prompt all metered; the bucket namespace lives in a column no caller can forge. |
| `auth.sso` | 3 | `n/a` with a reason, or: identities table with `UNIQUE (provider, subject)`, PKCE + state + nonce verified, no auto-link on an unverified email, per-environment redirect URIs registered, and unlink refused when it would leave zero login methods. |
| `account.profile` | 1 | A signed-in user can see their identity, plan/entitlement state and recent activity on one page, served by one endpoint. |
| `account.management` | 1 | Change password (re-auth → revoke everywhere → re-establish this session from a fresh counter) and change email (verify-before-switch, both addresses notified, revoke everywhere on commit). Export and deletion entry points link to `privacy-legal.md`. |
| `account.settings` | 1 | Preferences and consent controls persist and are read back by the features that depend on them; a timezone exists before any per-day feature ships. |
