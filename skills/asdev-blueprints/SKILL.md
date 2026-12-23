---
name: asdev-blueprints
description: The capability inventory a web project should have — tiered contracts, invariants and definitions of done for environments, auth, admin and RBAC, GDPR, legal pages, notifications, support, a machine API, billing, search and gamification. Use ONLY to decide whether a capability exists and meets the standard — scaffolding a new project, auditing what a project is missing or whether it is launch-, production- or GDPR-ready, or adding a capability it lacks. Not for work on existing code, styling, debugging, running scanners or test suites, or a project's own domain features.
---

# Platform Blueprint

What a project must have, by when, and with which guarantees. The rules live in the reference files, one per area.
With the optional `local/` overlay installed, `local/reference-map.md` and `local/pointers/` name working examples in
the owner's own projects. Where a project's `AGENTS.md` differs, the project wins.

Scaffold a new project (§2), audit one (§3), or build one capability (§4). An audit does not build: the owner decides
what comes next.

## 2. Scaffold

1. **Ask once for what you cannot work out:** name, domain, what the product is, which Tier-3 areas apply, and whether
   machine-generated content is part of it (`mapi.work`, `mapi.test-accounts` and the write half of
   `mapi.openapi-clients` apply only then). Tiers 0–2 are assumed; one that does not apply is `n/a` with a reason.
2. **Idiom:** a REST front controller with PDO, unless the owner says otherwise. Never mix idioms.
3. **Copy from `assets/`:** `env.example.template` → `.env.example`; `AGENTS.template.md` → `AGENTS.md`;
   `CLAUDE.template.md` → `CLAUDE.md`; `docs-skeleton/*` → `.docs/`; `platform-manifest.template.md` →
   `.docs/reference/platform-manifest.md`; `htaccess-deny.snippet` → `.htaccess` (adapt the directory list);
   `auditignore.template` → `.auditignore`; `audit-baseline.template.json` → `.audit-baseline.json`;
   `pre-commit.template.sh` → `.git/hooks/pre-commit` (executable); `ci-workflow.template.yml` →
   `.github/workflows/ci.yml` (fill every `<PLACEHOLDER>`). Add a `.gitignore` (`.env`, `.claude/`, `.aiexclude`,
   `.tmp/`, runtime directories).
4. **Build Tier 0.** The secrets test and the health endpoint are not optional. The staging lock, server-level deny,
   deploy keys, webhooks and vhosts are the owner's: put them in `.docs/owner-task.md`.
5. **Git:** `main` and `staging`, with the first commit on `staging`.
6. **Fill the manifest,** report it with the owner's actions, and stop. Higher tiers are built on request.

## 3. Audit

1. Check every id in §5 against §7 ("done means") of its reference file, by reading the code rather than the
   project's docs.
2. Mark each row `done`, `partial` (what is missing), `todo`, `deferred` (why) or `n/a` (why).
3. Rewrite `.docs/reference/platform-manifest.md` with an "Audit history" line. If it is split, that file stays the
   index and the rows live in `platform-manifest/`.
4. Write `.docs/reference/platform-audit-<YYYY-MM-DD>.md` and link it from that line: what blocks each tier, the most
   valuable gaps, and every §6 invariant the code breaks, with file and line. Move the previous report to
   `.docs/reference/archive/<YYYY-MM>/`.

## 4. Build

1. Read the reference file and the overlay's pointer, build in the project's own idiom, and test each invariant that
   can be tested. A capability that had only a design brief gets its paths recorded in the overlay once it ships.
2. A change to logging, retention, export or a provider updates the policy pages in the same phase.
3. Update the manifest row. Without a manifest, create it from the template, marked "partial: only the rows marked are
   attested", and leave what you have not checked as `todo`: an unchecked `done` is worse than an honest `todo`.

## 5. The inventory

Ids are stable: every manifest uses them, and §7 of one reference file defines each. These lines only name them.

### Tier 0 — before the first push to staging

[foundation.md](references/foundation.md)

| id | what |
|---|---|
| `env.secrets` | ignored `.env`, blank `.env.example`, first-run test |
| `env.environments` | local, staging, production; fail closed |
| `env.staging-lock` | tailnet only, `noindex` |
| `docs.layout` | `AGENTS.md`, `.docs/`, manifest |
| `http.deny` | private files unreachable over HTTP |
| `http.headers` | security headers, CSP |
| `release.versioning` | one version constant, busts caches |
| `db.migrations` | additive, ledger, lock, pre-dump |
| `db.backups` | scheduled, bounded, off-site copy |
| `test.battery` | one release gate, disposable database, CI |
| `ops.health` | public: up or down only; the rest behind a token |
| `mail.transport` | one sender; real mail only from production |

### Tier 1 — before the first real user

[identity.md](references/identity.md)

| id | what |
|---|---|
| `auth.core` | register, log in, log out, sessions |
| `auth.verify-email` | verified-address gate |
| `auth.password-reset` | forgot and reset |
| `auth.password-policy` | length floor; breach check none by default |
| `auth.remember-me` | split token |
| `auth.mfa` | TOTP, recovery codes |
| `auth.captcha` | Turnstile per surface |
| `auth.rate-limits` | per (ip, identifier), and a higher cap per ip |
| `account.profile` | profile and dashboard |
| `account.management` | email, password, MFA, sessions |
| `account.settings` | timezone, preferences, consent |

[admin.md](references/admin.md)

| id | what |
|---|---|
| `admin.panel` | one server-side gate |
| `admin.rbac` | permissions and ranks; nobody acts on an equal or higher rank |
| `admin.users` | find, suspend, set role, grant |
| `admin.settings` | whitelisted; operator secrets encrypted |
| `admin.kill-switches` | maintenance and features, each with its fail direction |
| `admin.audit-log` | append-only |
| `admin.dashboard` | server-computed figures |

[privacy-legal.md](references/privacy-legal.md)

| id | what |
|---|---|
| `privacy.consent` | no banner with only strictly necessary cookies |
| `privacy.export` | self-service, from the inventory |
| `privacy.deletion` | request, grace, scheduled sweep |
| `privacy.retention` | committed matrix and runner |
| `legal.pages` | terms, privacy, refund, licences, cookies |
| `legal.reconciliation` | policy and code change together |

[compliance.md](references/compliance.md)

| id | what |
|---|---|
| `privacy.third-party` | no outside host before consent |
| `privacy.analytics` | aggregate counters |
| `privacy.age-gate` | neutral age screen |
| `privacy.minors` | high-privacy defaults for everyone |
| `privacy.records` | register of purposes and parties |
| `privacy.rights` | correction, objection, withdrawal |
| `privacy.breach` | runbook, 72-hour clock, log |
| `privacy.signals` | Global Privacy Control |

[notifications.md](references/notifications.md)

| id | what |
|---|---|
| `notify.user` | inbox, badge, mark as read |
| `notify.admin` | the same, for current admins |
| `notify.email` | on, with an unsubscribe link |
| `notify.email-preferences` | manage link, one-click unsubscribe |

### Tier 2 — before public launch

[machine-api.md](references/machine-api.md)

| id | what |
|---|---|
| `mapi.credentials` | scoped, revocable, per environment |
| `mapi.gates` | switch, toggles, grants |
| `mapi.read` | tiered table allowlist |
| `mapi.schema` | fingerprint, migration ledger |
| `mapi.work` | claim, lease, submit; draft-only |
| `mapi.test-accounts` | temporary accounts, staging only |
| `mapi.ip-allowlist` | CIDR list per credential |
| `mapi.openapi-clients` | contract, CLI, MCP |

[support.md](references/support.md)

| id | what |
|---|---|
| `support.public` | guest tickets, verified first |
| `support.user` | ticket portal |
| `support.admin` | one queue for staff |
| `support.attachments` | validated, private, purged |

[foundation.md](references/foundation.md) has the first, [engagement.md](references/engagement.md) the second.

| id | what |
|---|---|
| `seo.core` | sitemap, robots, canonical, server rendering |
| `search.core` | `LIKE` first, `FULLTEXT` once measured |

### Tier 3 — where applicable

The manifest's profile line decides; `n/a` needs a reason. **`billing.*` needs `legal.pages` done first:** merchant
review and domain verification read `/terms`, `/privacy`, `/refund` and `/pricing` without JavaScript.

| id | what | reference |
|---|---|---|
| `billing.provider` | behind an interface; Paddle by default | [billing.md](references/billing.md) |
| `billing.plans` | plans as data, pricing page | billing.md |
| `billing.webhooks` | store, acknowledge, then work | billing.md |
| `billing.entitlements` | server-side, manual grants | billing.md |
| `billing.referrals` | reward on the first paid invoice, clawback | billing.md |
| `billing.renewal-terms` | renewal line, cancelling, withdrawal | billing.md |
| `auth.sso` | Google and Apple sign-in; **design brief only** | identity.md §6 |
| `support.email` | mailbox view; stores nothing, Delete moves to Trash | support.md §6 |
| `content.notice-action` | reports, takedowns, counter-notice | compliance.md |
| `game.xp-levels` | XP ledger, computed level | engagement.md |
| `game.achievements` | badges, awarded once | engagement.md |
| `game.streaks` | the user's own day | engagement.md |
| `teams.workspaces` | access by membership only, no implicit hold for the creator; owner, admin, editor, viewer under the rank rule; hashed, seat-capped invites; deleting a workspace hands its projects back | local overlay |
| `integrations.webhooks` | leased deliveries with claims; endpoint host matched exactly, never by substring; a malformed delivery id is repaired, not fatal; a failed enqueue never fails the action | local overlay |
| `pwa.service-worker` | network-first with `no-cache` fetches and server `no-cache` on JS and CSS, both; cache name in lockstep with the version; having none is a valid recorded decision | local overlay |
| `admin.i18n` | one complete language file, others overlay it per key; every new admin string is a key | local overlay |

## 6. Invariants that cross domains

The first thing an audit checks the code against. Other files cite the numbers, so they stay; gaps are items cut on
2026-12-23.

1. **One clock.** An expiry is written and read by the database's clock, never PHP's `date()` against `NOW()`. Two
   exceptions: a streak's day is the user's own day, and a retention cutoff counted in days may be computed in PHP and
   bound as a parameter. Tokens, leases, lockouts and verification windows get none.
2. **`TIMESTAMP` columns spell out `NULL` or `NOT NULL` and a `DEFAULT`. Booleans from a client are read strictly:**
   `!empty("false")` is true.
3. **Migrations are additive and idempotent.** One that can change existing data needs the owner's explicit approval
   and never rides the deploy hook.
4. **Advisory-lock names are server-wide.** Put the schema name in them, or staging waits on production.
5. **A test that runs first** fails on a real value in `.env.example`. Secrets resolve per environment and fail closed.
6. **Non-production is `noindex`,** and staging answers only on the tailnet, with its own database and secrets.
7. **A kill switch is read after the transport guards** (method, origin, CSRF, body size) **and before any domain
   refusal,** the machine API included. Each switch declares its own fail direction. Admins can still sign in during
   maintenance.
11. **Export and deletion read one inventory.** Anonymisation comes before deletion and throws when it fails.
13. **The machine API reads from a committed allowlist with explicit tiers, never a denylist.** Credential, session
    and secret tables are blocked, and `users` gives at most a count. **Machine content is draft-only:** nothing goes
    live without a person's approval.
14. **Policy and code change in the same phase.**
15. **Uploads and documents made for one user are served through an access check,** from outside the document root.
    Shared media named by content hash may sit inside it: that is by design.
16. **Using up a single-use thing** (reset token, recovery code, claim, invite seat) is one conditional write judged by
    its affected rows. Read-then-update was found in three separate codebases.
17. **Anything enforced lives in a committed file the code loads,** never only in prose: the copy in prose drifts.
18. **The master key lives in `.env`; operator secrets live encrypted in the database** and are edited in the panel
    (mailbox, provider keys, integration tokens). Each purpose has its own derived key, and the `.env` value is the
    fallback field by field. Plaintext in the database is the defect. (Owner, 2026-08-23.)
19. **No browser request to another host before consent,** except what an action the user asked for needs, on that page
    only and named in the records register.
20. **Every email carries a link to manage it,** appended by the one sender. The support mailbox has its own client,
    which adds it itself.
21. **No recurring price without its renewal terms,** from the same reader.

## 8. Maintaining this skill

- Run `python scripts/self_test.py` after an edit, or when a file the overlay points to moves.
- **The `description` above stays under 1,500 characters:** the skill listing cuts it at about 1,535.
- Everything needed lives in this folder. The shared files cite no URL, temporary document or repository.
- **A new capability** gets an id (`area.name`), a line in §5, a row in `assets/platform-manifest.template.md`, and its
  contract and §7 row in one reference file.
- **A brief that shipped:** add its paths to `local/reference-map.md` and `local/pointers/`, and drop the "design brief
  only" marker here and in the manifest template.
- **When a project contradicts a reference file,** the code is the evidence: fix the reference file.
