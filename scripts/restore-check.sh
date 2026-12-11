#!/usr/bin/env bash
# Prove the newest database backup restores: load it into a scratch database, count rows, drop it.
# (It never touches the live database.) To really restore, load the dump into an empty database yourself.
set -euo pipefail
cd "$(dirname "$0")/.."
FILE="$(ls -1 backups/db-*.sql.gz 2>/dev/null | sort | tail -n 1)"
[ -n "$FILE" ] || { echo "no backups found" >&2; exit 1; }
psql_db() { docker compose exec -T db sh -c "psql -U \"\$POSTGRES_USER\" -d $1 -q -v ON_ERROR_STOP=1 ${2:-}"; }

psql_db postgres '-c "DROP DATABASE IF EXISTS restore_check" -c "CREATE DATABASE restore_check"'
trap 'psql_db postgres "-c \"DROP DATABASE IF EXISTS restore_check\"" >/dev/null' EXIT
gzip -dc "$FILE" | psql_db restore_check '> /dev/null'
echo "restored $FILE; rows:"
psql_db restore_check '-tA -c "select '"'"'users'"'"', count(*) from users union all select '"'"'resources'"'"', count(*) from resources union all select '"'"'chunks'"'"', count(*) from chunks union all select '"'"'questions'"'"', count(*) from questions"'
