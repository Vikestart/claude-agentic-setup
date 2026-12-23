---
name: asdev-web-audit
description: The Python scanners for the owner's web projects (security, markup and debug leftovers, accessibility, broken assets, unused CSS, third-party requests) and the gate that runs them. Use for an audit or readiness check, and for the gate before finishing a larger web change or a release.
---

# Web audit

Plain Python 3. These are pattern scanners: a clean run means nothing obvious matched, not that the
code is safe, so still read the SQL and the escaping you write.

```powershell
python "$HOME\.claude\skills\asdev-web-audit\scripts\audit_all.py" --path <project-dir> --changed
```

`--changed` covers files that differ from `HEAD` plus untracked ones, `--since main` a whole branch,
`--staged` the index. Without one of them a mature project buries your findings under old ones.
`-q` prints counts, `--advisory` the non-blocking findings in full, `--max 0` everything. Exit 1 means
blocking findings.

**When it fails, first see what you introduced:** `audit_delta.py --path <project-dir>` (`--since main`
for a branch) reports NEW / FIXED / PRE-EXISTING and exits 1 only on NEW. `git commit --no-verify` is
fine once it shows zero new; say so in the commit message.

**Fix the cause, not the finding.** If the flagged line is right, leave it. A lasting exception gets one
entry in the project's `.audit-baseline.json` (exact scanner, rule, file and line, with a written
reason); `.auditignore` is for whole paths. Never delete files or change vendored code on a scanner's
word.

## What runs

**Blocking:** `syntax_check` (`php -l`, `node --check`), `security_audit`, `lint_rules` (markup, split
icons, debug leftovers), `convention_audit` (plus `local/project-rules.json` where it exists), `a11y_audit`,
`link_checker`, and the owner list's missing-item check.

**Advisory:** `unused_css_detector` (cannot see class names built at run time; check the JS before
deleting) and `third_party_audit` (browser requests to other hosts; accepted hosts go under `hosts:` in
`.auditignore`).

Two rules need judgement:
- `XSS_DOM` cannot tell a trusted render helper from user data. Expect a few false positives.
- `SQL_INJECTION` also flags whitelisted identifiers (`FROM {$table}` behind an `$allowed` map) and
  int-cast values. Confirm the guard is there; don't weaken the rule.

## Other tools (`--help` has the flags)

- `crlf.py` reports line endings and `--fix` writes them. It does not read `.gitattributes`: keep
  `eol=lf` paths out (checksummed migration SQL, `*.sh`).
- `owner_tasks.py` closes items on the owner's list on their word (`--done`, `--drop`, `--ticked`), and
  `--inbox` shows what they answered in the dashboard.
- `brain.py setup | check` sets up and checks a project's `.docs/brain/`.
- `falsify.py --suite "<cmd>" --mutations <spec>` is optional, for a guard whose failure would be
  costly: it reverts the guard and shows that the suite notices. `--check` only tests that the spec's
  anchors are unique. One run at a time per `--cwd`, since runs share a recovery file. The spec:

```
@@@ includes/auth.php
name: admin gate
expect: non-admin reached the admin page
<<<<<<< OLD
if (!$user->isAdmin()) {
======= NEW
if (false) {
>>>>>>> END
```
