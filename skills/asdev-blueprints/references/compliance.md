# Privacy and legal duties

Covers `privacy.third-party`, `privacy.analytics`, `privacy.age-gate`, `privacy.minors`, `privacy.records`,
`privacy.rights`, `privacy.breach` and `privacy.signals` (Tier 1), and `content.notice-action` (Tier 3). Consent,
export, deletion, retention and the legal pages are in [privacy-legal.md](privacy-legal.md).

## 1. Scope and timing

**These rules hold for every project, including where no law applies yet** (owner, 2026-12-10). The projects
serve the whole world, the US included, and one strict rule is cheaper than a variant per country.

**Not legal advice;** a lawyer's read is the owner's call. Each contract ends with its duties. Everything was
checked **2026-12-10**, unless a row gives a later date. Levels, for how well each is established:
- **L**: read in the law's or the authority's own text;
- **C**: read in an unofficial copy of the text;
- **S**: summaries only;
- **U**: not checked, so never state it to a user as law.

## 2. The contract

### 2.1 `privacy.third-party`

**The browser sends no request to another host before consent.** The one exception is the **necessary class**: what
an action the user asked for needs, such as the captcha on the form being sent, the payment provider's script on
the checkout page, or an SSO provider's script on the sign-in page. It is:
- loaded only on the page whose action needs it, never site-wide;
- named with its reason in the records register (2.5) and in `.auditignore` `hosts:`;
- **never blocked by a declined banner or a privacy signal:** that would break sign-up and payment for everyone who
  said no;
- disclosed as necessary on the privacy page, not asked about.

**A product others install** lists in `hosts:` only the hosts every install contacts. A host behind an optional
feature stays unlisted, so the scanner (advisory) keeps naming it.

- **Fonts, icons, scripts and styles are self-hosted,** with their licences on the licences page. Another host
  would get every visitor's IP address.
- **Embeds** (maps, videos, social posts) are click-to-load: a placeholder names the host and nothing is fetched
  before the click, which is consent for that one embed.
- **Images and avatars from another host** are copied or proxied, hashed-email avatar services included: each
  lookup tells that host who is reading the page.
- **Not covered:** ordinary links and SSO redirects, which are navigation, and server-to-server calls, whose
  processors belong in the register.
- **The CSP enforces it:** `default-src 'self'`, plus the necessary hosts on the pages that need them
  (`http.headers`). The scanner `third_party_audit.py` (`asdev-web-audit`) reads one line at a time, so it misses a
  URL built at run time or stored in the database.

| Duty | Law | Level |
|---|---|---|
| Storing or reading anything on the device needs consent unless strictly necessary; covers pixels and tracked links | ePrivacy Directive Art. 5(3); EDPB Guidelines 2/2023 | L (scope only) |
| A captcha is strictly necessary for the form it protects, so it loads there without consent | ePrivacy Directive Art. 5(3) | U |
| Norway: cookie consent to the GDPR standard since 1 January 2025; refusing as easy as accepting | ekomloven § 3-15 | S |
| UK: analytics-only and appearance cookies exempt since 5 February 2026 (this contract stays stricter) | Data (Use and Access) Act 2025 | S |

### 2.2 `privacy.analytics`

**Allowed:** first-party, aggregate, cookieless counters such as `(day, path, referrer_host, count)`, product
events included. With no identifier, IP address or cookie there is nothing to consent to or erase. Rate-limit the
beacon and reduce the path to a known set.

**Never, in any form** (owner):
- keystrokes or field contents, even unsent ones;
- mouse movement, scroll maps, heatmaps or session replay;
- fingerprinting;
- a third-party advertising or cross-site tracking pixel;
- open pixels in email, or per-recipient click tracking (a redirect link carrying the recipient's id).

**A third-party analytics tag is off by default.** The owner may choose one for a site they run: it loads only
after consent, is named in the register and on the manifest row, and records nothing on the list above. A product
others install adds none itself; a site's admin may, held until consent.

**Client error reports** carry message, file, line and version only: no query strings, which can hold tokens, and
no field values.

**A per-user event history is personal data:** it needs a basis in the register, a retention row, and a place in
the export and erase inventories.

| Duty | Law | Level |
|---|---|---|
| California wiretap suits over site tracking continue; from 2027 only the state may sue over "pen register" tracking | Penal Code § 631; SB 690 (signed 30 September 2026) | S |

### 2.3 `privacy.age-gate`

**One check, inside the one registration gate** that every account-creating path calls: password sign-up, SSO's
new-account step, invites, and any door added later. It runs after "registration open" and before the captcha.
Accounts made by an admin or by tests are exempt.

**The question: month and year of birth, as two selects.**
- Years run from this year back about 120. No default, no preselected value, and nothing that shows or hints at the
  cutoff.
- In the birth month the birthday counts as not yet reached.
- A missing, partial, future or impossible date is a field to correct.
- A date under the minimum gets one neutral refusal ("Sorry, you can't create an account yet.") that ends the
  attempt and never says why or what age would pass.

**SSO.** Only new accounts are asked; neither the question nor a block ever stops someone signing in. A button that
only registers asks before the hop to the provider; one that does both asks on the completion screen, once the
account turns out to be new. An answer given before the hop travels in session storage, short-lived and deleted
when read; when it is missing, ask again.

**Nothing is kept:** not the date, not "confirmed at or above N" (it proves nothing, and later gets treated as
verification), and no row, log line or counter for a refusal. A test checksums the tables and the error log around
a refused attempt on every door.

**The block after a refusal** only stops an instant retry; clearing cookies ends it.
- It is a signed `__Host-` cookie, HMAC under a subkey of its own server secret, `AGE_GATE_SECRET`.
- It holds only when the block **began**. Its length is the admin setting as it reads **now**, so lowering it
  shortens every running block and 0 ends them all.
- While it runs, every date is refused.
- With no secret, or 0 hours, no block is set and the refusal still holds.

**Settings** (`admin.settings`): minimum age 13–21, default 13; block length 0–168 hours, default 24. An unset or
malformed value reads as its default, never as "no check".

**The minimum is 16 when the project offers anything consent-based** (a marketing opt-in, say): below 16 the GDPR
wants a parent's consent for that.

**Existing accounts are not re-gated.** The privacy page says this is a screen, not verification, that the question
is asked and nothing is kept, and lists the block cookie as strictly necessary.

| Duty | Law | Level |
|---|---|---|
| Age questions are neutral: no default age, nothing that invites lying | 16 CFR 312 as amended 2025; FTC COPPA FAQ | L |
| A cookie to stop going back and answering again is recommended by FTC staff | FTC COPPA FAQ | L |
| Amended COPPA Rule compliance date 22 April 2026 | 16 CFR 312 as amended 2025 | S |
| A child's own consent counts from 16; member states may lower it to 13 | GDPR Art. 8 | L |
| A mixed-audience service may tell ages apart; one directed at children needs parental consent, not just a refusal | FTC COPPA FAQ | L |
| Australia: age-restricted social media must keep under-16s out (since 10 December 2025) | eSafety Commissioner | L |
| Brazil: self-declared age is not enough for adult content (in force 17 March 2026) | Law 15.211/2025 | S |

### 2.4 `privacy.minors`

**These defaults apply to every account,** since nothing stored tells a minor's account apart.
- **High privacy by default.** A profile is private and unsearchable until the user opens it, activity is not
  listed publicly unless the user turns that on, and location is off.
- **No profiling** for advertising or recommendations beyond the user's own data in the product. No profiled ads at
  all.
- **No nudging toward less privacy:** nothing pushes a user to share more, weaken a setting, or stay longer than
  they chose. Engagement features (streaks, reminders) say what they do and can be switched off. Reminders by email
  or push are opt-in.
- **Plain language** a teenager can follow, shown where the choice is made.

| Duty | Law | Level |
|---|---|---|
| Under 18: high privacy by default, profiling off, no nudging | ICO Age Appropriate Design Code (Children's Code) | L (in force since: U) |
| Platforms accessible to minors: protect them, no profiled ads to minors, they need not collect extra data just to find out age | DSA Art. 28; Commission guidelines 14 July 2025 | L |
| DSA Art. 28 does not bind micro or small enterprises | DSA Art. 19 | L |

### 2.5 `privacy.records`

**A committed, machine-readable register the code loads,** for example `config/privacy-register.json`. It is the
one source for hosts, processors and purposes.

**Purposes,** each with: id and plain description; lawful basis (contract, legitimate interests with a one-line
balancing note, consent, or legal obligation); data categories and whose data it is; its retention row
(`privacy.retention`); recipients.

**Parties** (each processor, independent controller and necessary third-party host), each with: role and purpose;
data shared; processing location; transfer safeguard (adequacy, the EU–US Data Privacy Framework, standard
clauses); where the signed processor agreement is kept, never the document itself; the host names it serves the
browser from.

**Read by** the privacy and subprocessors pages (`legal.pages`), the export's opening note, `legal.reconciliation`,
and **a test that fails when:**
- a host in `.auditignore` `hosts:` is absent from the register;
- a party lacks a location or safeguard;
- a purpose lacks a basis or retention row.

| Duty | Law | Level |
|---|---|---|
| A record of processing; the under-250-staff exemption is lost when processing is not occasional (accounts are not occasional) | GDPR Art. 30 | L |
| Lawful bases | GDPR Art. 6 | C |
| Processor contract; transfers outside the EEA need adequacy or safeguards | GDPR Arts. 28, 44–46 | C |
| EU–US Data Privacy Framework in force; an appeal is pending (C-703/25 P) | Decision (EU) 2023/1795 | S |

### 2.6 `privacy.rights`

- **Correction.** Every field the user gave is editable in settings. A dispute over derived data is a request.
- **Objection and restriction.** Objection to direct marketing is absolute and takes effect at once: unsubscribing
  *is* that objection. Objection to legitimate-interest processing, and restriction, go through the request log.
  Restriction is a flag that stops everything except storage.
- **Withdrawing consent** is as easy as giving it: the same place, no more steps. Settings lists every
  consent-based item with its switch.
- **Automated decisions.** A feature that decides something with legal or similarly significant effect purely by
  machine (an automated moderator suspending an account, say) is named on the privacy page, offers review by a
  person, and can be contested. An AI feature that only suggests is disclosed as processing.
- **A request log in admin,** with its own retention row: received, type, identity check, due date, any extension,
  outcome, closed. The due date is one month from receipt, on the database clock. An extension of up to two more
  months is told to the person within the first month, with the reason.
- **Identity checks are proportionate.** A signed-in request needs none. An emailed one is answered at the
  account's address. Ask for more only when there is real doubt, and never routinely for an ID document.
- **The channel** is published, free, and works without an account.
- **A complaints route about data use** (an electronic form will do), acknowledged and answered.
- **The privacy page names the right to complain to a data protection authority.**

| Duty | Law | Level |
|---|---|---|
| Answer within one month; two more if complex, saying so within the first | GDPR Art. 12(3) | L |
| Extra identity proof only when there is real doubt | GDPR Art. 12(6) | C |
| Withdrawing consent as easy as giving it; correction, restriction, portability, objection (absolute for direct marketing); automated decisions | GDPR Arts. 7(3), 16, 18, 20–22 | C |
| UK: a data protection complaints procedure (from 19 June 2026) | Data (Use and Access) Act 2025 s.103 | S |
| The acknowledgement period for UK complaints | Data (Use and Access) Act 2025 | U |
| The privacy notice names the right to complain to an authority | GDPR Art. 13 | U |

### 2.7 `privacy.breach`

**A runbook** in `.docs/reference/`, written before it is needed. It names the authority, the owner's contact for
it, and who decides when the owner cannot be reached.
1. **Contain.**
2. **Assess:** what data, whose, how many people, and the likely harm.
3. **Decide.** Notify the authority **within 72 hours of becoming aware**, on the database clock, unless the breach
   is unlikely to put anyone at risk. Tell the people affected without undue delay when the risk to them is high.
4. **Log** it, whatever was decided.

**The breach log** (committed, or an admin table with a retention row) records every breach, notified or not: when
it was found, what happened, the data and people affected, the consequences, what was done, and the decision with
its reason.

| Duty | Law | Level |
|---|---|---|
| Notify the authority within 72 h unless unlikely to result in a risk | GDPR Art. 33(1) | L |
| Document every breach, notified or not | GDPR Art. 33(5) | C |
| Tell the people affected when the risk is high | GDPR Art. 34 | C |

### 2.8 `privacy.signals`

**Global Privacy Control** (`Sec-GPC: 1`, or `navigator.globalPrivacyControl`) counts as declining every consented
category, before any banner is answered, and the banner or privacy page shows that it was honoured. Do Not Track is
treated the same way.
- Only the visitor's own explicit choice on the site overrides it, for that site.
- It never touches the necessary class.

These projects are below California's thresholds today. The rule holds anyway (section 1).

| Duty | Law | Level |
|---|---|---|
| California: honour opt-out preference signals and show they were processed (from 1 January 2026) | 11 CCR § 7025 | S |
| CCPA applies above $28,488,750 yearly revenue (2027–2028; $26,625,000 for 2025–2026; adjusted every two years), 100,000 consumers, or half of revenue from selling data (revenue read 2026-12-23) | Cal. Civ. Code § 1798.140; CPPA adjustment table | L (revenue), S (rest) |

### 2.9 `content.notice-action`

**Applies wherever users upload or publish content that others can see;** otherwise `n/a` with that reason. Notices
cover any illegal content, not only copyright.

- **Upload terms.** The uploader warrants they hold the rights and grants a licence to host. The terms state the
  moderation rules, including any automated tools. The upload form states the rule in one line, where the file is
  chosen.
- **Notice form.** A report button on every public item opens it, and it works signed out (captcha and rate limit,
  as `support.public`). It asks why the content is illegal, its exact location, the notifier's name and email, and
  a statement of good faith. Name and email are optional for a report of child sexual abuse material (DSA Art.
  16(2)(c)). A copyright notice adds the work claimed and a statement, under penalty of perjury, that the notifier
  is the owner or acts for them. The notifier gets a receipt, and later the decision.
- **Takedown queue in admin.** Each notice has a status, a decision, its reasons and the deciding person; every
  action writes an `admin.audit-log` row. Content under a credible notice is **hidden, not deleted**, until
  decided, so a wrong takedown can be restored.
- **Stay-down.** A removed file's hash is stored alone, linked to no notice, uploader or account (linked, it can be
  personal data), so the same file cannot be uploaded again. Exact copies only.
- **Statement of reasons to the uploader:** what was restricted, the facts, whether a machine decided, the law or
  term relied on, and how to contest it.
- **Counter-notice and restore.** The uploader can contest. For copyright, a valid counter-notice goes to the
  claimant, and the content comes back after 10–14 business days unless the claimant reports a lawsuit.
- **Repeat infringers.** The terms state a policy (accounts ended after a set number of upheld notices). It is
  enforced, and users are told of it.
- **Threats to life or safety** are reported to the authorities.
- **Contact points:** one for authorities and one for users, both electronic, published, and stating their
  languages.

**Owner actions** (`.docs/owner-task.md`):
- **A US designated agent.** Register it with the Copyright Office and renew it every three years, or the safe
  harbour lapses.
- **An EU legal representative (DSA Art. 13)** for a provider with no EU establishment that hosts content for users
  in the EU. A Norwegian operator counts as outside until the DSA enters the EEA. A lawyer confirms.
- **Whether child sexual abuse material reporting duties apply.** There is no duty to monitor, but on actual
  knowledge the material is reported and preserved for a year.

| Duty | Law | Level |
|---|---|---|
| Every hosting service, any size: contact points, moderation rules in the terms, an electronic notice mechanism with the listed fields, receipt and decision to the notifier, a statement of reasons, threats to life reported | DSA Arts. 11, 12, 14, 16, 17, 18 | L |
| A legal representative in the EU for a provider established outside it | DSA Art. 13 | L |
| Norway has not taken the DSA into the EEA | — | S |
| US safe harbour: a public, registered agent; counter-notice and restore after 10–14 business days; a repeat-infringer policy told to users | 17 U.S.C. 512(c), (g), (i) | L |
| The agent registration lapses after three years | 37 CFR 201.38 | S |
| Report child sexual abuse material on actual knowledge; no duty to monitor; preserve one year | 18 U.S.C. 2258A | L |
| The upload-filter duty binds only large for-profit content-sharing services, not these projects | Directive 2019/790 Arts. 2(6), 17 | L |

## 3. Invariants

Gaps in the numbers are items cut on 2026-12-23; their rules are in section 2.

9. **Every legal duty carries its law, level and check date.** Two dates had already moved between plan and check:
   Canada's unsubscribe life was 60 days, not 30, and the EU withdrawal button applied from June 2026.

## 5. Decision points

| Decision | Default | Notes |
|---|---|---|
| Is the project "directed at children"? | **No** (general audience) | If yes: COPPA parental consent and the Children's Code in full, as their own phase. Refusing under-13s is not enough for a children's service. |
| Real age assurance (beyond a screen) | **None** | Needed for adult content, Australia's social-media minimum age, or Brazil's adult-content rule. Its own phase if one applies. |
| Data protection impact assessment | **Only for high risk** | Large-scale profiling, children's data at scale, or AI applied to personal data trigger one (GDPR Art. 35, C). |

## 7. Manifest rows

| Capability id | Tier | Done means |
|---|---|---|
| `privacy.third-party` | 1 | No browser request to another host before consent except the necessary class, which is per page, in the register and the `hosts:` allowlist, and never blocked by a decline; fonts, icons, scripts and styles self-hosted; embeds click-to-load; the CSP enforces it. |
| `privacy.analytics` | 1 | First-party aggregate counters only: no keystrokes, field contents, mouse paths, replay, fingerprinting, advertising or cross-site trackers, a third-party analytics tag unless chosen for that site (held until consent, recorded), open pixels or per-recipient click tracking; error reports carry no field values or query strings. |
| `privacy.age-gate` | 1 | A neutral month-and-year question in the one registration gate on every account-creating door (SSO asked only for a new account, and again if lost); nothing about the answer kept; a signed cookie holding the block's start, its length an admin setting where 0 frees all; minimum an admin setting, floor 13, 16 with anything consent-based. |
| `privacy.minors` | 1 | High-privacy defaults, no profiling, no nudging toward less privacy, engagement features that can be switched off with opt-in reminders, for every account. |
| `privacy.records` | 1 | A committed machine-readable register of purposes (basis, data, retention row) and parties (role, location, safeguard, hosts), read by the privacy pages, with a test tying it to the `hosts:` allowlist. |
| `privacy.rights` | 1 | Correction, objection, restriction and consent withdrawal beside export and deletion; a request log on the database clock with the one-month deadline; proportionate identity checks; automated decisions named, contestable and reviewed by a person; a published channel and a complaints route. |
| `privacy.breach` | 1 | A committed runbook (contain, assess, notify within 72 h where required, tell users at high risk) and a breach log recording every breach and the decision. |
| `privacy.signals` | 1 | Global Privacy Control honoured as declining every consented category, shown as honoured, never touching the necessary class. |
| `content.notice-action` | 3 | A report button and signed-out notice form, a takedown queue with audit trail where content is hidden pending decision, statements of reasons, counter-notice and restore, a repeat-infringer policy, contact points, upload terms; owner actions (US agent and renewal, EU representative, abuse-material reporting) listed in the manifest. |
