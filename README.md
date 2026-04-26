# Household Budget App

Private household budget app for Chris and Jif.

## Current Phase

Phase 1: one working loop.

The goal is to prove that one transaction can be entered, saved, viewed after reload, and survive container restart.

## Phase 1 Scope

Included:

- login/logout
- two seeded users: Chris and Jif
- create transaction
- list household transactions
- SQLite persistence
- Docker Compose
- backup script

Not included:

- budgets
- CSV import/export
- dashboard
- ERA/Plaid
- AI helper
- audit table
- account CRUD
- category CRUD
- user CRUD
- public registration
- public exposure before HTTPS/reverse proxy

## Source of Truth

Read these first:

- BUILD_DOCTRINE.md
- AI_BUILD_INTEGRITY_RULES.md

## Project Path

/opt/projects/budget-app

## Security Notes

Do not commit .env, database files, backups, real financial data, passwords, secrets, or API keys.

Local smoke testing may use HTTP on localhost or private network only.

Before public exposure, configure HTTPS through Caddy/nginx or another reverse proxy.
