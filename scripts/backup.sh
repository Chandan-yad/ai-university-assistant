#!/usr/bin/env bash
# Dump the database and the uploaded files into ./backups and keep the last KEEP_DAYS days.
# Run from cron, e.g.:  0 3 * * *  cd /srv/ai-university-assistant && scripts/backup.sh
# These stay on the same machine: also copy ./backups somewhere else (another server, S3, rclone).
set -euo pipefail
cd "$(dirname "$0")/.."
KEEP_DAYS="${KEEP_DAYS:-14}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DB="backups/db-$STAMP.sql.gz"
FILES="backups/uploads-$STAMP.tar.gz"
mkdir -p backups

docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --no-owner' | gzip > "$DB"
docker compose exec -T api tar -C /data -czf - uploads > "$FILES"

# A truncated dump is worse than none, so check before any old backup is deleted.
gzip -dc "$DB" | tail -n 5 | grep -q "PostgreSQL database dump complete" || { rm -f "$DB" "$FILES"; echo "dump incomplete" >&2; exit 1; }
tar -tzf "$FILES" > /dev/null || { rm -f "$DB" "$FILES"; echo "uploads archive broken" >&2; exit 1; }

find backups \( -name 'db-*.sql.gz' -o -name 'uploads-*.tar.gz' \) -mtime +"$KEEP_DAYS" -delete
echo "ok: $DB ($(du -h "$DB" | cut -f1)), $FILES ($(du -h "$FILES" | cut -f1))"
