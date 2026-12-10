"""Migration runner tests on the dedicated test database.

Tests that build a schema from nothing, or from an earlier state, do so in a
scratch schema of the test database and drop it afterwards.
"""

from __future__ import annotations

import uuid
from contextlib import contextmanager

import pytest
from psycopg import errors
from psycopg.types.json import Jsonb

from analogy_gold.db.connection import connection_from_url
from analogy_gold.db.migrate import apply_migrations, bookkeeping_table, migrations_dir

BASELINE = "0005_import_tables"
RENAME = "0006_table_name_prefix"
KEY_NAMES = "0008_descriptive_key_names"
ANALOGY_CORE = "0010_analogy_core"
ANALOGY_SYSTEMS = "0011_analogy_systems"
SOURCE_INFORMATION = "0012_source_information"
IMPORT_TABLES = {"tbl_import_source", "tbl_import_dataset", "tbl_import_file", "tbl_import_record",
                 "tbl_schema_migrations"}
CORE_TABLES = {"tbl_expression", "tbl_expression_term", "tbl_base_target", "tbl_provenance",
               "tbl_provenance_derivation", "tbl_expression_provenance", "tbl_analogy_assertion",
               "tbl_analogy_question", "tbl_question_choice"}
SYSTEM_TABLES = {"tbl_system_analogy", "tbl_system_correspondence", "tbl_system_analogy_question"}
SOURCE_INFORMATION_TABLES = {"tbl_classification_scheme", "tbl_question_classification", "tbl_relation_label",
                             "tbl_expression_relation", "tbl_expression_relation_term"}
TABLES = IMPORT_TABLES | CORE_TABLES | SYSTEM_TABLES | SOURCE_INFORMATION_TABLES
IMPORT_VIEWS = {"vw_import_files", "vw_import_records", "vw_import_fields"}
CORE_VIEWS = {"vw_provenance", "vw_analogy_assertions", "vw_analogy_question_choices", "vw_analogy_questions",
              "vw_base_targets", "vw_analogy_directionality", "vw_analogy_conflicts",
              "vw_expression_provenance", "vw_base_target_provenance"}
SYSTEM_VIEWS = {"vw_system_analogies", "vw_system_correspondences", "vw_system_phenomena",
                "vw_system_analogy_questions"}
SOURCE_INFORMATION_VIEWS = {"vw_classification_schemes", "vw_question_classifications", "vw_relation_labels",
                            "vw_expression_relations"}
VIEWS = IMPORT_VIEWS | CORE_VIEWS | SYSTEM_VIEWS | SOURCE_INFORMATION_VIEWS
EARLIER_TABLES = {"import_source", "import_dataset", "import_file", "import_record", "schema_migrations"}
ARCHIVED = {"0001_init", "0002_phase2_semantic", "0003_phase3_precision", "0004_phase4_fast"}
SHA = "a" * 64


def _all_migrations() -> list[str]:
    return [p.stem for p in sorted(migrations_dir().glob("*.sql"))]


def _tables(conn, schema: str) -> set[str]:
    with conn.cursor() as cur:
        cur.execute("SELECT tablename FROM pg_tables WHERE schemaname = %s", (schema,))
        return {r["tablename"] for r in cur.fetchall()}


def _views(conn, schema: str) -> set[str]:
    with conn.cursor() as cur:
        cur.execute("SELECT viewname FROM pg_views WHERE schemaname = %s", (schema,))
        return {r["viewname"] for r in cur.fetchall()}


def _names(conn, schema: str, query: str) -> set[str]:
    with conn.cursor() as cur:
        cur.execute(query, (schema,))
        return {r["name"] for r in cur.fetchall()}


def _constraints(conn, schema: str) -> set[str]:
    return _names(conn, schema, "SELECT conname AS name FROM pg_constraint WHERE connamespace = %s::regnamespace")


def _indexes(conn, schema: str) -> set[str]:
    return _names(conn, schema, "SELECT indexname AS name FROM pg_indexes WHERE schemaname = %s")


def _sequences(conn, schema: str) -> set[str]:
    return _names(conn, schema, "SELECT sequencename AS name FROM pg_sequences WHERE schemaname = %s")


def _of_the_import_tables(names: set[str]) -> set[str]:
    return {n for n in names if n.startswith(("tbl_import_", "tbl_schema_migrations"))}


def _versions(conn) -> list[str]:
    with conn.cursor() as cur:
        cur.execute(f"SELECT version FROM {bookkeeping_table(conn)} ORDER BY version")
        return [r["version"] for r in cur.fetchall()]


@contextmanager
def _scratch_schema(test_db_url: str):
    """A connection that sees only a new, empty schema of the test database."""
    schema = f"mig_test_{uuid.uuid4().hex[:12]}"
    conn = connection_from_url(test_db_url)
    try:
        with conn.cursor() as cur:
            cur.execute(f"CREATE SCHEMA {schema}")
            cur.execute(f"SET search_path TO {schema}")
        conn.commit()
        yield conn, schema
    finally:
        conn.rollback()
        with conn.cursor() as cur:
            cur.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        conn.commit()
        conn.close()


def _build_database_as_it_was_before_the_rename(conn) -> dict:
    """Put the scratch schema in the state the databases were in before
    migration 0006: the bookkeeping table as the runner then created it, the
    baseline applied as written, and one row in each import table."""
    with conn.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                description TEXT NOT NULL DEFAULT ''
            )
            """
        )
        cur.execute((migrations_dir() / f"{BASELINE}.sql").read_text(encoding="utf-8"))
        cur.execute("INSERT INTO import_source (name, revision) VALUES ('example/pack', 'abc123') RETURNING id")
        source_id = cur.fetchone()["id"]
        cur.execute("INSERT INTO import_dataset (name) VALUES ('WORDS') RETURNING id")
        dataset_id = cur.fetchone()["id"]
        cur.execute(
            """
            INSERT INTO import_file (source_id, dataset_id, path_in_source, stored_path, file_role,
                                     serialization, record_layout, byte_size, sha256, record_count)
            VALUES (%s, %s, 'words/test.jsonl', 'pack/words/test.jsonl', 'questions', 'jsonl', 'word_question', 10, %s, 2)
            RETURNING id
            """,
            (source_id, dataset_id, SHA),
        )
        file_id = cur.fetchone()["id"]
        record_ids = []
        for record_no, (identifier, content) in enumerate(
                (("328e33-en", {"stem": ["Beirut", "Lebanon"]}), (None, {"stem": ["public ", "\n"]})), 1):
            cur.execute(
                "INSERT INTO import_record (file_id, record_no, source_record_id, content) "
                "VALUES (%s, %s, %s, %s) RETURNING id",
                (file_id, record_no, identifier, Jsonb(content)),
            )
            record_ids.append(cur.fetchone()["id"])
        cur.execute("SELECT version, applied_at FROM schema_migrations")
        baseline_row = cur.fetchall()
    conn.commit()
    return {"source_id": source_id, "dataset_id": dataset_id, "file_id": file_id,
            "record_ids": record_ids, "baseline_row": baseline_row}


def test_runner_sees_only_current_migrations():
    """Archived migrations are kept on disk but are out of the runner's reach."""
    seen = set(_all_migrations())
    assert {BASELINE, RENAME, KEY_NAMES, ANALOGY_CORE, ANALOGY_SYSTEMS, SOURCE_INFORMATION} <= seen
    assert not (seen & ARCHIVED)
    archived = {p.stem for p in (migrations_dir() / "archive").glob("*.sql")}
    assert archived == ARCHIVED


@pytest.mark.db
def test_runner_builds_schema_from_nothing(test_db_url):
    """A new, empty database receives every migration in order and ends with
    the current names only. A second run finds nothing left to do."""
    with _scratch_schema(test_db_url) as (conn, schema):
        assert _tables(conn, schema) == set()
        assert bookkeeping_table(conn) is None

        first = apply_migrations(conn)
        assert first == _all_migrations()
        assert first[0] == BASELINE
        assert _tables(conn, schema) == TABLES
        assert _views(conn, schema) == VIEWS
        assert bookkeeping_table(conn) == "tbl_schema_migrations"
        assert _versions(conn) == first

        assert apply_migrations(conn) == []
        assert _versions(conn) == first
        assert _tables(conn, schema) == TABLES


@pytest.mark.db
def test_database_migrated_before_the_renames_keeps_everything(test_db_url):
    """A database that already holds the baseline and data under the earlier
    names is renamed in place, tables first and key columns after: same rows,
    same identifiers, same rules."""
    with _scratch_schema(test_db_url) as (conn, schema):
        before = _build_database_as_it_was_before_the_rename(conn)
        assert _tables(conn, schema) == EARLIER_TABLES
        assert bookkeeping_table(conn) == "schema_migrations"

        applied = apply_migrations(conn)
        assert applied == [m for m in _all_migrations() if m != BASELINE]
        assert applied[0] == RENAME
        assert _tables(conn, schema) == TABLES
        assert apply_migrations(conn) == []

        # Every constraint, index and sequence carries the new prefix.
        for names in (_constraints(conn, schema), _indexes(conn, schema), _sequences(conn, schema)):
            assert names and all(n.startswith("tbl_") for n in names), names
        # The import tables have what they had; the later tables add their own.
        assert len(_of_the_import_tables(_constraints(conn, schema))) == 17
        assert len(_of_the_import_tables(_indexes(conn, schema))) == 9
        assert len(_of_the_import_tables(_sequences(conn, schema))) == 4

        with conn.cursor() as cur:
            # The rows, their identifiers and their relationships are as they were.
            cur.execute("SELECT import_source_id, name, revision FROM tbl_import_source")
            assert cur.fetchall() == [
                {"import_source_id": before["source_id"], "name": "example/pack", "revision": "abc123"}]
            cur.execute("SELECT import_dataset_id, name FROM tbl_import_dataset")
            assert cur.fetchall() == [{"import_dataset_id": before["dataset_id"], "name": "WORDS"}]
            cur.execute("SELECT import_file_id, import_source_id, import_dataset_id, stored_path, sha256 "
                        "FROM tbl_import_file")
            assert cur.fetchall() == [{"import_file_id": before["file_id"], "import_source_id": before["source_id"],
                                       "import_dataset_id": before["dataset_id"],
                                       "stored_path": "pack/words/test.jsonl", "sha256": SHA}]
            cur.execute("SELECT import_record_id, import_file_id, record_no, original_record_id, content "
                        "FROM tbl_import_record ORDER BY import_record_id")
            assert cur.fetchall() == [
                {"import_record_id": before["record_ids"][0], "import_file_id": before["file_id"], "record_no": 1,
                 "original_record_id": "328e33-en", "content": {"stem": ["Beirut", "Lebanon"]}},
                {"import_record_id": before["record_ids"][1], "import_file_id": before["file_id"], "record_no": 2,
                 "original_record_id": None, "content": {"stem": ["public ", "\n"]}},
            ]
            # The views show the same rows under the present names.
            cur.execute("SELECT import_record_id, import_file_id, import_dataset_id, import_source_id, record_no, "
                        "original_record_id FROM vw_import_records ORDER BY import_record_id")
            assert cur.fetchall() == [
                {"import_record_id": record_id, "import_file_id": before["file_id"],
                 "import_dataset_id": before["dataset_id"], "import_source_id": before["source_id"], "record_no": n,
                 "original_record_id": identifier}
                for n, (record_id, identifier) in enumerate(zip(before["record_ids"], ("328e33-en", None)), 1)]
            cur.execute("SELECT import_file_id, record_count, imported_record_count FROM vw_import_files")
            assert cur.fetchall() == [
                {"import_file_id": before["file_id"], "record_count": 2, "imported_record_count": 2}]
            # The record of the baseline migration was carried over untouched.
            cur.execute("SELECT version, applied_at FROM tbl_schema_migrations WHERE version = %s", (BASELINE,))
            assert cur.fetchall() == before["baseline_row"]

            # Identifiers continue from where they were.
            cur.execute("INSERT INTO tbl_import_source (name) VALUES ('another') RETURNING import_source_id")
            assert cur.fetchone()["import_source_id"] == before["source_id"] + 1
        conn.commit()

        # The rules still hold, under their new names.
        with pytest.raises(errors.UniqueViolation) as duplicate, conn.cursor() as cur:
            cur.execute("INSERT INTO tbl_import_dataset (name) VALUES ('WORDS')")
        assert duplicate.value.diag.constraint_name == "tbl_import_dataset_name_key"
        conn.rollback()
        with pytest.raises(errors.ForeignKeyViolation) as orphan, conn.cursor() as cur:
            cur.execute("DELETE FROM tbl_import_file")
        assert orphan.value.diag.constraint_name == "tbl_import_record_import_file_id_fkey"
        conn.rollback()


@pytest.mark.db
def test_rename_that_cannot_finish_changes_nothing(test_db_url):
    """The rename is one transaction. If any part of it fails, the database
    keeps its earlier names and the migration is not recorded."""
    with _scratch_schema(test_db_url) as (conn, schema):
        _build_database_as_it_was_before_the_rename(conn)
        with conn.cursor() as cur:
            cur.execute("CREATE TABLE tbl_import_record (in_the_way integer)")  # the fourth rename will fail
        conn.commit()

        with pytest.raises(errors.DuplicateTable):
            apply_migrations(conn)
        conn.rollback()

        assert _tables(conn, schema) == EARLIER_TABLES | {"tbl_import_record"}
        assert bookkeeping_table(conn) == "schema_migrations"
        assert _versions(conn) == [BASELINE]
        with conn.cursor() as cur:
            cur.execute("SELECT count(*) AS n FROM import_record")
            assert cur.fetchone()["n"] == 2


@pytest.mark.db
def test_applied_migrations_are_recognized(conn):
    """On the already-migrated test database the runner applies nothing."""
    assert apply_migrations(conn) == []
    versions = _versions(conn)
    assert versions == _all_migrations()
    assert not (set(versions) & ARCHIVED)


@pytest.mark.db
def test_schema_holds_only_the_current_tables_and_views(conn):
    assert _tables(conn, "public") == TABLES
    assert _views(conn, "public") == VIEWS


def test_analogy_migrations_come_after_the_import_migrations_core_first():
    names = _all_migrations()
    assert (names.index(KEY_NAMES) < names.index(ANALOGY_CORE) < names.index(ANALOGY_SYSTEMS)
            < names.index(SOURCE_INFORMATION))


@pytest.mark.db
def test_analogy_migrations_leave_the_import_tables_as_they_were(test_db_url):
    """Migrations 0010, 0011 and 0012 add tables and views. Applied to a database
    that holds imported records, they change no row and no definition of the
    import tables."""
    with _scratch_schema(test_db_url) as (conn, schema):
        _build_database_as_it_was_before_the_rename(conn)

        def import_tables_now() -> dict:
            state = {}
            with conn.cursor() as cur:
                for table in sorted(IMPORT_TABLES - {"tbl_schema_migrations"}):
                    cur.execute(f"SELECT t::text AS row FROM {table} t ORDER BY 1")
                    state[table] = [r["row"] for r in cur.fetchall()]
                cur.execute(
                    """
                    SELECT table_name, column_name, data_type, is_nullable
                    FROM information_schema.columns
                    WHERE table_schema = %s AND table_name LIKE 'tbl_import_%%'
                    ORDER BY table_name, ordinal_position
                    """,
                    (schema,),
                )
                state["columns"] = cur.fetchall()
            return state

        # Bring the scratch schema to the state just before the analogy migrations.
        with conn.cursor() as cur:
            for name in _all_migrations():
                if name in (BASELINE, ANALOGY_CORE, ANALOGY_SYSTEMS, SOURCE_INFORMATION):
                    continue
                cur.execute((migrations_dir() / f"{name}.sql").read_text(encoding="utf-8"))
        conn.commit()
        assert _tables(conn, schema) == IMPORT_TABLES
        before = import_tables_now()
        assert len(before["tbl_import_record"]) == 2

        assert apply_migrations(conn) == [ANALOGY_CORE, ANALOGY_SYSTEMS, SOURCE_INFORMATION]
        assert _tables(conn, schema) == TABLES
        assert _views(conn, schema) == VIEWS
        assert import_tables_now() == before
        assert len(_of_the_import_tables(_constraints(conn, schema))) == 17
        with conn.cursor() as cur:
            for table in sorted(CORE_TABLES | SYSTEM_TABLES | SOURCE_INFORMATION_TABLES):
                cur.execute(f"SELECT count(*) AS n FROM {table}")
                assert cur.fetchone()["n"] == 0, table


@pytest.mark.db
def test_core_repository_does_not_depend_on_the_system_structures(test_db_url):
    """The supporting structures refer to the core. Nothing in the core, and
    nothing of the source information, refers to them: they can be removed,
    without CASCADE, and the rest is whole."""
    with _scratch_schema(test_db_url) as (conn, schema):
        apply_migrations(conn)
        with conn.cursor() as cur:
            for view in ("vw_system_analogy_questions", "vw_system_phenomena",
                         "vw_system_correspondences", "vw_system_analogies"):
                cur.execute(f"DROP VIEW {view}")
            for table in ("tbl_system_analogy_question", "tbl_system_correspondence", "tbl_system_analogy"):
                cur.execute(f"DROP TABLE {table}")
            assert _tables(conn, schema) == IMPORT_TABLES | CORE_TABLES | SOURCE_INFORMATION_TABLES
            assert _views(conn, schema) == IMPORT_VIEWS | CORE_VIEWS | SOURCE_INFORMATION_VIEWS
            for view in sorted(CORE_VIEWS | SOURCE_INFORMATION_VIEWS):
                cur.execute(f"SELECT count(*) AS n FROM {view}")
                assert cur.fetchone()["n"] == 0
        conn.rollback()


@pytest.mark.db
def test_core_repository_cannot_be_removed_while_the_system_structures_exist(test_db_url):
    """The dependency runs one way only: the system structures need the core."""
    with _scratch_schema(test_db_url) as (conn, schema):
        apply_migrations(conn)
        with pytest.raises(errors.DependentObjectsStillExist), conn.cursor() as cur:
            cur.execute("DROP TABLE tbl_analogy_question")
        conn.rollback()
