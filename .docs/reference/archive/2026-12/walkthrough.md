# Walkthrough — Privacy and legal rules in the blueprints and the audit (2026-12-11)

## What was built

- **Rules** in `asdev-blueprints`: a new `references/compliance.md`, `notify.email-preferences`,
  `billing.renewal-terms` (billing §2.8), eleven new capability ids and invariants 19–21. Each legal
  duty sits in a table with its source, date checked and confidence level
  ([sources](reference/privacy-legal-sources.md)).
- **Scanner** `third_party_audit.py` (advisory): browser requests to other hosts and tracker hosts;
  each project lists the hosts it accepts under `hosts:` in its committed `.auditignore`.
- **For the project chats:** [the paste-ready audit instruction](reference/privacy-legal-project-pass.md).

## How it was verified

- Detached `opus-high-reviewer` reviews of the plan and of the built work; all 13 findings on the
  built work were accepted and fixed.
- Scanner: 11 tests; `falsify/third-party.spec` 24/24 RED for the right reason.
- `self_test.py` 110 checks, 0 failures, 7 warnings (the overlay's paths to Nebulingo files not on
  this machine's checkout among them); `install/verify.py` 34/34; `install/test_setup.py` OK; gate 0
  blocking.
- Scanner run read-only on the six projects. Nothing was written in any of them.

## Worth knowing

- The rules (steps 2–4) were pushed before the closing review; its fixes followed the same day.
- Not legal advice. Claims marked unconfirmed or secondary in the sources file need a lawyer before
  anyone relies on them.
- The scanner reads one line at a time: addresses built at run time or stored in a database are
  review work.
