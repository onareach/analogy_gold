"""The import tables accept and reject what docs/import_data_dictionary.md says.

These tests exercise the table definitions only. They are not an import
procedure: every row is written to the test database and rolled back.
"""

from __future__ import annotations

import pytest
from psycopg import errors
from psycopg.types.json import Jsonb

pytestmark = pytest.mark.db

SHA_A = "a" * 64
SHA_B = "b" * 64


def _source(conn, name="example source", revision=None) -> int:
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO tbl_import_source (name, revision) VALUES (%s, %s) RETURNING import_source_id",
            (name, revision),
        )
        return cur.fetchone()["import_source_id"]


def _dataset(conn, name="EXAMPLE") -> int:
    with conn.cursor() as cur:
        cur.execute("INSERT INTO tbl_import_dataset (name) VALUES (%s) RETURNING import_dataset_id", (name,))
        return cur.fetchone()["import_dataset_id"]


def _file(conn, source_id, dataset_id, *, path_in_source="a.jsonl",
          stored_path="example/a.jsonl", sha256=SHA_A) -> int:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO tbl_import_file
                (import_source_id, import_dataset_id, path_in_source, stored_path, file_role,
                 serialization, record_layout, byte_size, sha256, record_count)
            VALUES (%s, %s, %s, %s, 'questions', 'jsonl', 'example_layout', 10, %s, 1)
            RETURNING import_file_id
            """,
            (source_id, dataset_id, path_in_source, stored_path, sha256),
        )
        return cur.fetchone()["import_file_id"]


def _record(conn, file_id, record_no=1, content=None, original_record_id=None) -> int:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO tbl_import_record (import_file_id, record_no, original_record_id, content)
            VALUES (%s, %s, %s, %s) RETURNING import_record_id
            """,
            (file_id, record_no, original_record_id, Jsonb(content if content is not None else {})),
        )
        return cur.fetchone()["import_record_id"]


def test_two_sources_may_share_a_name_without_a_revision(conn):
    assert _source(conn, "same name") != _source(conn, "same name")


def test_dataset_name_is_unique(conn):
    _dataset(conn, "SAT")
    with pytest.raises(errors.UniqueViolation):
        _dataset(conn, "SAT")


def test_identical_file_from_a_second_source_is_accepted(conn):
    d = _dataset(conn)
    _file(conn, _source(conn), d, stored_path="first/a.jsonl", sha256=SHA_A)
    _file(conn, _source(conn), d, stored_path="second/a.jsonl", sha256=SHA_A)
    with conn.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM tbl_import_file WHERE sha256 = %s", (SHA_A,))
        assert cur.fetchone()["n"] == 2


def test_same_retained_file_cannot_be_imported_twice(conn):
    d = _dataset(conn)
    _file(conn, _source(conn), d, stored_path="first/a.jsonl")
    with pytest.raises(errors.UniqueViolation):
        _file(conn, _source(conn), d, stored_path="first/a.jsonl", sha256=SHA_B)


def test_a_path_names_one_file_within_a_source(conn):
    s, d = _source(conn), _dataset(conn)
    _file(conn, s, d, path_in_source="a.jsonl", stored_path="first/a.jsonl")
    with pytest.raises(errors.UniqueViolation):
        _file(conn, s, d, path_in_source="a.jsonl", stored_path="other/a.jsonl")


@pytest.mark.parametrize(
    "overrides",
    [
        {"stored_path": "/Users/someone/a.jsonl"},  # absolute path
        {"sha256": "A" * 64},  # not lowercase hexadecimal
        {"sha256": "abc"},  # wrong length
    ],
)
def test_malformed_file_rows_are_rejected(conn, overrides):
    with pytest.raises(errors.CheckViolation):
        _file(conn, _source(conn), _dataset(conn), **overrides)


def test_file_needs_an_existing_source_and_dataset(conn):
    with pytest.raises(errors.ForeignKeyViolation):
        _file(conn, 999_999, _dataset(conn))


def test_record_position_is_unique_within_a_file_and_starts_at_one(conn):
    f = _file(conn, _source(conn), _dataset(conn))
    _record(conn, f, 1)
    with pytest.raises(errors.CheckViolation):
        with conn.transaction():
            _record(conn, f, 0)
    with pytest.raises(errors.UniqueViolation):
        _record(conn, f, 1)


@pytest.mark.parametrize("table", ["tbl_import_file", "tbl_import_source", "tbl_import_dataset"])
def test_rows_still_in_use_cannot_be_deleted(conn, table):
    """A file with records, and a source or dataset with files, stay put."""
    s, d = _source(conn), _dataset(conn)
    f = _file(conn, s, d)
    _record(conn, f)
    row_id = {"tbl_import_file": f, "tbl_import_source": s, "tbl_import_dataset": d}[table]
    key = table.removeprefix("tbl_") + "_id"  # the primary key is named after its table
    with pytest.raises(errors.ForeignKeyViolation):
        with conn.cursor() as cur:
            cur.execute(f"DELETE FROM {table} WHERE {key} = %s", (row_id,))


def test_content_keeps_values_exactly(conn):
    original = {
        "stem": ["Beirut", "Lebanon"],
        "choice": [["public ", "CPU"], ["b", "a"]],
        "text": ["abacus:computer", "\n", ""],
        "answer": 1,
    }
    f = _file(conn, _source(conn), _dataset(conn))
    rid = _record(conn, f, content=original, original_record_id="0")
    with conn.cursor() as cur:
        cur.execute("SELECT content, original_record_id FROM tbl_import_record WHERE import_record_id = %s", (rid,))
        row = cur.fetchone()
    assert row["content"] == original
    assert row["original_record_id"] == "0"
