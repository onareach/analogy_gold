"""The supporting structures for analogous systems: three tables and four views.

A mapping between two systems, its correspondences, and the questions derived
from it. The same two systems are given here by two origins, as SCAN's two
files give them.
"""

from __future__ import annotations

import pytest
from psycopg import errors

import analogy_builders as b

pytestmark = pytest.mark.db

VIEW_COLUMNS = {
    "vw_system_analogies": [
        "system_analogy_id", "base_system", "target_system", "source_analogy_type", "correspondence_count",
        "correspondences", "source_shuffled_targets", "question_count", "provenance_kind", "agent", "dataset_name",
        "source_name", "stored_path", "record_no", "original_record_id", "correspondence_origins",
        "base_expression_id", "target_expression_id", "provenance_id", "import_record_id"],
    "vw_system_correspondences": [
        "system_analogy_id", "base_system", "target_system", "correspondence_no", "base_phenomenon",
        "target_phenomenon", "source_alternatives", "source_analogy_type", "provenance_kind", "agent",
        "dataset_name", "source_name", "stored_path", "record_no", "original_record_id", "base_expression_id",
        "target_expression_id", "provenance_id", "import_record_id", "system_analogy_provenance_id"],
    "vw_system_phenomena": [
        "system", "system_role", "phenomenon", "correspondence_count", "corresponds_to", "other_system",
        "provenance_kind", "agent", "dataset_name", "source_name", "first_correspondence_no",
        "system_analogy_id", "system_expression_id", "phenomenon_expression_id", "other_system_expression_id",
        "system_analogy_provenance_id"],
    "vw_system_analogy_questions": [
        "system_analogy_id", "base_system", "target_system", "source_analogy_type", "base_expression",
        "designated_target", "choice_count", "question_source_classifications", "dataset_name", "split_label",
        "link_provenance_kind", "link_agent", "analogy_question_id", "import_record_id",
        "system_analogy_provenance_id", "link_provenance_id"],
}

AUTHORS_ROWS = [("sun", "nucleus", None), ("planet", "electron", None), ("mass", "charge", None),
                ("attracts", "attracts", None), ("gravity", "electromagnetism", "pull, force")]


def _refused(conn, error, constraint: str | None, action) -> None:
    conn.commit()
    with pytest.raises(error) as refusal:
        action()
    assert refusal.value.diag.constraint_name == constraint
    conn.rollback()


@pytest.fixture
def systems(conn):
    """solar system -> atom, as two origins give it.

    The authors' file gives one row for each correspondence, so every
    correspondence has an origin of its own and the mapping takes the first.
    The repackaged file gives the whole mapping in one record, with the pair of
    system names placed first. Two questions were computed from the second.
    """
    s: dict = {"e": {}}

    def e(text: str) -> int:
        if text not in s["e"]:
            s["e"][text] = b.expression(conn, text)
        return s["e"][text]

    authors_file = b.import_file(conn, dataset="SYSTEMS", stored_path="authors/pairs.csv", file_role="mappings",
                                 source="authors")
    repackaged_file = b.import_file(conn, dataset="SYSTEMS", stored_path="repackaged/data.jsonl",
                                    file_role="mappings", source="repackaged")
    questions_file = b.import_file(conn, dataset="SYSTEMS", stored_path="repackaged/questions.jsonl",
                                   split_label="test", source="repackaged")

    row_origins = [b.source_origin(conn, b.import_record(conn, authors_file, number))
                   for number in range(1, len(AUTHORS_ROWS) + 1)]
    s["authors"] = b.system_analogy(conn, e("solar system"), e("atom"), row_origins[0], "science")
    for number, ((base, target, alternatives), origin) in enumerate(zip(AUTHORS_ROWS, row_origins), start=1):
        b.correspondence(conn, s["authors"], number, e(base), e(target), origin, alternatives)

    record_origin = b.source_origin(conn, b.import_record(conn, repackaged_file, 1, original_record_id="3"))
    s["repackaged"] = b.system_analogy(conn, e("solar system"), e("atom"), record_origin, "science")
    repackaged_rows = [("solar system", "atom"), *[(base, target) for base, target, _ in AUTHORS_ROWS]]
    for number, (base, target) in enumerate(repackaged_rows, start=1):
        b.correspondence(conn, s["repackaged"], number, e(base), e(target), record_origin)

    # Two ordinary questions, and the link that says which mapping they were computed from.
    s["matching"] = b.our_origin(conn, "term matching", "generated", "questions matched to mappings by their terms")
    s["questions"] = []
    for number, (base, answer, distractor) in enumerate(
            (("sun : planet", "nucleus : electron", "atom : charge"),
             ("mass : gravity", "charge : electromagnetism", "nucleus : electron")), start=1):
        question_id = b.question(conn, b.source_origin(conn, b.import_record(conn, questions_file, number)), e(base))
        b.choice(conn, question_id, 1, b.pairing(conn, e(base), e(distractor)), designated=False)
        b.choice(conn, question_id, 2, b.pairing(conn, e(base), e(answer)), designated=True)
        b.system_analogy_question(conn, s["repackaged"], question_id, s["matching"])
        s["questions"].append(question_id)
    s["origins"] = {"rows": row_origins, "record": record_origin}
    conn.commit()
    return s


def test_views_have_the_documented_columns(conn):
    for view, columns in VIEW_COLUMNS.items():
        assert [r["column_name"] for r in b.rows(conn, """
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = %s ORDER BY ordinal_position
        """, (view,))] == columns, view


def test_a_mapping_has_many_correspondences_in_order(conn, systems):
    stored = b.rows(conn, """
        SELECT sc.correspondence_no, cb.content AS base, ct.content AS target, sc.source_alternatives
        FROM tbl_system_correspondence sc
        JOIN tbl_expression cb ON cb.expression_id = sc.base_expression_id
        JOIN tbl_expression ct ON ct.expression_id = sc.target_expression_id
        WHERE sc.system_analogy_id = %s ORDER BY sc.correspondence_no
    """, (systems["authors"],))
    assert [(r["correspondence_no"], r["base"], r["target"], r["source_alternatives"]) for r in stored] == [
        (number, *row) for number, row in enumerate(AUTHORS_ROWS, start=1)]
    # The same word on both sides, and the same two systems from a second origin, are both accepted.
    assert stored[3]["base"] == stored[3]["target"] == "attracts"
    assert b.count(conn, "tbl_system_analogy") == 2
    assert b.count(conn, "tbl_system_correspondence") == 11


def test_system_tables_refuse_what_the_dictionary_says(conn, systems):
    e, origin = systems["e"], systems["origins"]["record"]
    _refused(conn, errors.UniqueViolation, "tbl_system_correspondence_pkey",
             lambda: b.correspondence(conn, systems["authors"], 5, e["sun"], e["nucleus"], origin))
    _refused(conn, errors.CheckViolation, "tbl_system_correspondence_correspondence_no_check",
             lambda: b.correspondence(conn, systems["authors"], 0, e["sun"], e["nucleus"], origin))
    _refused(conn, errors.ForeignKeyViolation, "tbl_system_correspondence_system_analogy_id_fkey",
             lambda: b.correspondence(conn, systems["repackaged"] + 1000, 1, e["sun"], e["nucleus"], origin))
    _refused(conn, errors.NotNullViolation, None,
             lambda: b.correspondence(conn, systems["authors"], 9, e["sun"], None, origin))
    _refused(conn, errors.NotNullViolation, None,
             lambda: b.system_analogy(conn, e["solar system"], e["atom"], None))
    _refused(conn, errors.UniqueViolation, "tbl_system_analogy_question_pkey",
             lambda: b.system_analogy_question(conn, systems["repackaged"], systems["questions"][0], systems["matching"]))
    _refused(conn, errors.ForeignKeyViolation, "tbl_system_analogy_question_analogy_question_id_fkey",
             lambda: b.system_analogy_question(conn, systems["authors"], systems["questions"][1] + 1000, systems["matching"]))
    _refused(conn, errors.NotNullViolation, None,
             lambda: b.system_analogy_question(conn, systems["authors"], systems["questions"][0], None))
    # A phenomenon may stand in several correspondences of one mapping, at different positions.
    b.correspondence(conn, systems["authors"], 6, e["sun"], e["charge"], systems["origins"]["rows"][0])
    # A mapping with correspondences or questions cannot be deleted.
    conn.commit()
    with pytest.raises(errors.ForeignKeyViolation), conn.cursor() as cur:
        cur.execute("DELETE FROM tbl_system_analogy WHERE system_analogy_id = %s", (systems["repackaged"],))
    conn.rollback()


def test_system_analogies_view_is_one_row_per_mapping(conn, systems):
    found = {r["system_analogy_id"]: r for r in b.rows(conn, "SELECT * FROM vw_system_analogies")}
    assert set(found) == {systems["authors"], systems["repackaged"]}

    authors = found[systems["authors"]]
    assert (authors["base_system"], authors["target_system"], authors["source_analogy_type"]) == (
        "solar system", "atom", "science")
    # Five correspondences from five records, and no questions: none of the counts multiplies another.
    assert (authors["correspondence_count"], authors["correspondence_origins"], authors["question_count"]) == (5, 5, 0)
    assert authors["correspondences"] == (
        "1. sun → nucleus\n2. planet → electron\n3. mass → charge\n4. attracts → attracts\n"
        "5. gravity → electromagnetism   [alternatives: pull, force]")
    assert (authors["source_name"], authors["stored_path"], authors["record_no"]) == ("authors", "authors/pairs.csv", 1)

    repackaged = found[systems["repackaged"]]
    assert (repackaged["correspondence_count"], repackaged["correspondence_origins"], repackaged["question_count"]) == (6, 1, 2)
    assert repackaged["correspondences"].split("\n")[0] == "1. solar system → atom"
    assert (repackaged["source_name"], repackaged["original_record_id"]) == ("repackaged", "3")


def test_system_correspondences_view_is_one_row_per_correspondence(conn, systems):
    assert b.count(conn, "vw_system_correspondences") == b.count(conn, "tbl_system_correspondence") == 11
    authors = b.rows(conn, "SELECT * FROM vw_system_correspondences WHERE system_analogy_id = %s "
                           "ORDER BY correspondence_no", (systems["authors"],))
    assert [(r["correspondence_no"], r["base_phenomenon"], r["target_phenomenon"], r["source_alternatives"], r["record_no"])
            for r in authors] == [(n, *row, n) for n, row in enumerate(AUTHORS_ROWS, start=1)]
    assert {(r["base_system"], r["target_system"], r["source_analogy_type"]) for r in authors} == {
        ("solar system", "atom", "science")}
    # Each correspondence names the record that supplies it; the mapping names the first.
    assert [r["provenance_id"] for r in authors] == systems["origins"]["rows"]
    assert {r["system_analogy_provenance_id"] for r in authors} == {systems["origins"]["rows"][0]}


def test_system_phenomena_view_lists_a_system_mapping_by_mapping(conn, systems):
    e = systems["e"]
    b.correspondence(conn, systems["authors"], 6, e["sun"], e["charge"], systems["origins"]["rows"][0])
    solar = b.rows(conn, "SELECT * FROM vw_system_phenomena WHERE system = 'solar system' AND system_analogy_id = %s "
                         "ORDER BY first_correspondence_no", (systems["authors"],))
    assert [r["phenomenon"] for r in solar] == ["sun", "planet", "mass", "attracts", "gravity"]
    assert {(r["system_role"], r["other_system"]) for r in solar} == {("base", "atom")}
    # A phenomenon set beside two phenomena is one row that lists both.
    assert (solar[0]["correspondence_count"], solar[0]["corresponds_to"]) == (2, "nucleus\ncharge")
    assert (solar[1]["correspondence_count"], solar[1]["corresponds_to"]) == (1, "electron")

    atom = b.rows(conn, "SELECT * FROM vw_system_phenomena WHERE system = 'atom' AND system_analogy_id = %s "
                        "ORDER BY first_correspondence_no", (systems["authors"],))
    assert [(r["phenomenon"], r["correspondence_count"], r["corresponds_to"]) for r in atom] == [
        ("nucleus", 1, "sun"), ("electron", 1, "planet"), ("charge", 2, "mass\nsun"), ("attracts", 1, "attracts"),
        ("electromagnetism", 1, "gravity")]
    assert {r["system_role"] for r in atom} == {"target"}
    # The other origin's representation of the same system is listed separately.
    assert b.one(conn, "SELECT count(*) AS n FROM vw_system_phenomena WHERE system = 'solar system'")["n"] == 5 + 6
    # Every correspondence is counted once on each side.
    for role in ("base", "target"):
        assert b.one(conn, "SELECT sum(correspondence_count) AS n FROM vw_system_phenomena WHERE system_role = %s",
                     (role,))["n"] == b.count(conn, "tbl_system_correspondence")


def test_system_analogy_questions_view_is_one_row_per_link(conn, systems):
    links = b.rows(conn, "SELECT * FROM vw_system_analogy_questions ORDER BY analogy_question_id")
    assert [(r["system_analogy_id"], r["analogy_question_id"]) for r in links] == [
        (systems["repackaged"], question_id) for question_id in systems["questions"]]
    assert [(r["base_system"], r["target_system"], r["base_expression"], r["designated_target"], r["choice_count"])
            for r in links] == [("solar system", "atom", "sun : planet", "nucleus : electron", 2),
                                ("solar system", "atom", "mass : gravity", "charge : electromagnetism", 2)]
    # The link is ours, and says so.
    assert {(r["link_provenance_kind"], r["link_agent"], r["link_provenance_id"]) for r in links} == {
        ("generated", "term matching", systems["matching"])}
    assert {(r["dataset_name"], r["split_label"]) for r in links} == {("SYSTEMS", "test")}


def test_a_link_to_a_mapping_is_not_an_assertion(conn, systems):
    """The questions stay ordinary questions: no assertion is made by the mapping, by its
    correspondences or by the link, and the core views show nothing of the mapping."""
    assert b.count(conn, "tbl_analogy_assertion") == 0
    assert {r["analogy_assertion_id"] for r in b.rows(conn, "SELECT analogy_assertion_id FROM tbl_analogy_question")} == {None}
    # Correspondences are not pairings: only the four choices made pairings.
    assert b.count(conn, "tbl_base_target") == 4
    # Expressions used only by the system tables are not in the core's view of expression origins.
    in_core_view = {r["expression"] for r in b.rows(conn, "SELECT expression FROM vw_expression_provenance")}
    assert "sun : planet" in in_core_view and "sun" not in in_core_view and "solar system" not in in_core_view
    # A question can still have an assertion of its own, apart from the link.
    e = systems["e"]
    pair = b.one(conn, "SELECT base_target_id FROM tbl_base_target WHERE base_expression_id = %s AND target_expression_id = %s",
                 (e["sun : planet"], e["nucleus : electron"]))["base_target_id"]
    claim = b.assertion(conn, pair, b.our_origin(conn, "D. Long"))
    b.one(conn, "UPDATE tbl_analogy_question SET analogy_assertion_id = %s WHERE analogy_question_id = %s "
                "RETURNING analogy_question_id", (claim, systems["questions"][0]))
    assert b.count(conn, "vw_system_analogy_questions") == 2
