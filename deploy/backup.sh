#!/usr/bin/env bash
# Бэкап SQLite. Запускать от пользователя, который может читать БД, например:
#   sudo -u lapki bash /opt/lapki-astro/deploy/backup.sh
set -euo pipefail
DB="${PET_ASTRO_DB_PATH:-/opt/lapki-astro/data/readings.db}"
OUT="${BACKUP_DIR:-/opt/lapki-astro/data/backups}"
mkdir -p "$OUT"
STAMP="$(date +%Y%m%d-%H%M%S)"
TARGET="$OUT/readings-$STAMP.db"
if command -v sqlite3 >/dev/null 2>&1; then
  sqlite3 "$DB" ".backup '$TARGET'"
else
  PYTHON="${PYTHON:-/opt/lapki-astro/venv/bin/python}"
  "$PYTHON" - "$DB" "$TARGET" <<'PY'
import sqlite3, sys
src = sqlite3.connect(sys.argv[1])
dst = sqlite3.connect(sys.argv[2])
try:
    src.backup(dst)
finally:
    dst.close()
    src.close()
PY
fi
find "$OUT" -type f -name 'readings-*.db' -mtime +30 -delete
echo "Backup: $TARGET"
