#!/bin/sh
set -e

# Wait for PostgreSQL (up to ~60 s).
python - <<'PY'
import os, sys, time
import psycopg

params = dict(
    dbname=os.environ.get("POSTGRES_DB"),
    user=os.environ.get("POSTGRES_USER"),
    password=os.environ.get("POSTGRES_PASSWORD"),
    host=os.environ.get("POSTGRES_HOST", "db"),
    port=os.environ.get("POSTGRES_PORT", "5432"),
)
for attempt in range(30):
    try:
        psycopg.connect(connect_timeout=3, **params).close()
        break
    except psycopg.OperationalError:
        print("Waiting for database...", flush=True)
        time.sleep(2)
else:
    print("Database is not reachable", file=sys.stderr)
    sys.exit(1)
PY

if [ "${DJANGO_MIGRATE_ON_START:-1}" = "1" ]; then
    python manage.py migrate --noinput
    python manage.py createcachetable
fi

exec "$@"
