"""The import procedure, and the independent verification, on small files.

Each test writes its own source files into a temporary retained-files folder
and imports them into the test database.
"""

from __future__ import annotations

import hashlib
import os
from datetime import date
from pathlib import Path

import pytest

from analogy_gold.importing import ImportFailure, run_import, verify_imports
from analogy_gold.importing.config import parse_import_config
from analogy_gold.importing.importer import ALREADY_IMPORTED, IMPORTED

pytestmark = pytest.mark.db

WORDS_TEST = (
    b'{"stem": ["Beirut", "Lebanon"], "answer": 1, "choice": [["China", "Gabon"], ["Belgrade", "Serbia"]], "prefix": "capital-world"}\n'
    b'{"stem": ["public ", "state"], "answer": 0, "choice": [["a", "b"], ["", " c"], ["a", "b"]], "prefix": ""}'
)
WORDS_VALID = b'{"stem": ["hitler", "dictator"], "answer": 0, "choice": [["x", "y"]], "prefix": "E01"}\n'
EXAM = (  # JSON Lines in a file named .json, with the source's own identifiers
    b'{"id": "328e33-en", "question": "candle:electric light", "choices": {"label": ["A", "B", "C"], '
    b'"text": ["abacus:computer", "carrier pigeon:telegraph", "\\n"]}, "answerKey": "A", "relation": [[], [[]]]}\n'
    b'{"id": "982f17-en", "question": "plant:coal", "choices": {"label": ["A"], "text": ["milk:yogurt"]}, '
    b'"answerKey": "A", "relation": [[["plant", "coal", "R3.7"]]]}\n'
)
STORIES = (  # CSV with CR LF row endings and cells that contain line breaks
    b"Index,Sentence,Options,Label\r\n"
    b'0,"He said ""go"", and left.","A. one\nB. two\nC. three\nD. four",C\r\n'
    b"1,  padded  ,,\r\n"
    b'2,"spans\r\ntwo lines",x,""'
)
TERM_LISTS = b'{"id": 7, "source": ["sun", "planet"], "target": ["nucleus", "electron"]}\n'


def _entry(raw: Path, stored_path: str, data: bytes, record_count: int, **settings) -> dict:
    """Write a source file and return its [[file]] entry."""
    target = raw / stored_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return {
        "stored_path": stored_path,
        "path_in_source": stored_path.split("/", 1)[1],
        "file_role": "questions",
        "byte_size": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "record_count": record_count,
        **settings,
    }


SOURCES = [
    {"key": "pack", "name": "example/word_pack", "location": "https://example.org/pack",
     "revision": "abc123", "citation": "Packager 2021", "license": "CC-BY-NC-4.0",
     "acquired_on": date(2026, 11, 10), "notes": "Repackaged collection."},
    {"key": "stories", "name": "example/stories"},
]
DATASETS = [
    {"name": "WORDS", "description": "Word pairs.", "creators": "A. Author", "citation": "Author 2013",
     "license": "unknown", "notes": "A note."},
    {"name": "EXAM"},
    {"name": "STORIES"},
]


@pytest.fixture
def raw(tmp_path: Path) -> Path:
    folder = tmp_path / "raw"
    folder.mkdir()
    return folder


def _files(raw: Path) -> list[dict]:
    words = {"source": "pack", "dataset": "WORDS", "serialization": "jsonl", "record_layout": "word_question"}
    return [
        _entry(raw, "pack/words/test.jsonl", WORDS_TEST, 2, split_label="test", **words),
        _entry(raw, "pack/words/valid.jsonl", WORDS_VALID, 1, split_label="valid", **words),
        _entry(raw, "pack/exam/test.json", EXAM, 2, source="pack", dataset="EXAM", split_label="test",
               serialization="jsonl", record_layout="exam_question", record_id_field="id"),
        _entry(raw, "stories/items.csv", STORIES, 3, source="stories", dataset="STORIES",
               serialization="csv", record_layout="story_question", record_id_field="Index",
               notes="Saved under a shorter name."),
    ]


def _config(files: list[dict], sources=SOURCES, datasets=DATASETS):
    return parse_import_config({"source": sources, "dataset": datasets, "file": files})


def _counts(conn) -> tuple[int, int, int, int]:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT (SELECT count(*) FROM tbl_import_source) AS s, (SELECT count(*) FROM tbl_import_dataset) AS d, "
            "(SELECT count(*) FROM tbl_import_file) AS f, (SELECT count(*) FROM tbl_import_record) AS r"
        )
        row = cur.fetchone()
    return row["s"], row["d"], row["f"], row["r"]


def _records(conn, stored_path: str) -> list[dict]:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT r.record_no, r.original_record_id, r.content FROM tbl_import_record r "
            "JOIN tbl_import_file f ON f.import_file_id = r.import_file_id WHERE f.stored_path = %s ORDER BY r.record_no",
            (stored_path,),
        )
        return cur.fetchall()


def _assert_nothing_imported(conn) -> None:
    conn.rollback()  # see what is actually committed
    assert _counts(conn) == (0, 0, 0, 0)


# ---- What a successful import stores --------------------------------------


def test_import_creates_sources_datasets_files_and_records(conn, raw):
    report = run_import(conn, _config(_files(raw)), raw)

    assert _counts(conn) == (2, 3, 4, 8)
    assert (report.sources_created, report.datasets_created) == (2, 3)
    assert (report.files_imported, report.records_imported) == (4, 8)
    assert {f.status for f in report.files} == {IMPORTED}

    with conn.cursor() as cur:
        cur.execute("SELECT * FROM tbl_import_source WHERE name = 'example/word_pack'")
        source = cur.fetchone()
        cur.execute("SELECT * FROM tbl_import_dataset WHERE name = 'WORDS'")
        dataset = cur.fetchone()
    assert (source["location"], source["revision"], source["citation"], source["license"]) == (
        "https://example.org/pack", "abc123", "Packager 2021", "CC-BY-NC-4.0")
    assert (source["acquired_on"], source["notes"]) == (date(2026, 11, 10), "Repackaged collection.")
    assert (dataset["description"], dataset["creators"], dataset["citation"], dataset["license"],
            dataset["notes"]) == ("Word pairs.", "A. Author", "Author 2013", "unknown", "A note.")


def test_each_file_is_tied_to_its_source_and_dataset_and_described(conn, raw):
    files = _files(raw)
    run_import(conn, _config(files), raw)
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT s.name AS source, d.name AS dataset, f.path_in_source, f.stored_path, f.file_role,
                   f.split_label, f.serialization, f.record_layout, f.record_id_field,
                   f.byte_size, f.sha256, f.record_count, f.notes
            FROM tbl_import_file f
            JOIN tbl_import_source s ON s.import_source_id = f.import_source_id
            JOIN tbl_import_dataset d ON d.import_dataset_id = f.import_dataset_id
            ORDER BY f.import_file_id
            """
        )
        rows = cur.fetchall()

    assert [(r["source"], r["dataset"], r["stored_path"]) for r in rows] == [
        ("example/word_pack", "WORDS", "pack/words/test.jsonl"),
        ("example/word_pack", "WORDS", "pack/words/valid.jsonl"),
        ("example/word_pack", "EXAM", "pack/exam/test.json"),
        ("example/stories", "STORIES", "stories/items.csv"),
    ]
    for row, entry in zip(rows, files):
        for name in ("path_in_source", "file_role", "serialization", "record_layout",
                     "byte_size", "sha256", "record_count"):
            assert row[name] == entry[name]
        for name in ("split_label", "record_id_field", "notes"):
            assert row[name] == entry.get(name)


def test_records_keep_position_identifier_names_and_values(conn, raw):
    run_import(conn, _config(_files(raw)), raw)

    words = _records(conn, "pack/words/test.jsonl")
    assert [(r["record_no"], r["original_record_id"]) for r in words] == [(1, None), (2, None)]
    assert words[0]["content"] == {
        "stem": ["Beirut", "Lebanon"], "answer": 1,
        "choice": [["China", "Gabon"], ["Belgrade", "Serbia"]], "prefix": "capital-world"}
    assert words[1]["content"] == {  # trailing space, empty text, repeated choice, order of choices
        "stem": ["public ", "state"], "answer": 0,
        "choice": [["a", "b"], ["", " c"], ["a", "b"]], "prefix": ""}

    exam = _records(conn, "pack/exam/test.json")
    assert [(r["record_no"], r["original_record_id"]) for r in exam] == [(1, "328e33-en"), (2, "982f17-en")]
    assert exam[0]["content"]["choices"]["text"] == ["abacus:computer", "carrier pigeon:telegraph", "\n"]
    assert exam[0]["content"]["relation"] == [[], [[]]]
    assert exam[0]["content"]["answerKey"] == "A"

    stories = _records(conn, "stories/items.csv")
    assert [(r["record_no"], r["original_record_id"]) for r in stories] == [(1, "0"), (2, "1"), (3, "2")]
    assert [r["content"] for r in stories] == [
        {"Index": "0", "Sentence": 'He said "go", and left.',
         "Options": "A. one\nB. two\nC. three\nD. four", "Label": "C"},
        {"Index": "1", "Sentence": "  padded  ", "Options": "", "Label": ""},
        {"Index": "2", "Sentence": "spans\r\ntwo lines", "Options": "x", "Label": ""},
    ]


def test_numeric_identifier_is_stored_as_its_text(conn, raw):
    files = [_entry(raw, "pack/lists/data.jsonl", TERM_LISTS, 1, source="pack", dataset="WORDS",
                    file_role="mappings", serialization="jsonl", record_layout="term_list",
                    record_id_field="id")]
    run_import(conn, _config(files), raw)
    (record,) = _records(conn, "pack/lists/data.jsonl")
    assert record["original_record_id"] == "7"
    assert record["content"]["id"] == 7  # the value itself stays a number


def test_serialization_is_taken_from_the_configuration_not_the_file_name(conn, raw):
    files = [_entry(raw, "pack/odd/lines.csv", WORDS_VALID, 1, source="pack", dataset="WORDS",
                    serialization="jsonl", record_layout="word_question")]
    run_import(conn, _config(files), raw)
    (record,) = _records(conn, "pack/odd/lines.csv")
    assert record["content"]["stem"] == ["hitler", "dictator"]


# ---- Repeated imports -----------------------------------------------------


def test_second_run_adds_nothing(conn, raw):
    config = _config(_files(raw))
    run_import(conn, config, raw)
    with conn.cursor() as cur:
        cur.execute("SELECT import_file_id, imported_at FROM tbl_import_file ORDER BY import_file_id")
        before = cur.fetchall()

    report = run_import(conn, config, raw)

    assert _counts(conn) == (2, 3, 4, 8)
    assert {f.status for f in report.files} == {ALREADY_IMPORTED}
    assert (report.sources_created, report.datasets_created, report.records_imported) == (0, 0, 0)
    with conn.cursor() as cur:
        cur.execute("SELECT import_file_id, imported_at FROM tbl_import_file ORDER BY import_file_id")
        assert cur.fetchall() == before


def test_identical_file_in_another_collection_is_imported_in_its_own_right(conn, raw):
    files = _files(raw) + [
        _entry(raw, "stories/copy/test.jsonl", WORDS_TEST, 2, source="stories", dataset="STORIES",
               serialization="jsonl", record_layout="word_question")]
    run_import(conn, _config(files), raw)

    assert _counts(conn) == (2, 3, 5, 10)
    with conn.cursor() as cur:
        cur.execute(
            "SELECT d.name FROM tbl_import_file f JOIN tbl_import_dataset d ON d.import_dataset_id = f.import_dataset_id "
            "WHERE f.sha256 = %s ORDER BY d.name",
            (hashlib.sha256(WORDS_TEST).hexdigest(),),
        )
        assert [r["name"] for r in cur.fetchall()] == ["STORIES", "WORDS"]


def test_file_added_later_joins_the_source_and_dataset_already_there(conn, raw):
    files = _files(raw)
    run_import(conn, _config(files[:1]), raw)
    assert _counts(conn) == (1, 1, 1, 2)

    report = run_import(conn, _config(files[:2]), raw)

    assert _counts(conn) == (1, 1, 2, 3)
    assert [f.status for f in report.files] == [ALREADY_IMPORTED, IMPORTED]
    with conn.cursor() as cur:
        cur.execute("SELECT count(DISTINCT import_source_id) AS s, count(DISTINCT import_dataset_id) AS d FROM tbl_import_file")
        assert cur.fetchone() == {"s": 1, "d": 1}


def test_separate_acquisition_with_the_same_source_name_gets_its_own_row(conn, raw):
    """A source is one acquisition. It is recognized by its files, not its name."""
    first, second, *_ = _files(raw)
    run_import(conn, _config([first]), raw)
    run_import(conn, _config([second]), raw)  # a configuration that lists none of the earlier files

    with conn.cursor() as cur:
        cur.execute("SELECT name FROM tbl_import_source ORDER BY import_source_id")
        assert [r["name"] for r in cur.fetchall()] == ["example/word_pack", "example/word_pack"]
        cur.execute("SELECT count(DISTINCT import_source_id) AS s, count(DISTINCT import_dataset_id) AS d FROM tbl_import_file")
        assert cur.fetchone() == {"s": 2, "d": 1}  # the dataset, found by name, is shared


def test_retained_file_changed_since_its_import_is_reported(conn, raw):
    files = _files(raw)
    run_import(conn, _config(files), raw)
    changed = WORDS_VALID.replace(b"hitler", b"Hitler")
    files[1] = _entry(raw, "pack/words/valid.jsonl", changed, 1, split_label="valid", source="pack",
                      dataset="WORDS", serialization="jsonl", record_layout="word_question")

    with pytest.raises(ImportFailure, match="pack/words/valid.jsonl: was imported with checksum"):
        run_import(conn, _config(files), raw)
    assert _counts(conn) == (2, 3, 4, 8)
    assert _records(conn, "pack/words/valid.jsonl")[0]["content"]["stem"] == ["hitler", "dictator"]


# ---- Refused imports leave nothing behind ----------------------------------


def test_checksum_mismatch_refuses_the_whole_import(conn, raw):
    files = _files(raw)
    (raw / "stories/items.csv").write_bytes(STORIES.replace(b"padded", b"PADDED"))  # same size

    with pytest.raises(ImportFailure, match="stories/items.csv: has checksum"):
        run_import(conn, _config(files), raw)
    _assert_nothing_imported(conn)


def test_size_mismatch_refuses_the_whole_import(conn, raw):
    files = _files(raw)
    (raw / "pack/words/valid.jsonl").write_bytes(WORDS_VALID + b"\n")

    with pytest.raises(ImportFailure, match="pack/words/valid.jsonl: is 88 bytes; the configuration expects 87"):
        run_import(conn, _config(files), raw)
    _assert_nothing_imported(conn)


def test_unexpected_number_of_records_refuses_the_whole_import(conn, raw):
    files = _files(raw)
    files[3]["record_count"] = 4

    with pytest.raises(ImportFailure, match="stories/items.csv: holds 3 records; the configuration expects 4"):
        run_import(conn, _config(files), raw)
    _assert_nothing_imported(conn)


def test_malformed_record_refuses_the_whole_import(conn, raw):
    files = _files(raw)
    broken = WORDS_TEST + b'\n{"stem": ["unfinished"'
    files.append(_entry(raw, "pack/words/broken.jsonl", broken, 3, source="pack", dataset="WORDS",
                        serialization="jsonl", record_layout="word_question"))

    with pytest.raises(ImportFailure, match="pack/words/broken.jsonl: line 3 is not valid JSON"):
        run_import(conn, _config(files), raw)
    _assert_nothing_imported(conn)  # the four good files were not imported either


def test_record_without_its_identifier_refuses_the_whole_import(conn, raw):
    files = _files(raw)
    files[0]["record_id_field"] = "id"  # these records have no such field

    with pytest.raises(ImportFailure, match="pack/words/test.jsonl: record 1 has no field 'id'"):
        run_import(conn, _config(files), raw)
    _assert_nothing_imported(conn)


def test_every_unusable_file_is_named_at_once(conn, raw):
    files = _files(raw)
    (raw / "pack/words/test.jsonl").unlink()
    (raw / "stories/items.csv").write_bytes(b"a,b\n1\n")

    with pytest.raises(ImportFailure) as failure:
        run_import(conn, _config(files), raw)
    assert "pack/words/test.jsonl: no file at" in str(failure.value)
    assert "stories/items.csv: is 6 bytes" in str(failure.value)
    _assert_nothing_imported(conn)


def test_failure_while_writing_undoes_the_files_already_written(conn, raw):
    """The last file passes every check on the file itself but holds a value
    PostgreSQL cannot store. By then the other four files have been written.
    All of it must be undone."""
    files = _files(raw)
    unstorable = b'{"stem": ["zero\\u0000byte"]}\n'
    files.append(_entry(raw, "stories/unstorable.jsonl", unstorable, 1, source="stories",
                        dataset="STORIES", serialization="jsonl", record_layout="word_question"))

    with pytest.raises(ImportFailure, match="stories/unstorable.jsonl: the database refused the import"):
        run_import(conn, _config(files), raw)
    _assert_nothing_imported(conn)

    # The same connection is usable afterwards, and the good files then import.
    run_import(conn, _config(files[:4]), raw)
    assert _counts(conn) == (2, 3, 4, 8)


# ---- Stored paths stay inside the retained-files folder --------------------


@pytest.mark.parametrize("stored_path", ["../outside.jsonl", "pack/../../outside.jsonl", "/tmp/outside.jsonl"])
def test_stored_path_outside_the_folder_is_refused(conn, raw, stored_path):
    (raw.parent / "outside.jsonl").write_bytes(WORDS_VALID)
    entry = _entry(raw, "pack/words/valid.jsonl", WORDS_VALID, 1, source="pack", dataset="WORDS",
                   serialization="jsonl", record_layout="word_question")
    entry["stored_path"] = stored_path

    with pytest.raises(ImportFailure, match="must be relative and may not contain"):
        run_import(conn, _config([entry]), raw)
    _assert_nothing_imported(conn)


def test_link_that_leads_outside_the_folder_is_refused(conn, raw):
    (raw.parent / "outside.jsonl").write_bytes(WORDS_VALID)
    entry = _entry(raw, "pack/words/valid.jsonl", WORDS_VALID, 1, source="pack", dataset="WORDS",
                   serialization="jsonl", record_layout="word_question")
    os.symlink(raw.parent / "outside.jsonl", raw / "pack/words/link.jsonl")
    entry["stored_path"] = "pack/words/link.jsonl"

    with pytest.raises(ImportFailure, match="leads outside"):
        run_import(conn, _config([entry]), raw)
    _assert_nothing_imported(conn)


# ---- Independent verification ----------------------------------------------


def test_verification_passes_after_an_import(conn, raw):
    run_import(conn, _config(_files(raw)), raw)
    checks = verify_imports(conn, raw)

    assert [c.stored_path for c in checks] == [
        "pack/words/test.jsonl", "pack/words/valid.jsonl", "pack/exam/test.json", "stories/items.csv"]
    assert [c.records_compared for c in checks] == [2, 1, 2, 3]
    assert all(c.ok for c in checks), [c.problems for c in checks]


@pytest.mark.parametrize(
    ("damage", "stored_path", "expected"),
    [
        ("UPDATE tbl_import_record SET content = jsonb_set(content, '{stem,0}', '\"public\"') "
         "WHERE content -> 'stem' ->> 0 = 'public '",
         "pack/words/test.jsonl", "record 2: content differs"),
        ("UPDATE tbl_import_record SET content = content || '{\"Label\": \"c\"}' WHERE content ->> 'Label' = 'C'",
         "stories/items.csv", "record 1: content differs"),
        ("UPDATE tbl_import_record SET content = content - 'relation' WHERE original_record_id = '982f17-en'",
         "pack/exam/test.json", "record 2: content differs"),
        ("UPDATE tbl_import_record SET original_record_id = '328E33-EN' WHERE original_record_id = '328e33-en'",
         "pack/exam/test.json", "record 1: original_record_id differs"),
        ("DELETE FROM tbl_import_record WHERE original_record_id = '1' AND content ? 'Sentence'",
         "stories/items.csv", "3 records in the file, record_count 3, 2 rows in tbl_import_record"),
        ("UPDATE tbl_import_file SET sha256 = repeat('0', 64) WHERE stored_path = 'pack/words/valid.jsonl'",
         "pack/words/valid.jsonl", "file has checksum"),
    ],
)
def test_verification_detects_a_difference(conn, raw, damage, stored_path, expected):
    run_import(conn, _config(_files(raw)), raw)
    with conn.cursor() as cur:
        cur.execute(damage)
        assert cur.rowcount == 1

    checks = {c.stored_path: c for c in verify_imports(conn, raw)}

    assert any(expected in problem for problem in checks[stored_path].problems), checks[stored_path].problems
    assert all(c.ok for path, c in checks.items() if path != stored_path)


def test_verification_detects_a_changed_or_missing_retained_file(conn, raw):
    run_import(conn, _config(_files(raw)), raw)
    (raw / "stories/items.csv").write_bytes(STORIES.replace(b"padded", b"PADDED"))
    (raw / "pack/exam/test.json").unlink()

    checks = {c.stored_path: c for c in verify_imports(conn, raw)}

    assert any("file has checksum" in p for p in checks["stories/items.csv"].problems)
    assert any("record 2: content differs" in p for p in checks["stories/items.csv"].problems)
    assert any("no file at" in p for p in checks["pack/exam/test.json"].problems)
    assert checks["pack/words/test.jsonl"].ok and checks["pack/words/valid.jsonl"].ok
