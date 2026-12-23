---
name: asdev-blueprints
description: The capability inventory a web project should have — tiered contracts, invariants and definitions of done for environments, auth, admin and RBAC, GDPR, legal pages, notifications, support, a machine API, billing, search and gamification. Use ONLY to decide whether a capability exists and meets the standard — scaffolding a new project, auditing what a project is missing or whether it is launch-, production- or GDPR-ready, or adding a capability it lacks. Not for work on existing code, styling, debugging, running scanners or test suites, or a project's own domain features.
---

# Platform Blueprint

What a project must have, by when, and with which guarantees. Each capability has a contract, its
invariants and a definition of done in one reference file. There is no code here; where the optional
`local/` overlay is installed, `local/reference-map.md` and `local/pointers/` name working examples in
the owner's own projects. Where a project's `AGENTS.md` differs, the project wins.

## 1. Which mode you are in

Scaffold a new project (§2), audit an existing one (§3), or build a capability (§4). An audit does not
build: the owner decides what comes next.

## 2. Scaffold

1. **Ask once for what you cannot work out:** name, domain, what the product is, which Tier-3 areas
   apply (billing, referrals, gamification, teams, SSO, email administration, PWA), and whether
   machine-generated content is part of it (`mapi.work`, `mapi.test-accounts` and the write half of
   `mapi.openapi-clients` apply only then). Tiers 0–2 are assumed; one that truly does not apply is
   recorded as `n/a` with a reason.
2. **Idiom:** a REST front controller with PDO, unless the owner says otherwise. Never mix idioms.
3. **Copy from `assets/`:** `env.example.template` → `.env.example`; `AGENTS.template.md` →
   `AGENTS.md`; `CLAUDE.template.md` → `CLAUDE.md`; `docs-skeleton/*` → `.docs/`;
   `platform-manifest.template.md` → `.docs/reference/platform-manifest.md`; `htaccess-deny.snippet` →
   `.htaccess` (adapt the directory list); `auditignore.template` → `.auditignore`;
   `audit-baseline.template.json` → `.audit-baseline.json`; `pre-commit.template.sh` →
   `.git/hooks/pre-commit` (executable); `ci-workflow.template.yml` → `.github/workflows/ci.yml` (fill
   every `<PLACEHOLDER>`). Add a `.gitignore` (`.env`, `.claude/`, `.aiexclude`, `.tmp/`, runtime
   directories).
4. **Build Tier 0** from [references/foundation.md](references/foundation.md). The secrets test and the
   health endpoint are not optional. The staging lock, server-level deny, deploy keys, webhooks and
   vhosts are the owner's: put them in `.docs/owner-task.md`.
5. **Git:** `main` and `staging`, with the first commit on `staging`.
6. **Fill the manifest**, report it with the owner's actions, and stop. Higher tiers are built on request.

## 3. Audit

1. Check every id in §5 against §7 ("definition of done") of its reference file, by reading the code
   rather than the project's docs.
2. Mark each row `done`, `partial` (what is missing), `todo`, `deferred` (why) or `n/a` (why).
3. Rewrite `.docs/reference/platform-manifest.md` with an "Audit history" line. If it is split, that
   file stays the index and the rows live in `platform-manifest/`.
4. Write `.docs/reference/platform-audit-<YYYY-MM-DD>.md` and link it from that line: what blocks each
   tier, the most valuable gaps, and every §6 invariant the code breaks, with file and line. Move the
   previous report to `.docs/reference/archive/<YYYY-MM>/`.

## 4. Build

1. Read the reference file (§2 contract, §3 invariants, §4 what not to copy, §5 decisions) and the
   overlay's pointer, if there is one.
2. Port it in the project's own idiom and keep the invariants; don't copy files across. Each invariant
   that can be checked gets a test.
3. A change to logging, retention, export or a provider updates the policy pages in the same phase
   (`legal.reconciliation`).
4. Update the manifest row. If the project has no manifest, create it from the template, marked
   "partial: only the rows marked are attested", and leave what you have not checked as `todo`: an
   unchecked `done` is worse than an honest `todo`.
5. A capability with only a design brief (§6 of its reference file) becomes the reference once it
   ships: record its paths in the overlay (§8).

## 5. The inventory

Ids are stable; they appear in every manifest and in §7 of exactly one reference file. Read the
reference file before touching the capability.

**Tier 0 — before the first push to staging** → [references/foundation.md](references/foundation.md)

| id | one line |
|---|---|
| `env.secrets` | git-ignored `.env`, tracked placeholder-only `.env.example`, enforced by a test that runs first |
| `env.environments` | local / staging / production, per-environment secret resolution that fails closed, `APP_ENV`↔`DB_NAME` agreement |
| `env.staging-lock` | staging answers only on the tailnet, own database, own secrets, `noindex` on every response |
| `docs.layout` | `AGENTS.md` + `CLAUDE.md` pointer, `.docs/` working documents, `.docs/reference/` with the manifest |
| `http.deny` | dotfiles, markdown, CLI-only dirs and runners unreachable over HTTP; three layers |
| `http.headers` | security headers + CSP baseline, per-page relaxations explicit |
| `release.versioning` | one version constant, cache-busting from it, SW cache name in lockstep if a PWA |
| `db.migrations` | ordered, additive + idempotent, ledger, advisory lock, pre-dump, data-risk refusal, deploy hook; contended DDL rehearsed on the disposable database first |
| `db.backups` | scheduled + pre-migration dumps outside the docroot, bounded retention, off-site copy |
| `test.battery` | one runner as the release gate with its scope printed; database suites declared and run only against a disposable target (schema or pinned instance, process-env config); three-job CI (hosted or self-hosted on the VPS) with timeouts and path-based scope; `.auditignore` + baseline + delegating pre-commit hook; delta audit on a failing gate |
| `ops.health` | liveness endpoint with DB + clock + version, safe for an uptime monitor |
| `mail.transport` | one sender, validated `MAIL_FROM`, non-production never sends real mail |

**Tier 1 — before the first real user**

| id | one line | reference |
|---|---|---|
| `auth.core` | register / login / logout, hardened sessions, enumeration-resistant, lockout | [identity.md](references/identity.md) |
| `auth.verify-email` | verified-email gate, hashed single-use tokens on the database clock | identity.md |
| `auth.password-reset` | forgot / reset with the same token rules, sessions revoked on change | identity.md |
| `auth.password-policy` | length floor, breach check where available, no composition theatre | identity.md |
| `auth.remember-me` | split selector/validator token, rotation on use, revoke-all | identity.md |
| `auth.mfa` | TOTP + hashed recovery codes, secrets encrypted with a key that travels with the *database* (a cloned database needs its key), re-auth to change | identity.md |
| `auth.captcha` | per-surface Turnstile, server-verified, defined behaviour when the provider is down | identity.md |
| `auth.rate-limits` | per-IP and per-account, metered after the check, on every auth and guest surface | identity.md |
| `account.profile` | profile page + dashboard | identity.md |
| `account.management` | change email (re-verify new, notify old), change password (re-auth), MFA setup, sessions | identity.md |
| `account.settings` | timezone, customisation, consent control | identity.md |
| `admin.panel` | the admin shell; authority checked server-side first on every admin surface | [admin.md](references/admin.md) |
| `admin.rbac` | named permissions via `can()`, ranks, nobody acts at or above their own rank | admin.md |
| `admin.users` | list / search / suspend / role / manual entitlement grant with expiry | admin.md |
| `admin.settings` | whitelisted site settings with types and bounds; operator secrets admin-editable, encrypted under the `.env` master key, `.env` as fallback | admin.md |
| `admin.kill-switches` | maintenance mode + feature kill switches, read first, fail closed | admin.md |
| `admin.audit-log` | append-only actor / target / action, no payload secrets | admin.md |
| `admin.dashboard` | server-computed, cached stats | admin.md |
| `privacy.consent` | strictly-necessary vs consented, stored, re-asked on policy version; cookieless analytics default | [privacy-legal.md](references/privacy-legal.md) |
| `privacy.export` | inventory-driven self-service export, re-auth, rate-limited | privacy-legal.md |
| `privacy.deletion` | request → grace → anonymisation prerequisites that throw → delete → receipt; legal hold | privacy-legal.md |
| `privacy.retention` | committed retention matrix + runner with dry-run default and bounded batches | privacy-legal.md |
| `legal.pages` | terms, privacy, refund, licences, cookie policy — server-rendered, JS-off | privacy-legal.md |
| `legal.reconciliation` | policy and code change in the same phase | privacy-legal.md |
| `privacy.third-party` | no outside host before consent bar a per-page necessary class; all else self-hosted | [compliance.md](references/compliance.md) |
| `privacy.analytics` | aggregate counters; no keystrokes or replay; a third-party tag only by choice, after consent | compliance.md |
| `privacy.age-gate` | neutral age screen on every account door; nothing kept | compliance.md |
| `privacy.minors` | high-privacy, no-nudge defaults for every account | compliance.md |
| `privacy.records` | committed register of purposes and parties the pages read | compliance.md |
| `privacy.rights` | correction, objection, withdrawal; request log on the DB clock | compliance.md |
| `privacy.breach` | runbook, 72-hour clock, a log of every breach | compliance.md |
| `privacy.signals` | Global Privacy Control declines consented categories | compliance.md |
| `notify.user` | one persistence seam, best-effort emitters, inbox + badge + mark-read | [notifications.md](references/notifications.md) |
| `notify.admin` | same seam, admin audience | notifications.md |
| `notify.email` | optional email channel under consent and quotas | notifications.md |
| `notify.email-preferences` | a manage link in every email; one-click unsubscribe | notifications.md |

**Tier 2 — before public launch**

| id | one line | reference |
|---|---|---|
| `mapi.credentials` | machine credentials hashed at rest, shown once, per environment, scoped, revocable | [machine-api.md](references/machine-api.md) |
| `mapi.gates` | kill switch read first, per-scope toggles, grants per credential, operator controls | machine-api.md |
| `mapi.read` | a committed, machine-readable table allowlist with open / limited / blocked tiers; credential, session and secret tables blocked; `users` at most an aggregate count; keyset paging | machine-api.md |
| `mapi.schema` | schema status endpoint: tables, columns, fingerprint, migration ledger; no secrets | machine-api.md |
| `mapi.work` | work orders: claim → lease → submit → canonical validation → commit; idempotent; draft-only | machine-api.md |
| `mapi.test-accounts` | staging-only temporary, address-bound, immutable accounts; five gates refuse production | machine-api.md |
| `mapi.ip-allowlist` | per-credential CIDR allowlists, both address families | machine-api.md |
| `mapi.openapi-clients` | OpenAPI as source of truth; thin CLI + MCP reference clients, dry-run default | machine-api.md |
| `support.public` | guest tickets: signed guest link, captcha, per-IP limits | [support.md](references/support.md) |
| `support.user` | logged-in portal with relaxed limits and history | support.md |
| `support.admin` | one queue: assign, status, reply, anonymised on account deletion | support.md |
| `support.attachments` | outside the docroot, opaque names, access-checked download, purge at every delete site | support.md |
| `seo.core` | sitemap, robots, canonical/OG/JSON-LD, SSR for public pages, `noindex` off production | foundation.md |
| `search.core` | FULLTEXT or per-entity index, ownership-scoped queries, public vs private indexes | [engagement.md](references/engagement.md) |

**Tier 3 — where applicable** (the manifest's profile line decides; `n/a` needs a reason). One
cross-tier dependency: `billing.*` requires `legal.pages` done first — merchant review and domain
verification read `/terms`, `/privacy`, `/refund` and `/pricing` without JavaScript.

| id | one line | reference |
|---|---|---|
| `billing.provider` | REST-via-cURL behind an interface, sandbox keys off production, Paddle default | [billing.md](references/billing.md) |
| `billing.plans` | plans as data, multi-duration, SSR pricing page | billing.md |
| `billing.webhooks` | signature → durable insert → ack → retryable domain step; idempotent by event id | billing.md |
| `billing.entitlements` | server-side resolution, manual grants, payer resolved per resource, non-prod mock only | billing.md |
| `billing.referrals` | reward on the friend's first paid invoice, clawback, self-referral refused | billing.md |
| `billing.renewal-terms` | renewal line by each price, online and signed-out cancel, withdrawal | billing.md |
| `auth.sso` | Google / Apple sign-in — **design brief only** | identity.md §6 |
| `support.email` | support mailbox in Admin — live IMAP/SMTP view, stores nothing, no delete | support.md §6 |
| `content.notice-action` | report, takedown queue, reasons, counter-notice; owner registrations | compliance.md |
| `game.xp-levels` | events ledger → derived XP and level, server-computed | engagement.md |
| `game.achievements` | idempotent awards keyed by (user, achievement), evaluated from the ledger | engagement.md |
| `game.streaks` | daily-activity calendar in the user's timezone, optional freezes | engagement.md |
| `teams.workspaces` | membership-only access (no implicit creator hold), owner/admin/editor/viewer with the rank rule, invites hashed and seat-capped, deleting a workspace hands projects back rather than cascading | local overlay |
| `integrations.webhooks` | leased deliveries with claims, host-exact (never substring) endpoint checks, a malformed delivery id repaired rather than fatal, enqueue non-fatal | local overlay |
| `pwa.service-worker` | network-first with no-cache fetches AND server `no-cache` on js/css (both layers), cache name in lockstep with the version; not having one is a legitimate recorded decision | local overlay |
| `admin.i18n` | one language file is the complete source of truth, others overlay it per key, every new admin string is a key rather than literal text | local overlay |

## 6. Invariants that cross domains

Each reference file carries its own, with the incident behind it. These hold everywhere and are the
first thing an audit checks the code against:

1. **One clock.** An expiry is written and read by the database's clock, never PHP's. Two deliberate exceptions: a day-granularity calendar comparison in the user's own timezone (streaks), where the *user's* day is the unit; and a coarse retention window (days) whose cutoff is computed in PHP and bound as a parameter so the runner is testable — skew of hours is harmless at that scale. Anything measured in minutes or hours (tokens, leases, lockouts, verification windows) gets no exception. *(identity, billing, machine-api; exceptions in engagement and privacy-legal)*
2. **Timestamps spell `NULL` / `NOT NULL`; booleans are read strictly** — never `!empty()`. *(foundation)*
3. **Migrations are additive and idempotent**; anything that can change existing data needs explicit owner approval and never rides the deploy hook. *(foundation)*
4. **Advisory-lock names are server-scoped** — namespace them by schema, or staging waits on production. *(foundation)*
5. **`.env.example` placeholders are enforced by a test that runs first**; secrets resolve per environment and fail closed. *(foundation)*
6. **Non-production is `noindex`, tailnet-only for staging, with its own database and secrets.** *(foundation)*
7. **Authority is checked server-side first** on every admin and machine surface; a kill switch is read before any *domain* refusal of the path it governs — transport guards (method, origin, CSRF, body size) legitimately stay ahead of it, so a hostile request never reaches a settings query. *(admin, machine-api)*
8. **Every token at rest is hashed, every secret is shown once**, and a credential can never mint a replacement. *(identity, machine-api)*
9. **Sensitive account changes re-authenticate** and notify the old address. *(identity)*
10. **Durable first, then ack**: a webhook is stored before it is acknowledged and the domain work is a retryable step. *(billing)*
11. **Export and deletion read one inventory; anonymisation is a prerequisite of deletion** and throws when it fails. *(privacy-legal)*
12. **Emitters are best-effort**: a notification never rolls back the write that caused it. *(notifications)*
13. **The machine API reads from a committed allowlist with explicit tiers, never a denylist**; credential, session and secret tables are blocked and `users` exposes at most an aggregate count; **machine content is draft-only** — it never goes live without human approval. *(machine-api)*
14. **Policy and code move in the same phase.** *(privacy-legal)*
15. **Everything a user uploads, and every per-user rendered document (attachments, exports, invoices, narration), is served through an access check**, from outside the docroot, with `nosniff`. Content-addressed shared media (generated audio, shared images) may live in the docroot for HTTP/SW caching — that is a design, not a defect. *(support, billing, machine-api)*
16. **Consuming a single-use thing — a reset token, a recovery code, a claim, an invite seat — is a conditional write judged on affected rows, under the row lock.** A read-then-update produced findings in three separate codebases independently. *(identity, machine-api, billing)*
17. **Anything enforced lives in a committed machine-readable artifact the code loads, never only in prose.** The read policy's prose copy drifted from its JSON (33 vs 34 blocked tables) while the JSON stayed right; the same rule is why the secrets policy is a test and the retention matrix has a runner. *(machine-api, foundation, privacy-legal)*
18. **The master key lives in `.env`; the individual secrets live encrypted in the database.** Operator configuration — mailbox credentials, provider keys, integration tokens — is admin-editable and diagnosable in the panel, stored under a per-purpose key derived from the master secret, with the `.env` value as a field-by-field fallback. "Secrets live in the `.env`" was a mis-statement; plaintext in the database is the defect. *(admin, foundation; owner decision 2026-08-23)*
19. **No browser request to another host before consent,** except what an action the user asked for needs, on that page only and named in the records register. *(compliance)*
20. **Every email carries a link to manage it,** appended by the one sender. *(notifications)*
21. **No recurring price without its renewal terms,** from the same reader. *(billing)*

## 7. Decisions already taken (defaults — the owner overrides per project)

- **Email administration** is a live mailbox view over a dependency-free IMAP/SMTP client: store
  nothing, no delete, no ticket conversion (`support.md` §6).

## 8. Maintaining this skill

- Run `python scripts/self_test.py` after editing a reference file, or when a file the overlay points
  to moves. It checks that pointers exist, not that they are right.
- **Everything needed lives in this folder;** project paths are examples. Never cite a temporary
  document, an external URL or a repository: put the knowledge in a reference file or an asset.
- **A new capability** gets an id (`area.name`), a line in §5, a row in
  `assets/platform-manifest.template.md`, and its contract and §7 row in one reference file.
- **A brief that shipped:** add its paths to `local/reference-map.md` and `local/pointers/`, and drop
  the "design brief only" marker here and in the manifest template.
- **When a project contradicts a reference file,** the code is the evidence: fix the reference file.
- Before changing the description above, read [MAINTENANCE.md](MAINTENANCE.md).
