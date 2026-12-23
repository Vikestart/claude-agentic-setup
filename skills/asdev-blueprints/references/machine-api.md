# Machine API

*Tier 2: `mapi.credentials`, `mapi.gates`, `mapi.read`, `mapi.schema`, `mapi.work`, `mapi.test-accounts`,
`mapi.ip-allowlist`, `mapi.openapi-clients`.*

It lets the owner's agents read staging and production without a shell or a database password. Build it after
`env.environments` has split the databases. Read half first; the write half (`mapi.work`) only where machine-generated
content is part of the product. The OpenAPI document exists from the first route.

## 2. The contract

### 2.1 `mapi.credentials`

- Besides the usual columns, a row holds the **accountable actor** (a real user), that actor's **session version and
  MFA state at issuance**, the address allowlist, and a short mutation lease (nonce and until), so one credential runs
  one mutation at a time and a crashed request frees itself.
- Wire format `<prefix>_<selector>.<validator>`, stored as SHA-256 over `prefix\0selector\0validator`. Shown once.
- Revoking is a **tombstone** with the ownership check inside the `UPDATE`. Issuing, revoking and changing authority
  re-authenticate and write an audit row.
- Every request re-checks the actor inside the one resolve function: active, authorised, not locked, no pending
  deletion, session version and MFA unchanged since issuance. **A database error denies.**
- `last_used_at` is written on mutations, and on reads at most every 5 minutes.
- **Credential names are contract.** Clients and tests hardcode the environment variable's name, so a rename breaks
  them all at once. Use a different name per environment, so a credential aimed at the wrong one fails loudly. On a
  machine that also holds credentials for remote environments, name its own endpoint's apart from theirs, and keep the
  remote ones in the local `.env` only. Blank keys go in `.env.example`.
- **The broker pattern:** one durable credential per environment, issued by a person. Outside production it may mint
  the temporary accounts of §2.6, and nothing else: a credential that can mint or revoke credentials lets a leaked one
  replace itself and lock the owner out.

### 2.2 `mapi.gates`

- **Levers:** one global kill switch, one flag per read resource, **two per work resource** (claim and commit), and
  grants per credential, unique on (credential, resource, kind, role, scope axis). Toggling one needs
  re-authentication, CSRF and one audit row.
- **The kill switch is read on every request after the transport guards** (method, origin, body size) **and before
  authentication and every other refusal.** Off means one stable code with `Retry-After`, the same on every route; an
  unreadable switch counts as off. On one project a feature's own check ran first, so a deployment with the feature
  off answered 404 instead of "not available here". Local missed it because its switch was on.
- **An authentication failure is one identical answer,** whatever the cause. Distinct, stable codes start after
  authentication: resource disabled, commit disabled, insufficient scope. With the kill switch and the authentication
  failure that makes five, and clients rely on telling them apart.
- Grants are denied by default and match exactly. The only wildcard is a reserved value for resources without a
  scope, which no request can send. Only read grants may be given in bulk.
- The server keeps flags consistent: commit cannot be on while claim is off, and nothing can be switched on where the
  environment would refuse to act anyway, because a stored `1` reads like a live capability. **Turning anything off
  always works, from anywhere:** it is the instant rollback.

### 2.3 `mapi.read`

- **A committed, machine-readable policy file is the allowlist.** The code loads and proves it at startup and raises
  on any fault, never falling back to a default. A new table is unreadable until it is listed. Prose about the policy
  drifts (one copy was off by a whole table), so generate it from the file.
- **Per table:** a tier (`open`, `limited`, `blocked`) with a written reason, projected columns, the blocked columns
  and why, declared filters (projected columns only), the keyset order key and a row cap. The published tier counts
  are checked against the entries.
- **`users` and every credential, session, secret, token, reset, support and behaviour table are blocked.** Expect a
  third to half of the schema. An admin change log is `limited`: its before and after columns can hold any value ever
  changed, including settings this policy blocks.
- **`users` serves an unfiltered row count and nothing else, and a count-only resource accepts no parameters,**
  refused before any SQL is built and by the policy validator too. A filtered count over unreadable rows leaks them
  bit by bit.
- **Settings tables add a key allowlist:** allowed prefixes, allowed exact keys, denied exact keys, and a deny pattern
  `secret|token|password|api_key|credential|private_key`. The admin panel relies on it for encrypted secrets.
- Query: `view`, `limit`, `cursor`, `filter.<column>`. Paging is keyset; a nullable column may not anchor it, and the
  cursor's length bound is derived from the order key's declared widths.
- Responses are `Cache-Control: no-store, private`. A read's ETag is for `If-None-Match`, never a precondition.

### 2.4 `mapi.schema`

- One GET-only resource **without parameters**, over `information_schema` and the migration ledger: columns, indexes,
  engine and collation, foreign keys with their actions, a `fingerprint` over those four, and the ledger with
  checksums and applied, pending and drifted counts. No request value reaches a query, so it cannot return a row. Say
  what the fingerprint covers.
- Serve it as a capability of the ordinary credential: one secret fewer. If it has a standalone token instead, a
  blank or too short token disables the endpoint, which then answers 404; a wrong token gets the same authentication
  failure as everywhere else.
- **Proving a migration ran in production.** The version endpoint is no evidence: a deploy publishes the files before
  it migrates. The migration runner writes a settings row (`{at, version, seconds, host}`) **after** the migration
  returns; allowlist that key and **poll it for up to ten minutes** until it names your release. Four deploys took
  27 s, 94 s, 178 s and over 5 minutes, all of it queue and lock. A single read inside that window once gave a
  confident, wrong "it failed".

### 2.5 `mapi.work`

| Concept | Holds | Unique |
|---|---|---|
| **order** | wanted work: resource, scope, target count, selector | one open per (topology, resource, scope, selector) |
| **workflow** | one attempt at an order | one active per order |
| **stage** | a step, with its state hash and provenance | one per source receipt |
| **claim** | a lease over selected units | one active per credential, and per subject slot |
| **idempotency** | key hash, request hash, stored response projection | (credential, environment, operation, key hash) |
| **receipt** | the immutable record that a commit happened | per claim, (environment, outcome), (environment, packet) |
| **review queue** | the validated payload awaiting a person | per receipt |

- Rows carry an environment id folded from the app's base URL and database name (invariant 14).
- Discovery lists only what this credential may do, with the effective flags. **An operator creates orders in the
  panel of the environment that will lease them,** never the client; that needs no re-authentication.
- Claims go `leased → validated → committed`; `cancelled`, `expired` and `superseded` are final. List with `IN` and
  `NOT IN`, so an unknown future state lands in history instead of vanishing.
- **Leases:** 30 minutes, 15 more per heartbeat, 120 at most, on the database's clock; responses carry the remaining
  seconds. Heartbeats have their own rate lane, so a spent mutation budget cannot kill a live claim.
- **Every mutation needs an idempotency key and a byte-exact strong ETag precondition.** The key is minted per method
  call and reused for that call's retries. Derived from the body, two separate but identical calls shared a key, and
  the second got a stale, possibly cancelled, result forever.
- **Validate** runs the real writer in a transaction it rolls back, records a digest of the reply and returns a new
  ETag. **Commit** resends the full reply, must match both, and writes everything in one transaction: rows, receipt,
  run log, claim and audit event.
- **Machine content is draft-only** (owner's directive; no toggle and no exception, so delete any "draft mode"
  setting). A commit puts the validated payload in the review queue and writes no domain row. An admin approves it
  through the same writer, against current state, so approval may refuse; or rejects it. A rejection does not refund
  the receipt, a retry needs a fresh identity, and "revise" makes a new pending row.
- **The machine API is not the only door.** Nearly every machine resource has a twin in the panel, a worker or the CLI
  that writes live. List them and route each through the queue under the machine resource's own key plus a mode
  field: a new key counts as "not interceptable" and silently arms nothing.
- **Provider calls made on the commit path are recorded at draft time and replayed at approval.** A QA gate that
  called the model again changed what the person had approved, and spent tokens. Record a null reply as a null, or the
  replay is one short and a good draft cannot be approved.
- **Retention:** finished claims 90 days, events 180, idempotency 24 hours, rate windows a few days; pruned by cron,
  never during a request.
- **A coverage ledger** has one row per place where machine work could enter, with a fixed set of classifications and a
  note on each one deliberately left out. Otherwise a gap goes unnoticed.

### 2.6 `mapi.test-accounts`

Never on production. Reuse the identity model's `is_test_account`, account origin and scheduled-deletion time; a second
expiry field gives two answers.

**One mint route.** The router has already read the kill switch (§2.2). Then five gates, in order:
1. **Environment:** `staging` or `local` only. Unset or unknown refuses. It comes first, so production answers as for
   a path that does not exist.
2. **The kill switch again,** in the handler, for callers inside the process that never met the router.
3. **A feature flag,** off by default.
4. **A second flag for administrator accounts,** which does nothing unless gate 3 is on.
5. **A floor inside the provisioning writer** (invariant 21).

- The address allowlist is required, and so is any field without a sensible default. Privilege fields (`role_id`,
  `is_admin`, `is_test_account`, `username`) are **refused with 422, never ignored**. Check the type of `role` too, at
  the endpoint and in the writer: `1`, `true` and `["admin"]` pass a check on names only.
- **Ceilings** per role, say 50 ordinary and 3 administrators: a full one refuses, it never makes room.
  **Lifetimes** 72 and 8 hours, under a 14-day cap in the writer; the cap does not replace the per-role limits.
- The password is returned once, stored as a hash, never logged, and absent from the audit row.
- Expiry locks the account out but erases nothing. **A cron sweep** limited to `is_test_account = 1 AND origin = api`
  erases through the audited path; the limit keeps it away from real users in their deletion grace. A sweep on the
  mint route only leaves an idle server holding its last expired accounts.
- **The type never changes:** a flip makes a test account without expiry, or strips the address binding. Assert it
  with a sweep of the code.
- A route with no resource or scope to hang a grant on is open to any valid credential, a read-only one included. Give
  the credential row a capability column for it, not a fake grant.

### 2.7 `mapi.ip-allowlist`

- One nullable JSON column per credential, and per user where test accounts exist. `NULL` and `[]` both mean
  unrestricted, so existing rows keep working. One matcher and one format serve both.
- Normalise when writing (IPv6 case and compression, IPv4-mapped IPv6 to IPv4, duplicates). Refuse an ambiguous entry,
  such as a CIDR with host bits set, and suggest the corrected form. **A corrupt stored value matches nothing.**
- Check it as soon as the bearer matches, before grants, locks and rate windows. For accounts, check at sign-in
  **and on every request**, or an exported session cookie gets around it.
- ⚠️ **The address is `REMOTE_ADDR` and nothing else;** clients can set any forwarding header. Behind a proxy it is the
  proxy's address, so an allowlist that lists the proxy lets everyone in and one that does not locks everyone out.
  Detect it (a loopback peer together with a forwarding header), log it once per process in the audit log, show it in
  the panel, and fix the server with `real_ip` or `mod_remoteip`, never by trusting the header.

### 2.8 `mapi.openapi-clients`

- **The OpenAPI document is the source of truth** for routes, shapes and operation ids. It lives in the repository and
  production serves it, exempt from the deny rules that hide `/scripts/`, `/includes/` and `/clients/`. **Assert that
  it names every dispatchable route,** from the dispatch table: a check that compares the clients with the document
  passes a route the document forgot, usually the newest.
- **A CLI and an MCP server share one transport module.** They are thin: no prompts, no validation, no authority
  decisions. MCP has one tool per `operationId`, equal both ways; an MCP-only convenience tool is authority without a
  route or an audit trail. Use the exact wire names, dotted filters included.
- **Secrets come from the environment only,** never argv, files, logs or error text; all output passes one redaction
  step. **Dry run is the default:** writing takes two explicit flags, and `confirm: true` on the MCP tool.
- HTTPS, loopback excepted. **A redirect is an error:** it sends the credential to a host nobody chose, and a 302
  turns a POST into a GET. Retry only `429` and `503`, honouring `Retry-After` up to 30 seconds; `409`, `412` and
  `422` are answers.
- ⚠️ **Apache withholds `Authorization` from the CGI environment,** so every bearer is rejected over real HTTP while
  tests that fake `$_SERVER` stay green. Fix both ends and keep both: the server republishes it in `.htaccess` and
  falls back to `apache_request_headers()`; the client sends a neutral header such as `X-Api-Token`, documented as the
  primary one.
- ⚠️ **A compressing production edge dropped or weakened `ETag`.** Carry it in header **and** body, send the
  precondition as `If-Match` **and** a vendor header, and refuse any disagreement beyond the one measured weak form.
- **`doctor`** says what the client can check itself (variable unset, wrong shape or length) and what only the server
  knows (revoked, expired, actor changed), and never guesses: the server's one identical failure is right but opaque.

## 3. Invariants

Gaps in the numbers are items cut on 2026-12-23; projects cite some of those that stay.

11. **A missing key proves nothing.** Someone read every row of a key-allowlisted settings table, did not find a
    setting and concluded it was absent; it was there, behind the allowlist. Say so where the read path is documented.
13. **One clock, the database's.** Callers pass a lifetime, never a timestamp. Where PHP's clock differs by more than
    the lifetime, an account is expired at birth. A test that measures expiry with PHP's `time()` asks the clock that
    wrote the value, and passes on the broken server.
14. **Unique keys include the environment, like the lookups.** Global receipt keys with lookups per environment made
    one environment's commit a raw duplicate-key error in the other.
19. **The idempotency store never holds a secret.** It keeps the response body, and a mint route's body carries the
    password. Ignore `Idempotency-Key` there and document that a timeout means "may or may not have happened" and a
    retry makes a second account; or store only the non-secret part with a success marker, so a retry answers
    "already done".
20. **Name both address families** in an allowlist; the address itself is `REMOTE_ADDR` only (§2.7). Over a private
    overlay network the client may arrive by IPv6, and an IPv4-only list, even `0.0.0.0/0`, then refuses every
    sign-in, looking just like a wrong address.
21. **The last test-account gate lives in the writer, and is tested through the writer.** The endpoint refuses first,
    so a test through the endpoint proved nothing about the floor.
22. **Test the defences that live in the deployment:** the `Authorization` rewrite rule, the deny rules, and that a
    valid browser session alone gets 401 on a machine route. Isolated tests cannot see them fail.
23. **A JSON-RPC notification does the work and gets no reply,** errors included. One server returned 204 before
    dispatching a call without an `id`: the caller saw success and nothing had happened.

## 5. Decision points

| Decision | Default |
|---|---|
| Credential grain | **Operator only.** Personal tokens per user are a product feature; add them when users ask. |
| Schema shape | **Full structure and fingerprint,** not just table names. Neither can return a row. |
| Test accounts | **Staging only,** once agents need flows behind sign-up or a session. |
| IP allowlist | **Optional for credentials, required for test accounts.** |
| MCP transport | **HTTPS POST** where the server is public; **stdio** where the client must hold a local credential. |

## 7. Manifest rows

| Capability | Tier | Done means |
|---|---|---|
| `mapi.credentials` | 2 | Credentials are hashed at rest, shown once, per-environment, scoped, revocable by tombstone, with `last_used_at` tracking; every request re-checks the accountable actor; no credential can mint or revoke a credential; the credential names are in `.env.example` and in the client. |
| `mapi.gates` | 2 | A global kill switch is read after the transport guards and before authentication on every request; per-resource flags and per-credential grants exist with deny-by-default exact matching; the admin panel toggles them behind re-authentication with one audit row each; turning anything off always works; an authentication failure is one identical answer, and refusals after it have distinct, stable codes. |
| `mapi.read` | 2 | A committed policy file the code loads and proves lists every readable table with a reason, a per-table column allowlist and declared filters; `users` and every credential/secret/session table are blocked, save an unfiltered `users` count; count-only resources accept no parameters; paging is keyset with a derived cursor bound; the enforced file, not a document, is the allowlist. |
| `mapi.schema` | 2 | A scope-gated, parameterless, GET-only resource reports tables/columns/indexes/foreign keys, a fingerprint and the migration ledger, and cannot return an application row; a dev box can prove a production migration ran by polling a marker written after the migration returns. |
| `mapi.work` | 2 | Order → workflow → claim → validate → commit works end to end with DB-clock leases, per-invocation idempotency, ETag preconditions, a one-transaction commit with a unique receipt, and retention; every machine commit lands in a human review queue that replays the same writer on approval, with no toggle; a coverage ledger names every machine-work seam. |
| `mapi.test-accounts` | 2 | One mint route, refused on production by five independent gates the last of which lives in the provisioning writer; accounts are expiring, address-bound, type-immutable, origin-tracked and ceiling-limited per role, and are swept by cron through the audited erasure path; the password is returned once, stored only as a hash and never logged. |
| `mapi.ip-allowlist` | 2 | One CIDR-aware v4+v6 matcher and one stored format shared by credentials and accounts; enforced immediately after the bearer matches and, for accounts, on every request; `REMOTE_ADDR` only, with proxy masking detected and surfaced; corrupt values fail closed; both address families named in the staging allowlist. |
| `mapi.openapi-clients` | 2 | An OpenAPI document in the repo is the source of truth and names every dispatchable route; a CLI and an MCP client share one transport module, are thin, read secrets from the environment only, default to dry-run, and carry the two-layer `Authorization`/ETag defences; `doctor` separates local from server-side auth failures; client source is unreachable over HTTP while the spec is deliberately served. |
