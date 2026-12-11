# The privacy and legal pass, for a project's chat

Paste the block into the chat of each live project (Nebulingo, Tilspire, Framvis, TSWDB, xampp-pulse,
tilspire-com; astole is retired). It audits and plans; it changes no application code. Written
2026-12-11.

```
FYI from the setup chat: asdev-blueprints has new privacy and legal rules, and the audit suite has a
new advisory scanner, third_party_audit.py. Re-read both rather than relying on memory. Please do an
audit pass: no application code changes.

1. Read asdev-blueprints SKILL.md (the new ids and invariants 19-21), references/compliance.md,
   notify.email-preferences in references/notifications.md and, if we sell subscriptions,
   billing.renewal-terms (references/billing.md 2.8).
2. Add a "hosts:" section to the committed .auditignore: our own hosts, then each outside host that
   an action the user asked for needs, indented, with the reason as a comment. Never list a host only
   to silence a finding. Exclude build output the scanner should not read.
3. Run: python $HOME/.claude/skills/asdev-web-audit/scripts/third_party_audit.py --max 0
   and judge each finding (it reads one line at a time: also check addresses built at run time or
   stored in the database).
4. Audit against the new ids and update .docs/reference/platform-manifest.md. Check especially:
   trackers or fonts from another host; a refund page promising less than 14 days; account deletion
   that leaves a subscription renewing; a recurring price without its renewal terms; an email without
   the link to manage it.
5. Put each gap on our roadmap with the priority you recommend, and ask me to confirm the order.
6. List what only I can do (for example: registering a US DMCA agent and renewing it every three
   years where users upload; an EU DSA representative, for a lawyer to confirm; whether CSAM reporting
   applies; DKIM signing both List-Unsubscribe headers).
```
