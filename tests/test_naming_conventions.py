"""The database naming conventions, checked against what the database holds.

    Tables        tbl_<name>
    Views         vw_<name>
    Primary keys  <table name without tbl_>_id
    Foreign keys  the name of the column referred to; where the foreign key
                  serves a particular role, that name prefixed with the role
                  (base_expression_id, target_expression_id)

Legitimate exceptions to the primary-key rule:

    Composite keys   A primary key of two or more columns, as in an associative
                     table, is accepted as it is. It is not named after its
                     table; its columns keep the names of what they refer to.
    Recorded keys    A table listed in PRIMARY_KEY_EXCEPTIONS keeps the
                     single-column key named there.

The rules are in `convention_problems`, which reads the catalog of one schema.
It is run against the real schema, so it covers every table and view a later
migration adds, and against small example schemas that show what is accepted
and what is reported.
"""

from __future__ import annotations

import uuid

import pytest

from analogy_gold.db.connection import connection_from_url

pytestmark = pytest.mark.db

# Tables that keep a single-column primary key with a name of their own.
# Add a table here only for a deliberate exception, and say why.
PRIMARY_KEY_EXCEPTIONS = {
    "tbl_schema_migrations": "version",  # the bookkeeping key was already descriptive
}

_COLUMN_NAMES = """
    (SELECT array_agg(a.attname::text ORDER BY k.position)
       FROM unnest({columns}) WITH ORDINALITY AS k(attnum, position)
       JOIN pg_attribute a ON a.attrelid = {table} AND a.attnum = k.attnum)
"""


def _all(conn, query: str, values: tuple = ()) -> list[dict]:
    with conn.cursor() as cur:
        cur.execute(query, values)
        return cur.fetchall()


def _tables(conn, schema: str) -> list[str]:
    return sorted(r["tablename"] for r in _all(
        conn, "SELECT tablename FROM pg_tables WHERE schemaname = %s", (schema,)))


def _views(conn, schema: str) -> list[str]:
    return sorted(r["viewname"] for r in _all(
        conn, "SELECT viewname FROM pg_views WHERE schemaname = %s", (schema,)))


def _primary_keys(conn, schema: str) -> dict[str, list[str]]:
    rows = _all(conn, f"""
        SELECT t.relname AS table_name,
               {_COLUMN_NAMES.format(columns="c.conkey", table="c.conrelid")} AS columns
        FROM pg_constraint c
        JOIN pg_class t     ON t.oid = c.conrelid
        JOIN pg_namespace n ON n.oid = t.relnamespace
        WHERE c.contype = 'p' AND n.nspname = %s
    """, (schema,))
    return {r["table_name"]: r["columns"] for r in rows}


def _foreign_keys(conn, schema: str) -> list[dict]:
    return _all(conn, f"""
        SELECT t.relname  AS table_name,
               rt.relname AS referenced_table,
               {_COLUMN_NAMES.format(columns="c.conkey", table="c.conrelid")}   AS columns,
               {_COLUMN_NAMES.format(columns="c.confkey", table="c.confrelid")} AS referenced_columns
        FROM pg_constraint c
        JOIN pg_class t     ON t.oid = c.conrelid
        JOIN pg_class rt    ON rt.oid = c.confrelid
        JOIN pg_namespace n ON n.oid = t.relnamespace
        WHERE c.contype = 'f' AND n.nspname = %s
        ORDER BY t.relname, c.conname
    """, (schema,))


def convention_problems(conn, schema: str, primary_key_exceptions: dict[str, str] | None = None) -> list[str]:
    """Every departure from the naming conventions in one schema. Empty if there is none."""
    exceptions = primary_key_exceptions or {}
    problems: list[str] = []
    tables = _tables(conn, schema)

    for table in tables:
        if not table.startswith("tbl_"):
            problems.append(f"{table}: table name does not begin with tbl_")
    for view in _views(conn, schema):
        if not view.startswith("vw_"):
            problems.append(f"{view}: view name does not begin with vw_")

    keys = _primary_keys(conn, schema)
    for table in tables:
        columns = keys.get(table)
        if columns is None:
            problems.append(f"{table}: has no primary key")
        elif len(columns) > 1:
            pass  # a composite key, as in an associative table, is accepted as it is
        else:
            expected = exceptions.get(table, table.removeprefix("tbl_") + "_id")
            if columns[0] != expected:
                problems.append(f"{table}: primary key is {columns[0]}; expected {expected}")

    for fk in _foreign_keys(conn, schema):
        for column, referenced in zip(fk["columns"], fk["referenced_columns"], strict=True):
            # The same name, or that name with a role in front of it.
            if column != referenced and not column.endswith("_" + referenced):
                problems.append(
                    f"{fk['table_name']}.{column}: refers to {fk['referenced_table']}.{referenced}; "
                    f"expected {referenced} or <role>_{referenced}")

    for r in _all(conn, """
        SELECT table_name FROM information_schema.columns
        WHERE table_schema = %s AND column_name = 'id' ORDER BY table_name
    """, (schema,)):
        problems.append(f"{r['table_name']}: has a column named plain id")

    return problems


# ---- The real schema ------------------------------------------------------


def test_database_follows_the_naming_conventions(conn):
    assert _tables(conn, "public") and _views(conn, "public")
    assert convention_problems(conn, "public", PRIMARY_KEY_EXCEPTIONS) == []


def test_present_keys_are_named_as_documented(conn):
    assert _primary_keys(conn, "public") == {
        # bookkeeping and the import tables
        "tbl_schema_migrations": ["version"],
        "tbl_import_source": ["import_source_id"],
        "tbl_import_dataset": ["import_dataset_id"],
        "tbl_import_file": ["import_file_id"],
        "tbl_import_record": ["import_record_id"],
        # the core analogy repository
        "tbl_expression": ["expression_id"],
        "tbl_expression_term": ["expression_id", "term_no"],
        "tbl_base_target": ["base_target_id"],
        "tbl_provenance": ["provenance_id"],
        "tbl_provenance_derivation": ["provenance_id", "derived_from_provenance_id"],
        "tbl_expression_provenance": ["expression_id", "provenance_id"],
        "tbl_analogy_assertion": ["analogy_assertion_id"],
        "tbl_analogy_question": ["analogy_question_id"],
        "tbl_question_choice": ["question_choice_id"],
        # the supporting structures for analogous systems
        "tbl_system_analogy": ["system_analogy_id"],
        "tbl_system_correspondence": ["system_analogy_id", "correspondence_no"],
        "tbl_system_analogy_question": ["system_analogy_id", "analogy_question_id"],
        # source-supplied classifications and relation annotations
        "tbl_classification_scheme": ["classification_scheme_id"],
        "tbl_question_classification": ["question_classification_id"],
        "tbl_relation_label": ["relation_label_id"],
        "tbl_expression_relation": ["expression_relation_id"],
        "tbl_expression_relation_term": ["expression_relation_id", "term_no"],
    }
    assert [(fk["table_name"], fk["columns"], fk["referenced_table"], fk["referenced_columns"])
            for fk in _foreign_keys(conn, "public")] == [
        ("tbl_analogy_assertion", ["base_target_id", "base_expression_id"], "tbl_base_target", ["base_target_id", "base_expression_id"]),
        ("tbl_analogy_assertion", ["provenance_id"], "tbl_provenance", ["provenance_id"]),
        ("tbl_analogy_question", ["analogy_assertion_id", "base_expression_id"], "tbl_analogy_assertion", ["analogy_assertion_id", "base_expression_id"]),
        ("tbl_analogy_question", ["base_expression_id"], "tbl_expression", ["expression_id"]),
        ("tbl_analogy_question", ["provenance_id"], "tbl_provenance", ["provenance_id"]),
        ("tbl_base_target", ["base_expression_id"], "tbl_expression", ["expression_id"]),
        ("tbl_base_target", ["target_expression_id"], "tbl_expression", ["expression_id"]),
        ("tbl_classification_scheme", ["import_dataset_id"], "tbl_import_dataset", ["import_dataset_id"]),
        ("tbl_expression_provenance", ["expression_id"], "tbl_expression", ["expression_id"]),
        ("tbl_expression_provenance", ["provenance_id"], "tbl_provenance", ["provenance_id"]),
        ("tbl_expression_relation", ["analogy_question_id"], "tbl_analogy_question", ["analogy_question_id"]),
        ("tbl_expression_relation", ["expression_id"], "tbl_expression", ["expression_id"]),
        ("tbl_expression_relation", ["provenance_id"], "tbl_provenance", ["provenance_id"]),
        ("tbl_expression_relation", ["question_choice_id"], "tbl_question_choice", ["question_choice_id"]),
        ("tbl_expression_relation", ["relation_label_id"], "tbl_relation_label", ["relation_label_id"]),
        ("tbl_expression_relation_term", ["expression_relation_id"], "tbl_expression_relation", ["expression_relation_id"]),
        ("tbl_expression_term", ["expression_id"], "tbl_expression", ["expression_id"]),
        ("tbl_import_file", ["import_dataset_id"], "tbl_import_dataset", ["import_dataset_id"]),
        ("tbl_import_file", ["import_source_id"], "tbl_import_source", ["import_source_id"]),
        ("tbl_import_record", ["import_file_id"], "tbl_import_file", ["import_file_id"]),
        ("tbl_provenance", ["import_record_id"], "tbl_import_record", ["import_record_id"]),
        ("tbl_provenance_derivation", ["derived_from_provenance_id"], "tbl_provenance", ["provenance_id"]),
        ("tbl_provenance_derivation", ["provenance_id"], "tbl_provenance", ["provenance_id"]),
        ("tbl_question_choice", ["base_target_id", "base_expression_id"], "tbl_base_target", ["base_target_id", "base_expression_id"]),
        ("tbl_question_choice", ["analogy_question_id", "base_expression_id"], "tbl_analogy_question", ["analogy_question_id", "base_expression_id"]),
        ("tbl_question_classification", ["analogy_question_id"], "tbl_analogy_question", ["analogy_question_id"]),
        ("tbl_question_classification", ["classification_scheme_id"], "tbl_classification_scheme", ["classification_scheme_id"]),
        ("tbl_question_classification", ["provenance_id"], "tbl_provenance", ["provenance_id"]),
        ("tbl_system_analogy", ["base_expression_id"], "tbl_expression", ["expression_id"]),
        ("tbl_system_analogy", ["provenance_id"], "tbl_provenance", ["provenance_id"]),
        ("tbl_system_analogy", ["target_expression_id"], "tbl_expression", ["expression_id"]),
        ("tbl_system_analogy_question", ["analogy_question_id"], "tbl_analogy_question", ["analogy_question_id"]),
        ("tbl_system_analogy_question", ["provenance_id"], "tbl_provenance", ["provenance_id"]),
        ("tbl_system_analogy_question", ["system_analogy_id"], "tbl_system_analogy", ["system_analogy_id"]),
        ("tbl_system_correspondence", ["base_expression_id"], "tbl_expression", ["expression_id"]),
        ("tbl_system_correspondence", ["provenance_id"], "tbl_provenance", ["provenance_id"]),
        ("tbl_system_correspondence", ["system_analogy_id"], "tbl_system_analogy", ["system_analogy_id"]),
        ("tbl_system_correspondence", ["target_expression_id"], "tbl_expression", ["expression_id"]),
    ]


def test_constraints_indexes_and_sequences_are_named_after_their_tables(conn):
    for query in (
        "SELECT conname AS name FROM pg_constraint WHERE connamespace = 'public'::regnamespace",
        "SELECT indexname AS name FROM pg_indexes WHERE schemaname = 'public'",
        "SELECT sequencename AS name FROM pg_sequences WHERE schemaname = 'public'",
    ):
        names = [r["name"] for r in _all(conn, query)]
        assert names and all(n.startswith("tbl_") for n in names), names


def test_views_use_the_key_names_of_the_tables(conn):
    """A key shown by a view has the name it has in its table."""
    key_names = {"import_source_id", "import_dataset_id", "import_file_id", "import_record_id"}
    shown: dict[str, set[str]] = {}
    for r in _all(conn, """
        SELECT table_name, column_name FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = ANY(%s)
    """, (_views(conn, "public"),)):
        shown.setdefault(r["table_name"], set()).add(r["column_name"])

    assert shown["vw_import_files"] & key_names == {"import_file_id", "import_dataset_id", "import_source_id"}
    assert shown["vw_import_records"] & key_names == key_names
    # The earlier, shorter names are gone.
    for columns in shown.values():
        assert not columns & {"record_id", "file_id", "dataset_id", "source_id", "source_record_id"}


# ---- Example schemas: what the rules accept and what they report ------------


@pytest.fixture
def example(test_db_url):
    """A connection to a new, empty schema of the test database, dropped afterwards.

    Returns a function that runs some SQL there and gives the schema's
    convention problems.
    """
    schema = f"naming_test_{uuid.uuid4().hex[:12]}"
    conn = connection_from_url(test_db_url)

    def problems_after(sql: str, primary_key_exceptions: dict[str, str] | None = None) -> list[str]:
        with conn.cursor() as cur:
            cur.execute(sql)
        conn.commit()
        return convention_problems(conn, schema, primary_key_exceptions)

    try:
        with conn.cursor() as cur:
            cur.execute(f"CREATE SCHEMA {schema}")
            cur.execute(f"SET search_path TO {schema}")
        conn.commit()
        yield problems_after
    finally:
        conn.rollback()
        with conn.cursor() as cur:
            cur.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        conn.commit()
        conn.close()


EXPRESSIONS_AND_TAGS = """
    CREATE TABLE tbl_expression (expression_id bigint PRIMARY KEY, wording text NOT NULL);
    CREATE TABLE tbl_tag        (tag_id        bigint PRIMARY KEY, label   text NOT NULL);
"""


def test_associative_table_with_a_composite_primary_key_is_accepted(example):
    assert example(EXPRESSIONS_AND_TAGS + """
        CREATE TABLE tbl_expression_tag (
            expression_id bigint NOT NULL REFERENCES tbl_expression (expression_id),
            tag_id        bigint NOT NULL REFERENCES tbl_tag (tag_id),
            PRIMARY KEY (expression_id, tag_id)
        );
    """) == []


def test_associative_table_may_instead_have_a_key_of_its_own(example):
    assert example(EXPRESSIONS_AND_TAGS + """
        CREATE TABLE tbl_expression_tag (
            expression_tag_id bigint PRIMARY KEY,
            expression_id     bigint NOT NULL REFERENCES tbl_expression (expression_id),
            tag_id            bigint NOT NULL REFERENCES tbl_tag (tag_id),
            UNIQUE (expression_id, tag_id)
        );
    """) == []


def test_foreign_keys_with_roles_are_accepted(example):
    """Two references to the same table, and a table that refers to itself."""
    assert example("""
        CREATE TABLE tbl_expression (
            expression_id        bigint PRIMARY KEY,
            parent_expression_id bigint REFERENCES tbl_expression (expression_id)
        );
        CREATE TABLE tbl_analogy (
            analogy_id           bigint PRIMARY KEY,
            base_expression_id   bigint NOT NULL REFERENCES tbl_expression (expression_id),
            target_expression_id bigint NOT NULL REFERENCES tbl_expression (expression_id)
        );
        CREATE TABLE tbl_expression_pair (
            base_expression_id   bigint NOT NULL REFERENCES tbl_expression (expression_id),
            target_expression_id bigint NOT NULL REFERENCES tbl_expression (expression_id),
            PRIMARY KEY (base_expression_id, target_expression_id)
        );
    """) == []


def test_composite_key_may_include_a_column_that_is_not_a_foreign_key(example):
    assert example(EXPRESSIONS_AND_TAGS + """
        CREATE TABLE tbl_expression_word (
            expression_id bigint  NOT NULL REFERENCES tbl_expression (expression_id),
            position      integer NOT NULL,
            word          text    NOT NULL,
            PRIMARY KEY (expression_id, position)
        );
    """) == []


def test_foreign_key_to_a_composite_key_is_accepted(example):
    assert example(EXPRESSIONS_AND_TAGS + """
        CREATE TABLE tbl_expression_tag (
            expression_id bigint NOT NULL REFERENCES tbl_expression (expression_id),
            tag_id        bigint NOT NULL REFERENCES tbl_tag (tag_id),
            PRIMARY KEY (expression_id, tag_id)
        );
        CREATE TABLE tbl_expression_tag_note (
            expression_tag_note_id bigint PRIMARY KEY,
            expression_id          bigint NOT NULL,
            tag_id                 bigint NOT NULL,
            FOREIGN KEY (expression_id, tag_id) REFERENCES tbl_expression_tag (expression_id, tag_id)
        );
    """) == []


def test_single_column_key_with_another_name_needs_a_recorded_exception(example):
    sql = "CREATE TABLE tbl_setting (name text PRIMARY KEY, value text);"
    assert example(sql) == ["tbl_setting: primary key is name; expected setting_id"]
    assert example("SELECT 1", {"tbl_setting": "name"}) == []


def test_composite_key_does_not_excuse_a_misnamed_foreign_key(example):
    assert example(EXPRESSIONS_AND_TAGS + """
        CREATE TABLE tbl_expression_tag (
            expression bigint NOT NULL REFERENCES tbl_expression (expression_id),
            tag_id     bigint NOT NULL REFERENCES tbl_tag (tag_id),
            PRIMARY KEY (expression, tag_id)
        );
    """) == ["tbl_expression_tag.expression: refers to tbl_expression.expression_id; "
             "expected expression_id or <role>_expression_id"]


def test_departures_from_the_conventions_are_reported(example):
    assert example("""
        CREATE TABLE expression     (id bigint PRIMARY KEY);
        CREATE TABLE tbl_tag        (id bigint PRIMARY KEY);
        CREATE TABLE tbl_note       (note_id bigint PRIMARY KEY, tag bigint REFERENCES tbl_tag (id));
        CREATE TABLE tbl_scratchpad (remark text);
        CREATE VIEW  note_list AS SELECT note_id FROM tbl_note;
    """) == [
        "expression: table name does not begin with tbl_",
        "note_list: view name does not begin with vw_",
        "expression: primary key is id; expected expression_id",
        "tbl_scratchpad: has no primary key",
        "tbl_tag: primary key is id; expected tag_id",
        "tbl_note.tag: refers to tbl_tag.id; expected id or <role>_id",
        "expression: has a column named plain id",
        "tbl_tag: has a column named plain id",
    ]
