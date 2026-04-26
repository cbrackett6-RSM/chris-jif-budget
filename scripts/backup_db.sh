#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DB_PATH="${PROJECT_ROOT}/data/budget.db"
BACKUP_DIR="${PROJECT_ROOT}/data/backups"
STAMP="$(date +%Y%m%d_%H%M%S)"

mkdir -p "${BACKUP_DIR}"

if [ ! -f "${DB_PATH}" ]; then
  echo "ERROR: database not found at ${DB_PATH}" >&2
  exit 1
fi

cp "${DB_PATH}" "${BACKUP_DIR}/budget.db.${STAMP}.bak"
echo "Backup written: ${BACKUP_DIR}/budget.db.${STAMP}.bak"
