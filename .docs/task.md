# Tasks — privacy and legal rules in the blueprints and the audit

The plan is [implementation_plan.md](implementation_plan.md). Written 2026-12-10; waiting for the
detached plan review (done 2026-12-10, taken in) and the owner's approval (2026-12-10). Next: step 4
(`billing.md`). Steps 2–3 committed, with the parts of 5 and 7 they need, so `self_test` stays green.

- [x] Plan review (`opus-high-reviewer`), findings taken in
- [x] Owner approval (decisions in the plan's "Decided")
- [x] 1. Check the law: sources and dates for every claim
      ([privacy-legal-sources.md](reference/privacy-legal-sources.md))
- [x] 2. New `references/compliance.md` (nine contracts with duties tables; `privacy-legal.md` would
      have passed ~45 kB); `privacy-legal.md` gains the pointer, operator identity and two decisions
- [x] 3. `notifications.md`: `notify.email-preferences`, modelled on Nebulingo's L2 (merged to its staging)
- [ ] 4. `billing.md`: renewal terms and cancellation
- [ ] 5. `SKILL.md`: inventory rows and invariants, within budget. Done: `MAINTENANCE.md` holds the
      trigger-probe paragraph; rows for the ten new ids; invariants 19 (third party) and 20 (email
      link); 27,270 of 27,648 bytes. Left: the `billing.renewal-terms` row and its invariant
- [ ] 6. Advisory scanner `third_party_audit.py`, allowlist in `.auditignore`, tests, falsified
- [ ] 7. Manifest template, `self_test.py`, `local/reference-map.md`. Done for the ten ids; left:
      `billing.renewal-terms`, and prefixing the L1/L2 paths in the map with `nebulingo/` once this
      machine's Nebulingo checkout has them (they are on its `origin/staging`; unprefixed, they are
      `self_test` warnings rather than failures)
- [ ] 8. Paste-ready audit instruction for the project chats
- [ ] 9. Docs, detached review of the built work, commit and push
