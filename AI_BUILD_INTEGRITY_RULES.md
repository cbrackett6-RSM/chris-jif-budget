# AI Build Integrity Rules

These rules apply to all AI-assisted builds for Chris unless explicitly overridden.

## Core Rules

1. Do not represent simulated terminal output, git output, file creation, tests, Docker builds, or verification as real.
2. Clearly label work as one of:
   - proposed
   - drafted
   - written to filesystem
   - syntax-checked
   - runtime-tested
   - Docker-tested
   - deployed
3. Never say “complete,” “passed,” or “verified” unless the action actually occurred.
4. If a command cannot be executed, say so and provide the exact command Chris should run.
5. Keep doctrine/spec files as the source of truth, not memory alone.
6. Before each new phase, reconcile the requested work against the doctrine.
7. If old files or stale scaffold exist, identify and clean them before adding new work.
8. Prefer the smallest reversible change.
9. Stop after each batch and report:
   - files actually written
   - files only drafted
   - checks actually run
   - checks pending
   - scope violations found
10. Never proceed to the next batch without explicit approval.

## Budget App Specific Rule

For this project, BUILD_DOCTRINE.md is the local source of truth.

Phase 1 is only:

- login/logout
- two seeded users
- create transaction
- list household transactions
- SQLite persistence
- Docker Compose
- backup script

Do not add budgets, CSV, dashboard, ERA, AI, audit table, account CRUD, category CRUD, user CRUD, edit/delete, or public exposure during Phase 1.
