"""Source-supplied classifications and relation annotations (migration 0012).

Four parts:

1. the five tables and the views that show them, on rows written straight
   into the tables;
2. the migration itself, applied to a database that already holds questions;
3. the normalization of this information from imported records, for questions
   new and old, and its independent verification;
4. the configuration file.

Two refinements required by the approval of 2026-12-03 have tests of their
own: an annotation belongs to one place (the same expression offered as
choices A and C is annotated at each independently), and a term that stands
at more than one position of its expression is shown at every one of them.
"""

from __future__ import annotations

import shutil

import pytest
from click.testing import CliRunner
from psycopg import errors

import analogy_builders as b
from analogy_gold.db.connection import connection_from_url
from analogy_gold.db.migrate import apply_migrations, migrations_dir
from analogy_gold.normalizing import (
    INFORMATION_ADDED,
    NormalizationFailure,
    SourceInformationError,
    load_source_information,
    normalize,
    normalizer,
    parse_source_information,
    verify_normalization,
)
from analogy_gold.normalizing.normalizer import ALREADY_NORMALIZED, NORMALIZED
from test_migrations import SOURCE_INFORMATION, _scratch_schema

pytestmark = pytest.mark.db

VIEW_COLUMNS = {
    "vw_classification_schemes": [
        "scheme_name", "dataset_name", "source_field_name", "description", "question_count", "label_count",
        "source_classifications", "our_classifications", "classification_scheme_id", "import_dataset_id"],
    "vw_question_classifications": [
        "analogy_question_id", "scheme_name", "label", "provenance_kind", "agent", "base_expression",
        "dataset_name", "split_label", "stored_path", "record_no", "original_record_id", "source_field_name",
        "question_classification_id", "classification_scheme_id", "provenance_id", "question_provenance_id",
        "import_record_id"],
    "vw_relation_labels": [
        "relation_vocabulary", "source_label", "relation_name", "relation_group", "definition",
        "annotation_count", "documented_in", "interpretation_note", "relation_label_id"],
    "vw_expression_relations": [
        "expression_relation_id", "expression", "question_role", "choice_no", "choice_label",
        "is_designated_correct", "relation_no", "annotated_terms", "source_label", "relation_name",
        "relation_group", "relation_vocabulary", "term_positions", "term_positions_ambiguous", "term_count",
        "provenance_kind", "agent", "dataset_name", "split_label", "stored_path", "record_no",
        "original_record_id", "analogy_question_id", "question_choice_id", "expression_id", "relation_label_id",
        "provenance_id", "import_record_id"],
    "vw_import_fields": [
        "dataset_name", "stored_path", "record_layout", "field_name", "value_types", "records_with_field",
        "empty_values", "distinct_values", "example_value", "import_file_id", "import_dataset_id"],
}

# The columns migration 0012 added to four views that existed before it.
ADDED_COLUMNS = {
    "vw_analogy_question_choices": {"source_target_relations", "stored_path", "record_no"},
    "vw_analogy_questions": {"source_classifications", "classifications", "source_base_relations",
                             "choice_source_relations", "stored_path", "record_no"},
    "vw_system_analogies": {"source_shuffled_targets"},
    "vw_system_analogy_questions": {"source_analogy_type", "question_source_classifications"},
}


def _refused(conn, error, constraint: str, action) -> None:
    conn.commit()
    with pytest.raises(error) as refusal:
        action()
    assert refusal.value.diag.constraint_name == constraint
    conn.rollback()


def _relations(conn, where: str = "true", values: tuple = ()) -> list[dict]:
    return b.rows(conn, f"SELECT * FROM vw_expression_relations WHERE {where} ORDER BY expression_relation_id", values)


# =============================================================================
# 1. The tables and the views
# =============================================================================


def _questions(conn) -> dict:
    """Two questions, written with the tables that existed before migration 0012.

    The first offers the same expression as choices A and C.
    """
    m: dict = {}
    exam = b.import_file(conn, dataset="EXAM", stored_path="exam/test.json", record_layout="ekar_question",
                         split_label="test")
    m["files"] = {"exam": exam}
    m["records"] = [
        b.import_record(conn, exam, 1, {
            "question": "tea:teapot:teacup", "level": "hard", "relation": [[["teapot", "teacup", "R2.2"]]],
            "choices": {"label": ["A", "B", "C", "D"], "text": ["a:b", "c:d", "a:b", "bucket:iron bucket:bucket"]}},
            "q-one"),
        b.import_record(conn, exam, 2, {"question": "a:b", "level": "", "choices": {"label": ["A"], "text": ["c:d"]}},
                        "q-two"),
    ]
    m["origins"] = [b.source_origin(conn, record_id) for record_id in m["records"]]
    e = m["e"] = {
        "tea": b.expression(conn, "tea : teapot : teacup", ["tea", "teapot", "teacup"]),
        "ab": b.expression(conn, "a : b", ["a", "b"]),
        "cd": b.expression(conn, "c : d", ["c", "d"]),
        "bucket": b.expression(conn, "bucket : iron bucket : bucket", ["bucket", "iron bucket", "bucket"]),
        "whole": b.expression(conn, "a text kept whole"),
    }
    one = b.question(conn, m["origins"][0], e["tea"])
    two = b.question(conn, m["origins"][1], e["ab"])
    m["questions"] = [one, two]
    pairing = {target: b.pairing(conn, e["tea"], e[target]) for target in ("ab", "cd", "bucket")}
    m["choices"] = {
        "A": b.choice(conn, one, 1, pairing["ab"], label="A", designated=False),
        "B": b.choice(conn, one, 2, pairing["cd"], label="B", designated=True),
        "C": b.choice(conn, one, 3, pairing["ab"], label="C", designated=False),  # the expression of A again
        "D": b.choice(conn, one, 4, pairing["bucket"], label="D", designated=False),
        "two A": b.choice(conn, two, 1, b.pairing(conn, e["ab"], e["cd"]), label="A", designated=True),
    }
    return m


@pytest.fixture
def material(conn):
    """The two questions, with classifications and relation annotations of every kind.

    Of the first question, under its own origin: its base is annotated; choice A
    and choice C, which offer the same expression, are annotated differently;
    choice B is not annotated by the source, and is by us; choice D has a term
    twice. The expression of A and C is also annotated by itself, by a record
    that has no question, and it is the base of the second question, which
    gives it no annotation.
    """
    m = _questions(conn)
    kb = b.import_file(conn, dataset="KB", stored_path="kb/pairs.jsonl", file_role="pairs")
    m["kb_origin"] = b.source_origin(conn, b.import_record(conn, kb, 1, {"pair": ["a", "b"]}, "kb-1"))
    m["reviewer"] = b.our_origin(conn, "reviewer")
    m["program"] = b.our_origin(conn, "a program", "generated")
    origin, e, choices = m["origins"][0], m["e"], m["choices"]
    one, two = m["questions"]

    documented = "the paper"
    label = m["labels"] = {
        "is_a": b.relation_label(conn, "E-KAR", "R2.2", "is_a", "R2: Extension", "One term is the hypernym of the other.",
                                 documented, "matching the code to the entry is ours"),
        "part_of": b.relation_label(conn, "E-KAR", "R2.3", "part_of", "R2: Extension", "One term is a part of the other.",
                                    documented, "matching the code to the entry is ours"),
        "unused": b.relation_label(conn, "E-KAR", "R5.3", "sufficient_to", "R5: Association", None, documented,
                                   "no record writes this code"),
        "other": b.relation_label(conn, "OTHER", "R2.2"),  # the same text in another vocabulary: another label
    }
    r = m["relations"] = {
        "base": b.relation(conn, label["is_a"], origin, ["teapot", "teacup"], question=one),
        "A": b.relation(conn, label["is_a"], origin, ["a", "b"], choice=choices["A"]),
        "C first": b.relation(conn, label["part_of"], origin, ["b", "a"], choice=choices["C"]),
        "C third": b.relation(conn, label["is_a"], origin, ["a"], choice=choices["C"], relation_no=3),
        "D all": b.relation(conn, label["is_a"], origin, ["bucket", "iron bucket", "bucket"], choice=choices["D"]),
        "D two": b.relation(conn, label["part_of"], origin, ["iron bucket", "bucket"], choice=choices["D"], relation_no=2),
        "D absent": b.relation(conn, label["is_a"], origin, ["bucket", "pail"], choice=choices["D"], relation_no=3),
        "D no terms": b.relation(conn, label["part_of"], origin, choice=choices["D"], relation_no=4),
        "B ours": b.relation(conn, label["part_of"], m["reviewer"], ["c", "d"], choice=choices["B"]),
        "alone": b.relation(conn, label["other"], m["kb_origin"], ["a", "b"], expression=e["ab"]),
        "alone whole": b.relation(conn, label["is_a"], m["kb_origin"], ["a text", "kept whole"], expression=e["whole"],
                                  relation_no=2),
    }
    assert len(set(r.values())) == 11

    m["schemes"] = {
        "level": b.scheme(conn, "EXAM level", "EXAM", "level", "how hard the source says the question is"),
        "ours": b.scheme(conn, "Our difficulty"),
    }
    m["classifications"] = [
        b.classification(conn, one, m["schemes"]["level"], origin, "hard"),
        b.classification(conn, one, m["schemes"]["level"], m["reviewer"], "easy"),  # ours; the source's label stays
        b.classification(conn, one, m["schemes"]["ours"], m["reviewer"], "B2"),
        b.classification(conn, one, m["schemes"]["ours"], m["program"], "B1"),
    ]
    conn.commit()
    return m


def test_new_views_have_the_documented_columns(conn):
    for view, columns in VIEW_COLUMNS.items():
        assert [r["column_name"] for r in b.rows(conn, """
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = %s ORDER BY ordinal_position
        """, (view,))] == columns, view


# ---- An annotation belongs to one place -------------------------------------------


def test_an_annotation_names_exactly_one_place(conn, material):
    label, origin = material["labels"]["is_a"], material["origins"][0]
    e, choices, (one, _) = material["e"], material["choices"], material["questions"]
    _refused(conn, errors.CheckViolation, "tbl_expression_relation_one_place",
             lambda: b.relation(conn, label, origin, relation_no=9))
    _refused(conn, errors.CheckViolation, "tbl_expression_relation_one_place",
             lambda: b.relation(conn, label, origin, question=one, choice=choices["A"], relation_no=9))
    _refused(conn, errors.CheckViolation, "tbl_expression_relation_one_place",
             lambda: b.relation(conn, label, origin, choice=choices["A"], expression=e["ab"], relation_no=9))
    _refused(conn, errors.ForeignKeyViolation, "tbl_expression_relation_question_choice_id_fkey",
             lambda: b.relation(conn, label, origin, choice=10_000))
    _refused(conn, errors.CheckViolation, "tbl_expression_relation_relation_no_check",
             lambda: b.relation(conn, label, origin, choice=choices["B"], relation_no=0))


def test_one_origin_gives_one_place_one_annotation_at_each_position(conn, material):
    label, origin = material["labels"]["is_a"], material["origins"][0]
    e, choices, (one, _) = material["e"], material["choices"], material["questions"]
    _refused(conn, errors.UniqueViolation, "tbl_expression_relation_choice_origin_no_key",
             lambda: b.relation(conn, label, origin, choice=choices["A"]))
    _refused(conn, errors.UniqueViolation, "tbl_expression_relation_question_origin_no_key",
             lambda: b.relation(conn, label, origin, question=one))
    _refused(conn, errors.UniqueViolation, "tbl_expression_relation_expression_origin_no_key",
             lambda: b.relation(conn, label, material["kb_origin"], expression=e["ab"]))
    # The same position at another place, or from another origin, is another annotation.
    b.relation(conn, label, origin, choice=choices["B"])
    b.relation(conn, label, material["reviewer"], choice=choices["A"])
    b.relation(conn, label, material["reviewer"], expression=e["ab"])


def test_what_is_annotated_cannot_be_removed_from_under_its_annotation(conn, material):
    def delete(table: str, key: str, value: int):
        with conn.cursor() as cur:
            cur.execute(f"DELETE FROM {table} WHERE {key} = %s", (value,))

    _refused(conn, errors.ForeignKeyViolation, "tbl_expression_relation_question_choice_id_fkey",
             lambda: delete("tbl_question_choice", "question_choice_id", material["choices"]["A"]))
    _refused(conn, errors.ForeignKeyViolation, "tbl_expression_relation_term_expression_relation_id_fkey",
             lambda: delete("tbl_expression_relation", "expression_relation_id", material["relations"]["A"]))
    _refused(conn, errors.ForeignKeyViolation, "tbl_expression_relation_relation_label_id_fkey",
             lambda: delete("tbl_relation_label", "relation_label_id", material["labels"]["is_a"]))
    _refused(conn, errors.CheckViolation, "tbl_expression_relation_term_term_no_check",
             lambda: b.one(conn, "INSERT INTO tbl_expression_relation_term VALUES (%s, 0, 'x') RETURNING term_no",
                           (material["relations"]["D no terms"],)))


def test_the_same_expression_offered_twice_is_annotated_at_each_choice_independently(conn, material):
    """Choices A and C of one question offer 'a : b'. The source annotates them differently."""
    one = material["questions"][0]
    shown = {r["choice_label"]: r for r in b.rows(
        conn, "SELECT * FROM vw_analogy_question_choices WHERE analogy_question_id = %s", (one,))}
    assert shown["A"]["target_expression"] == shown["C"]["target_expression"] == "a : b"
    assert shown["A"]["target_expression_id"] == shown["C"]["target_expression_id"]
    assert shown["A"]["source_target_relations"] == "a : b — R2.2 is_a"
    assert shown["C"]["source_target_relations"] == "b : a — R2.3 part_of\na — R2.2 is_a"

    of_the_expression = _relations(conn, "analogy_question_id = %s AND expression = 'a : b'", (one,))
    assert [(r["question_role"], r["choice_label"], r["choice_no"], r["relation_no"], r["annotated_terms"], r["source_label"])
            for r in of_the_expression] == [
        ("choice", "A", 1, 1, "a : b", "R2.2"), ("choice", "C", 3, 1, "b : a", "R2.3"), ("choice", "C", 3, 3, "a", "R2.2")]
    assert [r["question_choice_id"] for r in of_the_expression] == [
        material["choices"]["A"], material["choices"]["C"], material["choices"]["C"]]

    question = b.one(conn, "SELECT * FROM vw_analogy_questions WHERE analogy_question_id = %s", (one,))
    assert question["choice_source_relations"].split("\n")[:3] == [
        "A. a : b — R2.2 is_a", "C. b : a — R2.3 part_of", "C. a — R2.2 is_a"]


def test_no_view_multiplies_an_annotation_or_is_multiplied_by_one(conn, material):
    one, two = material["questions"]
    # One row for each annotation, and each annotation once.
    relations = _relations(conn)
    assert len(relations) == b.count(conn, "tbl_expression_relation") == 11
    assert sorted(r["expression_relation_id"] for r in relations) == sorted(material["relations"].values())
    assert sum(r["term_count"] for r in relations) == b.count(conn, "tbl_expression_relation_term") == 20

    # One row for each question and each choice, as before, whatever is annotated.
    questions = {r["analogy_question_id"]: r for r in b.rows(conn, "SELECT * FROM vw_analogy_questions")}
    assert set(questions) == {one, two}
    assert (questions[one]["choice_count"], questions[two]["choice_count"]) == (4, 1)
    assert questions[one]["choices"] == "A. a : b\nB. c : d\nC. a : b\nD. bucket : iron bucket : bucket"
    assert b.count(conn, "vw_analogy_question_choices") == b.count(conn, "tbl_question_choice") == 5

    # Every annotation its source gives a question is listed once in the question views: 1 of the base, 7 of choices.
    assert questions[one]["source_base_relations"] == "teapot : teacup — R2.2 is_a"
    by_question = questions[one]["choice_source_relations"].split("\n")
    by_choice = [line for r in b.rows(conn, "SELECT * FROM vw_analogy_question_choices ORDER BY question_choice_id")
                 if r["source_target_relations"] for line in r["source_target_relations"].split("\n")]
    assert len(by_question) == len(by_choice) == 7
    assert [line.split(". ", 1)[1] for line in by_question] == by_choice
    assert by_question[3:] == [
        "D. bucket : iron bucket : bucket — R2.2 is_a", "D. iron bucket : bucket — R2.3 part_of",
        "D. bucket : pail — R2.2 is_a", "D. R2.3 part_of"]  # the last names no terms
    assert b.one(conn, "SELECT sum(annotation_count) AS n FROM vw_relation_labels")["n"] == 11


def test_an_annotation_is_shown_only_at_the_place_it_was_given_for(conn, material):
    one, two = material["questions"]
    # 'a : b' is annotated at choices A and C of the first question and by itself. It is also the
    # base of the second question, whose own origin gives it nothing: nothing is shown there.
    second = b.one(conn, "SELECT * FROM vw_analogy_questions WHERE analogy_question_id = %s", (two,))
    assert (second["base_expression"], second["source_base_relations"], second["choice_source_relations"]) == (
        "a : b", None, None)
    # 'c : d' is a choice of both questions. Ours annotates it at choice B of the first only.
    shown = {(r["analogy_question_id"], r["choice_label"]): r["source_target_relations"]
             for r in b.rows(conn, "SELECT * FROM vw_analogy_question_choices")}
    assert shown[(one, "B")] is None and shown[(two, "A")] is None  # and ours is not shown as the source's
    assert {r["analogy_question_id"] for r in _relations(conn, "expression = 'c : d'")} == {one}


def test_an_annotation_of_an_expression_by_itself_has_no_question_context(conn, material):
    (alone,) = _relations(conn, "expression_relation_id = %s", (material["relations"]["alone"],))
    assert (alone["expression"], alone["annotated_terms"], alone["source_label"], alone["relation_vocabulary"],
            alone["relation_name"]) == ("a : b", "a : b", "R2.2", "OTHER", None)
    assert (alone["question_role"], alone["choice_no"], alone["choice_label"], alone["is_designated_correct"],
            alone["analogy_question_id"], alone["question_choice_id"]) == (None, None, None, None, None, None)
    assert (alone["expression_id"], alone["provenance_kind"], alone["dataset_name"], alone["original_record_id"]) == (
        material["e"]["ab"], "source", "KB", "kb-1")
    assert all("OTHER" not in (r["source_base_relations"] or "") + (r["choice_source_relations"] or "")
               for r in b.rows(conn, "SELECT * FROM vw_analogy_questions"))


def test_our_annotation_is_kept_apart_from_the_sources(conn, material):
    (ours,) = _relations(conn, "expression_relation_id = %s", (material["relations"]["B ours"],))
    assert (ours["provenance_kind"], ours["agent"], ours["choice_label"], ours["annotated_terms"], ours["dataset_name"]) == (
        "authored", "reviewer", "B", "c : d", None)
    assert ours["analogy_question_id"] == material["questions"][0]
    assert {r["provenance_kind"] for r in _relations(conn)} == {"source", "authored"}


# ---- Where the annotated terms stand in the expression ------------------------------


def test_a_term_that_stands_twice_in_its_expression_is_shown_at_both_positions(conn, material):
    """'bucket : iron bucket : bucket' has 'bucket' first and third. Neither is chosen."""
    relations, shown = material["relations"], {r["expression_relation_id"]: r for r in _relations(conn)}

    def positions(name: str) -> tuple:
        row = shown[relations[name]]
        return row["annotated_terms"], row["term_positions"], row["term_positions_ambiguous"], row["term_count"]

    assert positions("D all") == ("bucket : iron bucket : bucket", "1 or 3, 2, 1 or 3", True, 3)
    assert positions("D two") == ("iron bucket : bucket", "2, 1 or 3", True, 2)
    assert positions("D absent") == ("bucket : pail", "1 or 3, ?", True, 2)  # and a term the expression lacks
    assert positions("D no terms") == (None, None, False, 0)
    # A term with one position is not ambiguous, in whatever order the annotation gives the terms.
    assert positions("base") == ("teapot : teacup", "2, 3", False, 2)
    assert positions("A") == ("a : b", "1, 2", False, 2)
    assert positions("C first") == ("b : a", "2, 1", False, 2)
    assert positions("C third") == ("a", "1", False, 1)
    # An expression kept whole has no terms to stand at.
    assert positions("alone whole") == ("a text : kept whole", "?, ?", False, 2)
    assert [r["expression_relation_id"] for r in _relations(conn, "term_positions_ambiguous")] == [
        relations["D all"], relations["D two"], relations["D absent"]]


def test_annotation_terms_are_kept_as_written_and_positions_are_not_stored(conn, material):
    assert [r["term"] for r in b.rows(conn, "SELECT term FROM tbl_expression_relation_term "
                                            "WHERE expression_relation_id = %s ORDER BY term_no",
                                      (material["relations"]["D absent"],))] == ["bucket", "pail"]
    stored = {r["column_name"] for r in b.rows(conn, """
        SELECT column_name FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name IN ('tbl_expression_relation', 'tbl_expression_relation_term')""")}
    assert stored == {"expression_relation_id", "expression_id", "analogy_question_id", "question_choice_id",
                      "provenance_id", "relation_no", "relation_label_id", "term_no", "term"}


# ---- Relation labels -------------------------------------------------------------


def test_relation_labels_keep_the_authors_statements_apart_from_ours(conn, material):
    labels = {(r["relation_vocabulary"], r["source_label"]): r for r in b.rows(conn, "SELECT * FROM vw_relation_labels")}
    assert set(labels) == {("E-KAR", "R2.2"), ("E-KAR", "R2.3"), ("E-KAR", "R5.3"), ("OTHER", "R2.2")}
    is_a = labels[("E-KAR", "R2.2")]
    assert (is_a["relation_name"], is_a["relation_group"], is_a["definition"], is_a["documented_in"],
            is_a["interpretation_note"], is_a["annotation_count"]) == (
        "is_a", "R2: Extension", "One term is the hypernym of the other.", "the paper",
        "matching the code to the entry is ours", 6)
    # A documented label that no annotation uses is there all the same.
    unused = labels[("E-KAR", "R5.3")]
    assert (unused["relation_name"], unused["annotation_count"], unused["interpretation_note"]) == (
        "sufficient_to", 0, "no record writes this code")
    # The same text in another vocabulary is another label, with nothing documented and nothing of ours.
    other = labels[("OTHER", "R2.2")]
    assert (other["relation_name"], other["relation_group"], other["definition"], other["documented_in"],
            other["interpretation_note"], other["annotation_count"]) == (None, None, None, None, None, 1)
    assert other["relation_label_id"] != is_a["relation_label_id"]

    _refused(conn, errors.UniqueViolation, "tbl_relation_label_vocabulary_label_key",
             lambda: b.relation_label(conn, "E-KAR", "R2.2"))
    _refused(conn, errors.CheckViolation, "tbl_relation_label_source_label_not_empty",
             lambda: b.relation_label(conn, "E-KAR", ""))
    _refused(conn, errors.CheckViolation, "tbl_relation_label_relation_vocabulary_not_empty",
             lambda: b.relation_label(conn, "", "R1.1"))


# ---- Classifications ----------------------------------------------------------------


def test_a_source_label_and_ours_are_separate_rows_and_neither_replaces_the_other(conn, material):
    one, two = material["questions"]
    labels = b.rows(conn, "SELECT * FROM vw_question_classifications ORDER BY question_classification_id")
    assert [(r["analogy_question_id"], r["scheme_name"], r["label"], r["provenance_kind"], r["agent"]) for r in labels] == [
        (one, "EXAM level", "hard", "source", None), (one, "EXAM level", "easy", "authored", "reviewer"),
        (one, "Our difficulty", "B2", "authored", "reviewer"), (one, "Our difficulty", "B1", "generated", "a program")]
    # The dataset, file and record are those of the question, whoever gives the label.
    assert {(r["dataset_name"], r["stored_path"], r["record_no"], r["original_record_id"], r["base_expression"],
             r["question_provenance_id"]) for r in labels} == {
        ("EXAM", "exam/test.json", 1, "q-one", "tea : teapot : teacup", material["origins"][0])}
    assert [r["source_field_name"] for r in labels] == ["level", "level", None, None]

    questions = {r["analogy_question_id"]: r for r in b.rows(conn, "SELECT * FROM vw_analogy_questions")}
    assert questions[one]["source_classifications"] == "EXAM level: hard"
    assert questions[one]["classifications"] == (
        "EXAM level: easy (reviewer)\nOur difficulty: B2 (reviewer)\nOur difficulty: B1 (a program)")
    assert (questions[two]["source_classifications"], questions[two]["classifications"]) == (None, None)
    assert (questions[one]["stored_path"], questions[one]["record_no"]) == ("exam/test.json", 1)


def test_classification_schemes_view_counts_each_scheme_once(conn, material):
    schemes = {r["scheme_name"]: r for r in b.rows(conn, "SELECT * FROM vw_classification_schemes")}
    assert set(schemes) == {"EXAM level", "Our difficulty"}
    level, ours = schemes["EXAM level"], schemes["Our difficulty"]
    assert (level["dataset_name"], level["source_field_name"], level["question_count"], level["label_count"],
            level["source_classifications"], level["our_classifications"]) == ("EXAM", "level", 1, 2, 1, 1)
    assert (ours["dataset_name"], ours["source_field_name"], ours["question_count"], ours["label_count"],
            ours["source_classifications"], ours["our_classifications"]) == (None, None, 1, 2, 0, 2)
    b.scheme(conn, "Unused scheme")
    assert b.one(conn, "SELECT question_count, label_count FROM vw_classification_schemes "
                       "WHERE scheme_name = 'Unused scheme'") == {"question_count": 0, "label_count": 0}


def test_classification_tables_refuse_what_the_dictionary_says(conn, material):
    one, two = material["questions"]
    level, origin = material["schemes"]["level"], material["origins"][0]
    _refused(conn, errors.UniqueViolation, "tbl_question_classification_question_scheme_origin_key",
             lambda: b.classification(conn, one, level, origin, "harder"))
    _refused(conn, errors.CheckViolation, "tbl_question_classification_label_not_empty",
             lambda: b.classification(conn, two, level, material["origins"][1], ""))
    _refused(conn, errors.ForeignKeyViolation, "tbl_question_classification_analogy_question_id_fkey",
             lambda: b.classification(conn, 10_000, level, origin, "hard"))
    _refused(conn, errors.UniqueViolation, "tbl_classification_scheme_scheme_name_key",
             lambda: b.scheme(conn, "EXAM level"))
    _refused(conn, errors.UniqueViolation, "tbl_classification_scheme_dataset_field_key",
             lambda: b.scheme(conn, "EXAM level again", "EXAM", "level"))
    _refused(conn, errors.CheckViolation, "tbl_classification_scheme_dataset_with_field",
             lambda: b.scheme(conn, "Half a source", "EXAM", None))
    _refused(conn, errors.CheckViolation, "tbl_classification_scheme_scheme_name_not_empty",
             lambda: b.scheme(conn, ""))
    # Another field of the same dataset is another scheme; a label is kept exactly as given.
    other = b.scheme(conn, "EXAM topic", "EXAM", "topic")
    b.classification(conn, one, other, origin, " Grade 4/Unit 2 ")
    assert b.one(conn, "SELECT label FROM vw_question_classifications WHERE scheme_name = 'EXAM topic'")["label"] == (
        " Grade 4/Unit 2 ")


def test_neither_a_classification_nor_an_annotation_is_an_assertion(conn, material):
    assert b.count(conn, "tbl_analogy_assertion") == 0 and b.count(conn, "vw_analogy_assertions") == 0
    assert {r["analogy_assertion_id"] for r in b.rows(conn, "SELECT analogy_assertion_id FROM tbl_analogy_question")} == {None}
    assert {(r["assertions_analogous"], r["assertions_not_analogous"])
            for r in b.rows(conn, "SELECT * FROM vw_base_targets")} == {(0, 0)}


# ---- The import-field view, and the system views -------------------------------------


def test_import_fields_lists_the_outermost_fields_only(conn, material):
    fields = {r["field_name"]: r for r in b.rows(
        conn, "SELECT * FROM vw_import_fields WHERE stored_path = 'exam/test.json'")}
    # 'label' and 'text' lie inside 'choices' and are not listed; nor is what lies inside 'relation'.
    assert set(fields) == {"question", "level", "relation", "choices"}
    assert (fields["choices"]["value_types"], fields["choices"]["records_with_field"]) == ("object", 2)
    assert (fields["relation"]["value_types"], fields["relation"]["records_with_field"]) == ("array", 1)
    assert (fields["level"]["value_types"], fields["level"]["records_with_field"], fields["level"]["empty_values"],
            fields["level"]["distinct_values"]) == ("string", 2, 1, 2)
    assert {(r["dataset_name"], r["record_layout"]) for r in fields.values()} == {("EXAM", "ekar_question")}
    assert b.count(conn, "vw_import_fields") == 4 + 1  # and the one field of the other file


def test_system_views_show_the_shuffled_targets_and_both_classifications_side_by_side(conn, material):
    mappings = b.import_file(conn, dataset="EXAM", stored_path="exam/mappings.jsonl", file_role="mappings")
    with_list = b.source_origin(conn, b.import_record(conn, mappings, 1, {"target_random": ["d", "c", "d"]}))
    without = b.source_origin(conn, b.import_record(conn, mappings, 2, {"target_random": "not a list"}))
    e, (one, _) = material["e"], material["questions"]
    first = b.system_analogy(conn, e["ab"], e["cd"], with_list, "science")
    second = b.system_analogy(conn, e["ab"], e["cd"], without)
    b.system_analogy_question(conn, first, one, material["reviewer"])

    shown = {r["system_analogy_id"]: r for r in b.rows(conn, "SELECT * FROM vw_system_analogies")}
    assert shown[first]["source_shuffled_targets"] == "d\nc\nd"  # in the order given, a repeated term kept
    assert shown[second]["source_shuffled_targets"] is None
    assert (shown[first]["question_count"], shown[second]["question_count"]) == (1, 0)

    (link,) = b.rows(conn, "SELECT * FROM vw_system_analogy_questions")
    assert (link["source_analogy_type"], link["question_source_classifications"], link["base_expression"],
            link["choice_count"]) == ("science", "EXAM level: hard", "tea : teapot : teacup", 4)


# =============================================================================
# 2. The migration
# =============================================================================


def test_migration_0012_keeps_every_row_and_every_column_the_existing_views_showed(test_db_url, tmp_path, monkeypatch):
    """Applied to a database that holds questions, the migration leaves the four
    views it recreates with the rows and the values they had, and leaves every
    table that existed as it was."""
    earlier = tmp_path / "migrations"
    earlier.mkdir()
    for path in migrations_dir().glob("*.sql"):
        if path.stem != SOURCE_INFORMATION:
            shutil.copy(path, earlier)

    def view_rows(conn, view: str, columns: list[str]) -> list[dict]:
        return b.rows(conn, f"SELECT {', '.join(columns)} FROM {view} ORDER BY ({', '.join(columns)})::text")

    def table_rows(conn) -> dict:
        return {r["tablename"]: b.rows(conn, f"SELECT t::text AS row FROM {r['tablename']} t ORDER BY 1")
                for r in b.rows(conn, "SELECT tablename FROM pg_tables WHERE schemaname = current_schema() "
                                      "AND tablename <> 'tbl_schema_migrations' ORDER BY 1")}

    with _scratch_schema(test_db_url) as (conn, schema):
        with monkeypatch.context() as patch:
            patch.setattr("analogy_gold.db.migrate.migrations_dir", lambda: earlier)
            assert SOURCE_INFORMATION not in apply_migrations(conn)

        m = _questions(conn)
        mapping = b.system_analogy(conn, m["e"]["ab"], m["e"]["cd"], m["origins"][1], "science")
        b.correspondence(conn, mapping, 1, m["e"]["ab"], m["e"]["cd"], m["origins"][1])
        b.system_analogy_question(conn, mapping, m["questions"][0], b.our_origin(conn, "matching", "generated"))
        conn.commit()

        columns = {view: [r["column_name"] for r in b.rows(conn, """
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = %s AND table_name = %s ORDER BY ordinal_position""", (schema, view))]
            for view in ADDED_COLUMNS}
        assert all(columns[view] and not set(columns[view]) & added for view, added in ADDED_COLUMNS.items())
        views_before = {view: view_rows(conn, view, columns[view]) for view in ADDED_COLUMNS}
        tables_before = table_rows(conn)
        assert [len(views_before[view]) for view in ADDED_COLUMNS] == [5, 2, 1, 1]

        assert apply_migrations(conn) == [SOURCE_INFORMATION]

        assert {view: view_rows(conn, view, columns[view]) for view in ADDED_COLUMNS} == views_before
        for view, added in ADDED_COLUMNS.items():
            now = [r["column_name"] for r in b.rows(conn, """
                SELECT column_name FROM information_schema.columns
                WHERE table_schema = %s AND table_name = %s ORDER BY ordinal_position""", (schema, view))]
            assert set(now) == set(columns[view]) | added
            assert [c for c in now if c not in added] == columns[view]  # in the order they had
        after = table_rows(conn)
        assert {table: rows for table, rows in after.items() if table in tables_before} == tables_before
        assert all(rows == [] for table, rows in after.items() if table not in tables_before)
        assert len(after) == len(tables_before) + 5


# =============================================================================
# 3. Normalization and verification
# =============================================================================

INFORMATION = parse_source_information({
    "classification_scheme": [
        {"dataset": "WORDS", "field": "prefix", "name": "WORDS category", "description": "what the prefix says"},
        {"dataset": "STORIES", "field": "analogy_level", "name": "STORIES level"},
        {"dataset": "STORIES", "field": "distractor_similarity", "name": "STORIES distractors"},
        {"dataset": "NOT IMPORTED", "field": "prefix", "name": "Of a dataset that is not there"},
    ],
    "relation_vocabulary": [{
        "name": "E-KAR", "documented_in": "the paper", "interpretation_note": "the reading is ours",
        "label": [
            {"source_label": "R2.2", "relation_name": "is_a", "relation_group": "R2: Extension",
             "definition": "One term is the hypernym of the other."},
            {"source_label": "R9.9", "relation_name": "never_used", "relation_group": "R9: Unused",
             "definition": "Documented and used by no record.", "interpretation_note": "formed by us"},
        ],
    }],
})

# One E-KAR question that offers 'a : b' as choices A and C, annotated differently at each.
EXAM = {
    "id": "x1", "question": "tea:teapot", "answerKey": "B",
    "choices": {"label": ["A", "B", "C", "D"], "text": ["a:b", "c:d", "a:b", "bucket:iron bucket:bucket"]},
    "explanation": ["about the question", "about A", "about B", "about C", "about D"],
    "relation": [
        [["tea", "teapot", "R2.2"]],                         # the question
        [["a", "b", "R2.2"]],                                # choice A
        [],                                                  # choice B
        [[], ["b", "a", "R7.7"]],                            # choice C: nothing, then a code that is not documented
        [["bucket", "iron bucket", "bucket", "R2.2"]],       # choice D
    ],
}
NARRATIVE = {"id": "n1", "proverb": "p", "analogy_level": "far", "distractor_similarity": "near",
             "correct_answer": "2", "query_narrative": "A farmer waited.", "first_choice": "A sailor waited.",
             "second_choice": "A student studied."}

EXISTING_TABLES = [
    ("tbl_expression", "expression_id"), ("tbl_expression_term", "expression_id, term_no"),
    ("tbl_base_target", "base_target_id"), ("tbl_provenance", "provenance_id"),
    ("tbl_provenance_derivation", "provenance_id, derived_from_provenance_id"),
    ("tbl_expression_provenance", "expression_id, provenance_id"),
    ("tbl_analogy_assertion", "analogy_assertion_id"), ("tbl_analogy_question", "analogy_question_id"),
    ("tbl_question_choice", "question_choice_id"), ("tbl_system_analogy", "system_analogy_id"),
    ("tbl_system_correspondence", "system_analogy_id, correspondence_no"),
    ("tbl_system_analogy_question", "system_analogy_id, analogy_question_id"),
    ("tbl_import_source", "import_source_id"), ("tbl_import_dataset", "import_dataset_id"),
    ("tbl_import_file", "import_file_id"), ("tbl_import_record", "import_record_id"),
]
NEW_TABLES = [
    ("tbl_classification_scheme", "classification_scheme_id"),
    ("tbl_question_classification", "question_classification_id"), ("tbl_relation_label", "relation_label_id"),
    ("tbl_expression_relation", "expression_relation_id"),
    ("tbl_expression_relation_term", "expression_relation_id, term_no"),
]
ALL_CREATED = {"classification schemes": 3, "question classifications": 3, "relation labels": 3,
               "relation annotations": 4, "relation annotation terms": 9}


CLASSIFYING_FIELD = "Every classifying field of a question's record"
SOURCE_LABEL = "Every label stored as a source's"
RECORD_RELATION = "E-KAR: every relation annotation of a record"
SOURCE_RELATION = "Every relation annotation stored as a source's"
TERM_NUMBERS = "The terms of every relation annotation"
CONFIGURED = "Every classification scheme and documented relation label"


def _contents(conn, tables) -> dict[str, list[dict]]:
    return {table: b.rows(conn, f"SELECT * FROM {table} ORDER BY {key}") for table, key in tables}


def _exceptions(conn) -> dict[str, int]:
    return {check.name: check.exceptions for check in verify_normalization(conn, INFORMATION).checks if not check.ok}


def _reported(conn, *beginnings: str) -> None:
    """The checks that find exceptions are exactly those whose names begin so."""
    found = sorted(_exceptions(conn))
    assert len(found) == len(beginnings), found
    for beginning in beginnings:
        assert any(name.startswith(beginning) for name in found), (beginning, found)


def _stored_information(conn) -> dict:
    """What the five tables say, without their identifiers."""
    return {
        "labels": b.rows(conn, "SELECT analogy_question_id, scheme_name, label, provenance_id "
                               "FROM vw_question_classifications ORDER BY 1, 2, 3"),
        "relations": b.rows(conn, "SELECT analogy_question_id, question_choice_id, relation_no, annotated_terms, "
                                  "source_label, provenance_id FROM vw_expression_relations ORDER BY 1, 2, 3"),
        "vocabulary": b.rows(conn, "SELECT relation_vocabulary, source_label, relation_name, relation_group, definition, "
                                   "documented_in, interpretation_note FROM tbl_relation_label ORDER BY 1, 2"),
        "schemes": b.rows(conn, "SELECT scheme_name, source_field_name, description FROM tbl_classification_scheme ORDER BY 1"),
    }


@pytest.fixture
def records(conn):
    """Imported question records of three layouts whose sources supply labels or annotations."""
    m: dict = {}
    words = b.import_file(conn, "WORDS", "words/test.jsonl", "relbert_question", split_label="test")
    exam = b.import_file(conn, "EXAM", "exam/test.json", "ekar_question", split_label="test")
    stories = b.import_file(conn, "STORIES", "stories/narratives.csv", "arn_question")
    plain = b.import_file(conn, "PLAIN", "plain/sentences.csv", "analobench_question")
    m["files"] = {"words": words, "exam": exam, "stories": stories, "plain": plain}
    m["labelled"] = b.import_record(conn, words, 1, {
        "stem": ["beauty", "aesthete"], "answer": 0, "prefix": " Grade 4/Unit 2 ", "choice": [["pleasure", "hedonist"]]})
    m["empty_label"] = b.import_record(conn, words, 2, {
        "stem": ["sun", "moon"], "answer": 0, "prefix": "", "choice": [["day", "night"]]})
    m["no_field"] = b.import_record(conn, words, 3, {"stem": ["up", "down"], "answer": 0, "choice": [["in", "out"]]})
    m["exam"] = b.import_record(conn, exam, 1, EXAM, "x1")
    m["narrative"] = b.import_record(conn, stories, 1, NARRATIVE, "n1")
    m["sentence"] = b.import_record(conn, plain, 1, {"Index": 0, "Label": "A", "Sentence": "One.", "Options": "A. Two."})
    conn.commit()
    return m


def _question_of(conn, record_id: int) -> dict:
    return b.one(conn, "SELECT * FROM vw_analogy_questions WHERE import_record_id = %s", (record_id,))


def test_normalization_stores_every_label_and_every_annotation_a_record_supplies(conn, records):
    report = normalize(conn, INFORMATION)
    assert report.information_created == ALL_CREATED
    assert [(f.stored_path, f.status, f.classifications_created, f.relations_created) for f in report.files] == [
        ("words/test.jsonl", NORMALIZED, 1, 0), ("exam/test.json", NORMALIZED, 0, 4),
        ("stories/narratives.csv", NORMALIZED, 2, 0), ("plain/sentences.csv", NORMALIZED, 0, 0)]

    # A label is the field exactly as written; an empty or absent field supplies none.
    assert _question_of(conn, records["labelled"])["source_classifications"] == "WORDS category:  Grade 4/Unit 2 "
    assert _question_of(conn, records["empty_label"])["source_classifications"] is None
    assert _question_of(conn, records["no_field"])["source_classifications"] is None
    assert _question_of(conn, records["narrative"])["source_classifications"] == (
        "STORIES distractors: near\nSTORIES level: far")  # two properties of one question, each on its own
    assert _question_of(conn, records["sentence"])["source_classifications"] is None
    # Each carries the origin of its question's own record, and none is ours.
    labels = b.rows(conn, "SELECT * FROM vw_question_classifications")
    assert all(r["provenance_id"] == r["question_provenance_id"] and r["provenance_kind"] == "source" for r in labels)
    assert all(r["classifications"] is None for r in b.rows(conn, "SELECT * FROM vw_analogy_questions"))
    # A scheme is stored for a dataset that has questions, and not for one that is not there.
    assert [(r["scheme_name"], r["dataset_name"], r["source_classifications"]) for r in b.rows(
        conn, "SELECT * FROM vw_classification_schemes ORDER BY classification_scheme_id")] == [
        ("WORDS category", "WORDS", 1), ("STORIES level", "STORIES", 1), ("STORIES distractors", "STORIES", 1)]

    exam = _question_of(conn, records["exam"])
    assert exam["source_base_relations"] == "tea : teapot — R2.2 is_a"
    assert exam["choice_source_relations"] == (
        "A. a : b — R2.2 is_a\nC. b : a — R7.7\nD. bucket : iron bucket : bucket — R2.2 is_a")
    assert b.count(conn, "tbl_analogy_assertion") == 0
    assert _exceptions(conn) == {}


def test_normalization_keeps_the_annotations_of_a_repeated_choice_apart(conn, records):
    """The record offers 'a : b' as choices A and C and annotates each differently."""
    normalize(conn, INFORMATION)
    choices = {r["choice_label"]: r for r in b.rows(
        conn, "SELECT * FROM vw_analogy_question_choices WHERE import_record_id = %s", (records["exam"],))}
    assert choices["A"]["target_expression_id"] == choices["C"]["target_expression_id"]
    assert choices["A"]["question_choice_id"] != choices["C"]["question_choice_id"]
    assert [choices[label]["source_target_relations"] for label in "ABCD"] == [
        "a : b — R2.2 is_a", None, "b : a — R7.7", "bucket : iron bucket : bucket — R2.2 is_a"]
    of_the_expression = _relations(conn, "expression = 'a : b'")
    assert [(r["choice_label"], r["relation_no"], r["annotated_terms"], r["source_label"], r["term_positions"])
            for r in of_the_expression] == [("A", 1, "a : b", "R2.2", "1, 2"), ("C", 2, "b : a", "R7.7", "2, 1")]
    # C's annotation keeps its position in the record, after the empty one.
    assert [r["question_choice_id"] for r in of_the_expression] == [
        choices["A"]["question_choice_id"], choices["C"]["question_choice_id"]]
    (ambiguous,) = _relations(conn, "term_positions_ambiguous")
    assert (ambiguous["choice_label"], ambiguous["term_positions"]) == ("D", "1 or 3, 2, 1 or 3")
    assert len(_relations(conn)) == 4


def test_documented_labels_are_stored_used_or_not_and_an_undocumented_one_with_the_label_alone(conn, records):
    normalize(conn, INFORMATION)
    assert [tuple(r.values()) for r in b.rows(conn, """
        SELECT source_label, relation_name, relation_group, definition, documented_in, interpretation_note, annotation_count
        FROM vw_relation_labels WHERE relation_vocabulary = 'E-KAR' ORDER BY relation_label_id""")] == [
        ("R2.2", "is_a", "R2: Extension", "One term is the hypernym of the other.", "the paper", "the reading is ours", 3),
        ("R9.9", "never_used", "R9: Unused", "Documented and used by no record.", "the paper", "formed by us", 0),
        ("R7.7", None, None, None, None, None, 1)]


def test_information_is_added_to_questions_normalized_earlier_without_touching_them(conn, records):
    """The state of the working database before migration 0012: questions normalized, no source information."""
    normalize(conn, INFORMATION)
    conn.commit()
    wanted = _stored_information(conn)
    with conn.cursor() as cur:
        cur.execute("TRUNCATE tbl_expression_relation_term, tbl_expression_relation, tbl_relation_label, "
                    "tbl_question_classification, tbl_classification_scheme")
    conn.commit()
    before = _contents(conn, EXISTING_TABLES)

    report = normalize(conn, INFORMATION)
    conn.commit()
    assert [(f.stored_path, f.status, f.questions_created, f.choices_created) for f in report.files] == [
        ("words/test.jsonl", INFORMATION_ADDED, 0, 0), ("exam/test.json", INFORMATION_ADDED, 0, 0),
        ("stories/narratives.csv", INFORMATION_ADDED, 0, 0), ("plain/sentences.csv", ALREADY_NORMALIZED, 0, 0)]
    assert report.created == {} and report.information_created == ALL_CREATED and report.changed_anything
    assert _contents(conn, EXISTING_TABLES) == before  # identifiers and times of recording included
    assert _stored_information(conn) == wanted
    assert _exceptions(conn) == {}


def test_a_second_run_adds_nothing_and_changes_nothing(conn, records):
    normalize(conn, INFORMATION)
    conn.commit()
    after_first = _contents(conn, EXISTING_TABLES + NEW_TABLES)
    for _ in range(2):
        again = normalize(conn, INFORMATION)
        assert not again.changed_anything and again.information_created == {}
        assert all(f.status == ALREADY_NORMALIZED for f in again.files)
        assert _contents(conn, EXISTING_TABLES + NEW_TABLES) == after_first


def test_only_what_is_missing_is_added_and_nothing_twice(conn, records):
    normalize(conn, INFORMATION)
    conn.commit()
    wanted = _stored_information(conn)
    complete = _contents(conn, NEW_TABLES)
    with conn.cursor() as cur:
        cur.execute("DELETE FROM tbl_question_classification WHERE label = 'far'")
        cur.execute("DELETE FROM tbl_expression_relation_term WHERE expression_relation_id IN "
                    "(SELECT expression_relation_id FROM vw_expression_relations WHERE choice_label = 'C')")
        cur.execute("DELETE FROM tbl_expression_relation WHERE expression_relation_id NOT IN "
                    "(SELECT expression_relation_id FROM tbl_expression_relation_term)")
    conn.commit()
    left = _contents(conn, NEW_TABLES)
    _reported(conn, CLASSIFYING_FIELD, RECORD_RELATION)

    report = normalize(conn, INFORMATION)
    assert report.information_created == {
        "question classifications": 1, "relation annotations": 1, "relation annotation terms": 2}
    assert _stored_information(conn) == wanted
    assert _exceptions(conn) == {}
    # Every row that was left is still there as it was, and there are as many rows as at first.
    now = _contents(conn, NEW_TABLES)
    for table, rows in left.items():
        assert all(row in now[table] for row in rows), table
        assert len(now[table]) == len(complete[table]), table


def test_a_row_that_is_stored_is_never_changed_by_a_run(conn, records):
    normalize(conn, INFORMATION)
    with conn.cursor() as cur:
        cur.execute("UPDATE tbl_classification_scheme SET description = 'described by hand'")
        cur.execute("UPDATE tbl_relation_label SET definition = 'defined by hand'")
        cur.execute("UPDATE tbl_question_classification SET label = 'changed by hand' WHERE label = 'far'")
    conn.commit()
    edited = _contents(conn, NEW_TABLES)
    assert not normalize(conn, INFORMATION).changed_anything
    assert _contents(conn, NEW_TABLES) == edited
    # The verification, which reads the records and the configuration, says what no longer agrees with them.
    _reported(conn, CLASSIFYING_FIELD, SOURCE_LABEL, CONFIGURED)


def test_a_scheme_stored_under_another_name_refuses_the_run(conn, records):
    normalize(conn, INFORMATION)
    conn.commit()
    b.import_record(conn, records["files"]["words"], 4, {
        "stem": ["a", "b"], "answer": 0, "prefix": "new", "choice": [["c", "d"]]})
    conn.commit()
    before = _contents(conn, EXISTING_TABLES + NEW_TABLES)
    renamed = parse_source_information({"classification_scheme": [
        {"dataset": "WORDS", "field": "prefix", "name": "WORDS kind"}]})
    with pytest.raises(NormalizationFailure, match="is stored as the scheme 'WORDS category'.*names it 'WORDS kind'"):
        normalize(conn, renamed)
    assert _contents(conn, EXISTING_TABLES + NEW_TABLES) == before  # the new record was not normalized either


@pytest.mark.parametrize("file, content, message", [
    ("exam", {**EXAM, "relation": [[["tea", "teapot", "R2.2"]]]}, "1 relation entries for a question and 4 choices"),
    ("exam", {**EXAM, "relation": [[["R2.2"]], [], [], [], []]}, "is not terms followed by a code"),
    ("exam", {k: v for k, v in EXAM.items() if k != "relation"}, "has no field 'relation'"),
    ("words", {"stem": ["a", "b"], "answer": 0, "prefix": 7, "choice": [["c", "d"]]}, "field 'prefix' is not text"),
    ("stories", {**NARRATIVE, "analogy_level": ["far"]}, "field 'analogy_level' is not text"),
])
def test_source_information_of_the_wrong_shape_refuses_the_whole_run(conn, records, file, content, message):
    b.import_record(conn, records["files"][file], 9, content)
    conn.commit()
    with pytest.raises(NormalizationFailure, match=f", record 9: .*{message}"):
        normalize(conn, INFORMATION)
    assert all(b.count(conn, table) == 0 for table, _ in NEW_TABLES)
    assert b.count(conn, "tbl_analogy_question") == 0 and b.count(conn, "tbl_expression") == 0


def test_the_tables_are_kept_from_background_maintenance_until_the_run_is_committed(conn, records, test_db_url, monkeypatch):
    """While a run is in progress, nothing may record statistics about its uncommitted rows;
    reading the tables is not held up."""
    seen: dict = {}
    link = normalizer.link_questions_to_mappings

    def near_the_end_of_the_run(cur):
        other = connection_from_url(test_db_url)
        try:
            seen["rows_visible_to_others"] = b.count(other, "tbl_base_target")
            with pytest.raises(errors.LockNotAvailable):
                with other.cursor() as c:
                    c.execute("LOCK TABLE tbl_base_target IN SHARE UPDATE EXCLUSIVE MODE NOWAIT")
            seen["maintenance_kept_out"] = True
        finally:
            other.close()
        return link(cur)

    monkeypatch.setattr(normalizer, "link_questions_to_mappings", near_the_end_of_the_run)
    normalize(conn, INFORMATION)
    conn.commit()
    assert seen == {"rows_visible_to_others": 0, "maintenance_kept_out": True}
    with conn.cursor() as cur:  # once the run is committed, the lock is gone
        cur.execute("LOCK TABLE tbl_base_target IN SHARE UPDATE EXCLUSIVE MODE NOWAIT")
    conn.rollback()


_A_TO = """
    UPDATE tbl_expression_relation er SET question_choice_id = other.question_choice_id
    FROM tbl_question_choice a
    JOIN tbl_question_choice other ON other.analogy_question_id = a.analogy_question_id AND other.choice_label = '{}'
    WHERE er.question_choice_id = a.question_choice_id AND a.choice_label = 'A'
"""


@pytest.mark.parametrize("damage, reported", [
    ("UPDATE tbl_question_classification SET label = btrim(label) WHERE label <> btrim(label)",  # outer spaces removed
     [CLASSIFYING_FIELD, SOURCE_LABEL]),
    ("DELETE FROM tbl_question_classification WHERE label = 'near'", [CLASSIFYING_FIELD]),
    ("UPDATE tbl_question_classification SET provenance_id = (SELECT min(provenance_id) FROM tbl_provenance "
     "WHERE provenance_id <> tbl_question_classification.provenance_id) WHERE label = 'far'",  # another record's origin
     [CLASSIFYING_FIELD, SOURCE_LABEL]),
    ("INSERT INTO tbl_question_classification (analogy_question_id, classification_scheme_id, provenance_id, label) "
     "SELECT q.analogy_question_id, s.classification_scheme_id, q.provenance_id, 'invented' "
     "FROM tbl_analogy_question q, tbl_classification_scheme s, vw_provenance p "
     "WHERE p.provenance_id = q.provenance_id AND p.stored_path = 'words/test.jsonl' AND p.record_no = 2 "
     "AND s.scheme_name = 'WORDS category'",  # a label for a record whose field is empty
     [CLASSIFYING_FIELD, SOURCE_LABEL]),
    (_A_TO.format("C"), [RECORD_RELATION, SOURCE_RELATION]),  # A's annotation moved to C, which offers the same expression
    (_A_TO.format("B"), [RECORD_RELATION, SOURCE_RELATION]),
    ("UPDATE tbl_expression_relation SET relation_no = relation_no + 1 WHERE analogy_question_id IS NOT NULL",
     [RECORD_RELATION, SOURCE_RELATION]),
    ("UPDATE tbl_expression_relation SET relation_label_id = (SELECT relation_label_id FROM tbl_relation_label "
     "WHERE source_label = 'R9.9') WHERE analogy_question_id IS NOT NULL", [RECORD_RELATION]),
    ("UPDATE tbl_expression_relation_term SET term = upper(term) WHERE term = 'tea'", [RECORD_RELATION]),
    ("UPDATE tbl_expression_relation_term SET term = CASE term WHEN 'a' THEN 'b' ELSE 'a' END "
     "WHERE term IN ('a', 'b')", [RECORD_RELATION]),  # two terms exchanged
    ("DELETE FROM tbl_expression_relation_term WHERE term_no = 1", [RECORD_RELATION, TERM_NUMBERS]),
    ("INSERT INTO tbl_expression_relation (question_choice_id, provenance_id, relation_no, relation_label_id) "
     "SELECT c.question_choice_id, q.provenance_id, 1, (SELECT min(relation_label_id) FROM tbl_relation_label) "
     "FROM tbl_question_choice c JOIN tbl_analogy_question q USING (analogy_question_id) WHERE c.choice_label = 'B'",
     [SOURCE_RELATION]),
    ("INSERT INTO tbl_expression_relation (expression_id, provenance_id, relation_no, relation_label_id) "
     "SELECT q.base_expression_id, q.provenance_id, 1, (SELECT min(relation_label_id) FROM tbl_relation_label) "
     "FROM tbl_analogy_question q JOIN vw_provenance p USING (provenance_id) WHERE p.dataset_name = 'EXAM'",
     [SOURCE_RELATION]),  # the base annotated again, as an expression by itself, under the record's origin
    ("DELETE FROM tbl_relation_label WHERE source_label = 'R9.9'", [CONFIGURED]),
    ("UPDATE tbl_relation_label SET relation_name = 'kind_of' WHERE source_label = 'R2.2'", [CONFIGURED]),
    ("UPDATE tbl_relation_label SET interpretation_note = NULL WHERE source_label = 'R9.9'", [CONFIGURED]),
    ("UPDATE tbl_relation_label SET documented_in = 'elsewhere' WHERE source_label = 'R2.2'", [CONFIGURED]),
    ("UPDATE tbl_classification_scheme SET description = 'otherwise' WHERE scheme_name = 'WORDS category'", [CONFIGURED]),
    ("UPDATE tbl_classification_scheme SET scheme_name = 'WORDS kind' WHERE scheme_name = 'WORDS category'", [CONFIGURED]),
    ("WITH gone AS (DELETE FROM tbl_question_classification WHERE label = 'far') "
     "DELETE FROM tbl_classification_scheme WHERE scheme_name = 'STORIES level'", [CONFIGURED]),
])
def test_the_verification_reports_source_information_that_no_longer_agrees_with_the_records(conn, records, damage, reported):
    normalize(conn, INFORMATION)
    assert _exceptions(conn) == {}
    with conn.cursor() as cur:
        cur.execute(damage)
        assert cur.rowcount > 0
    _reported(conn, *reported)


def test_the_verification_counts_the_source_information(conn, records):
    normalize(conn, INFORMATION)
    b.classification(conn, b.one(conn, "SELECT min(analogy_question_id) AS q FROM tbl_analogy_question")["q"],
                     b.scheme(conn, "Our difficulty"), b.our_origin(conn, "reviewer"), "B2")
    report = verify_normalization(conn, INFORMATION)
    assert report.ok
    assert [tuple(s.values()) for s in report.by_scheme] == [
        ("WORDS category", "WORDS", "prefix", 1, 0, 1), ("STORIES level", "STORIES", "analogy_level", 1, 0, 1),
        ("STORIES distractors", "STORIES", "distractor_similarity", 1, 0, 1), ("Our difficulty", None, None, 0, 1, 1)]
    assert report.by_vocabulary == [{"vocabulary": "E-KAR", "labels": 3, "documented": 2, "used": 2, "annotations": 4,
                                     "of_bases": 1, "of_choices": 3, "of_expressions_alone": 0}]
    totals = report.totals
    assert (totals["classification_schemes"], totals["question_classifications"],
            totals["source_question_classifications"], totals["relation_labels"], totals["relation_annotations"],
            totals["source_relation_annotations"], totals["relation_annotation_terms"]) == (4, 4, 3, 3, 4, 4, 9)
    assert totals["assertions"] == 0


def test_the_commands_add_the_information_report_it_and_then_find_nothing_more_to_do(conn, records, test_db_url, monkeypatch):
    """With the project's own configuration: no scheme names these datasets, and E-KAR's 28 labels are documented."""
    from analogy_gold.cli import main

    assert "analogy_gold_test" in test_db_url
    monkeypatch.setenv("ANALOGY_GOLD_DATABASE_URL", test_db_url)  # the commands must not reach the working database
    conn.commit()
    runner = CliRunner()

    first = runner.invoke(main, ["normalize"])
    assert first.exit_code == 0, first.output
    assert ("Source information: 0 classifications of questions and 4 relation annotations with 9 terms added; "
            "0 classification schemes and 29 relation labels added.") in first.output
    assert "0 source classifications, 4 relation annotations" in first.output
    assert "tbl_expression_relation" in first.output and "tbl_relation_label" in first.output

    verified = runner.invoke(main, ["verify-normalization"])
    assert verified.exit_code == 0, verified.output
    assert "PROBLEM" not in verified.output and "found no exceptions, 0 found some" in verified.output
    assert "Relation labels and annotations, by vocabulary:" in verified.output
    assert "29 relation labels, 4 relation annotations (4 of them supplied by sources) with 9 terms." in verified.output

    again = runner.invoke(main, ["normalize"])
    assert again.exit_code == 0, again.output
    assert "Everything was already normalized. Nothing was changed." in again.output

    with conn.cursor() as cur:
        cur.execute("UPDATE tbl_expression_relation_term SET term = 'x' WHERE term = 'tea'")
    conn.commit()
    damaged = runner.invoke(main, ["verify-normalization"])
    assert damaged.exit_code == 1 and "PROBLEM" in damaged.output


# =============================================================================
# 4. The configuration
# =============================================================================


def test_the_project_configuration_names_the_eight_schemes_and_documents_the_28_labels():
    information = load_source_information()
    assert [(s.dataset, s.field, s.name) for s in information.classification_schemes] == [
        ("SAT", "prefix", "SAT question note"), ("U2", "prefix", "U2 grade"), ("U4", "prefix", "U4 level"),
        ("Google", "prefix", "Google relation category"), ("BATS", "prefix", "BATS relation file"),
        ("SCAN", "prefix", "SCAN question analogy type"), ("ARN", "analogy_level", "ARN analogy level"),
        ("ARN", "distractor_similarity", "ARN distractor similarity")]
    assert all(s.description for s in information.classification_schemes)

    (ekar,) = information.relation_vocabularies
    assert ekar.name == "E-KAR" and "Table 5" in ekar.documented_in and "is our reading" in ekar.interpretation_note
    assert [label.source_label for label in ekar.labels] == [
        *("R1.1", "R1.2"), *(f"R2.{n}" for n in range(1, 9)), *(f"R3.{n}" for n in range(1, 11)),
        *(f"R4.{n}" for n in range(1, 5)), *(f"R5.{n}" for n in range(1, 5))]
    assert all(label.relation_name and label.definition for label in ekar.labels)
    # Each label is in the group its code names.
    assert all(label.relation_group.startswith(label.source_label.split(".")[0] + ": ") for label in ekar.labels)
    assert {label.relation_group for label in ekar.labels} == {
        "R1: Semantic", "R2: Extension", "R3: Intension", "R4: Grammar", "R5: Association"}
    # The one label no imported record uses says so itself; the others take the vocabulary's note.
    assert [(label.source_label, label.relation_name) for label in ekar.labels if label.interpretation_note] == [
        ("R5.3", "sufficient_to")]
    assert next(label for label in ekar.labels if label.source_label == "R5.3").interpretation_note.startswith(
        "No imported E-KAR record writes this code.")


@pytest.mark.parametrize("data, message", [
    ({"classification_scheme": [{"dataset": "A", "field": "f", "name": "N", "colour": "red"}]}, "colour"),
    ({"classification_scheme": [{"dataset": "A", "field": "f", "name": "N"}, {"dataset": "B", "field": "f", "name": "N"}]},
     "scheme name 'N' is used more than once"),
    ({"classification_scheme": [{"dataset": "A", "field": "f", "name": "N"}, {"dataset": "A", "field": "f", "name": "M"}]},
     "field 'f' of dataset 'A' has more than one scheme"),
    ({"classification_scheme": [{"dataset": "A", "field": "f", "name": ""}]}, "name"),
    ({"relation_vocabulary": [{"name": "V", "label": [{"source_label": "x"}, {"source_label": "x"}]}]},
     "label 'x' of vocabulary 'V' is listed more than once"),
    ({"relation_vocabulary": [{"name": "V"}, {"name": "V"}]}, "relation vocabulary 'V' is listed more than once"),
    ({"schemes": []}, "schemes"),
])
def test_a_configuration_that_cannot_be_used_is_refused(data, message):
    with pytest.raises(SourceInformationError, match=message):
        parse_source_information(data)


def test_a_configuration_file_that_cannot_be_read_is_refused(tmp_path):
    with pytest.raises(SourceInformationError, match="cannot read"):
        load_source_information(tmp_path / "absent.toml")
    (tmp_path / "broken.toml").write_text("[[classification_scheme]\n", encoding="utf-8")
    with pytest.raises(SourceInformationError, match="is not valid TOML"):
        load_source_information(tmp_path / "broken.toml")
    assert parse_source_information({}).classification_schemes == []
