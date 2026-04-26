# Household Budget App — Build Doctrine

Owner: Chris + Jif  
Status: Phase 1 pre-build  
Source of truth: this file

## Purpose

Build a simple private household budget app for Chris and Jif that tracks household transactions, supports monthly budgeting later, and shows individual/combined views without becoming a full financial platform.

## Users

Two users only:

- Chris
- Jif

Private household use only. No public registration. No SaaS architecture. No third-party users.

## Core Jobs

The finished useful app must eventually do three things:

1. Let Chris and Jif enter or import transactions and assign them to accounts/categories.
2. Show monthly budget vs. actual spending by person and combined household.
3. Export clean CSV data and keep recoverable backups.

Phase 1 is smaller than the full useful app.

## Anti-Scope

Do not build these in MVP:

- No investment tracking
- No bill pay
- No money movement
- No transfers between accounts
- No external account aggregation
- No ERA/Plaid integration
- No AI chat/helper
- No Social Security projection
- No Uruguay planning
- No side-gig automation
- No alerts or notifications
- No shared-expense splitting
- No complex reconciliation
- No public registration
- No multi-user SaaS architecture
- No charts until the core loop works
- No “while we’re at it” features

## Stack

Use:

- Backend: Python / FastAPI
- Frontend: HTMX / server-rendered templates
- Database: SQLite
- Deployment: Docker Compose
- Storage: SQLite file mounted as Docker volume
- Money fields: integer cents, not floating-point REAL
- Auth: login form with two seeded users
- Password hashing: Argon2id preferred; bcrypt acceptable if Argon2 adds friction

Do not use Supabase.  
Do not use browser-only storage.  
Do not use a cloud database for MVP.

## Resolved Build Decisions

### Auth Method

Use a simple login form with two seeded users: Chris and Jif.

No shared password.  
No public registration.  
No anonymous access.

Passwords must be seeded from environment variables or a local seed script. Do not hardcode default passwords.

### Person / Ownership Model

Use both:

- separate user accounts for login
- transaction ownership/person field through user_id

Each account and transaction belongs to Chris or Jif. Combined view later aggregates both.

### Backup Destination

Phase 1 must include a backup script that creates timestamped SQLite snapshots.

Local mounted backup directory is acceptable for development/testing.

Before real public use, backups must be copied off-VPS using a simple external method such as rsync, rclone, S3-compatible storage, Backblaze, or manual download.

### Backup Frequency

For MVP:

- manual backup script
- daily scheduled backup documented as a deployment step
- backup before upgrades/migrations

Do not back up after every write.

### Audit Trail

Do not build a full audit trail in Phase 1.

Phase 1 should include normal timestamps such as:

- created_at
- updated_at
- created_by_user_id if easy

But do not build a separate audit log table unless explicitly approved later.

Backups and audit trails are different things. Phase 1 needs backups, not a full change-history system.

### CSV Import Format

CSV import is not Phase 1.

When CSV import is added later, use one canonical app-owned format, not bank-specific formats.

Future canonical columns:

date
amount
merchant_or_description
category
account
owner
notes
status

## Phase 1 — One Working Loop

Goal: prove that one transaction can be entered, saved, viewed after reload, and survive container restart.

Phase 1 includes only:

1. SQLite schema reviewed before implementation
2. Two seeded users: Chris and Jif
3. Login/logout
4. One transaction entry form
5. One transaction list view, newest first
6. Basic account/category/person fields sufficient to save a transaction
7. SQLite persistence in Docker volume
8. Simple backup script
9. Docker Compose run instructions
10. HTTPS/reverse-proxy assumptions documented, but public exposure is not required for the first local smoke test

Phase 1 does not include:

- budgets
- reports
- CSV import
- CSV export
- charts
- ERA
- AI
- full audit logging
- mobile polish
- edit/delete unless explicitly approved

## Phase 1 Done Test

Phase 1 is done only when:

1. Docker build succeeds.
2. App starts with Docker Compose.
3. Chris and Jif can log in separately.
4. Chris can enter one transaction.
5. Jif can see the transaction in the shared household transaction list.
6. The transaction survives page reload.
7. The transaction survives docker compose down && docker compose up.
8. Backup script produces a readable SQLite backup file.
9. No secrets are hardcoded.
10. No external finance APIs are called.

## Phase 2 — Budgeting and Views

Only after Phase 1 passes:

- monthly category budget setup
- budget vs. actual view
- individual view
- combined household view
- transaction edit/delete
- basic CSV import

## Phase 3 — Polish and Recovery

Only after Phase 2 passes:

- CSV export
- better UI
- mobile responsiveness
- backup restore test
- weird input handling
- small usability fixes from real use

## HTTPS Rule

Local Phase 1 smoke testing may run over HTTP on localhost or private network only.

Before any public internet exposure, configure HTTPS through Caddy/nginx or another reverse proxy.

## Guardrails

1. No new feature requests mid-phase.
2. Park ideas in a later list.
3. No external APIs in MVP.
4. Functional before pretty.
5. Smallest reversible change wins.
6. Do not broaden architecture to SaaS patterns.
7. Anything touching .env, API keys, credentials, session secrets, or passwords must be listed in the implementation report with every file/location touched.
8. If a proposed change requires secrets, external services, or public exposure, stop and ask before implementation.
EOFcat > BUILD_DOCTRINE.md <<'EOF'
# Household Budget App — Build Doctrine

Owner: Chris + Jif  
Status: Phase 1 pre-build  
Source of truth: this file

## Purpose

Build a simple private household budget app for Chris and Jif that tracks household transactions, supports monthly budgeting later, and shows individual/combined views without becoming a full financial platform.

## Users

Two users only:

- Chris
- Jif

Private household use only. No public registration. No SaaS architecture. No third-party users.

## Core Jobs

The finished useful app must eventually do three things:

1. Let Chris and Jif enter or import transactions and assign them to accounts/categories.
2. Show monthly budget vs. actual spending by person and combined household.
3. Export clean CSV data and keep recoverable backups.

Phase 1 is smaller than the full useful app.

## Anti-Scope

Do not build these in MVP:

- No investment tracking
- No bill pay
- No money movement
- No transfers between accounts
- No external account aggregation
- No ERA/Plaid integration
- No AI chat/helper
- No Social Security projection
- No Uruguay planning
- No side-gig automation
- No alerts or notifications
- No shared-expense splitting
- No complex reconciliation
- No public registration
- No multi-user SaaS architecture
- No charts until the core loop works
- No “while we’re at it” features

## Stack

Use:

- Backend: Python / FastAPI
- Frontend: HTMX / server-rendered templates
- Database: SQLite
- Deployment: Docker Compose
- Storage: SQLite file mounted as Docker volume
- Money fields: integer cents, not floating-point REAL
- Auth: login form with two seeded users
- Password hashing: Argon2id preferred; bcrypt acceptable if Argon2 adds friction

Do not use Supabase.  
Do not use browser-only storage.  
Do not use a cloud database for MVP.

## Resolved Build Decisions

### Auth Method

Use a simple login form with two seeded users: Chris and Jif.

No shared password.  
No public registration.  
No anonymous access.

Passwords must be seeded from environment variables or a local seed script. Do not hardcode default passwords.

### Person / Ownership Model

Use both:

- separate user accounts for login
- transaction ownership/person field through user_id

Each account and transaction belongs to Chris or Jif. Combined view later aggregates both.

### Backup Destination

Phase 1 must include a backup script that creates timestamped SQLite snapshots.

Local mounted backup directory is acceptable for development/testing.

Before real public use, backups must be copied off-VPS using a simple external method such as rsync, rclone, S3-compatible storage, Backblaze, or manual download.

### Backup Frequency

For MVP:

- manual backup script
- daily scheduled backup documented as a deployment step
- backup before upgrades/migrations

Do not back up after every write.

### Audit Trail

Do not build a full audit trail in Phase 1.

Phase 1 should include normal timestamps such as:

- created_at
- updated_at
- created_by_user_id if easy

But do not build a separate audit log table unless explicitly approved later.

Backups and audit trails are different things. Phase 1 needs backups, not a full change-history system.

### CSV Import Format

CSV import is not Phase 1.

When CSV import is added later, use one canonical app-owned format, not bank-specific formats.

Future canonical columns:

date
amount
merchant_or_description
category
account
owner
notes
status

## Phase 1 — One Working Loop

Goal: prove that one transaction can be entered, saved, viewed after reload, and survive container restart.

Phase 1 includes only:

1. SQLite schema reviewed before implementation
2. Two seeded users: Chris and Jif
3. Login/logout
4. One transaction entry form
5. One transaction list view, newest first
6. Basic account/category/person fields sufficient to save a transaction
7. SQLite persistence in Docker volume
8. Simple backup script
9. Docker Compose run instructions
10. HTTPS/reverse-proxy assumptions documented, but public exposure is not required for the first local smoke test

Phase 1 does not include:

- budgets
- reports
- CSV import
- CSV export
- charts
- ERA
- AI
- full audit logging
- mobile polish
- edit/delete unless explicitly approved

## Phase 1 Done Test

Phase 1 is done only when:

1. Docker build succeeds.
2. App starts with Docker Compose.
3. Chris and Jif can log in separately.
4. Chris can enter one transaction.
5. Jif can see the transaction in the shared household transaction list.
6. The transaction survives page reload.
7. The transaction survives docker compose down && docker compose up.
8. Backup script produces a readable SQLite backup file.
9. No secrets are hardcoded.
10. No external finance APIs are called.

## Phase 2 — Budgeting and Views

Only after Phase 1 passes:

- monthly category budget setup
- budget vs. actual view
- individual view
- combined household view
- transaction edit/delete
- basic CSV import

## Phase 3 — Polish and Recovery

Only after Phase 2 passes:

- CSV export
- better UI
- mobile responsiveness
- backup restore test
- weird input handling
- small usability fixes from real use

## HTTPS Rule

Local Phase 1 smoke testing may run over HTTP on localhost or private network only.

Before any public internet exposure, configure HTTPS through Caddy/nginx or another reverse proxy.

## Guardrails

1. No new feature requests mid-phase.
2. Park ideas in a later list.
3. No external APIs in MVP.
4. Functional before pretty.
5. Smallest reversible change wins.
6. Do not broaden architecture to SaaS patterns.
7. Anything touching .env, API keys, credentials, session secrets, or passwords must be listed in the implementation report with every file/location touched.
8. If a proposed change requires secrets, external services, or public exposure, stop and ask before implementation.
