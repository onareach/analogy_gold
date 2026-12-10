"""Small helpers for tests of the analogy tables: each writes one row straight
into a table and returns its identifier.

They write exactly what they are given. A test that needs a row the database
should refuse writes it with these and expects the refusal.
"""

from __future__ import annotations

from psycopg.types.json import Jsonb

SHA = "c" * 64


def one(conn, query: str, values: tuple = ()) -> dict:
    with conn.cursor() as cur:
        cur.execute(query, values)
        return cur.fetchone()


def rows(conn, query: str, values: tuple = ()) -> list[dict]:
    with conn.cursor() as cur:
        cur.execute(query, values)
        return cur.fetchall()


def count(conn, relation: str) -> int:
    return one(conn, f"SELECT count(*) AS n FROM {relation}")["n"]


# ---- Imported records, for origins of the kind 'source' ---------------------


def import_file(conn, dataset: str = "EXAMPLE", stored_path: str = "example/questions.jsonl",
                record_layout: str = "example_question", file_role: str = "questions",
                split_label: str | None = None, source: str = "example/source") -> int:
    """A file row with its source and dataset. The dataset is reused by name."""
    source_id = one(conn, "INSERT INTO tbl_import_source (name) VALUES (%s) RETURNING import_source_id",
                    (source,))["import_source_id"]
    dataset_row = one(conn, "SELECT import_dataset_id FROM tbl_import_dataset WHERE name = %s", (dataset,))
    if dataset_row is None:
        dataset_row = one(conn, "INSERT INTO tbl_import_dataset (name) VALUES (%s) RETURNING import_dataset_id",
                          (dataset,))
    return one(conn,
               """
               INSERT INTO tbl_import_file
                   (import_source_id, import_dataset_id, path_in_source, stored_path, file_role, split_label,
                    serialization, record_layout, byte_size, sha256, record_count)
               VALUES (%s, %s, %s, %s, %s, %s, 'jsonl', %s, 100, %s, 0)
               RETURNING import_file_id
               """,
               (source_id, dataset_row["import_dataset_id"], stored_path.split("/", 1)[-1], stored_path,
                file_role, split_label, record_layout, SHA))["import_file_id"]


def import_record(conn, file_id: int, record_no: int, content: dict | None = None,
                  original_record_id: str | None = None) -> int:
    return one(conn,
               "INSERT INTO tbl_import_record (import_file_id, record_no, original_record_id, content) "
               "VALUES (%s, %s, %s, %s) RETURNING import_record_id",
               (file_id, record_no, original_record_id, Jsonb(content or {})))["import_record_id"]


# ---- The core tables --------------------------------------------------------


def expression(conn, content: str, terms: list[str] | None = None) -> int:
    expression_id = one(conn, "INSERT INTO tbl_expression (content) VALUES (%s) RETURNING expression_id",
                        (content,))["expression_id"]
    for term_no, term in enumerate(terms or [], start=1):
        one(conn, "INSERT INTO tbl_expression_term (expression_id, term_no, term) VALUES (%s, %s, %s) RETURNING term_no",
            (expression_id, term_no, term))
    return expression_id


def pairing(conn, base_id: int, target_id: int) -> int:
    return one(conn,
               "INSERT INTO tbl_base_target (base_expression_id, target_expression_id) VALUES (%s, %s) "
               "RETURNING base_target_id", (base_id, target_id))["base_target_id"]


def source_origin(conn, import_record_id: int) -> int:
    return one(conn,
               "INSERT INTO tbl_provenance (provenance_kind, import_record_id) VALUES ('source', %s) "
               "RETURNING provenance_id", (import_record_id,))["provenance_id"]


def our_origin(conn, agent: str, kind: str = "authored", description: str | None = None,
               derived_from: tuple[int, ...] = ()) -> int:
    provenance_id = one(conn,
                        "INSERT INTO tbl_provenance (provenance_kind, agent, description) VALUES (%s, %s, %s) "
                        "RETURNING provenance_id", (kind, agent, description))["provenance_id"]
    for earlier in derived_from:
        one(conn,
            "INSERT INTO tbl_provenance_derivation (provenance_id, derived_from_provenance_id) VALUES (%s, %s) "
            "RETURNING provenance_id", (provenance_id, earlier))
    return provenance_id


def assertion(conn, base_target_id: int, provenance_id: int, is_analogous: bool = True,
              is_bidirectional: bool | None = None, source_explanation: str | None = None,
              explanation: str | None = None, base_expression_id: int | None = None) -> int:
    """An assertion about a pairing. Its base is read from the pairing unless
    one is given, which lets a test offer a base the database should refuse."""
    if base_expression_id is None:
        base_expression_id = one(conn, "SELECT base_expression_id FROM tbl_base_target WHERE base_target_id = %s",
                                 (base_target_id,))["base_expression_id"]
    return one(conn,
               """
               INSERT INTO tbl_analogy_assertion
                   (base_target_id, base_expression_id, provenance_id, is_analogous, is_bidirectional,
                    source_explanation, explanation)
               VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING analogy_assertion_id
               """,
               (base_target_id, base_expression_id, provenance_id, is_analogous, is_bidirectional,
                source_explanation, explanation))["analogy_assertion_id"]


def question(conn, provenance_id: int, base_expression_id: int | None, analogy_assertion_id: int | None = None,
             source_explanation: str | None = None) -> int:
    return one(conn,
               """
               INSERT INTO tbl_analogy_question (provenance_id, base_expression_id, analogy_assertion_id, source_explanation)
               VALUES (%s, %s, %s, %s) RETURNING analogy_question_id
               """,
               (provenance_id, base_expression_id, analogy_assertion_id, source_explanation))["analogy_question_id"]


def choice(conn, analogy_question_id: int, choice_no: int, base_target_id: int, *,
           designated: bool | None = None, label: str | None = None, source_explanation: str | None = None,
           base_expression_id: int | None = None) -> int:
    """An answer choice. Its base is read from the question unless one is given."""
    if base_expression_id is None:
        base_expression_id = one(conn, "SELECT base_expression_id FROM tbl_analogy_question WHERE analogy_question_id = %s",
                                 (analogy_question_id,))["base_expression_id"]
    return one(conn,
               """
               INSERT INTO tbl_question_choice
                   (analogy_question_id, choice_no, choice_label, base_target_id, base_expression_id,
                    is_designated_correct, source_explanation)
               VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING question_choice_id
               """,
               (analogy_question_id, choice_no, label, base_target_id, base_expression_id, designated,
                source_explanation))["question_choice_id"]


# ---- Source-supplied classifications and relation annotations ---------------


def scheme(conn, name: str, dataset: str | None = None, field: str | None = None, description: str | None = None) -> int:
    """A classification scheme. With a dataset and a field it is a source's; with neither, ours."""
    dataset_id = None
    if dataset is not None:
        dataset_id = one(conn, "SELECT import_dataset_id FROM tbl_import_dataset WHERE name = %s",
                         (dataset,))["import_dataset_id"]
    return one(conn,
               "INSERT INTO tbl_classification_scheme (scheme_name, import_dataset_id, source_field_name, description) "
               "VALUES (%s, %s, %s, %s) RETURNING classification_scheme_id",
               (name, dataset_id, field, description))["classification_scheme_id"]


def classification(conn, analogy_question_id: int, classification_scheme_id: int, provenance_id: int, label: str) -> int:
    return one(conn,
               "INSERT INTO tbl_question_classification (analogy_question_id, classification_scheme_id, provenance_id, label) "
               "VALUES (%s, %s, %s, %s) RETURNING question_classification_id",
               (analogy_question_id, classification_scheme_id, provenance_id, label))["question_classification_id"]


def relation_label(conn, vocabulary: str, label: str, name: str | None = None, group: str | None = None,
                   definition: str | None = None, documented_in: str | None = None, note: str | None = None) -> int:
    return one(conn,
               "INSERT INTO tbl_relation_label (relation_vocabulary, source_label, relation_name, relation_group, "
               "definition, documented_in, interpretation_note) VALUES (%s, %s, %s, %s, %s, %s, %s) "
               "RETURNING relation_label_id",
               (vocabulary, label, name, group, definition, documented_in, note))["relation_label_id"]


def relation(conn, relation_label_id: int, provenance_id: int, terms: list[str] | tuple[str, ...] = (), *,
             question: int | None = None, choice: int | None = None, expression: int | None = None,
             relation_no: int = 1) -> int:
    """A relation annotation of the base of a question, of the target of a choice, or of an expression by itself.

    It writes whichever places it is given, so that a test can offer none or
    two and expect the refusal.
    """
    relation_id = one(conn,
                      "INSERT INTO tbl_expression_relation (analogy_question_id, question_choice_id, expression_id, "
                      "provenance_id, relation_no, relation_label_id) VALUES (%s, %s, %s, %s, %s, %s) "
                      "RETURNING expression_relation_id",
                      (question, choice, expression, provenance_id, relation_no, relation_label_id))["expression_relation_id"]
    for term_no, term in enumerate(terms, start=1):
        one(conn, "INSERT INTO tbl_expression_relation_term (expression_relation_id, term_no, term) "
                  "VALUES (%s, %s, %s) RETURNING term_no", (relation_id, term_no, term))
    return relation_id


# ---- The supporting tables for analogous systems ----------------------------


def system_analogy(conn, base_id: int, target_id: int, provenance_id: int, analogy_type: str | None = None) -> int:
    return one(conn,
               """
               INSERT INTO tbl_system_analogy (base_expression_id, target_expression_id, provenance_id, source_analogy_type)
               VALUES (%s, %s, %s, %s) RETURNING system_analogy_id
               """, (base_id, target_id, provenance_id, analogy_type))["system_analogy_id"]


def correspondence(conn, system_analogy_id: int, correspondence_no: int, base_id: int, target_id: int,
                   provenance_id: int, alternatives: str | None = None) -> None:
    one(conn,
        """
        INSERT INTO tbl_system_correspondence
            (system_analogy_id, correspondence_no, base_expression_id, target_expression_id, provenance_id, source_alternatives)
        VALUES (%s, %s, %s, %s, %s, %s) RETURNING correspondence_no
        """, (system_analogy_id, correspondence_no, base_id, target_id, provenance_id, alternatives))


def system_analogy_question(conn, system_analogy_id: int, analogy_question_id: int, provenance_id: int) -> None:
    one(conn,
        "INSERT INTO tbl_system_analogy_question (system_analogy_id, analogy_question_id, provenance_id) "
        "VALUES (%s, %s, %s) RETURNING system_analogy_id", (system_analogy_id, analogy_question_id, provenance_id))
