"""Pytest fixtures. Uses analogy_gold_test only — never the production workbench DB."""

from __future__ import annotations

import os

import pytest

from analogy_gold.db.connection import connection_from_url
from analogy_gold.db.migrate import apply_migrations
from analogy_gold.settings import get_settings

# Application tables emptied before each test that uses `conn`. Add new tables
# here as migrations introduce them.
APPLICATION_TABLES = ", ".join([
    # source-supplied classifications and relation annotations (migration 0012)
    "tbl_expression_relation_term", "tbl_expression_relation", "tbl_relation_label",
    "tbl_question_classification", "tbl_classification_scheme",
    # the supporting structures for analogous systems (migration 0011)
    "tbl_system_analogy_question", "tbl_system_correspondence", "tbl_system_analogy",
    # the core analogy repository (migration 0010)
    "tbl_question_choice", "tbl_analogy_question", "tbl_analogy_assertion",
    "tbl_expression_provenance", "tbl_provenance_derivation", "tbl_provenance",
    "tbl_base_target", "tbl_expression_term", "tbl_expression",
    # the import tables (migration 0005)
    "tbl_import_record", "tbl_import_file", "tbl_import_dataset", "tbl_import_source",
])


def _test_url() -> str:
    return os.environ.get("ANALOGY_GOLD_TEST_DATABASE_URL") or get_settings().test_database_url


def _assert_is_test_db(url: str) -> None:
    if "analogy_gold_test" not in url:
        raise RuntimeError(
            f"Refusing to run tests against non-test database URL ({url!r}). "
            "Set ANALOGY_GOLD_TEST_DATABASE_URL to .../analogy_gold_test"
        )


@pytest.fixture(scope="session")
def test_db_url() -> str:
    url = _test_url()
    _assert_is_test_db(url)
    return url


@pytest.fixture(scope="session")
def migrated_db(test_db_url: str):
    """The test database with every pending migration applied."""
    conn = connection_from_url(test_db_url)
    try:
        apply_migrations(conn)
        conn.commit()
    finally:
        conn.close()
    return test_db_url


@pytest.fixture
def conn(migrated_db: str):
    """A connection to the migrated test database with empty application tables.

    The tables are emptied before the test and again after it, so the test
    database is left empty whether or not a test committed anything.
    """

    def empty_tables() -> None:
        c.rollback()
        with c.cursor() as cur:
            cur.execute(f"TRUNCATE {APPLICATION_TABLES} RESTART IDENTITY CASCADE")
        c.commit()

    c = connection_from_url(migrated_db)
    try:
        empty_tables()
        yield c
        empty_tables()
    finally:
        c.close()
