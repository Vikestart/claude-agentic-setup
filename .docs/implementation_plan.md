# Implementation plan — privacy and legal rules in the blueprints and the audit

**Goal:** every project, now and later, follows a written set of privacy and legal rules: age at
sign-up, no third-party requests without consent (except what an action the user asked for needs),
an unsubscribe or preferences link in automated email, renewal terms beside recurring prices, coarse
analytics only, a notice-and-takedown route for uploads, and the GDPR (and similar) duties
`privacy-legal.md` does not cover yet. The rules live where projects already look
(`asdev-blueprints`); the scanner flags what code can show.

**Decided (owner, 2026-12-10):**
- The six principles and "everything GDPR and similar laws need", as rules for all projects, even
  where none applies yet.
- Security, sign-in and receipt emails carry a "Manage email preferences" link, not a switch that
  turns them off; marketing email needs opt-in first and a one-click unsubscribe.
- One planned phase, written on Opus; a detached `opus-high-reviewer` review of the plan first
  (done 2026-12-10, see "Review").
- **Approved 2026-12-10** with the open decisions settled: §8's trigger-probe paragraph moves to a
  tracked `MAINTENANCE.md`; default minimum age 13; the scanner stays advisory until the projects
  have their allowlists. The owner's projects serve the whole world, the US included, so the US
  takedown agent registration (and its three-year renewal) is an owner action for **every** project
  that hosts user uploads.

## Scope
- In: `asdev-blueprints` contracts, invariants, manifest rows, `self_test.py` and the local reference
  map; one new advisory scanner; a paste-ready audit instruction for each project's chat.
- Out: changes to project code (each project's chat, from its own roadmap); a lawyer's review and any
  registration with an authority (owner); the brain phase's leftovers (roadmap, "Waiting").

## Steps
1. **Check the law first** (this chat has web search). Every legal duty the contracts state goes into
   a duties table in its reference file: the duty, the statute by name and section (the skill never
   cites URLs, SKILL.md §8), the date checked, and "unconfirmed" where no official source was found.
   Topics: COPPA as amended in 2025 (neutral age screen, compliance date); GDPR Art. 6, 7(3), 8, 12(6),
   15–22, 27, 28, 30, 33–35, 44–49; the UK Children's Code and the DSA's minor protection (under 18);
   ePrivacy, UK PECR, CAN-SPAM (postal address, 30-day opt-out life, 10 business days), RFC 8058;
   Consumer Rights Directive withdrawal (Art. 9, 16(m)) and the 2023/2673 withdrawal function
   (date, and Norway's transposition); ROSCA, the vacated FTC cancellation rule, California's
   automatic renewal law as amended by AB 2863; CIPA and pixel claims; DMCA §512 (agent, counter-
   notice, three-year renewal), DSA Arts. 11, 12, 14, 16, 17, Art. 17 of the copyright directive,
   18 U.S.C. 2258A; e-Commerce Directive Art. 5; CCPA/CPRA and Global Privacy Control.
2. **`references/privacy-legal.md`** (32.9 kB; split into a second file past ~45 kB):
   - `privacy.third-party`: no request from the browser to another host before consent, except
     **what an action the user asked for needs** (a captcha on a form, the payment provider's checkout
     script): loaded only on that page, each host in the records register with its reason, never
     blocked by a declined banner or the Global Privacy Control signal. Fonts, icons, scripts and
     styles otherwise self-hosted; maps, videos and other embeds behind click-to-load.
   - `privacy.analytics`: first-party, aggregate, cookieless (as now); never keystrokes, field
     contents, mouse paths, session replay, a third-party tracker, or email open pixels and
     per-recipient click tracking.
   - `privacy.age-gate`: a neutral age screen on **every** account-creation path (sign-up, SSO,
     invites, admin-created accounts): asks the birth year or age without showing the cutoff; a
     refusal sets a short-lived cookie so the form cannot be retried at once; only "confirmed at or
     above N" and the date are kept. The minimum is an admin setting, floor 13. Existing accounts are
     not re-gated. Says plainly that it screens and does not verify.
   - `privacy.minors`: for users under 18 where a project admits them: high-privacy defaults, no
     profiling or nudging (UK Children's Code, DSA).
   - `privacy.records`: a committed, machine-readable register (invariant 17): each purpose with its
     lawful basis, data and retention; each processor and "necessary" third-party host with its
     contract, location and transfer safeguard. Export, deletion and the privacy page read it.
   - `privacy.rights`: correction, objection and restriction beside export and deletion; consent
     withdrawn as easily as given; a request log with the one-month clock; identity checks
     proportionate (a signed-in user is not asked for ID); automated decisions (Art. 22) named for
     any AI feature.
   - `privacy.breach`: a runbook and a breach log: assess, notify the authority within 72 h where
     required, tell users when the risk is high, log every breach either way.
   - `privacy.signals`: Global Privacy Control honoured as an opt-out of the consented categories
     (not of the "necessary" class).
   - `content.notice-action`: notices for any illegal content, not only copyright: a report button on
     every public upload, a takedown queue in admin with an audit trail, a statement of reasons to
     the uploader, a counter-notice and restore path, a repeat-infringer rule, published contact
     points; terms that put the rights warranty on the user. Owner actions: the US agent
     registration and its three-year renewal; whether CSAM reporting duties apply.
   - `legal.pages` gains the operator's identity and contact details; decision points: an impact
     assessment, a UK or EU representative, when a project counts as "for children".
3. **`references/notifications.md`:** `notify.email-preferences`, scoped to **automated email to
   account holders and marketing** (guest support replies, hand-written mailbox replies and the
   deletion receipt are named exceptions):
   - every such email links to a preferences page that works signed out through a signed,
     single-purpose token valid at least 30 days; the page shows only a masked address, and its GET
     asks for a click (mail scanners open links);
   - marketing and digests: opt-in first, one-click `List-Unsubscribe` plus `List-Unsubscribe-Post`
     (a cookieless POST, so a written CSRF exception for that one endpoint), DKIM covering those
     headers, the sender's postal address, honoured at once;
   - a suppression list that outlives account deletion, with its own retention row;
   - security, sign-in and receipt emails link to the same page, which says why they stay on.
4. **`references/billing.md`:** `billing.renewal-terms`, for **recurring prices only**:
   - "Renews automatically until cancelled", with the renewal price and period, beside every
     recurring price, at checkout and in the confirmation email, all from the one plans reader;
   - express consent to the renewal terms, recorded; cancellation steps in the confirmation email;
     cancelling online, as easy as signing up;
   - the EU 14-day withdrawal right and the consent to start a digital service at once; the online
     withdrawal function if step 1 confirms its date;
   - which of these a merchant of record (Paddle) already carries, so projects neither repeat nor
     contradict its checkout.
5. **`SKILL.md`:** inventory rows for the new ids, and cross-domain invariants: no third-party
   request without consent except the "necessary" class; automated email carries the preferences
   link; renewal terms beside recurring prices. The file is at 27.5 of its 27 kB budget: §8's
   trigger-probe paragraph moves to a tracked `MAINTENANCE.md` beside `SKILL.md`, linked from §8, so
   it stays shared (open decision).
6. **Scanner `third_party_audit.py`, advisory** (non-blocking in `audit_all`; blocking only later,
   on the owner's word): stylesheets, fonts (`@import`, `@font-face`, CSS `url()`), scripts
   (`src`, ES `import ... from`, dynamic `import()`), iframes, preconnects and images from another
   host, and known session-replay and tracker hosts in any form. The allowlist and the project's own
   hosts come from a committed `hosts:` section in the project's `.auditignore`, so it travels with
   the repo. Its limits are stated in the skill: one line at a time; URLs built at run time or stored
   in a database stay review work. Unit tests; falsified.
7. **Manifest template, `self_test.py` and `local/reference-map.md`** (a row per new id, as
   `self_test` requires with the overlay installed); `self_test` green.
8. **Projects:** a paste-ready instruction for the Nebulingo, Tilspire, Framvis, TSWDB, xampp-pulse
   and tilspire-com chats: add their `hosts:` allowlist, audit against the new contracts, put the gaps
   on their own roadmap with the owner's priority; no code changes in that pass. Astole is skipped.
9. **Docs:** decision in `setup-architecture.md`, changelog line, FYI for running chats.

## Verification
- Every new or changed contract carries its duties table; the final review reads the text for any
  legal claim not in a table (a grep cannot find an untagged claim).
- Cross-contract check: a grep of `references/` for each outside host the blueprints recommend
  (Turnstile, Paddle, Gravatar and any other found) — each is either in the "necessary" class or
  removed. Expected: none left unclassified.
- `self_test.py` green with the overlay installed.
- `third_party_audit.py`: unit tests for each form, the allowlist, the project's own host and
  same-host cases, and that it is not blocking; a mutations file (`falsify/third-party.spec`), each
  RED for the right reason.
- The scanner run read-only on the six projects: findings counted and reported, nothing written there.
- `install/test_setup.py` (rule budgets), `verify.py`, `doc_hygiene.py`, `audit_all.py --changed`.
- Ends with a detached `opus-high-reviewer` review of the built work (privacy is sensitive).

## Subagents
None for building: one writer keeps the legal judgement in one place. Reviews: `opus-high-reviewer`
(Opus 5.5) on the plan (done) and on the built work before it is pushed.

## Release
This repo: commit and push to `main`. Projects: nothing written from this chat.

## Review (opus-high-reviewer, 2026-12-10)
Taken in: the "necessary" third-party class (Turnstile and checkout would otherwise break sign-up and
payment for anyone declining consent); the scanner advisory first with a committed allowlist (it
would have blocked every project's gate, its rules file being git-ignored); email scope, RFC 8058,
CSRF exception, scanner-safe GET, DKIM, CAN-SPAM, suppression list; renewal terms for recurring
prices only, withdrawal right, California consent, ROSCA, merchant of record; a neutral age screen on
every account path and protections for 13–17; notice-and-action for all illegal content; operator
identity, representative, pixels, consent withdrawal, Art. 22, proportionate ID checks; statutes
cited by name, not URL; the reference-map rows; MAINTENANCE.md instead of `local/`. Changed: the
recommended default age (16 would have refused 13–15-year-olds where the law allows 13).

## Review of the built work (opus-high-reviewer, 2026-12-11): how each finding gets fixed
Numbers as in [task.md](task.md) step 9. All paths under `skills/`.
1. `billing.md` §2.8 `/cancel`: every field but the email is a choice; mail to an unmatched address is
   a fixed template without the free-text reason; limit sends per recipient and per IP; no captcha
   (a barrier under § 312k); the visitor can save the declaration on screen.
2. Add `resumeSubscription()` (seventh method; Paddle: PATCH `scheduled_change: null`, pending
   cancellations only, checked 2026-12-11). Withdrawing a deletion calls it; the "was it you" email
   links it. A failed provider cancel is retried, an admin told, deletion waits. A paying team
   owner's cancel or deletion tells the members. Also `privacy-legal.md` §2.3 and the manifest row.
3. §2.6: cancelling is ours (§2.8); only payment method and invoices go to the portal.
4. A match is cancelled at period end at once; cause or a chosen date also goes to the admin queue and
   the confirmation says an earlier end is being reviewed.
5. `compliance.md` DSA 28 row: platforms "need not" collect data to find out age.
6. Duties row "captcha as strictly necessary", level U; `identity.md` decision row: Turnstile;
   reCAPTCHA v3 only after consent.
7. `notifications.md`: the link switches off, never switches marketing on (that needs sign-in; no
   Undo that opts back in to marketing).
8. Notice form: name and email optional for child sexual abuse reports (DSA Art. 16(2)(c)).
9. ePrivacy / EDPB rows: "L (scope only)" in `compliance.md` and `notifications.md`.
10. Scanner: `ws(s)://`; XHR `.open`; any quoted font-service address; import-map `.js` values in
    markup; every `srcset` candidate; skip userinfo before the host; trackers only in a URL, a quoted
    string or a CSP line, not in `<a>` tags or prose; a `hosts:` entry must look like a host, else it
    stays a path (`_common.py`).
11. A test case and a mutation for each branch the review named.
12. `asdev-blueprints/SKILL.md` back to LF (`crlf.py --lf`; it was LF at 89a91e7).
13. `compliance.md` SSO: the age question only when a new account is being made.
Then: tests, falsify, `verify.py`, commit, push; walkthrough; roadmap "Now" line; final report.

## Residual risks
- This is not legal advice; laws differ by country and change. Each duty carries its source and date
  so a stale one can be found; a lawyer's read before relying on it is the owner's call.
- The scanner misses URLs built at run time or stored in a database; the contract names them as
  review work.
- An age screen can be lied to; the contract says so rather than claiming verification.

## Open decisions
- **Decided (owner, 2026-12-10, "I agree"), supersedes the age-gate bullet in step 2:**
  `privacy.age-gate` takes Nebulingo's L1 age check (merged to its staging 2026-12-10;
  `.docs/reference/accounts.md` there, § The age check at sign-up) as the reference: month and year
  selects listing every year from this one back (neutral), on both the password and the SSO door
  (asked again on the SSO completion screen if the answer was lost on the way); **nothing about the
  answer is kept**, not even "confirmed at or above N" (replaces the plan's line); a signed cookie
  holding only when a block began, its length an admin setting where lowering it or 0 frees blocked
  browsers; admin-made and test accounts exempt. The GDPR Art. 8 gap is closed by the minimum, not a
  stored flag: a project that offers anything consent-based (a marketing opt-in) sets its minimum to
  16, as Nebulingo does; 13 stays the floor for a project with none. Minors' defaults (no profiling,
  no nudging) apply to every account. Step 3 reads Nebulingo's `wip/l2-unsubscribe` (its /email
  page) the same way before writing `notify.email-preferences`.
- Model: done, the owner switched this chat back to Opus 5.5 (2026-12-10).
- **Built differently from step 3 as written (2026-12-10), following Nebulingo's L2 /email page:**
  *every* email carries the footer, so there are no named exceptions (mail with no account behind it
  links to the plain preferences page); the token does not expire (bound to the secret and base URL),
  which meets CASL's 60 days; always-sent kinds carry no `List-Unsubscribe` header. Step 2's contracts
  went into a new `references/compliance.md`, since `privacy-legal.md` would have passed ~45 kB.
- Later: whether the scanner becomes blocking, once the projects have their allowlists.
- Step 4 was written on Sonnet 5.5 at high effort (the owner switched models, 2026-12-11); the closing
  Opus review covers it.
- **Owner's call, a default is written in billing.md §5 meanwhile:** (a) the signed-out cancel page
  applies at the period's end and tells the account holder, so someone who knows a subscriber's email
  can end the renewal, visibly and reversibly; (b) a monthly plan sends its own yearly reminder to
  California buyers, since Paddle's skip terms under 180 days (a lawyer decides whose duty it is).

Step 1's other findings go into steps 2–4 as written in
[privacy-legal-sources.md](reference/privacy-legal-sources.md), "What step 1 changes in the plan".
