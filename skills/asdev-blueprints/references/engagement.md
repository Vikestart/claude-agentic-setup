# Engagement
*Covers `search.core` (Tier 2) and `game.xp-levels`, `game.achievements`, `game.streaks` (Tier 3).*

## 2. The contract

**When it applies.** Search needs a body of content to search. `game.*` needs an activity people repeat, such as daily
study. Otherwise the row is `n/a` with that reason. The three `game.*` ids can be built separately.

**`game.xp-levels`.** Every grant is a ledger row with `UNIQUE(user_id, event_type, event_key)`, where the key names
which occurrence was rewarded. The level is computed from the total on read, so a new curve needs no migration.

**`game.achievements`.** A threshold badge (level 10) is computed from the total. A badge for one event (passing an
exam) is an award row, unique per (user, achievement).

**`game.streaks`.** The streak is evaluated on the user's next activity, not by a cron job. Reminders by email or push
are opt-in (`privacy.minors`).

## 3. Invariants

*Gaps in the numbers are items cut on 2026-12-23.*

3. **The ledger lies under every grant from day one;** `xp_total` is only a cache, updated by the same write that adds
   the row. A bare counter looks right until the first replay or race, and a ledger added later tends to cover only
   some of the events.
4. **An earned badge stays earned,** also when the content behind it is unpublished.
5. **A streak's day is the user's own day, in their timezone** (`account.settings`). Write and compare it with that one
   clock, never the server's date: UTC and Oslo disagree for an hour or two every night.
7. **A paid perk is checked at award and again at spend.** A user who downgrades in between must not spend a Pro-only
   streak freeze.
10. **Admin search checks permission per entity group.** A caller with less access gets fewer groups, never an error.

## 5. Decision points

1. **Search engine:** `LIKE` first. Go to `FULLTEXT` only when the cost of `LIKE` has been measured on the real table
   and matters.

## 7. Manifest rows

| id | tier | done means |
|---|---|---|
| `search.core` | 2 | a query endpoint over the project's content corpus, scoped by ownership or permission inside the query itself — `n/a` recorded explicitly when there is no searchable corpus |
| `game.xp-levels` | 3 | XP is granted only from a server-observed event; level/progress is a pure function of the lifetime total, recomputed on read, never a separately stored value |
| `game.achievements` | 3 | every award is idempotent — a threshold badge as a pure function of a tracked stat, an event-triggered badge as a uniquely-keyed award row |
| `game.streaks` | 3 | a daily-activity calendar compared against the user's own day boundary, with any freeze mechanism consumed by compare-and-swap under contention |
