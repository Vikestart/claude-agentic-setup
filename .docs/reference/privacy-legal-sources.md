# Privacy and legal rules: what the law says, and where it was read

Step 1 of the privacy and legal phase, checked **2026-12-10**; UK subscriptions, the California amount,
§ 312k BGB and representatives rechecked at the source **2026-12-23**. The duties tables in the
`asdev-blueprints` references are written from this file. The skill cites statutes by name only;
the links live here, so a stale duty can be rechecked. This is not legal advice.

**How well each point is established:**
- **L** — read in the law's or the authority's own text.
- **S** — law-firm, vendor or news summaries only.
- **U** — unconfirmed. Do not state it as a duty without saying so.

## What step 1 changes in the plan
1. **Unsubscribe links must work for at least 60 days**, not 30 (Canada, CASL s.11(2), L).
2. **The one-click endpoint must not redirect** and gets no cookies or sign-in (RFC 8058, L).
3. **The age screen cannot support the minors rules as planned.** Keeping only "at or above N" does
   not say who is under 16 or 18. GDPR Art. 8 (L) lets consent-based processing (a marketing opt-in,
   say) stand on the child's own consent only from 16, or a lower national age down to 13.
   → owner decision, see the plan.
4. **DSA Art. 28 (minors) does not apply to micro or small firms** (Art. 19, same section, L). The UK
   Children's Code still does. DSA Arts. 11, 12, 14, 16, 17 and 18 apply whatever the size (L).
5. **An EU legal representative (DSA Art. 13, L)** is needed by a provider with no establishment in
   the EU that hosts users' content and offers the service there. Norway has not yet taken the DSA
   into the EEA (S), so a Norwegian operator counts as outside. Owner action.
6. **New for `billing.renewal-terms`:** Germany needs a cancel button reachable **without signing in**
   (§ 312k BGB, S); UK subscription rules apply to contracts from **1 January 2027** (DMCC Act, L).
7. **New for `privacy.rights`:** UK organisations need a data protection complaints procedure since
   19 June 2026 (Data (Use and Access) Act 2025 s.103, S).
8. **An age screen that only refuses is not enough for a service directed at children** (COPPA lets
   a mixed-audience service tell ages apart, not turn children away; FTC FAQ, L) → decision point.

## Children and age
| Point | Source | Level |
|---|---|---|
| Age questions are neutral: no default age, nothing that invites lying | 16 CFR 312 as amended 2025; FTC COPPA FAQ | L |
| A cookie to stop going back and answering again is recommended by FTC staff | FTC COPPA FAQ | L |
| Amended COPPA Rule: compliance date 22 April 2026 | 90 FR (page number differs between sources) | S |
| Consent-based processing for a child: 16, member states may lower to 13; reasonable effort to check parental consent | GDPR Art. 8 | L |
| Children's Code, under 18: high privacy by default, profiling off, no nudging | ICO Age Appropriate Design Code | L (its in-force date: U) |
| Platforms accessible to minors: protect them; no profiled ads to minors; need not collect data just to find out age | DSA Art. 28; Commission guidelines 14 July 2025 | L |
| Australia: age-restricted social media must keep under-16s out (since 10 December 2025) | eSafety Commissioner | L |
| Brazil: Digital ECA in force 17 March 2026; self-declared age not enough for adult content | Law 15.211/2025 | S |

## GDPR duties
| Point | Source | Level |
|---|---|---|
| Answer a rights request within one month, two more if complex, saying so in the first | Art. 12(3) | L |
| Report a breach to the authority within 72 h unless unlikely to risk anyone; document every breach | Art. 33(1), 33(5) | L (33(5): unofficial copy) |
| Tell the people affected when the risk is high | Art. 34 | unofficial copy |
| Record of processing; the under-250 exemption is lost when processing is not occasional | Art. 30 | L |
| EU representative for controllers outside the EEA, unless processing is occasional and low-risk. A Norwegian operator needs none: the EEA Agreement (Protocol 1 para 8, Decision 154/2018) reads "Union" as the EEA. No authority found that says so outright | Art. 27 | L (text), U (Norway) |
| UK representative for a controller with no UK establishment that offers its service to people there; the same exception, which running accounts hardly meets (the ICO's pages refused the fetch) | UK GDPR Art. 27 | L (text), U (accounts) |
| Lawful bases; withdrawing consent as easy as giving it; access, correction, erasure, restriction, portability, objection (absolute for direct marketing); automated decisions | Arts. 6, 7(3), 15–18, 20–22 | unofficial copy (gdpr-info.eu) |
| Extra identity proof only when there is real doubt | Art. 12(6) | unofficial copy |
| Processor contract; impact assessment for high risk; transfers outside the EEA need adequacy or safeguards | Arts. 28, 35, 44–46 | unofficial copy |
| EU–US Data Privacy Framework in force; appeal pending (C-703/25 P) | Decision (EU) 2023/1795 | S |
| EU "Digital Omnibus" cookie and GDPR changes: still a proposal | — | S |

## Third parties, cookies, tracking
| Point | Source | Level |
|---|---|---|
| Storing or reading anything on the device needs consent unless strictly necessary; email tracking pixels and tracked links are covered | ePrivacy Dir. Art. 5(3); EDPB Guidelines 2/2023 | L (title and scope) |
| Norway: cookie consent to GDPR standard since 1 January 2025; refusing as easy as accepting | ekomloven § 3-15 | S |
| UK: analytics-only and appearance cookies exempt since 5 February 2026 (ours stays stricter) | Data (Use and Access) Act 2025 | S |
| California wiretap suits over tracking continue (Penal Code § 631); from 2027 only the state may sue over "pen register" tracking | SB 690, signed 30 September 2026 | S |
| California: honour opt-out signals and show they were processed (from 1 January 2026) | 11 CCR 7025 | S |
| CCPA applies above $28,488,750 yearly revenue (2027–2028; $26,625,000 for 2025–2026; adjusted every two years), 100,000 consumers, or half of revenue from selling data | Cal. Civ. Code 1798.140; CPPA adjustment table | L (revenue), S (rest) |

## Email
| Point | Source | Level |
|---|---|---|
| Marketing: opt-out works 30 days after sending, honoured within 10 business days, sender's postal address | CAN-SPAM, 15 U.S.C. 7704; FTC guide | L |
| Canada: unsubscribe works 60 days, honoured within 10 business days | CASL s.11 | L |
| Australia: functional unsubscribe; 30 days and 5 business days | Spam Act 2003 s.18, Sch. 2 cl. 6 | U |
| Norway: prior consent for marketing email, with a narrow existing-customer exception | markedsføringsloven § 15 | S (guidance from 2018) |
| One-click: `List-Unsubscribe` with an HTTPS URI, `List-Unsubscribe-Post: List-Unsubscribe=One-Click`, both under DKIM; no cookies or sign-in; no redirect | RFC 8058 | L |

## Subscriptions
| Point | Source | Level |
|---|---|---|
| EU: order button says it creates a duty to pay, or the consumer is not bound; price and renewal shown right before | CRD 2011/83 Art. 8(2) | L |
| EU: 14 days to withdraw; a service started early on express request is paid pro rata; right lost on a paid service only when fully performed; on digital content with consent, acknowledgement and confirmation | Arts. 8(8), 9, 14(3), 16(a), 16(m) | L |
| EU: online "withdraw from contract here" then "confirm withdrawal", receipt by email; available the whole period | Art. 11a (applies 19 June 2026) | L (date: S) |
| Norway: same function adopted (angrerettloven § 20 a), **no start date set** at late October 2026 | Lov 19 June 2026 nr. 34 | S |
| US federal: disclose before billing details, express informed consent, simple way to stop charges | ROSCA, 15 U.S.C. 8403 | L |
| US: the FTC click-to-cancel rule was vacated (July 2025); new rulemaking opened March 2026 | 91 FR 12318 | S |
| California: express consent to the renewal terms, click to cancel, annual reminder, free-trial conversions covered (from 1 July 2025) | Bus. & Prof. Code 17601–17602 (AB 2863) | S |
| Germany: "Verträge hier kündigen" and "jetzt kündigen", a confirmation page, always available and easy to reach, immediate confirmation; otherwise cancel any time (read 2026-12-11) | § 312k BGB | L |
| Germany: no sign-in needed to reach it (the section's text does not say so) | § 312k BGB | S |
| Germany: the buttons are also required for a fixed term paid once that ends by itself, if something is supplied over the term; a one-off exchange stays outside | § 312k BGB; BGH 22 May 2025, I ZR 161/24 | L |
| Germany: the confirmation page holds only the required fields and the button; an offer to stay may come before the cancel button is clicked | § 312k(2) BGB; BGH 16 July 2026, I ZR 200/25 | unofficial copy |
| California: consent record kept 3 years or 1 year after the end; offer only beside a click-to-cancel; price change 7–30 days ahead (read 2026-12-11; leginfo and Justia refuse fetches) | AB 2863 | S |
| Paddle (its own pages, 2026-12-11): consent box for California only; renewal reminders only where required and for terms of 180 days or more; portal and paddle.net cancelling; online withdrawal button for EU buyers | vendor pages | L |
| France: online cancel button | Code de la consommation L215-1-1 | S |
| UK: subscription regime for contracts made from 1 January 2027 (older ones stay outside, renewals too); sellers outside the UK must comply | DMCC Act 2024 Part 4 Ch. 2; SI 2026/1365; government guidance | L |
| UK: key terms together just before the order; a reminder before a trial or discount ends, about every six months on shorter plans, twice before a renewal of 12 months or more | DMCC Act ss. 256, 258–259; guidance | L |
| UK: online exit without unnecessary steps; an end-of-contract notice within 24 hours of an online exit, three working days otherwise | DMCC Act ss. 260–261; guidance | L |
| UK: 14 days to cancel from the start, and again after a trial or discount and after each renewal of 12 months or more, with a notice each time | DMCC Act ss. 264–266; SI 2026/1275 | L |
| Whether Paddle sends the UK reminders and notices: not checked | — | U |

## Uploads and illegal content
| Point | Source | Level |
|---|---|---|
| Every hosting service, any size: public contact points, moderation rules in the terms, an electronic notice mechanism with the listed fields, a statement of reasons to the uploader, report threats to life | DSA Arts. 11, 12, 14, 16, 17, 18 | L |
| US safe harbour: designated agent public and registered; counter-notice, restore after 10–14 business days; repeat-infringer policy told to users | 17 U.S.C. 512(c), (g), (i) | L |
| Agent registration lapses after three years; fee $6 | 37 CFR 201.38 | S |
| Report child sexual abuse material on actual knowledge; no duty to monitor; preserve one year | 18 U.S.C. 2258A | L |
| Copyright Directive Art. 17 binds only large for-profit content-sharing services: not these projects | Dir. 2019/790 Art. 2(6) | L |
| Name, geographic address, email and register number permanently accessible | e-Commerce Dir. 2000/31 Art. 5 | L |

## Links
- GDPR: <https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32016R0679>
- DSA: <https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32022R2065>
- Consumer Rights Directive, consolidated: <https://eur-lex.europa.eu/eli/dir/2011/83/2026-09-27>
- EUR-Lex gives the fetch tool an empty page (HTTP 202): read it in the browser pane, by `art_N` id.
- COPPA FAQ: <https://www.ftc.gov/business-guidance/resources/complying-coppa-frequently-asked-questions>
- CAN-SPAM guide: <https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business>
- CASL s.11: <https://laws-lois.justice.gc.ca/eng/acts/E-1.6/section-11.html>
- RFC 8058: <https://www.rfc-editor.org/rfc/rfc8058>
- § 312k BGB: <https://www.gesetze-im-internet.de/bgb/__312k.html>; I ZR 161/24:
  <https://www.bundesgerichtshof.de/SharedDocs/Entscheidungen/DE/Zivilsenate/I_ZS/2024/I_ZR_161-24.pdf?__blob=publicationFile&v=1>;
  I ZR 200/25: <https://datenbank.nwb.de/Dokument/1097995/>
- UK subscriptions: <https://www.legislation.gov.uk/ukpga/2024/13/part/4/chapter/2>,
  <https://www.legislation.gov.uk/uksi/2026/1365/made>, <https://www.legislation.gov.uk/uksi/2026/1275/made>,
  <https://assets.publishing.service.gov.uk/media/6acf97da2de3184ccf8b814e/subscription-contracts-rules-guidance.pdf>
- California amounts: <https://cppa.ca.gov/regulations/cpi_adjustment.html>
- Representatives: <https://www.efta.int/sites/default/files/uploads/2026-04/32016R0679-consolidated.pdf>,
  <https://www.legislation.gov.uk/eut/eea-agreement/attachment/1>, <https://www.legislation.gov.uk/eur/2016/679/article/27>
- AB 2863 summaries: <https://fenwick.com/insights/publications/california-tightens-requirements-for-automatically-renewing-subscriptions>,
  <https://dwt.com/insights/2024/10/ab-2863-updates-california-automatic-renewal-law>
- Paddle: <https://developer.paddle.com/changelog/2025/explicit-consent-negative-option/>,
  <https://www.paddle.com/help/manage/your-customers/which-emails-will-customers-receive-on-paddle-billing>,
  <https://www.paddle.com/help/manage/your-customers/enhanced-billing-notifications-location-list>,
  <https://developer.paddle.com/concepts/customer-portal>, <https://www.paddle.com/legal/refund-policy>,
  <https://www.paddle.com/legal/buyer-terms>
- 17 U.S.C. 512: <https://www.law.cornell.edu/uscode/text/17/512>; 2258A: <https://www.law.cornell.edu/uscode/text/18/2258A>
- ICO code: <https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/childrens-information/childrens-code-guidance-and-resources/age-appropriate-design-a-code-of-practice-for-online-services/>
- Australia: <https://www.esafety.gov.au/about-us/industry-regulation/social-media-age-restrictions>
- Norway, DSA status: <https://www.twobirds.com/en/trending-topics/digital-services-act-tracker-and-uk-online-safety-act/norway>
