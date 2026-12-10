#!/usr/bin/env bash
# Project-local PostgreSQL cluster using Homebrew postgresql@16 binaries.
# Does NOT touch EnterpriseDB /Library/PostgreSQL/16 (port 5432) or brew services.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PGDATA="${ANALOGY_GOLD_PGDATA:-$ROOT/data/pgdata}"
PORT="${ANALOGY_GOLD_PGPORT:-55432}"
# Unix socket path must be short (macOS limit ~103 bytes); keep sockets out of deep project paths.
SOCKDIR="${ANALOGY_GOLD_PGSOCK:-/tmp/analogy_gold_pg}"
BIN="${ANALOGY_GOLD_PGBIN:-/usr/local/opt/postgresql@16/bin}"
LOG="$ROOT/data/pgdata.log"
ROLE=analogy_gold
DB=analogy_gold
TEST_DB=analogy_gold_test

export PATH="$BIN:$PATH"
# Avoid "postmaster became multithreaded during startup" on macOS.
export LC_ALL="${LC_ALL:-C}"
export LANG="${LANG:-C}"
mkdir -p "$SOCKDIR"

cmd="${1:-}"
case "$cmd" in
  init)
    if [[ -d "$PGDATA" && -f "$PGDATA/PG_VERSION" ]]; then
      echo "cluster already exists at $PGDATA"
      exit 0
    fi
    mkdir -p "$(dirname "$PGDATA")"
    initdb -D "$PGDATA" --auth-local=trust --auth-host=trust --encoding=UTF8 --locale=C
    # Listen only on localhost; dedicated port.
    {
      echo "listen_addresses = '127.0.0.1'"
      echo "port = $PORT"
      echo "unix_socket_directories = '$SOCKDIR'"
      echo "max_connections = 40"
      echo "shared_buffers = 128MB"
    } >> "$PGDATA/postgresql.conf"
    echo "initialized $PGDATA on port $PORT (sockets: $SOCKDIR)"
    ;;
  start)
    if pg_ctl -D "$PGDATA" status >/dev/null 2>&1; then
      echo "already running"
      exit 0
    fi
    # Ensure conf uses short socket dir even if cluster was init'd earlier with a long path.
    if rg -q "unix_socket_directories" "$PGDATA/postgresql.conf"; then
      # rewrite last assignment via append override (postgres uses last value)
      echo "unix_socket_directories = '$SOCKDIR'" >> "$PGDATA/postgresql.conf"
    fi
    pg_ctl -D "$PGDATA" -l "$LOG" -o "-p $PORT -k $SOCKDIR" start
    for i in $(seq 1 30); do
      if pg_isready -h 127.0.0.1 -p "$PORT" >/dev/null 2>&1; then
        echo "ready on 127.0.0.1:$PORT"
        exit 0
      fi
      sleep 0.2
    done
    echo "failed to become ready; see $LOG" >&2
    exit 1
    ;;
  stop)
    pg_ctl -D "$PGDATA" -m fast stop || true
    ;;
  status)
    pg_ctl -D "$PGDATA" status || true
    pg_isready -h 127.0.0.1 -p "$PORT" || true
    ;;
  provision)
# Local development default only. The cluster listens on 127.0.0.1 with trust
# authentication, so this password is not required for local connections.
# It is not a production secret.
    # Create role + databases (idempotent). Uses trust on localhost.
    psql -h 127.0.0.1 -p "$PORT" -d postgres -v ON_ERROR_STOP=1 <<SQL
DO \$\$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '$ROLE') THEN
    CREATE ROLE $ROLE LOGIN PASSWORD 'analogy_gold_local_dev';
  END IF;
END
\$\$;
SELECT 'role_ok' AS status;
SQL
    psql -h 127.0.0.1 -p "$PORT" -d postgres -tc "SELECT 1 FROM pg_database WHERE datname='$DB'" | grep -q 1 \
      || psql -h 127.0.0.1 -p "$PORT" -d postgres -c "CREATE DATABASE $DB OWNER $ROLE"
    psql -h 127.0.0.1 -p "$PORT" -d postgres -tc "SELECT 1 FROM pg_database WHERE datname='$TEST_DB'" | grep -q 1 \
      || psql -h 127.0.0.1 -p "$PORT" -d postgres -c "CREATE DATABASE $TEST_DB OWNER $ROLE"
    psql -h 127.0.0.1 -p "$PORT" -d postgres -c "GRANT ALL PRIVILEGES ON DATABASE $DB TO $ROLE"
    psql -h 127.0.0.1 -p "$PORT" -d postgres -c "GRANT ALL PRIVILEGES ON DATABASE $TEST_DB TO $ROLE"
    # Schema privileges for future objects
    for d in "$DB" "$TEST_DB"; do
      psql -h 127.0.0.1 -p "$PORT" -d "$d" -v ON_ERROR_STOP=1 <<SQL
GRANT ALL ON SCHEMA public TO $ROLE;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO $ROLE;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO $ROLE;
SQL
    done
    echo "provisioned role=$ROLE db=$DB test_db=$TEST_DB"
    ;;
  url)
    echo "postgresql://${ROLE}:analogy_gold_local_dev@127.0.0.1:${PORT}/${DB}"
    ;;
  *)
    echo "Usage: $0 {init|start|stop|status|provision|url}" >&2
    exit 2
    ;;
esac
