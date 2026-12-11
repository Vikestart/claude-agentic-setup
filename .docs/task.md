# Tasks — privacy and legal rules in the blueprints and the audit

The plan is [implementation_plan.md](implementation_plan.md). Written 2026-12-10; waiting for the
detached plan review (done 2026-12-10, taken in) and the owner's approval (2026-12-10). Next: step 9's
detached review of the built work (commits after 89a91e7), then fixes, the walkthrough and the push.

- [x] Plan review (`opus-high-reviewer`), findings taken in
- [x] Owner approval (decisions in the plan's "Decided")
- [x] 1. Check the law: sources and dates for every claim
      ([privacy-legal-sources.md](reference/privacy-legal-sources.md))
- [x] 2. New `references/compliance.md` (nine contracts with duties tables; `privacy-legal.md` would
      have passed ~45 kB); `privacy-legal.md` gains the pointer, operator identity and two decisions
- [x] 3. `notifications.md`: `notify.email-preferences`, modelled on Nebulingo's L2 (merged to its staging)
- [x] 4. `billing.md` §2.8 `billing.renewal-terms` (2026-12-11), with a sixth provider method, the
      refund default raised from 7 to 14 days, and deletion cancelling the subscription first
- [x] 5. `SKILL.md`: rows for the eleven new ids, invariants 19–21, `MAINTENANCE.md`
- [x] 6. Advisory scanner `third_party_audit.py`, `hosts:` in `.auditignore`, 8 tests, 12 mutations RED;
      run read-only on the six projects
- [ ] 7. Manifest template, `self_test.py`, `local/reference-map.md`. Done for all eleven ids; left:
      prefixing the L1/L2 paths in the map with `nebulingo/` once this machine's Nebulingo checkout
      has them (they are on its `origin/staging`; unprefixed, they are `self_test` warnings rather
      than failures)
- [x] 8. [Paste-ready audit instruction](reference/privacy-legal-project-pass.md) for the project chats
- [ ] 9. Docs (decision and changelog done), detached review of the built work, fixes, push
