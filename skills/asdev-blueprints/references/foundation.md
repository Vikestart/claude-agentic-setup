# Foundation — platform contract

*Covers env.secrets, env.environments, env.staging-lock, docs.layout, http.deny, http.headers, release.versioning,
db.migrations, db.backups, test.battery, ops.health and mail.transport (Tier 0), and seo.core (Tier 2).*

## 2. The contract

Tier 0 exists before the first push to `staging`: staging is a real deployment from its first day. An id without an
entry here is covered by its row in §7 and the invariants; `env.environments` is invariants 2–4.

**env.secrets.** One accessor reads every secret, and it reads `$_ENV`, `getenv()` *and* `$_SERVER`. A value set by
Apache `SetEnv` arrives only in `$_SERVER`: one reader that bypassed the accessor could not see a required secret
that everything else found. A missing required secret throws, naming the key and never the value. The file holds
what the site needs to start (database login, master key) plus fallbacks; operator secrets are edited in the panel
and stored encrypted (`admin.md` invariant 13).

**env.staging-lock.** The staging vhost is bound to the private address (Tailscale), and the public address refuses
at connection level. Changing DNS alone locks nothing: name-based hosting keeps answering on the public address for
anyone who sends the hostname. The separate staging database is a second control, never a substitute.

**http.deny.** The layers, the directory list and the traps are in `assets/htaccess-deny.snippet`. A command-line
runner also carries its own `PHP_SAPI` guard, and the local dev router denies the same paths.

**release.versioning.** Where clients enforce a minimum version, that floor may never exceed the current version,
or every client loops between "update" and "still too old".

**db.migrations.** The deploy hook runs the migrator *after* the new code is live, so new code meeting the old
schema is the normal state of every deploy. Therefore:
- Everything the hook runs is additive and idempotent.
- A statement that can change or delete existing data needs the owner's approval and is run by hand on the server.
  The deploy hook never gets the data-change allowance. Only a fresh CI database does, because there every
  migration is pending.
- The whole run holds one advisory lock (invariant 8).
- A migration on a large or busy table is rehearsed first: on a copy of the production schema, on production's
  exact server version, timed, with the database suites run afterwards.

**db.backups.** Two streams: scheduled, and before every migration.
- A blank backup path means backups are *off*. Never guess a path: a dump holds every password hash and all
  personal data, and a guess can land in the docroot.
- Each stream has its own filename prefix, disjoint from the other, or each stream's pruning deletes the other's
  files.
- Write under a temporary name and rename once the dump's completion marker is present, so a cut-off file never
  looks usable.
- The database password goes in a 0600 options file, never on the command line.
- A copy leaves the server.

**test.battery.** The CI workflow and its traps are in `assets/ci-workflow.template.yml`.
- *Disposable database:* suites never touch the working schema or anything staging or production can reach. The
  connection details live in **process** environment variables, never in `.env`, so no ordinary request can pick
  them up. They are gone in a new shell, and the runner must then fail loudly (invariant 11). A marker table inside
  the disposable schema lets a session recover the values instead of guessing.
- *Release gate:* the full battery with `scope=full` in its summary, plus `audit_all.py --changed`, plus
  `audit_delta.py --since main` when the audit fails, to separate new findings from old ones. The pre-commit hook
  audits the staged index, not the tree, so another session's unfinished work does not block a commit. All of it
  calls the one `asdev-web-audit` copy; scanners are never copied into a project.
- *CI switched off* is a recorded state: `test.battery` becomes `partial`, with the reason, how to switch it back
  on, and the local full battery plus a live staging check as the gate meanwhile.

**ops.health.** The public tier says up or down and nothing more. Component states, job freshness and version sit
behind a token (invariant 15): `HEALTH_TOKEN`, or a read-only machine credential the project already has. Never a user
session, which an uptime monitor cannot hold.

## 3. Invariants

*Gaps in the numbers are items cut on 2026-12-23.*

1. **The secrets policy is a test that runs first in the gate, not a sentence.** Live credentials were once
   committed in a tracked `.env.example` while the audit stayed green, because no scanner can know a specific
   secret value. The test asserts two things: no live `.env` value appears in any tracked file, and every
   credential-shaped key in a tracked template is blank or a placeholder.
2. **The only fallback host in the code is loopback.** A default chosen by operating system once pointed at
   production, so a developer machine with a cut-off `.env` connected there and said nothing.
3. **Refuse to start when a Windows host opens the production schema.** This can be a hard stop because no server
   can trigger it. The general check that `APP_ENV` matches the schema only reports, at error level: a false alarm
   there would take the site down.
4. **A secrets directory scoped to one environment is authoritative.** If it exists but its `.env` cannot be read,
   refuse to start; never fall through to a neighbour. Staging was once handed production's `.env`, live payment
   keys included, and the only symptom was a CSRF error at login.
5. **Verify the staging lock by forcing the address, never in a browser:** `curl.exe --resolve <host>:443:<ip>`
   against the private *and* the public address. Once DNS points at the private one, a browser shows a working site
   while the public address may still serve everyone. (In PowerShell plain `curl` can be an alias without
   `--resolve`.)
7. **The data-risk detector is a backstop, not the control.** Its `UPDATE` pattern missed a migration with a `JOIN`
   between the table and `SET`. The control is the approval; the detector errs towards false alarms.
8. **Advisory-lock names are shared by the whole database server.** Append the result of `SELECT DATABASE()` to
   every name. A staging deploy once waited fifteen minutes on production's worker lock.
11. **A partial run must never look like a full one.** The summary prints `scope=full` or `scope=hermetic`, and
    missing disposable-database settings are an error: 19 suites were once skipped with exit code 0. Suites are
    found by glob, and those that need a database are *declared* in a manifest. A dependency scan only backs that
    up, and an undeclared suite it finds fails the gate: several suites that read the connection straight from the
    environment were taken for hermetic and "passed" without running, with the gate green throughout. A suite
    excused from CI carries a written reason.
15. **A late cron or failed sweep never turns the public health answer red.** That answer means "can serve
    requests", and an uptime monitor pages on it. Late jobs show in the token tier, where a job that has never run
    or is switched off is not an alarm either. Recording a heartbeat must not be able to break the job it records.
19. **Outside production, mail is logged and never sent.** Without that check, a tester who registers on staging,
    or an admin who answers a ticket there, mails a real person. Test that the check works. In production a failed
    mail never fails the action that caused it, and the From address is validated as one mailbox, because a line
    break in it becomes a new header.
20. **The Content-Security-Policy has exactly one emitter.** Two policies are enforced as their intersection, so a
    second one at the server breaks the first. Script hashes computed in a Windows checkout (CRLF) do not match the
    LF bytes production serves.
21. **Every `TIMESTAMP` column spells both `NULL`/`NOT NULL` and an explicit `DEFAULT`.** What is left out is
    decided by the server setting `explicit_defaults_for_timestamp`. With it off, the first bare column also gets
    `ON UPDATE CURRENT_TIMESTAMP`, so an `expires_at` moves on every update. More than a dozen columns differed
    between two of one project's databases while the migration ledger was clean; only a field-by-field schema
    comparison showed it.
25. **Start a disposable database instance detached** (PowerShell `Start-Process`) and confirm `SELECT VERSION()`
    before believing a red battery. One started with `nohup` from a tool call dies with that call, and the next run
    reports dozens of suites "not running", which looks like a mass regression. Never restart it during a run.
27. **One writer at a time on a disposable database.** Two sessions resetting the same one corrupt both runs, and
    the failures look like real regressions.
28. **Every CI job has a timeout, and CI runs the exact database version of the local rig and production.** Three
    hung runs rode GitHub's 360-minute default and burned over half a month's minutes.

## 5. Decision points

2. **Backup mechanism:** a `mysqldump` subprocess. Where none is allowed, a JSON export over an explicit list of
   content tables, never `users` or credentials.
4. **CSP:** enforced from day one on a new project. On existing pages, report-only until a sweep of every surface
   shows no violations.
5. **CSP script hashes:** computed per request when there is a service worker or development happens on Windows
   (invariant 20). A constant needs pinned line endings on every file it is computed from.
6. **Scheduled dumps:** on, even when the host makes nightly images; those are for disaster recovery. A project
   that settles for the host's backup records that in the manifest.
7. **Disposable database:** a throwaway *schema* on the local server, created and dropped by the runner. Use a
   second *instance* (own port, production's exact version) once a suite rehearses migrations, tests lock
   contention or depends on collations. Its runner refuses any data directory outside the repository's ignored
   scratch folder, so it cannot reach a real database.

## 7. Manifest rows

| id | tier | done means |
|---|---|---|
| `env.secrets` | 0 | git-ignored secrets file + tracked placeholder-only example, with an enforced test that no live value ever reaches a tracked file |
| `env.environments` | 0 | local/staging/production resolve to distinct databases via one explicit key that fails closed to loopback; no OS or hostname sniffing anywhere |
| `env.staging-lock` | 0 | staging answers only on a private network address; the public address refuses at the connection level even with a correctly-named `Host` header, verified by forcing the address |
| `docs.layout` | 0 | `AGENTS.md` (environments, deep-reference map, invariants) + a one-line `CLAUDE.md` pointer + a present `.docs/roadmap.md`, per the global `.docs/` workflow |
| `http.deny` | 0 | dot files and directories, non-public directories and the migration runner refuse over HTTP at two or more independent layers, each verified by disabling the layer above it |
| `http.headers` | 0 | baseline security headers + a CSP (report-only is acceptable initially) on every response; non-production sends `X-Robots-Tag: noindex` |
| `release.versioning` | 0 | one version constant bumped in lockstep with any client cache key; a minimum-version floor that can never exceed the current version |
| `db.migrations` | 0 | an idempotent, ordered, ledgered migration runner; any statement that can touch existing data takes an explicit, separately-approved path that the deploy hook never has |
| `db.backups` | 0 | a scheduled dump outside the docroot with bounded, disjoint-prefix retention and an off-site copy — or an explicit, recorded decision that host-level backup covers it instead |
| `test.battery` | 0 | a globbed suite set with a three-job CI workflow (timeouts, pinned server version, path-scoped `database` job) wired up and enabled; every run's scope printed in its own output; database-bearing suites declared and run only against a disposable target whose configuration lives in process environment; `.auditignore`, `.audit-baseline.json` and the delegating pre-commit hook in place |
| `ops.health` | 0 | a public liveness endpoint that says up or down and nothing more; component detail and version only behind a token |
| `mail.transport` | 0 | one `send()` function every outbound mail goes through; non-production never reaches a real inbox |
| `seo.core` | 2 | a generated (never hand-maintained) sitemap, `robots.txt`, per-page metadata, and non-production noindex, all sourced from the app's own route/page map |
