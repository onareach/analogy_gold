"""Import retained source files into the four import tables, as they are.

One procedure serves every file. What differs between files (serialization,
identifier field, role, layout, split) comes from the import configuration.
Nothing here looks inside a record beyond finding its identifier.

An import run has two steps:

1. Every file is read and checked first: its location, size, checksum,
   records and number of records. The database is not touched.
2. Everything is then written in a single transaction. If anything fails,
   the database is left exactly as it was.

Running the same import again adds nothing: a file whose stored path is
already in tbl_import_file is recognized and skipped.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import psycopg

from analogy_gold.importing.config import FileEntry, ImportConfig
from analogy_gold.importing.paths import StoredPathError, resolve_stored_path
from analogy_gold.importing.readers import SourceFileError, SourceRecord, read_records

IMPORTED = "imported"
ALREADY_IMPORTED = "already imported"


class ImportFailure(Exception):
    """The import was refused. Nothing was written to the database."""


@dataclass
class FileOutcome:
    stored_path: str
    dataset: str
    status: str  # IMPORTED or ALREADY_IMPORTED
    record_count: int


@dataclass
class ImportReport:
    files: list[FileOutcome] = field(default_factory=list)
    sources_created: int = 0
    datasets_created: int = 0

    @property
    def files_imported(self) -> int:
        return sum(1 for f in self.files if f.status == IMPORTED)

    @property
    def records_imported(self) -> int:
        return sum(f.record_count for f in self.files if f.status == IMPORTED)


@dataclass
class _PreparedFile:
    entry: FileEntry
    byte_size: int
    sha256: str
    records: list[SourceRecord]
    record_ids: list[str | None]


# --------------------------------------------------------------------------
# Step 1: read and check the files. No database access.
# --------------------------------------------------------------------------


def _record_id(fields: dict[str, Any], id_field: str | None, record_no: int) -> str | None:
    """The source's own identifier for a record, exactly as given."""
    if id_field is None:
        return None
    if id_field not in fields:
        raise SourceFileError(f"record {record_no} has no field {id_field!r}")
    value = fields[id_field]
    if isinstance(value, str):
        return value
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    raise SourceFileError(
        f"record {record_no}: field {id_field!r} is neither text nor a whole number"
    )


def _prepare_file(raw_dir: Path, entry: FileEntry) -> _PreparedFile:
    data = resolve_stored_path(raw_dir, entry.stored_path).read_bytes()

    # The checksum is taken from the same bytes that are parsed below.
    sha256 = hashlib.sha256(data).hexdigest()
    if len(data) != entry.byte_size:
        raise SourceFileError(f"is {len(data):,} bytes; the configuration expects {entry.byte_size:,}")
    if sha256 != entry.sha256:
        raise SourceFileError(f"has checksum {sha256}; the configuration expects {entry.sha256}")

    records = read_records(data, entry.serialization)
    if len(records) != entry.record_count:
        raise SourceFileError(
            f"holds {len(records):,} records; the configuration expects {entry.record_count:,}"
        )
    record_ids = [_record_id(r.fields, entry.record_id_field, r.record_no) for r in records]
    return _PreparedFile(entry, len(data), sha256, records, record_ids)


def _prepare_files(raw_dir: Path, config: ImportConfig) -> list[_PreparedFile]:
    prepared, problems = [], []
    for entry in config.files:
        try:
            prepared.append(_prepare_file(raw_dir, entry))
        except (StoredPathError, SourceFileError, OSError) as exc:
            problems.append(f"{entry.stored_path}: {exc}")
    if problems:
        raise ImportFailure("\n".join(problems))
    return prepared


# --------------------------------------------------------------------------
# Step 2: write to the database, inside one transaction.
# --------------------------------------------------------------------------


def _files_already_imported(cur: psycopg.Cursor, prepared: list[_PreparedFile]) -> dict[str, dict]:
    """Rows of tbl_import_file for the stored paths in this run, after checking
    that each still agrees with its retained file and with the configuration."""
    cur.execute(
        """
        SELECT f.stored_path, f.sha256, f.record_count, f.import_source_id,
               d.name AS dataset_name,
               (SELECT count(*) FROM tbl_import_record r WHERE r.import_file_id = f.import_file_id) AS records_stored
        FROM tbl_import_file f
        JOIN tbl_import_dataset d ON d.import_dataset_id = f.import_dataset_id
        WHERE f.stored_path = ANY(%s)
        """,
        ([p.entry.stored_path for p in prepared],),
    )
    already = {row["stored_path"]: row for row in cur.fetchall()}

    problems = []
    for p in prepared:
        row = already.get(p.entry.stored_path)
        if row is None:
            continue
        if row["sha256"] != p.sha256:
            problems.append(
                f"{p.entry.stored_path}: was imported with checksum {row['sha256']}; "
                f"the retained file now has {p.sha256}"
            )
        if row["records_stored"] != row["record_count"]:
            problems.append(
                f"{p.entry.stored_path}: the database holds {row['records_stored']:,} of its "
                f"{row['record_count']:,} records"
            )
        if row["dataset_name"] != p.entry.dataset:
            problems.append(
                f"{p.entry.stored_path}: was imported under dataset {row['dataset_name']!r}; "
                f"the configuration says {p.entry.dataset!r}"
            )
    if problems:
        raise ImportFailure("\n".join(problems))
    return already


def _sources_already_in_use(config: ImportConfig, already: dict[str, dict]) -> dict[str, int]:
    """For each source of the configuration, the tbl_import_source row that its
    already-imported files belong to.

    tbl_import_source has no uniqueness rule, by design, so a source is recognized
    by the files that were acquired from it, not by its name.
    """
    in_use: dict[str, set[int]] = {}
    for entry in config.files:
        row = already.get(entry.stored_path)
        if row is not None:
            in_use.setdefault(entry.source, set()).add(row["import_source_id"])
    mixed = sorted(key for key, ids in in_use.items() if len(ids) > 1)
    if mixed:
        raise ImportFailure(
            "files already imported from more than one source are listed under one source: "
            + ", ".join(mixed)
        )
    return {key: next(iter(ids)) for key, ids in in_use.items()}


def _dataset_id(cur: psycopg.Cursor, config: ImportConfig, name: str, report: ImportReport) -> int:
    cur.execute("SELECT import_dataset_id FROM tbl_import_dataset WHERE name = %s", (name,))
    row = cur.fetchone()
    if row is not None:
        return row["import_dataset_id"]
    d = next(d for d in config.datasets if d.name == name)
    cur.execute(
        """
        INSERT INTO tbl_import_dataset (name, description, creators, citation, license, notes)
        VALUES (%s, %s, %s, %s, %s, %s) RETURNING import_dataset_id
        """,
        (d.name, d.description, d.creators, d.citation, d.license, d.notes),
    )
    report.datasets_created += 1
    return cur.fetchone()["import_dataset_id"]


def _new_source_id(cur: psycopg.Cursor, config: ImportConfig, key: str, report: ImportReport) -> int:
    s = next(s for s in config.sources if s.key == key)
    cur.execute(
        """
        INSERT INTO tbl_import_source (name, location, revision, citation, license, acquired_on, notes)
        VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING import_source_id
        """,
        (s.name, s.location, s.revision, s.citation, s.license, s.acquired_on, s.notes),
    )
    report.sources_created += 1
    return cur.fetchone()["import_source_id"]


def _insert_file(cur: psycopg.Cursor, p: _PreparedFile, source_id: int, dataset_id: int) -> None:
    e = p.entry
    cur.execute(
        """
        INSERT INTO tbl_import_file
            (import_source_id, import_dataset_id, path_in_source, stored_path, file_role, split_label,
             serialization, record_layout, record_id_field, byte_size, sha256,
             record_count, notes)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING import_file_id
        """,
        (
            source_id, dataset_id, e.path_in_source, e.stored_path, e.file_role, e.split_label,
            e.serialization, e.record_layout, e.record_id_field, p.byte_size, p.sha256,
            len(p.records), e.notes,
        ),
    )
    file_id = cur.fetchone()["import_file_id"]
    cur.executemany(
        """
        INSERT INTO tbl_import_record (import_file_id, record_no, original_record_id, content)
        VALUES (%s, %s, %s, %s::jsonb)
        """,
        [
            (file_id, record.record_no, record_id, record.json_text)
            for record, record_id in zip(p.records, p.record_ids)
        ],
    )
    cur.execute("SELECT count(*) AS n FROM tbl_import_record WHERE import_file_id = %s", (file_id,))
    stored = cur.fetchone()["n"]
    if stored != len(p.records):
        raise ImportFailure(
            f"{e.stored_path}: {stored:,} records were stored; {len(p.records):,} were read"
        )


def run_import(conn: psycopg.Connection, config: ImportConfig, raw_dir: Path) -> ImportReport:
    """Import every file of `config` that is not already in the database.

    Raises ImportFailure, having written nothing, if any file or any database
    step is not as expected.
    """
    prepared = _prepare_files(raw_dir, config)

    report = ImportReport()
    with conn.transaction(), conn.cursor() as cur:
        already = _files_already_imported(cur, prepared)
        source_ids = _sources_already_in_use(config, already)
        dataset_ids: dict[str, int] = {}

        for p in prepared:
            e = p.entry
            if e.stored_path in already:
                report.files.append(
                    FileOutcome(e.stored_path, e.dataset, ALREADY_IMPORTED, len(p.records))
                )
                continue
            try:
                if e.dataset not in dataset_ids:
                    dataset_ids[e.dataset] = _dataset_id(cur, config, e.dataset, report)
                if e.source not in source_ids:
                    source_ids[e.source] = _new_source_id(cur, config, e.source, report)
                _insert_file(cur, p, source_ids[e.source], dataset_ids[e.dataset])
            except psycopg.Error as exc:
                raise ImportFailure(f"{e.stored_path}: the database refused the import: {exc}") from exc
            report.files.append(FileOutcome(e.stored_path, e.dataset, IMPORTED, len(p.records)))
    return report
