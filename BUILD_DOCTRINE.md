# BUILD_DOCTRINE.md v0.2

## Purpose

Build a combined household budget + life-planning app for Chris and Jiffy. Track real money, model future scenarios, support relocation and life-decision dreaming. Private use only.

This is **not** a transaction tracker with goals bolted on. The life-planning side is the **wedge** that distinguishes this from off-the-shelf alternatives.

## Users

Two users only: Chris and Jiffy. Private household use. No public registration, no SaaS multi-tenancy.

## Primary quality bar

**Insightful** is the tiebreaker. Accurate is baseline. UX is continuous improvement.

## Anti-Scope

See FEATURES.md § Anti-Scope. Do not implement anything listed there without rewriting this doctrine first.

## Stack

- Backend: Python / FastAPI
- Frontend: HTMX + server-rendered Jinja2 templates (escalate to client-side JS only where keyboard nav / inline editing genuinely require it; do not introduce React/Vue/Svelte)
- Database: SQLite (acceptable for two-user load)
- Migrations: **Alembic**, set up in Phase 2. Past Phase 2, hand-edited schema changes are forbidden.
- Money fields: integer cents, never floating-point
- Deployment: Docker Compose on Hostinger VPS
- Reverse proxy: Caddy (Phase 2)
- Auth: form login with two seeded users; passwords from `.env` for initial seed only; rotated through UI after first run
- Password hashing: Argon2id
- Session storage: HttpOnly + SameSite=Lax cookies; secure flag in production

Do not use: Supabase, browser-only persistence for user data, floating-point arithmetic in money paths.

## Build workflow

- **Builder:** Claude Code (Sonnet), run locally on Chris's Mac
- **Verifier:** Claude Code (separate session), reading actual committed repo state
- **Approver:** Chris, at risk gates only
- Committed repo state is the evidence layer. No `.hermes/` parallel evidence tree.
- Builder ends sessions with: `Ready for verification.`
- Only Verifier may say: `VERIFIED`, `FAILED`, `BLOCKED`, or `UNVERIFIED`.
- Karpathy Block applies — see RSM doctrine.

### Risk gates (require Chris approval)

- Real financial data (live account values, real history beyond test data)
- Secrets or credentials (`.env` writes, key files, password seeds, session secrets)
- Public deployment / DNS / domain changes
- Database migrations that drop columns or tables, or touch existing user data
- Merge from feature branch to `main`
- Destructive git actions (force-push, hard reset on shared branches)
- Paid services on behalf of the household
- Anything touching `RSM/`, `MIH-OS/`, or `CertMapper` paths

If a build session hits a gate, it stops, reports, and waits for explicit Chris approval. **No "skip" or "proceed anyway" options offered.**

## Migration discipline (new in v0.2)

**Lesson learned from Phase 1→2 deploy:** Claude Code added model changes without writing migrations. Result was a runtime crash and a wipe-and-reseed recovery. Acceptable once for a personal project; **not acceptable from Phase 2 forward.**

Rules:

1. **Alembic is set up in Phase 2.** Initial migration captures current schema as baseline.
2. **Every schema change ships with a migration.** No exceptions.
3. **Migrations are tested before merge.** Verifier runs `alembic upgrade head` against a copy of the current database and confirms the app starts cleanly.
4. **Downgrade paths must exist** for migrations that add/remove tables or columns, change column types, rename or move columns, or transform data. Migrations that only add indexes or constraints may skip the downgrade path if the PR description justifies skipping.
5. **Data-touching migrations require explicit Chris approval** (covered by risk gate above).

## Build phase discipline

- One phase at a time. Phase N does not start Phase N+1 work without explicit Chris approval.
- **Phase Done Tests** are mandatory before moving to the next phase. Builder writes; Verifier confirms; Chris signs off.
- Doctrine deviations get documented in PR description with reasoning, even when approved. The deviation log lives below.

## Secrets handling

- All secrets in `.env`
- `.env` in `.gitignore` (verified by Verifier on every PR)
- `.env.example` placeholders only, never real values
- Touching `.env` triggers logging on the **Anthropic API Key — Rotation Checklist** Notion page per RSM standard
- Initial seed passwords rotated through UI immediately after first successful login

## HTTPS rule

- Local Phase 1 testing may run over HTTP via SSH tunnel
- **Phase 2 introduces HTTPS via Caddy on a real domain.** All access from this point is HTTPS.
- Caddy handles TLS termination and auto-renews Let's Encrypt certs

## Backup discipline

- Daily backup script runs on VPS via cron
- Backups timestamped, kept at `/opt/projects/budget-app/data/backups/`
- **Pre-migration backup is automatic** for any migration touching existing data
- Off-VPS backup configured by Phase 5 latest, before scenarios/projections become depended-upon data

## Reference apps (study, don't copy)

- **Actual Budget** — frontend UX patterns
- **Firefly III** — data model patterns
- **Maybe Finance** (archived) — visual hierarchy, dashboard polish

None of these do the life-planning / scenario-comparison wedge. That part is original.

## Doctrine deviation log

| Date | Phase | Deviation | Approved? | Notes |
|------|-------|-----------|-----------|-------|
| 2026-06-02 | 1 | Builder shipped Phase 1+2+most of Phase 3 in one session | Accepted in Builder report; doctrine v0.1 silently violated | Deviation log itself added in v0.2 to prevent silent drift going forward |
| 2026-06-03 | 1→2 transition | Model changes shipped without migrations; database wiped and reseeded | Accepted because no real data lost; Alembic mandate added in v0.2 to prevent recurrence | — |

## Version history

- **v0.1** (2026-05) — pre-build doctrine for transaction-tracker MVP only. Anti-scoped relocation, savings goals, projections.
- **v0.2** (2026-06-03) — combined budget + life-planning vision. Phase plan expanded to 8 phases. Scenarios as first-class data model. Migration discipline added. Deviation log added. Insightful established as primary quality bar.
