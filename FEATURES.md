# FEATURES.md

## Vision

A private household app that does two things well:

1. **Track real money** — transactions, accounts, categories, monthly budgets, both individually and combined.
2. **Dream scenarios** — sit back with a cup of kava and ask "what if?" Model relocations, savings goals, future income streams, big outlays. Compare paths. See timelines shift.

Built for two users: Chris and Jiffy. Private. Self-hosted. Desktop-first responsive web app. No SaaS, no public registration, no third parties unless explicitly added.

## Primary quality bar: INSIGHTFUL

The app should make Chris and Jiffy understand things about their finances they didn't know. When scope decisions arise mid-build, **insight wins over polish or feature breadth**. Accuracy is a baseline (not optional, but not a tiebreaker). UX is a continuous improvement.

Test: would seeing this feature make us say "huh, I didn't realize that" or "I want to play with this number"? If yes, prioritize. If no, defer.

## Architectural decision — scenarios as a first-class concept

All "future" data — income streams, expense changes, outlays, savings goals — lives under a `scenarios` table. One scenario is the baseline (current trajectory). Others are named dreams ("Uruguay 2028 with Jiffy consulting", "Stay in Asheville, retire at 67", etc.).

This separates **what is** (transactions, account balances) from **what we're imagining** (future assumptions). Means: experiments don't pollute real data. Means: scenarios can be cloned, compared, refined freely.

## Phase Plan

### Phase 1 — Foundation ✅ DONE (with deviations — see BUILD_DOCTRINE.md § Doctrine deviation log)

- Two-user login (Chris + Jiffy)
- Transaction entry, list, persistence
- 16-category seed
- Docker deployment to VPS
- Backup script
- Integer-cents discipline
- Argon2id password hashing

### Phase 2 — Finish Monthly Budgeting + Real URL

- Target-setting UI (form to set/edit monthly category targets)
- Edit/delete transactions in list view
- CSV export
- Password change UI
- **Split transactions** (one purchase, multiple categories)
- **Transfer linking** (account-to-account moves don't count as income/expense)
- **Recurring transaction schedules** (rent, subscriptions, utilities)
- **Public URL + HTTPS via Caddy** on a real domain
- **Database migration discipline** — Alembic set up; no more wipe-and-reseed past this point

### Phase 3 — Desktop Dashboard Rebuild

- Multi-panel layout designed for desktop screens
- **Inline cell editing** for transactions and targets
- **Keyboard navigation** (arrows, Enter, Tab)
- **Bulk operations** on selected transactions
- **Bulk paste** from clipboard
- **Sortable/filterable columns** with sticky headers
- **Calendar view** as alternate layout
- **Undo/redo** for transaction edits
- **Below-the-line tagging** for non-budget income/expenses
- **Responsive design starts here** — desktop primary, mobile graceful

### Phase 4 — Scenarios Foundation

- `scenarios` table + child tables
- Baseline scenario auto-created from current data
- Create / name / clone / edit / delete scenarios
- **Future Income Streams editor** — Social Security, rental income, side-gig income, pensions, consulting. Per stream: owner, start date, end date, monthly amount, inflation-adjusted flag, confidence (low/med/high), notes.
- **Future Expense Changes editor** — mortgage payoff, Medicare onset, etc.
- **Future One-Time Outlays editor** — Uruguay move, kitchen reno, etc.
- **Savings Goals editor** (as scenario element) — name, target amount, target date, priority, linked contributions
- *No projections rendered yet — this phase is just the data model and inputs*

### Phase 5 — Projection Engine

- Given a selected scenario, compute the timeline
- **Net worth chart over time** (the motivating chart)
- **Goal on-track indicators** (ahead / on track / behind)
- **Runway calculator** (months of expenses covered by liquid savings)
- **Pace indicator** on the dashboard
- **Cash flow projection** (monthly income vs expenses, charted forward)
- *Charts arrive here — the v0.1 doctrine's "no charts until core loop works" rule is satisfied*

### Phase 6 — Scenario Comparison ("kava dreaming")

- **Side-by-side view** of two scenarios
- Real-time sliders/inputs to edit assumptions
- **Difference highlighting**
- **Plain-English summary** of why one scenario differs from another
- This is the showcase phase. The reason the whole app exists. Polish matters here.

### Phase 7 — Move Plans

- Generic Move Plan module (Uruguay is *instance #1*, not the only model)
- **Move-cost line items** — visa, shipping, deposits, transition overlap
- **Post-move expense delta projections** — different cost-of-living assumptions
- **Currency-locale notes** (computation stays USD-only)
- Move plans are themselves a kind of scenario element

### Phase 8 — PWA + Polish + Reserved

- **PWA manifest + service worker** (installable on iPhone and Android home screens)
- Final responsive polish
- Whatever has surfaced as needed
- *AI/scenario assistant could go here IF AT ALL — only after real usage patterns emerge*

## Anti-Scope (explicitly not building)

- **Bank syncing via Plaid / SimpleFIN / GoCardless.** Schema hooks remain; integration does not.
- **Auto-categorization via ML / AI.** Manual UI is faster and more trustworthy.
- **Credit score monitoring.** Not why this app exists.
- **Subscription / bill negotiation services.**
- **"Roast mode" or other novelty AI chatbots.**
- **Investment portfolio integration.** Manual entry of "total value" as account balance is fine.
- **Native iOS / Android apps.** PWA covers 95% of the benefit at 5% of the cost.

## Conditionally deferred

- **Multi-currency** — USD-only computationally; notes can reference local currency.
- **Monte Carlo / probabilistic projections** — Phase 8+ if at all.
- **Time-series projection to age 100** (ProjectionLab-style) — build only if Phase 5 proves valuable.
- **WishList / planned purchases that pre-allocate budget** — Phase 8 candidate.
- **Custom user-defined reports** — power-user feature, premature.

## Patterns to steal (without forking)

Three open-source apps to study; don't fork:

- **Actual Budget** — frontend UX patterns (inline editing, keyboard nav, split, transfers, undo/redo)
- **Firefly III** — data model patterns (recurring schedules, piggy banks, transfer linking, multi-currency hooks)
- **Maybe Finance** (archived) — visual hierarchy, dashboard polish; their B2B pivot to financial forecasting validates the kava-dreaming niche

## What "amazing" means

- **Amazing accurate** — every number right. *Baseline.*
- **Amazing UX** — beautiful, fast, low friction. *Continuous improvement.*
- **Amazing insightful** — surfaces things Chris and Jiffy didn't know. *Tiebreaker. The wedge.*
