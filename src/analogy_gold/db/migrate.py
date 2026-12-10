"""Apply ordered SQL migrations from migrations/.

The runner keeps a bookkeeping table with one row per migration applied.

The table is named tbl_schema_migrations. Until migration
0006_table_name_prefix it was named schema_migrations, and that migration
renames it along with the other tables. The runner therefore looks for the
table under its present name first and its earlier name second, and looks
again after every migration. This makes the same code correct for:

- a database migrated before the rename: it finds schema_migrations, applies
  0006, and from then on finds tbl_schema_migrations;
- a database already past the rename: it finds tbl_schema_migrations;
- a new, empty database: it creates the table under the earlier name, because
  migration 0005 was written for that name and is kept as it was applied.
  Migration 0006 renames it moments later.
"""

from __future__ import annotations

from pathlib import Path

import psycopg
from psycopg.rows import tuple_row

from analogy_gold.settings import PACKAGE_ROOT

BOOKKEEPING_TABLE = "tbl_schema_migrations"
EARLIER_BOOKKEEPING_TABLE = "schema_migrations"  # its name before migration 0006


def migrations_dir() -> Path:
    return PACKAGE_ROOT / "migrations"


def bookkeeping_table(conn: psycopg.Connection) -> str | None:
    """The bookkeeping table's name in this database, or None if it has none."""
    with conn.cursor(row_factory=tuple_row) as cur:
        for name in (BOOKKEEPING_TABLE, EARLIER_BOOKKEEPING_TABLE):
            cur.execute("SELECT to_regclass(%s) IS NOT NULL", (name,))
            if cur.fetchone()[0]:
                return name
    return None


def _require_bookkeeping_table(conn: psycopg.Connection) -> str:
    name = bookkeeping_table(conn)
    if name is None:
        raise RuntimeError(
            f"Neither {BOOKKEEPING_TABLE} nor {EARLIER_BOOKKEEPING_TABLE} exists, "
            "so the migration just applied cannot be recorded."
        )
    return name


def apply_migrations(conn: psycopg.Connection) -> list[str]:
    """Apply, in name order, every migration not yet recorded. Return their names."""
    applied: list[str] = []

    table = bookkeeping_table(conn)
    with conn.cursor(row_factory=tuple_row) as cur:
        if table is None:
            table = EARLIER_BOOKKEEPING_TABLE
            cur.execute(
                f"""
                CREATE TABLE {table} (
                    version TEXT PRIMARY KEY,
                    applied_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                    description TEXT NOT NULL DEFAULT ''
                )
                """
            )
        cur.execute(f"SELECT version FROM {table}")
        have = {row[0] for row in cur.fetchall()}

    for path in sorted(migrations_dir().glob("*.sql")):
        version = path.stem
        if version in have:
            continue
        sql = path.read_text(encoding="utf-8")
        # Each file is one transaction of its own (BEGIN ... COMMIT); run it as a script.
        with conn.cursor() as cur:
            cur.execute(sql)
        # The migration may have renamed the bookkeeping table, so find it again.
        table = _require_bookkeeping_table(conn)
        with conn.cursor() as cur:
            # The file records itself; this makes sure of it if a file does not.
            cur.execute(
                f"""
                INSERT INTO {table} (version, description)
                VALUES (%s, %s)
                ON CONFLICT (version) DO NOTHING
                """,
                (version, path.name),
            )
        conn.commit()
        applied.append(version)
    return applied
