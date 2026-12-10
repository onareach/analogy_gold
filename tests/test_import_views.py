"""The two views over the import tables: vw_import_files and vw_import_records.

Each test writes a few rows straight into the tables and reads them back
through the views.
"""

from __future__ import annotations

from datetime import date

import pytest
from psycopg.types.json import Jsonb

pytestmark = pytest.mark.db

SHA_A = "a" * 64
SHA_B = "b" * 64

FILES_VIEW_COLUMNS = [
    "import_file_id", "dataset_name", "source_name", "stored_path", "path_in_source", "file_role", "split_label",
    "serialization", "record_layout", "record_id_field", "byte_size", "sha256", "record_count",
    "imported_record_count", "imported_at", "file_notes",
    "import_dataset_id", "dataset_description", "dataset_creators", "dataset_citation", "dataset_license", "dataset_notes",
    "import_source_id", "source_location", "source_revision", "source_citation", "source_license",
    "source_acquired_on", "source_notes",
]
RECORDS_VIEW_COLUMNS = [
    "import_record_id", "dataset_name", "stored_path", "split_label", "record_no", "original_record_id",
    "file_role", "record_layout", "serialization", "record_id_field", "path_in_source", "sha256", "imported_at",
    "source_name", "source_location", "source_revision", "source_acquired_on",
    "import_file_id", "import_dataset_id", "import_source_id", "content",
]

ODD = {"stem": ["Beirut", "public "], "choices": ["\n", "", " c"], "answer": 0, "note": None}


def _one(conn, query: str, values: tuple = ()) -> dict:
    with conn.cursor() as cur:
        cur.execute(query, values)
        return cur.fetchone()


def _all(conn, query: str, values: tuple = ()) -> list[dict]:
    with conn.cursor() as cur:
        cur.execute(query, values)
        return cur.fetchall()


def _source(conn, name: str, **columns) -> int:
    names = ["name", *columns]
    return _one(conn, f"INSERT INTO tbl_import_source ({', '.join(names)}) "
                      f"VALUES ({', '.join(['%s'] * len(names))}) RETURNING import_source_id", (name, *columns.values()))["import_source_id"]


def _dataset(conn, name: str, **columns) -> int:
    names = ["name", *columns]
    return _one(conn, f"INSERT INTO tbl_import_dataset ({', '.join(names)}) "
                      f"VALUES ({', '.join(['%s'] * len(names))}) RETURNING import_dataset_id", (name, *columns.values()))["import_dataset_id"]


def _file(conn, source_id: int, dataset_id: int, stored_path: str, record_count: int, *, sha256: str = SHA_A,
          split_label: str | None = None, record_id_field: str | None = None, notes: str | None = None) -> int:
    return _one(conn,
                """
                INSERT INTO tbl_import_file
                    (import_source_id, import_dataset_id, path_in_source, stored_path, file_role, split_label, serialization,
                     record_layout, record_id_field, byte_size, sha256, record_count, notes)
                VALUES (%s, %s, %s, %s, 'questions', %s, 'jsonl', 'word_question', %s, 120, %s, %s, %s)
                RETURNING import_file_id
                """,
                (source_id, dataset_id, stored_path.split("/", 1)[1], stored_path, split_label,
                 record_id_field, sha256, record_count, notes))["import_file_id"]


def _record(conn, file_id: int, record_no: int, content: dict, original_record_id: str | None = None) -> int:
    return _one(conn, "INSERT INTO tbl_import_record (import_file_id, record_no, original_record_id, content) "
                      "VALUES (%s, %s, %s, %s) RETURNING import_record_id",
                (file_id, record_no, original_record_id, Jsonb(content)))["import_record_id"]


@pytest.fixture
def material(conn) -> dict:
    """Two sources, two datasets and three files. WORDS has two files from the
    same source; EXAM has one file from the other. One file holds no records."""
    pack = _source(conn, "example/word_pack", location="https://example.org/pack", revision="abc123",
                   citation="Packager 2021", license="CC-BY-NC-4.0", acquired_on=date(2026, 11, 10),
                   notes="Repackaged collection.")
    other = _source(conn, "example/exam")
    words = _dataset(conn, "WORDS", description="Word pairs.", creators="A. Author", citation="Author 2013",
                     license="unknown", notes="A note.")
    exam = _dataset(conn, "EXAM")
    test = _file(conn, pack, words, "pack/words/test.jsonl", 2, split_label="test", notes="Saved as found.")
    valid = _file(conn, pack, words, "pack/words/valid.jsonl", 0, split_label="valid", sha256=SHA_B)
    exam_file = _file(conn, other, exam, "exam/test.json", 3, sha256=SHA_B, record_id_field="id")
    records = {
        "words 1": _record(conn, test, 1, ODD),
        "words 2": _record(conn, test, 2, {"stem": ["a", "b"]}),
        "exam 1": _record(conn, exam_file, 1, {"id": "328e33-en", "question": "candle:electric light"}, "328e33-en"),
        "exam 2": _record(conn, exam_file, 2, {"id": "982f17-en"}, "982f17-en"),
    }
    conn.commit()
    return {"pack": pack, "other": other, "words": words, "exam": exam,
            "test": test, "valid": valid, "exam_file": exam_file, "records": records}


def _columns(conn, view: str) -> list[str]:
    return [r["column_name"] for r in _all(
        conn, "SELECT column_name FROM information_schema.columns "
              "WHERE table_schema = 'public' AND table_name = %s ORDER BY ordinal_position", (view,))]


def test_views_have_the_documented_columns(conn):
    assert _columns(conn, "vw_import_files") == FILES_VIEW_COLUMNS
    assert _columns(conn, "vw_import_records") == RECORDS_VIEW_COLUMNS


def test_columns_shared_by_the_two_views_have_the_same_names():
    shared = set(FILES_VIEW_COLUMNS) & set(RECORDS_VIEW_COLUMNS)
    assert shared == {"import_file_id", "dataset_name", "source_name", "stored_path", "path_in_source", "file_role",
                      "split_label", "serialization", "record_layout", "record_id_field", "sha256", "imported_at",
                      "import_dataset_id", "import_source_id", "source_location", "source_revision", "source_acquired_on"}


def test_empty_tables_give_empty_views(conn):
    assert _all(conn, "SELECT * FROM vw_import_files") == []
    assert _all(conn, "SELECT * FROM vw_import_records") == []


def test_records_view_has_exactly_one_row_per_record(conn, material):
    rows = _all(conn, "SELECT import_record_id FROM vw_import_records ORDER BY import_record_id")
    assert [r["import_record_id"] for r in rows] == sorted(material["records"].values())
    assert _one(conn, "SELECT count(*) AS n FROM tbl_import_record")["n"] == len(rows) == 4


def test_records_view_shows_each_record_with_its_file_dataset_and_source(conn, material):
    row = _one(conn, "SELECT * FROM vw_import_records WHERE import_record_id = %s", (material["records"]["words 1"],))
    imported_at = _one(conn, "SELECT imported_at FROM tbl_import_file WHERE import_file_id = %s", (material["test"],))["imported_at"]
    assert row == {
        "import_record_id": material["records"]["words 1"], "dataset_name": "WORDS",
        "stored_path": "pack/words/test.jsonl", "split_label": "test", "record_no": 1, "original_record_id": None,
        "file_role": "questions", "record_layout": "word_question", "serialization": "jsonl",
        "record_id_field": None, "path_in_source": "words/test.jsonl", "sha256": SHA_A, "imported_at": imported_at,
        "source_name": "example/word_pack", "source_location": "https://example.org/pack",
        "source_revision": "abc123", "source_acquired_on": date(2026, 11, 10),
        "import_file_id": material["test"], "import_dataset_id": material["words"], "import_source_id": material["pack"],
        "content": ODD,
    }

    exam = _all(conn, "SELECT record_no, original_record_id, dataset_name, source_name, source_location, split_label, "
                      "record_id_field, import_file_id FROM vw_import_records WHERE dataset_name = 'EXAM' ORDER BY record_no")
    assert exam == [
        {"record_no": n, "original_record_id": i, "dataset_name": "EXAM", "source_name": "example/exam",
         "source_location": None, "split_label": None, "record_id_field": "id", "import_file_id": material["exam_file"]}
        for n, i in ((1, "328e33-en"), (2, "982f17-en"))
    ]


def test_records_view_shows_content_exactly_as_stored(conn, material):
    through_view = _all(conn, "SELECT import_record_id, content::text AS t FROM vw_import_records ORDER BY import_record_id")
    in_table = _all(conn, "SELECT import_record_id, content::text AS t FROM tbl_import_record ORDER BY import_record_id")
    assert through_view == in_table


def test_files_view_has_exactly_one_row_per_file(conn, material):
    rows = _all(conn, "SELECT import_file_id, dataset_name, source_name FROM vw_import_files ORDER BY import_file_id")
    assert rows == [
        {"import_file_id": material["test"], "dataset_name": "WORDS", "source_name": "example/word_pack"},
        {"import_file_id": material["valid"], "dataset_name": "WORDS", "source_name": "example/word_pack"},
        {"import_file_id": material["exam_file"], "dataset_name": "EXAM", "source_name": "example/exam"},
    ]


def test_files_view_shows_each_file_with_its_dataset_and_source(conn, material):
    row = _one(conn, "SELECT * FROM vw_import_files WHERE import_file_id = %s", (material["test"],))
    imported_at = _one(conn, "SELECT imported_at FROM tbl_import_file WHERE import_file_id = %s", (material["test"],))["imported_at"]
    assert row == {
        "import_file_id": material["test"], "dataset_name": "WORDS", "source_name": "example/word_pack",
        "stored_path": "pack/words/test.jsonl", "path_in_source": "words/test.jsonl", "file_role": "questions",
        "split_label": "test", "serialization": "jsonl", "record_layout": "word_question", "record_id_field": None,
        "byte_size": 120, "sha256": SHA_A, "record_count": 2, "imported_record_count": 2,
        "imported_at": imported_at, "file_notes": "Saved as found.",
        "import_dataset_id": material["words"], "dataset_description": "Word pairs.", "dataset_creators": "A. Author",
        "dataset_citation": "Author 2013", "dataset_license": "unknown", "dataset_notes": "A note.",
        "import_source_id": material["pack"], "source_location": "https://example.org/pack", "source_revision": "abc123",
        "source_citation": "Packager 2021", "source_license": "CC-BY-NC-4.0",
        "source_acquired_on": date(2026, 11, 10), "source_notes": "Repackaged collection.",
    }


def test_files_view_counts_the_records_actually_held(conn, material):
    """record_count is what was counted in the file at import; imported_record_count
    is what the database holds now. The view reports both and corrects neither."""
    counts = {r["stored_path"]: (r["record_count"], r["imported_record_count"])
              for r in _all(conn, "SELECT stored_path, record_count, imported_record_count FROM vw_import_files")}
    assert counts == {
        "pack/words/test.jsonl": (2, 2),
        "pack/words/valid.jsonl": (0, 0),   # a file with no records still appears
        "exam/test.json": (3, 2),           # one record short of what the file was recorded to hold
    }
