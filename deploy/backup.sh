#!/usr/bin/env bash
# Бэкап SQLite. Запускать от пользователя, который может читать БД, например:
#   sudo -u lapki bash /opt/lapki-astro/deploy/backup.sh
set -euo pipefail
DB="${PET_ASTRO_DB_PATH:-/opt/lapki-astro/data/readings.db}"
OUT="${BACKUP_DIR:-/opt/lapki-astro/data/backups}"
mkdir -p "$OUT"
STAMP="$(date +%Y%m%d-%H%M%S)"
sqlite3 "$DB" ".backup '$OUT/readings-$STAMP.db'"
find "$OUT" -type f -name 'readings-*.db' -mtime +30 -delete
echo "Backup: $OUT/readings-$STAMP.db"
