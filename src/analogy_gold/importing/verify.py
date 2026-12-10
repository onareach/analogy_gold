"""Compare what the database holds with the retained source files.

This is a check on the importer, so it does not use the importer's readers or
the import configuration. It works from the database alone: for every row of
tbl_import_file it finds the retained file, reads it with the separate parsers
below, and compares every record.

For each file it checks:

- the retained file is where stored_path says, with the recorded size and checksum;
- the number of records in the file, the recorded record_count and the number
  of rows in tbl_import_record all agree;
- record positions run 1, 2, 3 ... with none missing;
- each record's content equals the source record: the same field names and
  the same values, compared exactly;
- each record's original_record_id equals the identifier in the source record.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import psycopg

from analogy_gold.importing.paths import StoredPathError, resolve_stored_path

MAX_PROBLEMS_PER_FILE = 5


@dataclass
class FileCheck:
    file_id: int
    stored_path: str
    dataset: str
    records_compared: int = 0
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


class _Unreadable(Exception):
    pass


def _jsonl_records(data: bytes) -> list[dict[str, Any]]:
    lines = data.split(b"\n")
    if lines and lines[-1] == b"":
        lines.pop()
    records = []
    for number, line in enumerate(lines, start=1):
        try:
            records.append(json.loads(line))
        except ValueError as exc:
            raise _Unreadable(f"line {number} is not valid JSON") from exc
    return records


def _csv_rows(text: str) -> list[list[str]]:
    """A plain reading of CSV, one character at a time.

    Cells are separated by commas and rows by line breaks. A cell in double
    quotes may contain commas, line breaks, and doubled quotes that stand for
    one quote. Written without the csv module, as a second opinion on it.
    """
    rows: list[list[str]] = []
    row: list[str] = []
    cell: list[str] = []
    in_quotes = False
    cell_is_empty_so_far = True
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if in_quotes:
            if ch != '"':
                cell.append(ch)
                i += 1
            elif i + 1 < n and text[i + 1] == '"':
                cell.append('"')
                i += 2
            else:
                in_quotes = False
                i += 1
                if i < n and text[i] not in ",\r\n":
                    raise _Unreadable(f"text follows a closing quote at character {i}")
        elif ch == '"' and cell_is_empty_so_far:
            in_quotes = True
            cell_is_empty_so_far = False
            i += 1
        elif ch == ",":
            row.append("".join(cell))
            cell = []
            cell_is_empty_so_far = True
            i += 1
        elif ch in "\r\n":
            row.append("".join(cell))
            rows.append(row)
            row, cell = [], []
            cell_is_empty_so_far = True
            i += 2 if ch == "\r" and i + 1 < n and text[i + 1] == "\n" else 1
        else:
            cell.append(ch)
            cell_is_empty_so_far = False
            i += 1
    if in_quotes:
        raise _Unreadable("a quoted cell is never closed")
    if row or cell or not cell_is_empty_so_far:  # last row without a final line break
        row.append("".join(cell))
        rows.append(row)
    return rows


def _csv_records(data: bytes) -> list[dict[str, Any]]:
    rows = _csv_rows(data.decode("utf-8"))
    if not rows:
        raise _Unreadable("no header row")
    header = rows[0]
    records = []
    for number, row in enumerate(rows[1:], start=1):
        if len(row) != len(header):
            raise _Unreadable(f"record {number} has {len(row)} cells; the header has {len(header)}")
        records.append(dict(zip(header, row)))
    return records


_PARSERS = {"jsonl": _jsonl_records, "csv": _csv_records}


def _exact(value: Any) -> str:
    """A text form in which two values are equal only if they are identical.

    Plain == would call 1, 1.0 and true equal. Field order is ignored, because
    jsonb does not keep it.
    """
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def _expected_id(source: dict[str, Any], id_field: str | None) -> str | None:
    if id_field is None:
        return None
    value = source.get(id_field)
    return value if isinstance(value, str) else json.dumps(value)


def _check_file(cur: psycopg.Cursor, raw_dir: Path, f: dict) -> FileCheck:
    check = FileCheck(f["import_file_id"], f["stored_path"], f["dataset_name"])

    def problem(text: str) -> None:
        if len(check.problems) < MAX_PROBLEMS_PER_FILE:
            check.problems.append(text)
        elif len(check.problems) == MAX_PROBLEMS_PER_FILE:
            check.problems.append("further problems not listed")

    try:
        data = resolve_stored_path(raw_dir, f["stored_path"]).read_bytes()
    except (StoredPathError, OSError) as exc:
        problem(str(exc))
        return check

    if len(data) != f["byte_size"]:
        problem(f"file is {len(data):,} bytes; {f['byte_size']:,} recorded")
    sha256 = hashlib.sha256(data).hexdigest()
    if sha256 != f["sha256"]:
        problem(f"file has checksum {sha256}; {f['sha256']} recorded")

    parser = _PARSERS.get(f["serialization"])
    if parser is None:
        problem(f"no parser for serialization {f['serialization']!r}")
        return check
    try:
        source_records = parser(data)
    except (_Unreadable, UnicodeDecodeError) as exc:
        problem(f"file cannot be read: {exc}")
        return check

    cur.execute(
        "SELECT record_no, original_record_id, content FROM tbl_import_record "
        "WHERE import_file_id = %s ORDER BY record_no",
        (f["import_file_id"],),
    )
    stored = cur.fetchall()

    if not (len(source_records) == f["record_count"] == len(stored)):
        problem(
            f"{len(source_records):,} records in the file, record_count {f['record_count']:,}, "
            f"{len(stored):,} rows in tbl_import_record"
        )
    if [row["record_no"] for row in stored] != list(range(1, len(stored) + 1)):
        problem("record positions do not run 1, 2, 3 ... without a gap")

    for row, source in zip(stored, source_records):
        check.records_compared += 1
        if _exact(row["content"]) != _exact(source):
            problem(f"record {row['record_no']}: content differs from the source record")
        if row["original_record_id"] != _expected_id(source, f["record_id_field"]):
            problem(f"record {row['record_no']}: original_record_id differs from the source record")
    return check


def verify_imports(conn: psycopg.Connection, raw_dir: Path) -> list[FileCheck]:
    """Check every imported file against its retained file. Changes nothing."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT f.import_file_id, f.stored_path, f.serialization, f.record_id_field,
                   f.byte_size, f.sha256, f.record_count, d.name AS dataset_name
            FROM tbl_import_file f
            JOIN tbl_import_dataset d ON d.import_dataset_id = f.import_dataset_id
            ORDER BY f.import_file_id
            """
        )
        files = cur.fetchall()
        return [_check_file(cur, raw_dir, f) for f in files]
