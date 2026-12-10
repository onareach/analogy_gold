"""Show that a migration left the existing columns of the views as they were.

Run on 2026-12-03, before and after migration 0012, which drops four views
and creates them again with added columns. Kept as a record.

    record FILE    Write to FILE, for every view, its columns, its number of
                   rows and a fingerprint of its rows.
    compare FILE   Compute the same again, over the columns listed in FILE
                   only, and say for each view whether rows and fingerprint
                   are the same. Columns added since are named, not compared.

The fingerprint of a view is a checksum over every row, taking the recorded
columns in their recorded order. It does not depend on the order of the rows.
Two fingerprints are equal only if the view shows the same rows with the same
values in those columns.

It reads the database named by ANALOGY_GOLD_DATABASE_URL (or .env) and
changes nothing.

    .venv/bin/python scripts/one_time/2026-12-03_view_fingerprint.py record /tmp/views_before.json
    .venv/bin/python scripts/one_time/2026-12-03_view_fingerprint.py compare /tmp/views_before.json
"""

from __future__ import annotations

import json
import sys

from analogy_gold.db.connection import connect


def _columns(cur) -> dict[str, list[str]]:
    cur.execute(
        """
        SELECT c.table_name, c.column_name
        FROM information_schema.columns c
        JOIN information_schema.views v ON v.table_schema = c.table_schema AND v.table_name = c.table_name
        WHERE c.table_schema = 'public'
        ORDER BY c.table_name, c.ordinal_position
        """
    )
    columns: dict[str, list[str]] = {}
    for row in cur.fetchall():
        columns.setdefault(row["table_name"], []).append(row["column_name"])
    return columns


def _fingerprint(cur, view: str, columns: list[str]) -> tuple[int, str]:
    listed = ", ".join(f'"{c}"' for c in columns)
    cur.execute(
        f"""
        SELECT count(*) AS row_count, md5(coalesce(string_agg(h, '' ORDER BY h), '')) AS fingerprint
        FROM (SELECT md5(ROW({listed})::text) AS h FROM "{view}") x
        """
    )
    row = cur.fetchone()
    return row["row_count"], row["fingerprint"]


def main() -> int:
    if len(sys.argv) != 3 or sys.argv[1] not in ("record", "compare"):
        print(__doc__)
        return 2
    mode, path = sys.argv[1:]
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SET default_transaction_read_only = on")
        present = _columns(cur)
        if mode == "record":
            recorded = {}
            for view, columns in present.items():
                rows, fingerprint = _fingerprint(cur, view, columns)
                recorded[view] = {"columns": columns, "rows": rows, "fingerprint": fingerprint}
                print(f"{view:<32}{len(columns):>4} columns {rows:>9,} rows  {fingerprint}")
            with open(path, "w", encoding="utf-8") as out:
                json.dump(recorded, out, indent=1)
            return 0

        with open(path, encoding="utf-8") as source:
            recorded = json.load(source)
        different = 0
        for view, before in recorded.items():
            if view not in present or not set(before["columns"]) <= set(present[view]):
                print(f"{'DIFFERENT':<11}{view}: the view or some of its recorded columns are gone")
                different += 1
                continue
            rows, fingerprint = _fingerprint(cur, view, before["columns"])
            same = (rows, fingerprint) == (before["rows"], before["fingerprint"])
            different += not same
            added = [c for c in present[view] if c not in before["columns"]]
            print(
                f"{'same' if same else 'DIFFERENT':<11}{view:<32}{len(before['columns']):>4} columns {rows:>9,} rows"
                + (f"   added: {', '.join(added)}" if added else "")
            )
        new = sorted(set(present) - set(recorded))
        print(f"\n{len(recorded)} views compared; {different} differ. New views: {', '.join(new) or 'none'}.")
        return 1 if different else 0


if __name__ == "__main__":
    sys.exit(main())
