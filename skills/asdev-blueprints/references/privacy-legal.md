# Privacy and legal

Covers `privacy.consent`, `privacy.export`, `privacy.deletion`, `privacy.retention`, `legal.pages` and
`legal.reconciliation`, all Tier 1. The other privacy duties, and most of the law, are in
[compliance.md](compliance.md).

## 2. The contract

### 2.1 `privacy.consent`

- **No banner where a site sets only strictly necessary cookies** (owner, 2026-12-23): the session, the CSRF token,
  the consent record itself, a remember-me the user asked for. The cookie page (2.5) explains them. Cookieless
  analytics (compliance.md 2.2) is the default, so most sites need none. The rest of this contract applies as soon
  as something needs consent.
- **Refusing is as easy as accepting:** on the same first view, with as many clicks and as much weight. Changing
  the answer later is as easy as giving it, from the privacy page.
- **Stored:** a cookie with `choice|version|timestamp`, and for an account also a `user_consents` row (`user_id`,
  `category`, `choice`, `policy_version`, `decided_at`, `source`), which survives a new device, proves the choice,
  and is exported and erased. Marketing opt-ins go in the same table (`notify.email-preferences`).
- **A localStorage copy may restore a refusal after the cookies are cleared, never an acceptance:** that could undo
  a withdrawal. Wrap every storage access, since a browser that blocks storage throws.
- **A higher `PRIVACY_POLICY_VERSION` asks again.**
- **The banner ships visible in the server's HTML** and is hidden once answered. Its buttons are a real
  `<form method="post">`, answered with a cookie and a 303 to the same path. Revealing it with JavaScript made it
  the mobile LCP, and a page shell cached by an old service worker hid it from every returning visitor: set its
  visibility both ways on boot.
- A Global Privacy Control signal is a refusal given in advance (compliance.md 2.8).

### 2.2 `privacy.export`

**One inventory, read by export and deletion.** Two hand-kept lists drift apart.
- `ERASE_TABLES`: table to the columns that mean "this row is that person's data". **Written by hand, never taken
  from the schema.** A `user_id` can be the acting admin, a `created_by` whoever queued the job, and a generated
  `DELETE` finds one of those in the end.
- `EXPORT_COVERAGE`: the same keys, each with its datasets in the export. A runtime check **throws** when the two
  key sets differ.
- `USER_REFERENCE_COVERAGE`: every column in the live schema that points at a person, found by scanning (foreign
  keys plus the project's actor-column names), mapped to a dataset or to `@internal_operational`. **An unclassified
  column refuses the export.** Five tables without a foreign key had survived every "permanent" deletion for years.
- Record kinds get the same check. Admin-only notification kinds export as fixed generic text, because their copy
  can describe someone else.

**The download** is one JSON document.
- The password is asked again. The subject id comes from the session, never from input.
- A limit per account: a few in 24 hours, refused with the retry time.
- **Preflight:** run every query with an impossible subject id, and the coverage check, before the first byte. A
  query that fails halfway leaves a cut-off file that looks complete.
- Stream row by row, unbuffered, with no silent row cap. Log the export once the whole document was produced.
- **Included,** beyond the obvious: derived data, counters, devices, billing metadata, the activity log, consents,
  and the non-secret metadata of the person's machine credentials.
- **Never included:** password hashes, MFA secrets, recovery codes, remember-me and API token values or hashes,
  other people's identities (a referral says "made" or "joined", never by whom), internal admin and security notes.
- An opening note says what the file covers and where to send a wider request, never "everything we hold".

### 2.3 `privacy.deletion`

1. **Request:** password again, checked under a lock on the account row. The due date is stored. API credentials
   are revoked at once, and sessions where the project's model calls for it. A paid subscription is cancelled at its
   period's end (`billing.renewal-terms`); withdrawing the deletion resumes it, and nothing is deleted while the
   provider still renews. An email gives the date and how to cancel.
2. **Grace:** cancellable from the same place, with a standing notice on the profile and in the site's frame.
3. **Carrying it out:** a scheduled sweep in the retention runner (2.4) erases every account that is due. Checks at
   sign-in and on each request are an extra: with only those, someone who never came back was kept for ever. They
   have a switch of their own, `DELETION_APPLY_ENABLED`, set after one supervised dry run. No lawyer comes first: the
   person asked for it, and the law gives about a month (owner, 2026-12-23). Until it is set nobody is erased, so this
   is not done. An admin action covers the immediate case.
4. **In one transaction,** due date read again under the lock: derive the legal-hold pseudonym, so a missing key stops
   everything before the first write; snapshot the ids of the rows that will be kept; write the paths of the files to
   delete into the purge queue, since the rows that hold them go next; erase by the inventory, and null the columns in
   other people's rows that point here; anonymise the kept rows; verify; delete the account row, checking that exactly
   one went; commit.
   - **Anonymisers must throw here.** One that swallows errors, to spare other screens, lets the account go, leaves
     its id on the ticket and has the user told "deleted permanently".
   - **Verify against the snapshot,** naming the table that fails: nothing left in any erase table; every kept row
     still there, without a direct identifier and with the pseudonym. A vanished row would otherwise pass.
   - Any failure rolls everything back and says the account still exists.
5. **After the commit:** drain the purge queue (invariant 11), store the receipt (what was erased, what was kept, the
   pseudonym, the time), and send a last email with the same facts to the address **captured before the erasure**.
   A failed email undoes nothing.

**One function.** Self-service, the sweep, sign-in and admin deletion all call it; a second copy misses fixes.

**What survives, and why:** pseudonymised proof-of-use and billing rows (GDPR Art. 17(3)(e): defence of legal claims,
such as chargebacks), the anonymised text of support threads (their files go at once), the financial records tax law
requires, a direct seller's record of renewal consent (three years, [billing.md](billing.md) §2.8), and the hashed
suppression list ([notifications.md](notifications.md)). Everything the policy calls profile, content, chat history or
behavioural logs goes.

### 2.4 `privacy.retention`

**A committed matrix** (`.docs/reference/data-retention-matrix.md`): per data class, where it is stored, how long,
and which job enforces it, or plainly that none does yet. **Accepting the matrix is not arming the runner.**

**The runner** is command-line only, with its own SAPI guard, and denied over HTTP.
- Run bare it is a **dry run that only counts.** `--apply` also needs `RETENTION_APPLY_ENABLED` for the matrix's
  periods and `DELETION_APPLY_ENABLED` for due account deletions, each on its own, in that machine's secrets file:
  never in `.env.example`, never written by a deploy, and the runbook says which file. Removing the flag is the kill
  switch.
- It selects a few hundred ordered keys at a time and deletes exactly those, capped by rows and seconds, and
  returns `truncated` when more is left. One advisory lock, named per schema (SKILL.md §6).
- Cutoffs are computed by the caller and bound as parameters, so a test can move the clock 24 months. This is the
  allowed exception to the one-clock rule. An account's due date is not: the database compares that one.
- **Judge the run on its `errors` map.** Each step is guarded, so "no exception" always looks healthy.
- The status record holds one latest summary: job names, windows, counts. No ids, addresses, URLs or error text. A
  stale `running` shows as `interrupted`.
- It runs on a schedule, never on a dice roll per page view: a quiet site then deletes nothing for weeks.
- Besides the matrix's periods it carries out due account deletions (2.3), and removes every class of token
  (verification, reset, remember-me, pairing) within 30 days of expiry or revocation.

**A read-only scan proves it.** Does any row name a user who no longer exists? Are there orphaned files? Deletions
that are due and never ran? Kept records with an unreduced provider payload? It reports its **coverage** apart from
its findings: a clean scan that skipped half the schema is not clean.

**Reduce provider payloads before storing them, by an allowlist.** A stored webhook body held the subscriber's
name, email, card brand and last four, and **signed customer-portal URLs**, which are live access. It went into the
export and was kept two years on rows called "pseudonymised". A denylist keeps whatever the provider adds next.

### 2.5 `legal.pages`

**The set:** terms, privacy, refunds, licences and credits (data, fonts, media, libraries), the cookie page, and
subprocessors once there are any. The cookie page lists each cookie's name, purpose, category and lifetime; a
section of the privacy page will do until visitors choose per category.

- **Rendered by the server, complete without JavaScript.** Payment providers' reviewers and crawlers read them so.
- The text exists **in one place**, even with both an SPA and a server renderer. Each page shows "Last updated".
- They are plain partials: no `session_start()` and no `header()`, since output has begun when they are included.
- Route them in the production **and** the development router, or they 404 in one of the two.
- **Credits come from the source stored on the rows actually shown,** not from a fixed source-to-licence table.
- **Who runs the service, permanently reachable:** the operator's name, geographic address, email address, and
  company register and VAT numbers where they exist, on a page every footer links to. The EU requires this of any
  online service (e-Commerce Directive Art. 5, read in the official text 2026-12-10); marketing email also carries
  the postal address (`notify.email-preferences`).
- **The privacy page and the subprocessors page are rendered from the records register** (`privacy.records`):
  purposes, parties, hosts. The legal text never holds its own list. Subprocessors shows processors, independent
  controllers and recipients the customer chose in separate tables, each party with purpose, role and region, and a
  "last reviewed" date.

### 2.6 `legal.reconciliation`

**A change to what is logged, kept or exported, or to who processes data, updates the policy in the same phase.** A
published policy named one payment provider while the code charged through another.

**The reconciliation document** lists what the code does that the policy does not yet say correctly; the parties
(processor, independent controller, recipient the customer chose) with the wording each needs and what is
unconfirmed; dated evidence from primary sources, negative results included; a brief per policy section; and the
approvals still open (counsel, accountant, hosting facts). The policy is edited once, from it, when those are
closed. State controller or processor **per data class**: a product that stores its customers' end-user data is a
processor for that and a controller for its own accounts, and the policy says both.

## 3. Invariants

Gaps in the numbers are items cut on 2026-12-23; their rules are in section 2.

4. **The database decides whether a deletion is due:** `due IS NOT NULL AND due <= CURRENT_TIMESTAMP`, read again
   under the lock. Reading the date back through PHP's timezone purged a user still inside the 14-day grace window
   on an ordinary sign-in.
5. **The legal-hold pseudonym has its own secret (`LEGAL_HOLD_KEY`) and fails closed.** It is a stable one-way
   value, so a dispute can still tie a billing row to a proof-of-use row. One salt read a variable nobody had set
   and fell back to a string in the repository, so every pseudonym could be reversed by trying a few thousand ids.
   Never use the MFA key: it can never be rotated, and this one must be after exposure. Rotating orphans every
   pseudonym already stamped, so count the stamped rows in each table first.
11. **Files are deleted after the commit, through a stored queue that keeps a failed unlink.** Deleted earlier, a
   rollback leaves rows that point at nothing; queued only after the commit, a crash loses the paths for good. So the
   queue rows are written inside the transaction.
21. **Never promise more than the mechanism does.** A scrub that cannot rewrite everything counts and reports what
   is left. A backup's location is stated only once the endpoint, a landed backup and the old bucket's deletion
   were each checked. A visual redaction is only a cover over text that is still there, and the interface says so.

## 5. Decision points

| Decision | Default | Notes |
|---|---|---|
| Deletion grace period | **14 days**, user-cancellable | A business tool whose operator *is* the customer may delete immediately. |
| Behavioural and security logs | **12 months** | The policy and the job read the same constant. |
| Billing and proof of use | **24 months** | The chargeback window. One constant for the policy, the log tiers and the job. |
| A *live* subscriber's billing rows | **Leave them** | Prune only rows whose account is gone. |
| Statutory accounting period | **Not promised until an accountant confirms it** | Leave it blank rather than invent a number. |
| Arming the retention runner | **Owner → counsel → supervised dry run → arm** | Four separate steps, in that order; then a daily `--apply`. Due account deletions skip the counsel step (2.3). |
| A representative abroad | **For a Norwegian operator: UK before going commercial, EU none** | Without a UK establishment, a controller that offers its service to people there needs a UK representative (UK GDPR Art. 27), unless the processing is occasional and low-risk, which running accounts hardly is. A controller outside the EEA needs an EU one (GDPR Art. 27), with the same exception. A Norwegian operator does not: the EEA Agreement puts it inside for GDPR Art. 27 (both texts read 2026-12-23; no authority found that says it outright for Norway). The DSA representative is `content.notice-action`'s. |

## 7. Manifest rows

| Capability id | Tier | Done means |
|---|---|---|
| `privacy.consent` | 1 | No banner where only strictly necessary cookies are set, and the cookie page explains them. Otherwise a banner that works with JS disabled, ships visible, makes refusing as easy as accepting and withdrawing as easy as giving, stores the choice in a first-party cookie with the policy version, asks again on a new version, and is honest about what is actually set. Cookieless analytics is the default. |
| `privacy.export` | 1 | One declared inventory shared with deletion, a throwing parity assertion, every user-referencing column classified or explicitly excluded, password-re-authenticated, rate-limited per account, preflighted, streamed, containing no credentials or third-party identities. |
| `privacy.deletion` | 1 | Request → re-auth → cancellable grace → database-clock due date → a scheduled sweep that carries out every due deletion, whether or not the person returns → snapshot/erase/strict-anonymise/verify/delete in one transaction that rolls back on any failed postcondition, files purged post-commit, receipt recorded, legal hold pseudonymised under a dedicated fail-closed secret. |
| `privacy.retention` | 1 | A committed retention matrix, a CLI runner dry by default and armed only by machine-local flags, one for the matrix and one for due account deletions, bounded restartable batches under a schema-namespaced advisory lock, a counts-only status record, and an orphan/PII scan that reports its own coverage. |
| `legal.pages` | 1 | Terms, Privacy, Refund and Licences server-rendered from single-source copy, routed in every routing layer, working with JavaScript disabled, each carrying a last-updated date; the operator's name, address, email and register numbers reachable from every page; the privacy and subprocessors pages read the records register. |
| `legal.reconciliation` | 1 | A reconciliation document exists, and the project's phase checklist requires any logging/retention/export/provider change to update the affected policy sections in the same phase. |
