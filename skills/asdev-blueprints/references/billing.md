# Billing

*Tier 3, only where the product sells something: `billing.provider`, `billing.plans`, `billing.webhooks`,
`billing.entitlements`, `billing.referrals`, `billing.renewal-terms`.*

## 2. The contract

### 2.1 `billing.provider`

One interface, one adapter, one factory. REST over cURL, no SDK.

```php
interface PaymentInterface {
    public function isLive(): bool;
    public function createCheckoutLink(int $userId, string $email, string $returnUrl, array $plan): string;
    public function createPortalLink(int $userId, string $returnUrl): string;
    public function cancelAtPeriodEnd(string $subscriptionId): bool;
    public function resumeSubscription(string $subscriptionId): bool; // only while that cancellation is pending
    public function handleWebhook(string $payload, string $sigHeader): bool;
    public function webhookSignatureFromRequest(): string;
}
```

- **Checkout keys off our user id,** sent in the provider's custom-data field. The provider's own ids arrive by
  webhook, never from the client.
- **The factory's choice is a pure function** of (provider name, key present, is production) returning
  `live | mock | unavailable`, so a test can call it without configuration constants.
- **Select by name, not by which key is present.** A stale `PAYMENT_PROVIDER=stripe` beside another provider's live
  key must refuse, not sell through the other one.
- **Production never falls back to the sandbox.** An unresolvable choice gives the *unavailable* adapter: no URLs,
  webhooks refused, one log line, and **503**, which uptime checks see. A factory that returned the mock sent paying
  customers to a sandbox page that refused them: the store silently stopped selling and looked healthy.
- **The API base URL defaults to the sandbox.** Sandbox keys on local and staging, live keys only in production. The
  `me` endpoint and the token-protected health detail report `live | mock`.
- **Delete the other adapters, do not archive them:** whatever configuration can select is live code.

### 2.2 `billing.plans`

- In the `plans` table, **`code` and duration in months are identity**. Display name, `price_cents`, `currency`,
  `sort`, `is_active` and one nullable price-id column per provider are configuration.
- **One reader** serves the API, the pricing page and the admin editor, and computes the per-month price and "save X%".
- On a database error the reader **falls back to a coded list** that mirrors the seed. The provider's domain review
  loads the pricing page, without JavaScript: slightly old numbers beat a 500.
- A duration without a provider price id is **`configured: false`** and hidden from the page and the picker. Resolve
  a code to an active row before anything reaches the provider.
- **A price id from an environment variable is a fallback for the base monthly plan only.** Used for another
  duration, it bills a monthly rate for a year.
- Marketing copy reads the free-tier caps from the setting that enforces them.

### 2.3 Checkout

- Gates, on the server: signed in; the admin switch **`upgrades_enabled`**, read before the plan or the account is
  looked at (hiding the button is no gate); the plan resolves; the account has an email and is not a test account;
  billing is available, else 503; **no active subscription yet**, else 409 pointing at the portal.
- **Build a verified page of our own, outside the SPA,** even with a hosted redirect: the provider's dunning and
  update-payment-method emails link to it. An overlay's script gets its CSP allowance on that route only.

### 2.4 `billing.webhooks`

Bounded read → verify the signature over exactly those bytes → take the idempotency key and the minimised record
([privacy-legal.md](privacy-legal.md) §2.4) from the same string → insert durably → 200, or 5xx if the insert failed.
Domain work runs inline after that, and again from a retry sweep. Invariant 9 has the rules for the boundary.

**Acknowledging**
- **Only a durable event earns a 200,** which tells the provider never to send it again. One handler acknowledged
  payments it never applied: it ignored a failed insert, swallowed an entitlement error, and could die between them.
- **The key is the provider's event id, stored `UNIQUE`.** Hash the body only where the provider sends no id: a hash
  changes when any envelope field differs on redelivery.
- **The accepted id length equals the column's width,** asserted by a test. An 84-character id in a `VARCHAR(64)` is
  cut silently without strict mode, so a second real event with the same prefix is acknowledged as a duplicate and
  never applied. Refuse a longer id loudly and audit it in full.
- Only a collision on that key means "already processed". Any other constraint error stays retryable.
- Keep the audit row's `lastInsertId`; finding it again by a truncated event id reported applied changes as lost.
- **A `NULL` state is history from before the state machine, never pending work.** Otherwise the first sweep replays
  every event ever received. Assert it in a test.

**Signature**
- Accept **every** signature candidate in the header; providers send several while rotating secrets. No configured
  secret: refuse.
- **`WEBHOOK_TOLERANCE = 60` seconds**; 5 minutes is defensible. With an SDK's default of about 5, a drifted clock
  rejects every webhook, and the only symptom is "subscriptions stopped working". A provider that sends no timestamp
  leaves a replay window to close some other way.

**Retries**
- States: `received`, `processing`, `processed`, `failed` (retry at `next_attempt_at`), `dead`. A lease makes a
  crashed handler's row claimable again.
- About **6 attempts over 4.5 hours**: long enough for a database restart, short enough that a broken event is seen
  the same working day. Admins see `dead` rows and can requeue them.

**Ordering and locking**
- Order by the provider's own version marker (`updated_at` on the subscription, `occurred_at` on the event), never by
  arrival, and not by the resource's creation time, which is the same on every event.
- **Scope the order by account, not by subscription, and check the current plan.** After "cancel A, buy B", A's final
  event is truly the newest about A and would overwrite B, costing the customer up to a full period. An event about a
  subscription the account has moved on from may take the mirror only when it reports that one as live.
- **One handler per account at a time:** a per-user advisory lock, taken before the claim and held past the final
  stamp. Without it, 25 of 60 concurrent trials ended on the stale state.
- If you lock rows instead, lock by primary key only, ascending: `id IN (…)`. An `OR` query with `FOR UPDATE` ran as
  a full scan and locked **the whole users table**, so every login queued behind one webhook. An index does not
  reliably fix it.
- **Use `READ COMMITTED` for that transaction.** Under repeatable read, a plain re-read after the lock is stale. A
  locking read sees the latest commit, or fails with error 1020 where `innodb_snapshot_isolation` is on (it is the
  default in MariaDB 12.3, checked 2026-12-23).

### 2.5 `billing.entitlements`

- Enforced on the server, at the write that uses the paid capability.
- **Three sources, each with its own column or columns:** the subscription mirror (provider, customer id, subscription
  id, price id, status, renews-at, ends-at), the expiry of a manual grant, and referral credit (saved days, and an
  expiry once they run). Any one that holds gives paid access.
- **The manual expiry is set only by an admin's grant, and the provider's webhook always clears it.** Lazy expiry
  downgrades only when there is no provider subscription id and no referral credit left, so it can never drop a
  subscriber and needs no cron.
- **Referral credit has its own column, which no payment webhook clears or overwrites.** Stored in the manual column,
  a paying referrer's next webhook would wipe the reward. Only the grant, the clawback and the end of paid access
  (§2.7) write it.
- Lazy expiry runs when the account is loaded for sign-in, and a failed write there never breaks the sign-in. Queries
  that read someone else's tier, where it has not run, share **one SQL predicate** for "paid right now".
- Expiries are written and compared by the database's clock.
- **Entitlement follows the resource's payer, not the caller:** a free teammate gets paid features in a paid
  workspace. Resolve the payer once; every cap, branding choice and usage ledger reads that value. Team features also
  check the plan family, since a personal plan buys no seats.
- **A downgrade refuses new work above the free cap and never deletes anything.** Caps count everything the payer owns.
- Comped accounts count as members and are **left out of revenue estimates**.
- Match the provider's cancel semantics: some set `cancelled` at once and rely on an end date, others stay `active`
  until the period ends. `past_due` normally keeps access while the provider retries the card.

### 2.6 The customer's page, and refunds

- One page: tier, plan, the price **this** subscriber pays (from the mirror, not the plan row), renewal or end date,
  cancel, payment method, invoices. Cancelling is ours (§2.8). Payment method and invoices open the provider's portal,
  whose URLs are **single-use: mint on click, never store**. When upgrades are switched off, say so.
- The refund policy is a legal page ([privacy-legal.md](privacy-legal.md) §2.5). It says the window (§5), how often a
  refund beyond the statutory right may be had, how digital delivery affects withdrawal, how to ask, and what
  cancelling does to access already paid for.
- The refund happens at the provider and returns as a webhook. **Decide whether it ends access at once or at the
  period's end,** and make the entitlement predicate do that, whatever status the provider sends.

### 2.7 `billing.referrals`

- A `referrals` row holds referrer, referee (**`UNIQUE`**), code, status, `reward_granted`, created and qualified
  times. The account has `referral_code` and `referred_by`. Codes avoid `O`/`0` and `I`/`1`.
- **Carry `?ref=CODE` in the URL or the server session until sign-up, or ask first.** Browser storage at landing is
  not strictly necessary, so it needs consent. The server resolves the code; an unknown one or a self-referral does
  nothing, silently. Attribution is written once (`WHERE referred_by IS NULL`) and never aborts the registration.
- **The reward is one free month to the referrer, on the friend's first paid invoice.** A reward at sign-up is farmed
  with disposable addresses. **It is worth something to a referrer who already pays** (owner, 2026-12-23): while a
  subscription or a manual grant gives access, the days are saved, and they start when that access ends, in the same
  transaction. Counted from today, or from the end of a period that then renews, they pass unused. For a referrer
  without other access they run from `max(existing credit, now)`.
- **Claim, check, then credit, in one transaction:** `SELECT … FOR UPDATE`, set `reward_granted` where it is 0,
  require `rowCount() === 1`, and only then add the month. One implementation credited first and never read the
  result, so two concurrent payment events paid two months.
- **Three outcomes:** `granted`, `nothing to grant`, `database failed, retry`. A swallowed failure gets acknowledged
  and the reward is lost.
- Refuse self-referrals and accounts that share a payment instrument (compare the provider's fingerprint at the first
  paid invoice). Cap the credit, for example 12 months per referrer per year. An unconverted attribution expires.
- **Claw back** on a refund or chargeback inside the window: subtract the granted days, from the saved ones first, the
  expiry no lower than now, and set the status `clawed_back`. It is one more idempotent step of the webhook's domain
  work.
- Notify the referrer after the billing write commits.

### 2.8 `billing.renewal-terms`: recurring prices and cancelling

For every price that renews by itself. A one-off sale needs only the order button and the withdrawal rules below,
except a fixed-term membership paid once: German consumers get the cancel page for that too, though it ends by itself.
**The owner's rule: the renewal terms appear wherever the price does**, whether or not a law there asks for it.

**The renewal line.** "Renews automatically until cancelled", with the renewal price and period, beside every
recurring price: the pricing page, the plan picker, upgrade prompts, the button that opens checkout, any email quoting
a price.
- The plans reader (§2.2) returns the line together with the price. A test fails when a surface formats `price_cents`
  itself.
- A trial or introductory price says what follows it and when: "7 days free, then €9 a month".

**Consent is collected by whoever sells.**
- *Direct processor (we are the seller):* our own box, unticked, separate from accepting the terms, naming the amount,
  the period and how to cancel. Record the text version, price, period and time; keep the record for three years, or
  for one year after the subscription ends if that is later.
- *Merchant of record:* its checkout collects it. Add no second box that could disagree. Record what our page showed
  when checkout started: plan code, price, period, time.

**Confirmation.** The buyer gets an email with the renewal terms and how to cancel: the merchant of record's receipt,
or ours for a direct processor. No email of ours states other terms.

**Cancelling online**
- From the account page, in no more steps than signing up took. No phone call, no mail to support, no question that
  must be answered. A retention offer may be shown only while the cancel button stays visible on the same screen.
- It takes effect at the period's end. The end date is shown and confirmed by email at once, with the date and time
  the cancellation arrived.
- **A public page that needs no sign-in** (`/cancel`), linked in the footer of every page, server-rendered. Its entry
  button reads "Cancel subscription" (in German, "Verträge hier kündigen"), its submit button "Cancel now" ("jetzt
  kündigen"). It asks for an email address (to find the account and to confirm to), which subscription, ordinary or
  for cause (with the reason), and when it should end (default: the earliest date). All but the address and the
  reason are choices from a list. The page holds nothing else: no pause, no offer to stay.
  - Submitting stores the declaration with date and time and shows it so it can be saved.
  - **The page must not become a way to mail strangers.** The email to the typed address is a fixed template with the
    choices and the time, never the typed reason; only the account's own address gets the reason. Sends are limited
    per recipient and per client. No captcha: the German rule wants the page easy to reach.
  - The answer is the same whether the address has a subscription or not.
  - A match is cancelled at the period's end at once (`cancelAtPeriodEnd`), and the account holder gets a way to keep
    the subscription if it was not them (`resumeSubscription`, behind sign-in).
  - A cancellation for cause, or to a chosen date, also goes to an admin queue, and the confirmation says an earlier
    end is being reviewed. No match goes to the same queue: the declaration still counts if a person can identify the
    sender.
- **Requesting account deletion cancels the subscription** ([privacy-legal.md](privacy-legal.md) §2.3), and
  withdrawing the request resumes it. A failed provider call is retried, an admin is told, and the deletion waits:
  the provider does not know our row is gone and keeps charging the card.
- A paying team owner's cancellation or deletion tells the other members when paid access ends.

**Withdrawal (EU and EEA, UK).** Consumers have 14 days. In the UK, for contracts made from 1 January 2027, they start
again after a trial or discount and after each renewal of 12 months or more, with a separate notice. A service started
at once on the buyer's express request is paid pro rata up to the withdrawal. The right to withdraw from digital
content ends early only with the buyer's prior consent, their acknowledgement, and our confirmation. The EU requires
an online withdrawal function: "Withdraw from contract here", then "Confirm withdrawal", a receipt by email, available
for the whole period. A direct processor builds it on the `/cancel` page; with a merchant of record that has one, link
to it instead of building a second.

**The order button** says plainly that pressing it creates a duty to pay, with the price and renewal right above it.
With a merchant of record the button is theirs: look at it once on a sandbox checkout with an EU address.

**A price change for existing subscribers** is a deliberate act, announced 7 to 30 days before it applies, with how to
cancel. Editing a plan's price changes what new buyers see, nothing else.

**What Paddle already does** (read on its own pages, 2026-12-11; recheck before relying on it):

| Duty | Paddle | The project still does |
|---|---|---|
| Renewal consent | A checkbox, shown to California buyers only | The renewal line; the checkout record |
| Confirmation | Subscription confirmation and receipt emails, with a link to manage or cancel | Send nothing that states other terms |
| Reminders | Renewal (7 or 30 days before, only where the law requires, only for terms of 180 days or more), end of a trial longer than 7 days, end of a discount | A monthly plan gets no renewal reminder and a short trial no end notice: see §5 |
| Cancelling | Hosted portal (a link emailed to the buyer, or one we mint) and paddle.net. Its default cancel flow adds a survey and a retention offer. Paddle says the seller must offer a way to cancel too | Cancel on the account page; the public `/cancel` page; check the offer leaves cancel visible |
| Withdrawal | 14 days on one-off and first payments (EU, EEA, Switzerland, UK), again after a free trial and on UK annual renewals. An online button in the portal for EU buyers; UK buyers contact Paddle | A refund page that promises no less; a link to the portal; entitlement follows the refund webhook |
| Order button wording, prices on our pages, price-change notice | Not covered by the pages read | Check the button; the rest is ours |

| Duty | Law | Level |
|---|---|---|
| EU: the order button states the duty to pay, or the buyer is not bound; price and renewal shown right before | CRD 2011/83 Art. 8(2) | L |
| EU: 14 days to withdraw; pro rata for a service started early; digital content needs consent, acknowledgement and confirmation | CRD Arts. 8(8), 9, 14(3), 16(a), 16(m) | L |
| EU: online "withdraw from contract here" and "confirm withdrawal", from 19 June 2026 | CRD Art. 11a | L (date: S) |
| Norway: the same function adopted, no start date set | angrerettloven § 20 a | S |
| US: terms disclosed before billing details, express informed consent, a simple way to stop charges | ROSCA, 15 U.S.C. 8403 | L |
| US: the federal click-to-cancel rule was vacated (July 2025); new rulemaking opened March 2026 | 91 FR 12318 | S |
| California: express consent to the renewal terms and its record; online cancelling, an offer only beside the cancel button; yearly reminder; price-change notice 7 to 30 days before; free trials covered | Bus. & Prof. Code 17601–17602 (AB 2863) | S |
| Germany: the two labelled buttons and the page between them, always available and easy to reach; immediate confirmation; without them the consumer may cancel any time | § 312k BGB | L |
| Germany: reaching the button needs no sign-in | § 312k BGB, as read by summaries | S |
| Germany: the buttons are also required for a fixed term paid once that ends by itself, if something is supplied over the term | § 312k BGB; BGH, 22 May 2025, I ZR 161/24 | L |
| Germany: only the required fields and the button on the confirmation page | § 312k(2) BGB; BGH, 16 July 2026, I ZR 200/25 | C |
| France: online cancellation | Code de la consommation L215-1-1 | S |
| UK, contracts made from 1 January 2027, sellers abroad included: key terms together just before the order button; a reminder before a trial or discount ends, about every six months on shorter plans, and twice before a renewal of 12 months or more; online exit without unnecessary steps; an end-of-contract notice within 24 hours of an online exit, three working days otherwise; 14 days to cancel at the start, and again after a trial or discount and after each renewal of 12 months or more, with a separate notice | DMCC Act 2024 Part 4 Ch. 2; SI 2026/1275; SI 2026/1365; government guidance | L |

*Checked 2026-12-10; Germany 2026-12-11 and 2026-12-23; the UK 2026-12-23. Levels as in [compliance.md](compliance.md)
§1.*

## 3. Invariants

Gaps in the numbers are items cut on 2026-12-23; projects cite some of those that stay.

8. **Completing a mock purchase needs two things: not production, and a database that is not production's.** Compare
   `SELECT DATABASE()` with the committed production name, whatever `APP_ENV` says, and do the same for every other
   write path meant only for non-production. With the flag alone, a staging config pointed at production's data is a
   free-upgrade button on real accounts. Test it with a schema named like production's and expect 403. Where all
   environments use one schema name, the name proves nothing: compare a marker stored in the database itself (a
   settings row naming the environment), and refuse when it is missing or says production. That the resolved provider
   is the mock is a further check, no substitute: a staging site without keys always resolves to the mock. The
   endpoint serves the signed-in user, applies the live path's gates, writes the same audit row, and is never the
   webhook.

9. **The webhook boundary has no cookies, no CSRF check and no session-bearing init path.** It must also run from the
   command line. The body is bounded (413) before the HMAC, since anyone can reach it, and the signature is checked in
   constant time over exactly the bytes read. The stored record is a minimised transform of that string, never the
   raw body.

17. **The billing audit outlives the account:** its foreign key nulls the user instead of cascading, and the row is
    pseudonymised as [privacy-legal.md](privacy-legal.md) §2.3 says. On the billing path, a failed analytics write is
    logged and ignored; a failed entitlement write fails the event, so it is retried.

## 5. Decision points

| Decision | Default | Notes |
|---|---|---|
| Provider | **Paddle Billing** (merchant of record) | Seller of record for VAT and sales tax. Check current rates first. Decide **before the first subscriber**: assume subscriptions cannot move between merchants of record, so a switch makes everyone enter a card again. |
| Plan durations | **Monthly and annual**, quarterly optional | At a low monthly price the fixed fee per transaction can be about 10%; moving customers to annual saves more than changing provider. |
| Checkout shape | **Overlay on a verified page of our own** | The provider probably requires that page anyway (§2.3); a hosted redirect is a one-line fallback. |
| Refund window | **14 days from the first payment, and for UK buyers again each time §2.8 says** | Never shorter: it is the statutory withdrawal period (§2.8), which no "once a year" limit can cap. A merchant of record's refund policy applies to its sales; ours must not promise less. |
| Signed-out cancellation | **Apply at the period's end and tell the account holder** | Anyone who knows a subscriber's email can end their renewal; the notice makes it visible and reversible. Asking for an emailed confirmation first adds a step the German rule does not provide for. |
| Reminders and notices | **We send each one in the law table that the seller of record is not confirmed to send:** yearly on a monthly plan for California buyers; for UK buyers about every six months on shorter plans, before a trial or discount ends, twice before a renewal of 12 months or more, and with each new 14-day period | California (S) and the UK (L) ask for them. Paddle's reminders skipped terms under 180 days and trials of 7 days or less when read; not checked for the new UK rules. Whether the duty is the merchant of record's or ours is a lawyer's question. |
| Provider columns | **Neutral names (`sub_*`)** | A vendor's prefix leaks into the entitlement layer and client JSON, and renaming is free only while the columns are empty. |

## 6. Gaps and design briefs

**G3. Reconciliation.** A scheduled, read-only job compares the provider's subscription list (status, plan, period end)
with the mirror and reports differences to admins. Nothing else catches a dead event, a misconfigured webhook endpoint
or an edit in the provider's dashboard.

## 7. Manifest rows

| Capability id | Tier | Done means |
|---|---|---|
| `billing.provider` | 3 | One provider behind the seven-method interface with no SDK, selected by name by a pure function of configuration; 503 in production when it cannot be resolved, a keyless mock elsewhere; sandbox by default; sandbox keys on local and staging, live keys only in production. |
| `billing.plans` | 3 | A `plans` table where code and duration are identity, one reader shared by the API, the server-rendered pricing page and the admin editor, derived per-month and saving figures, a coded fallback, and unconfigured durations hidden rather than half-sold. |
| `billing.webhooks` | 3 | Bounded read → signature verified over those exact bytes → durable insert keyed on the provider event id → 200; a five-state retry machine with a dead letter and admin visibility; account-scoped ordering plus a current-plan check under a per-account lock; payload minimised at ingestion. |
| `billing.entitlements` | 3 | Server-enforced at every paid write, resolved from the subscription mirror, manual grants whose expiry the webhook always clears, and referral credit in a column no payment webhook touches; one shared "paid right now" predicate; payer resolved per resource where teams exist; a downgrade that refuses new work without deleting anything. |
| `billing.referrals` | 3 | Unambiguous codes, once-only server-side attribution with self-referral refusal and no browser storage without consent, the reward granted on the friend's first paid invoice by a compare-and-swap whose result is checked and which reports retryable failure distinctly, with the days saved while the referrer already has paid access, clawback and a stacking cap. |
| `billing.renewal-terms` | 3 | The renewal line from the plans reader beside every recurring price; consent recorded by whoever sells; cancelling online from the account page and from a public signed-out page, confirmed by email; the reminders and notices §5 names; the 14-day right and its online withdrawal function covered by us or the merchant of record; account deletion cancels first. |
