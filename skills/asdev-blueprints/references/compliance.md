# Privacy and legal duties — platform contract

*Part of the `asdev-blueprints` skill. Tier 1, except `content.notice-action` (Tier 3, wherever users
upload or publish). Read this before scaffolding, auditing, or building any of: `privacy.third-party`,
`privacy.analytics`, `privacy.age-gate`, `privacy.minors`, `privacy.records`, `privacy.rights`,
`privacy.breach`, `privacy.signals`, `content.notice-action`. Its companion
[privacy-legal.md](privacy-legal.md) owns consent, export, deletion, retention and the legal pages.*

## Contents

1. Scope and timing · 2. The contract (third parties · analytics · age gate · minors · records · rights
· breach · signals · notice and action) · 3. Invariants · 4. Reference implementations · 5. Decision
points · 6. Gaps and design briefs · 7. Manifest rows

## 1. Scope and timing

**These rules hold for every project, including where no law applies yet** (owner, 2026-12-10). The
projects serve the whole world, the US included. Building once to the strictest common rule costs less
than one variant per country, and less than retrofitting after the first complaint. Two of them only
get dearer with time. Every page that loads a Google font is one more page to fix. Every account made
before the age gate is an account it never screened.

**This is not legal advice.** Each contract ends with a **duties table**: the duty, the law by name and
section, and how well it is established. The skill cites no URLs (SKILL.md §8). The sources, with their
links, are kept by whoever maintains the skill. Everything was checked **2026-12-10**. Levels:
- **L**: read in the law's or the authority's own text;
- **C**: read in an unofficial copy of the text;
- **S**: summaries only;
- **U**: not checked, so never state it to a user as law.

A duty that has gone stale is found by its date. A lawyer's read before relying on any of it is the
owner's call.

Out of scope here:
- the consent banner, export, deletion, retention and legal pages ([privacy-legal.md](privacy-legal.md));
- email preferences and unsubscribe (`notify.email-preferences`, notifications.md);
- renewal terms beside recurring prices (`billing.renewal-terms`, billing.md);
- support attachments (support.md).

## 2. The contract

### 2.1 `privacy.third-party`

**The rule.** The browser sends no request to another host before consent. The one exception is the
**necessary class**: what an action the user asked for needs, such as the captcha on the form being
submitted, the payment provider's checkout script on the checkout page, or an SSO provider's script on
the sign-in page.

**Fonts, icons, scripts and styles are self-hosted.** No font service, no CDN, no remote icon kit: copy
the files into the project and list their licences on the licences page (`legal.pages`). A font or
library loaded from another host sends every visitor's IP address there, which counts as personal data,
before any choice was offered.

**The necessary class is narrow:**
- loaded only on the page whose action needs it, never site-wide;
- every host named in the records register (2.5) with its reason, and in the project's `.auditignore`
  `hosts:` allowlist;
- never blocked by a declined banner or a privacy signal (2.8), because blocking it would break sign-up
  or payment for everyone who said no;
- disclosed on the privacy page as necessary, not asked about.

A product others install lists in `hosts:` only the hosts every install contacts. A host behind an
optional feature stays unlisted, so the scanner (advisory) keeps naming it.

**Embeds** (maps, videos, social posts) sit behind **click-to-load**: a placeholder names the host, and
nothing is fetched until the click. The click is consent for that one embed.

**Images and avatars from another host** are copied to the server or proxied. A hashed-email avatar
service counts: each lookup tells that host who is reading the page.

**What is not covered:** an ordinary link is a navigation, not a request. An SSO redirect is navigation
the user chose. Server-to-server calls to a processor (mail, payment API) are not browser requests;
they belong in the register as processors.

**Enforcement.** The CSP is the control: `default-src 'self'`, with only the necessary hosts added on
the pages that need them (`http.headers`). The `asdev-web-audit` scanner `third_party_audit.py` is the
early warning: it reads one line at a time, so a URL built at run time or stored in the database stays
review work.

| Duty | Law | Level |
|---|---|---|
| Storing or reading anything on the device needs consent unless strictly necessary; covers pixels and tracked links | ePrivacy Directive Art. 5(3); EDPB Guidelines 2/2023 | L (scope only) |
| A captcha is strictly necessary for the form it protects, so it loads there without consent | ePrivacy Directive Art. 5(3) | U |
| Norway: cookie consent to the GDPR standard since 1 January 2025; refusing as easy as accepting | ekomloven § 3-15 | S |
| A transfer outside the EEA needs adequacy or safeguards | GDPR Arts. 44–46 | C |
| UK: analytics-only and appearance cookies exempt since 5 February 2026 (this contract stays stricter) | Data (Use and Access) Act 2025 | S |

### 2.2 `privacy.analytics`

**Allowed:** first-party, aggregate, cookieless counters as `privacy.consent` describes, such as
`(day, path, referrer_host, count)`. Product events (how often a feature is used) are aggregate
counters too.

**Never, in any form:**
- keystrokes or field contents, even unsent ones;
- mouse movement, scroll maps, heatmaps or session replay;
- fingerprinting;
- a third-party advertising or cross-site tracking pixel;
- open pixels in email, or per-recipient click tracking (a redirect link carrying the recipient's id).

**A third-party analytics tag is off by default.** The owner may choose one for a site they run: it
loads only after consent, is named in the register and on the manifest row, and records nothing on the
list above. A product others install adds none itself; a site's admin may, held until consent.

**Client error reports** carry message, file, line and version only. Strip query strings, which can hold
tokens. Never include field values.

**A per-user event history is personal data.** It needs a lawful basis in the register, a retention row,
and a place in the export and erasure inventories. That cost is why the default is counters.

**Why so strict:** recording what a person types or does on a page through a third party is the pattern
US wiretap suits target. Pixels and tracked links fall under the ePrivacy consent rule.

| Duty | Law | Level |
|---|---|---|
| Email tracking pixels and tracked links need consent | ePrivacy Directive Art. 5(3); EDPB Guidelines 2/2023 | L (scope only) |
| California wiretap suits over site tracking continue; from 2027 only the state may sue over "pen register" tracking | Penal Code § 631; SB 690 (signed 30 September 2026) | S |

### 2.3 `privacy.age-gate`

**One check, every door.** The check runs inside the one registration gate that every account-creating
path calls: password sign-up, an SSO provider's new-account step, invite acceptance, and any door added
later. It runs after the "registration open" check and before the captcha. Accounts made by an admin or
by tests are exempt: whoever makes them answers for them.

**The question: month and year of birth, as two selects.**
- The year list runs from this year back, about 120 years.
- No default and no preselected value.
- Nothing on the page shows or hints at the cutoff.
- Within the birth month, the birthday counts as not yet reached.
- A missing, partial, future or impossible date is a field to correct.
- A date under the minimum gets one neutral refusal ("Sorry, you can't create an account yet.") that
  ends the attempt. It never says why or what age would pass.

**SSO.** The question is for new accounts only; neither it nor a block ever stops someone signing in. A
button that only registers asks before the hop to the provider; one that does both asks on the completion
screen, once the account turns out to be new. Carry a pre-hop answer in the tab's session storage,
short-lived and deleted when read, and ask again whenever it is missing.

**Nothing is kept:** not the date, not "confirmed at or above N", not a row, a log line or a counter for
a refusal. A test checksums the tables and the error log around a refused attempt on every door.

**The block.**
- A refusal sets a signed `__Host-` cookie, HMAC under a subkey of a dedicated server secret.
- The cookie holds only when the block **began**. Its length is the admin setting as it reads **now**,
  so lowering it shortens every running block, and 0 ends them all. That lets support free a parent's
  browser that a child answered in.
- While a block runs, every date is refused.
- With no secret, or 0 hours, no block is set and the refusal still holds.
- Clearing cookies ends the block. It only stops an instant retry.

**Settings** (`admin.settings`):
- minimum age: 13–21, default 13;
- block length: 0–168 hours, default 24.

An unset or malformed value reads as its default, never as "no check".

**Set the minimum to 16 when the project offers anything consent-based** (a marketing opt-in, say).
Below 16, the GDPR wants a parent's consent for that, and with nothing stored the minimum is the only
thing that keeps younger users out of it. 13 is the floor for a project with nothing consent-based.

**Existing accounts are not re-gated.**

**It says what it is.** It is a screen, not verification. The privacy page says the question is asked
and nothing is kept, and lists the block cookie as strictly necessary.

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

**These defaults apply to every account.** Nothing about age is stored, so no account can be told apart
as a minor's, and defaults that suit a 13-year-old cost an adult nothing.

- **High privacy by default.** A profile is private and unsearchable until the user opens it. Activity
  is not listed publicly unless the user turns that on. Location is off.
- **No profiling** for advertising or recommendations beyond the user's own data in the product. No
  profiled ads at all.
- **No nudging toward less privacy:** no design that pushes a user to share more, weaken a setting, or
  stay longer than they chose. Engagement features (streaks, reminders) say what they do and can be
  switched off. Reminders by email or push are opt-in.
- **Plain language:** privacy information a teenager can follow, shown where the choice is made.

| Duty | Law | Level |
|---|---|---|
| Under 18: high privacy by default, profiling off, no nudging | ICO Age Appropriate Design Code (Children's Code) | L (in force since: U) |
| Platforms accessible to minors: protect them, no profiled ads to minors, they need not collect extra data just to find out age | DSA Art. 28; Commission guidelines 14 July 2025 | L |
| DSA Art. 28 does not bind micro or small enterprises | DSA Art. 19 | L |

### 2.5 `privacy.records`

**A committed, machine-readable register** that the code loads (SKILL.md invariant 17), for example
`config/privacy-register.json`. It holds two lists.

**Purposes.** Each with:
- id and a plain description;
- lawful basis: contract, legitimate interests (with a one-line balancing note), consent, or legal
  obligation;
- data categories and whose data it is;
- its row in the retention matrix (`privacy.retention`);
- recipients.

**Parties.** Each processor, independent controller and necessary third-party host, with:
- role and purpose;
- data shared;
- processing location;
- transfer safeguard (adequacy, the EU–US Data Privacy Framework, standard clauses);
- where the signed processor agreement is kept (never the document itself);
- the host names it serves the browser from.

**What reads it:**
- the privacy page and the subprocessors page (`legal.pages`), instead of hand-kept lists;
- the export's opening note;
- `legal.reconciliation`;
- a test, which fails when any of these holds:
  - a host in `.auditignore` `hosts:` is absent from the register;
  - a party lacks a location or safeguard;
  - a purpose lacks a basis or retention row.

**Choose the basis per purpose before writing the code:**
- contract for the account and the service itself;
- legitimate interests for security logs and fraud prevention;
- consent for marketing and anything optional;
- legal obligation for tax records.

| Duty | Law | Level |
|---|---|---|
| A record of processing; the under-250-staff exemption is lost when processing is not occasional (accounts are not occasional) | GDPR Art. 30 | L |
| Lawful bases | GDPR Art. 6 | C |
| Processor contract; transfers outside the EEA need adequacy or safeguards | GDPR Arts. 28, 44–46 | C |
| EU–US Data Privacy Framework in force; an appeal is pending (C-703/25 P) | Decision (EU) 2023/1795 | S |

### 2.6 `privacy.rights`

These sit beside export (`privacy.export`) and deletion (`privacy.deletion`).

- **Correction.** Every field the user gave is editable in settings. A dispute over derived data goes
  through a request.
- **Objection and restriction.** Objection to direct marketing is absolute and takes effect at once:
  unsubscribing *is* that objection. Objection to legitimate-interest processing, and requests to
  restrict, go through the request log. Restriction is a flag that stops everything except storage.
- **Withdrawing consent** is as easy as giving it: the same place, no more steps. Settings lists every
  consent-based item with its switch.
- **Automated decisions.** A feature that decides something with legal or similarly significant effect
  purely by machine (an automated moderator suspending an account, say) is named on the privacy page,
  offers review by a person, and can be contested. An AI feature that only suggests is disclosed as
  processing.
- **A request log in admin:** received, type, identity check, due date, any extension, outcome, closed.
  - The due date is one month from receipt, on the database clock (SKILL.md invariant 1).
  - An extension (up to two more months) is told to the person within the first month, with the reason.
  - The log has its own retention row.
- **Identity checks are proportionate.** A signed-in request needs no ID. An emailed request is answered
  at the address on the account. Ask for more only when there is real doubt, and never routinely for an
  ID document.
- **The channel** is published, free, and works without an account.
- **A complaints route about data use** (an electronic form will do), which is acknowledged and
  answered. The UK has required one since 19 June 2026.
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

**A runbook** in `.docs/reference/`, written before it is needed:
1. **Contain.**
2. **Assess:** what data, whose, how many people, and the likely harm.
3. **Decide.** Notify the authority **within 72 hours of becoming aware**, unless the breach is unlikely
   to put anyone at risk. Tell the people affected without undue delay when the risk to them is high.
4. **Log**, whatever was decided.

**The runbook names** the authority, the owner's contact for it, and who decides when the owner cannot
be reached.

**A breach log** (committed, or an admin table with a retention row) records every breach, notified or
not: when it was found, what happened, the data and people affected, the consequences, what was done,
and the decision with its reason.

| Duty | Law | Level |
|---|---|---|
| Notify the authority within 72 h unless unlikely to result in a risk | GDPR Art. 33(1) | L |
| Document every breach, notified or not | GDPR Art. 33(5) | C |
| Tell the people affected when the risk is high | GDPR Art. 34 | C |

### 2.8 `privacy.signals`

**Global Privacy Control** (`Sec-GPC: 1`, or `navigator.globalPrivacyControl`) counts as declining every
consented category, before the banner is answered. The banner or privacy page shows that the signal was
honoured.
- Only the visitor's own explicit choice on the site may override it, for that site.
- It never touches the necessary class.
- Do Not Track is treated the same way; it costs nothing.

**These projects sit below California's thresholds today.** The rule holds anyway (owner's principle,
§1).

| Duty | Law | Level |
|---|---|---|
| California: honour opt-out preference signals and show they were processed (from 1 January 2026) | 11 CCR § 7025 | S |
| CCPA applies from $26,625,000 revenue, 100,000 consumers, or half of revenue from selling data | Cal. Civ. Code § 1798.140 | L (revenue), S (rest) |

### 2.9 `content.notice-action`

**Applies wherever users upload or publish content that others can see.** It is `n/a`, with that
reason, when nothing user-made is shown to anyone but staff. Notices cover any illegal content, not
only copyright.

**Upload terms.**
- The uploader warrants they hold the rights to what they upload, and grants a licence to host it.
- The terms state the moderation rules, including any automated tools.
- The upload form states the rule in one line, where the file is chosen.

**Notice mechanism.**
- A report button on every public item opens a notice form that works signed out (captcha and rate
  limit, as `support.public`).
- The form asks why the content is illegal, its exact location, the notifier's name and email, and a
  statement of good faith. Name and email are optional for a report of child sexual abuse material
  (DSA Art. 16(2)(c)).
- A copyright notice adds the work claimed and a statement, under penalty of perjury, that the
  notifier is the owner or acts for them.
- The notifier gets a receipt, and later the decision.

**Takedown queue in admin.**
- Each notice has a status, a decision, its reasons and the deciding person; every action writes an
  `admin.audit-log` row.
- Content under a credible notice is **hidden, not deleted**, until decided, so a wrong takedown can be
  restored.
- A removed file's hash is kept, so the same file cannot be uploaded again. This mitigation stores no
  personal data.

**Statement of reasons to the uploader.** What was restricted, the facts, whether a machine decided,
the law or term relied on, and how to contest it.

**Counter-notice and restore.** The uploader can contest. For copyright, a valid counter-notice goes to
the claimant, and the content comes back after 10–14 business days unless the claimant reports a
lawsuit.

**Repeat infringers.** The terms state a policy (accounts ended after a set number of upheld notices).
It is enforced, and users are told of it.

**Threats to life or safety** are reported to the authorities.

**Contact points:** one for authorities and one for users. Both are electronic, published, and state
their languages.

**Owner actions** (manifest, "Owner actions pending"):
- **A US designated agent.** Register it with the Copyright Office and renew it every three years. It
  lapses otherwise, and with it the safe harbour.
- **An EU legal representative (DSA Art. 13)** for a provider with no EU establishment that hosts content
  for users in the EU. A Norwegian operator counts as outside until the DSA enters the EEA. A lawyer
  confirms.
- **Whether child sexual abuse material reporting duties apply.** There is no duty to monitor, but on
  actual knowledge the material is reported and preserved for a year.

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

Each rule, then the reasoning behind it. These are young: most come from reading the law, not from an
incident.

1. **Nothing about the age answer is kept.** A stored birth date is personal data with a basis, a
   retention row and an export entry of its own. A stored "confirmed at or above N" proves nothing,
   because a lie stays a lie, and it invites being treated as verification later. The minimum age does
   the legal work; the record would only be a liability.

2. **One age check inside the one registration gate, never in a form.** An SSO door or an invite flow
   added a year later goes around a check that lives in the sign-up page.

3. **The age block holds when it began, never when it ends.** Read against the setting as it is now, a
   lowered setting frees every blocked browser at once. A stored end time would keep a block the owner
   has already decided is too long.

4. **The necessary third-party class is per page and named in the register.** A "necessary" script
   loaded site-wide makes the consent rule meaningless. Blocking the real ones breaks sign-up or payment
   for everyone who declined. Only a narrow, named class avoids both.

5. **The register is the one source for hosts, processors and purposes.** The privacy page, the
   subprocessors page and the scanner's allowlist read it or are tested against it. A hand-kept
   processor list on the privacy page is how a policy names last year's payment provider
   (`legal.reconciliation`).

6. **Analytics never sees content.** Whatever records keystrokes, field values or replays is a copy of
   the communication itself. No consent wording makes that proportionate for a counter of page views.

7. **Content under a notice is hidden, not deleted, until decided, and every decision is told with its
   reasons.** A takedown that deletes cannot be undone when the notice proves false. An uploader with no
   reasons cannot contest.

8. **Rights-request and breach clocks run on the database clock.** One month and 72 hours are deadlines
   a regulator counts. They follow ONE CLOCK (SKILL.md invariant 1), not the PHP process's timezone.

9. **Every legal duty here carries its law and level.** A duty with no source cannot be rechecked when
   the law moves. Two dates in this file had already moved between plan and check: the CASL unsubscribe
   life was 60 days, not 30, and the EU withdrawal button applied from June 2026.

## 4. Reference implementations

*Pointers into the author's own repositories live in the optional `local/pointers/<name>.md` overlay,
which is not shared. The contract in §2 and the invariants in §3 stand on their own: they say what to
build and why, not where one team's copy happens to sit.*

## 5. Decision points

| Decision | Default | Notes |
|---|---|---|
| Minimum age | **13**; **16** when anything is consent-based | Admin setting, 13–21. The GDPR's age for a child's own consent is 16 unless a country lowers it. |
| Age block length | **24 hours** | Admin setting, 0–168. 0 ends every running block. |
| Is the project "directed at children"? | **No** (general audience) | If yes: COPPA parental consent and the Children's Code in full, as their own phase. Refusing under-13s is not enough for a children's service. |
| Real age assurance (beyond a screen) | **None** | Needed for adult content, Australia's social-media minimum age, or Brazil's adult-content rule. Its own phase if one applies. |
| Where the register lives | **One JSON file the code loads** | YAML or a PHP array works too, if it is the file the code reads. |
| Do Not Track | **Treated as GPC** | No law requires it; it costs nothing. |
| Data protection impact assessment | **Only for high risk** | Large-scale profiling, children's data at scale, or AI applied to personal data trigger one (GDPR Art. 35, C). |
| Copyright stay-down | **Hash of removed files** | Exact copies only; a filter matching altered copies is not required at this size. |

## 6. Gaps and design briefs

Only `privacy.age-gate` has a reference implementation (in the local overlay, where installed). For
every other id here, §2 **is** the design brief: no worked example ships with this file. The first
project to build one becomes the reference. Record its paths in the `local/` overlay.

## 7. Manifest rows

| Capability id | Tier | Done means |
|---|---|---|
| `privacy.third-party` | 1 | No browser request to another host before consent except the necessary class, which is per page, in the register and the `hosts:` allowlist, and never blocked by a decline; fonts, icons, scripts and styles self-hosted; embeds click-to-load; the CSP enforces it. |
| `privacy.analytics` | 1 | First-party aggregate counters only: no keystrokes, field contents, mouse paths, replay, fingerprinting, advertising or cross-site trackers, a third-party analytics tag unless chosen for that site (held until consent, recorded), open pixels or per-recipient click tracking; error reports carry no field values or query strings. |
| `privacy.age-gate` | 1 | A neutral month-and-year question in the one registration gate on every account-creating door (SSO asked only for a new account, and again if lost); nothing about the answer kept; a signed cookie holding the block's start, its length an admin setting where 0 frees all; minimum an admin setting, floor 13, 16 with anything consent-based. |
| `privacy.minors` | 1 | High-privacy defaults, no profiling, no nudging toward less privacy, engagement features that can be switched off with opt-in reminders, for every account. |
| `privacy.records` | 1 | A committed machine-readable register of purposes (basis, data, retention row) and parties (role, location, safeguard, hosts), read by the privacy pages, with a test tying it to the `hosts:` allowlist. |
| `privacy.rights` | 1 | Correction, objection, restriction and consent withdrawal beside export and deletion; a request log on the database clock with the one-month deadline; proportionate identity checks; a published channel and a complaints route. |
| `privacy.breach` | 1 | A committed runbook (contain, assess, notify within 72 h where required, tell users at high risk) and a breach log recording every breach and the decision. |
| `privacy.signals` | 1 | Global Privacy Control honoured as declining every consented category, shown as honoured, never touching the necessary class. |
| `content.notice-action` | 3 | A report button and signed-out notice form, a takedown queue with audit trail where content is hidden pending decision, statements of reasons, counter-notice and restore, a repeat-infringer policy, contact points, upload terms; owner actions (US agent and renewal, EU representative, abuse-material reporting) listed in the manifest. |
