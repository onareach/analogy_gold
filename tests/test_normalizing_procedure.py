"""The normalization procedure and its independent verification, on small material.

Each test writes imported records of the real layouts straight into the import
tables of the test database, normalizes them, and reads the analogy tables.
"""

from __future__ import annotations

import pytest
from click.testing import CliRunner

import analogy_builders as b
from analogy_gold.normalizing import NO_PROCEDURE, NormalizationFailure, normalize, verify_normalization
from analogy_gold.normalizing import normalizer
from analogy_gold.normalizing.linking import LINK_AGENT, MappingTerms, QuestionTerms, fits, fitting_mappings
from analogy_gold.normalizing.normalizer import ALREADY_NORMALIZED, NORMALIZED

pytestmark = pytest.mark.db

ANALOGY_TABLES = [
    ("tbl_expression", "expression_id"), ("tbl_expression_term", "expression_id, term_no"),
    ("tbl_base_target", "base_target_id"), ("tbl_provenance", "provenance_id"),
    ("tbl_provenance_derivation", "provenance_id, derived_from_provenance_id"),
    ("tbl_expression_provenance", "expression_id, provenance_id"),
    ("tbl_analogy_assertion", "analogy_assertion_id"), ("tbl_analogy_question", "analogy_question_id"),
    ("tbl_question_choice", "question_choice_id"), ("tbl_system_analogy", "system_analogy_id"),
    ("tbl_system_correspondence", "system_analogy_id, correspondence_no"),
    ("tbl_system_analogy_question", "system_analogy_id, analogy_question_id"),
    ("tbl_classification_scheme", "classification_scheme_id"),
    ("tbl_question_classification", "question_classification_id"),
    ("tbl_relation_label", "relation_label_id"), ("tbl_expression_relation", "expression_relation_id"),
    ("tbl_expression_relation_term", "expression_relation_id, term_no"),
]
IMPORT_TABLES = [("tbl_import_source", "import_source_id"), ("tbl_import_dataset", "import_dataset_id"),
                 ("tbl_import_file", "import_file_id"), ("tbl_import_record", "import_record_id")]


def _contents(conn, tables) -> dict[str, list[dict]]:
    """Every row of every table, whole: identifiers and times of recording included."""
    return {table: b.rows(conn, f"SELECT * FROM {table} ORDER BY {key}") for table, key in tables}


def _exceptions(conn) -> dict[str, int]:
    return {check.name: check.exceptions for check in verify_normalization(conn).checks if not check.ok}


def _choices(conn, record_id: int) -> list[tuple]:
    return [(r["choice_no"], r["choice_label"], r["target_expression"], r["is_designated_correct"], r["source_explanation"])
            for r in b.rows(conn, "SELECT * FROM vw_analogy_question_choices WHERE import_record_id = %s ORDER BY choice_no",
                            (record_id,))]


def _question(conn, record_id: int) -> dict:
    return b.one(conn, "SELECT * FROM vw_analogy_questions WHERE import_record_id = %s", (record_id,))


def _terms(conn, content: str) -> list[str] | None:
    found = b.rows(conn, "SELECT t.term FROM tbl_expression e JOIN tbl_expression_term t USING (expression_id) "
                         "WHERE e.content = %s ORDER BY t.term_no", (content,))
    return [r["term"] for r in found] or None


# ---- Material ---------------------------------------------------------------

EKAR = {
    "id": "bb6b40-en", "question": "paddy:rice", "answerKey": "B",
    "relation": [[["paddy", "rice", "R3.7"]], [], [], [], []],  # one entry for the question and one for each choice
    "choices": {"label": ["A", "B", "C", "D"],
                "text": ["walnut:walnut crisp", "cotton:cotton seed", "\n", "disease: medicine"]},
    "explanation": ['"rice" is a part of the "paddy".', "about A", "about B", "about C", "about D"],
}
EKAR_THREE = {
    "id": "0f3a11-en", "question": "bee:honey:hive", "answerKey": "A", "relation": [[], [], []],
    "choices": {"label": ["A", "B"], "text": ["cow:milk:barn", "paddy:rice"]},
    "explanation": ["three terms", "fits", "two terms under a three-term question"],
}
SENTENCES = {"Index": 7, "Label": "C", "Sentence": 'He said "go", and left.',
             "Options": "A. One thing. Then another.\nB. beauty : aesthete\nC. three\nD. four"}
NARRATIVE = {"id": "n1", "proverb": "April showers bring forth May flowers", "analogy_level": "far",
             "distractor_similarity": "near", "correct_answer": "2", "query_narrative": " A farmer waited.\n",
             "first_choice": "A sailor waited. ", "second_choice": "A student studied."}


@pytest.fixture
def benchmarks(conn):
    """Questions of the four layouts in five files of four datasets."""
    m: dict = {}
    words = b.import_file(conn, "WORDS", "words/test.jsonl", "relbert_question", split_label="test")
    more = b.import_file(conn, "MORE", "more/test.jsonl", "relbert_question", split_label="test")
    exam = b.import_file(conn, "EXAM", "exam/test.json", "ekar_question", split_label="test")
    stories = b.import_file(conn, "STORIES", "stories/sentences.csv", "analobench_question")
    narratives = b.import_file(conn, "STORIES", "stories/narratives.csv", "arn_question")
    m["plain"] = b.import_record(conn, words, 1, {
        "stem": ["beauty", "aesthete"], "answer": 0, "prefix": "x",
        "choice": [["pleasure", "hedonist"], ["emotion", "demagogue"], ["luxury", "ascetic"]]})
    m["repeated"] = b.import_record(conn, words, 2, {  # capitals differ; one choice offered twice
        "stem": ["Beauty", "Aesthete"], "answer": 1, "prefix": "",
        "choice": [["a", "b"], ["pleasure", "hedonist"], ["a", "b"]]})
    m["reversed"] = b.import_record(conn, words, 3, {  # a base that is a target elsewhere; spaces in terms
        "stem": ["pleasure", "hedonist"], "answer": 0, "prefix": "",
        "choice": [["beauty", "aesthete"], ["sun ", " moon"]]})
    m["other_answer"] = b.import_record(conn, more, 1, {  # the first question again, designated differently
        "stem": ["beauty", "aesthete"], "answer": 2, "prefix": "y",
        "choice": [["pleasure", "hedonist"], ["emotion", "demagogue"], ["luxury", "ascetic"]]})
    m["exam"] = b.import_record(conn, exam, 1, EKAR, "bb6b40-en")
    m["exam_three"] = b.import_record(conn, exam, 2, EKAR_THREE, "0f3a11-en")
    m["sentences"] = b.import_record(conn, stories, 1, SENTENCES, "7")
    m["narrative"] = b.import_record(conn, narratives, 1, NARRATIVE, "n1")
    m["files"] = {"words": words, "more": more, "exam": exam, "stories": stories, "narratives": narratives}
    conn.commit()
    return m


# ---- Questions ----------------------------------------------------------------


def test_each_question_record_becomes_one_question_with_its_choices(conn, benchmarks):
    report = normalize(conn)
    assert [(f.stored_path, f.status, f.questions_created, f.choices_created) for f in report.files] == [
        ("words/test.jsonl", NORMALIZED, 3, 8), ("more/test.jsonl", NORMALIZED, 1, 3),
        ("exam/test.json", NORMALIZED, 2, 6), ("stories/sentences.csv", NORMALIZED, 1, 4),
        ("stories/narratives.csv", NORMALIZED, 1, 2)]
    assert b.count(conn, "tbl_analogy_question") == 8 and b.count(conn, "tbl_question_choice") == 23
    assert report.created == {"expressions": b.count(conn, "tbl_expression"),
                              "expression terms": b.count(conn, "tbl_expression_term"),
                              "pairings": b.count(conn, "tbl_base_target"), "origins": 8}

    plain = _question(conn, benchmarks["plain"])
    assert (plain["base_expression"], plain["choice_count"], plain["designated_answer"], plain["designated_target"]) == (
        "beauty : aesthete", 3, "1", "pleasure : hedonist")
    assert (plain["dataset_name"], plain["split_label"], plain["provenance_kind"], plain["source_explanation"],
            plain["analogy_assertion_id"]) == ("WORDS", "test", "source", None, None)
    assert _choices(conn, benchmarks["plain"]) == [
        (1, None, "pleasure : hedonist", True, None), (2, None, "emotion : demagogue", False, None),
        (3, None, "luxury : ascetic", False, None)]
    assert _terms(conn, "beauty : aesthete") == ["beauty", "aesthete"]
    assert _exceptions(conn) == {}


def test_identity_is_exact_and_expressions_and_pairings_are_stored_once(conn, benchmarks):
    normalize(conn)
    # Capitals and spaces make different expressions; nothing is lower-cased or trimmed.
    for content in ("beauty : aesthete", "Beauty : Aesthete", "sun  :  moon", " A farmer waited.\n", "A sailor waited. "):
        assert b.one(conn, "SELECT count(*) AS n FROM tbl_expression WHERE content = %s", (content,))["n"] == 1, content
    assert _terms(conn, "sun  :  moon") == ["sun ", " moon"]

    # One expression, whichever side it stands on and however many questions use it.
    uses = b.one(conn, """
        SELECT (SELECT count(*) FROM tbl_analogy_question q WHERE q.base_expression_id = e.expression_id) AS as_base,
               (SELECT count(*) FROM tbl_base_target bt WHERE bt.target_expression_id = e.expression_id) AS as_target
        FROM tbl_expression e WHERE e.content = 'pleasure : hedonist'""")
    assert (uses["as_base"], uses["as_target"]) == (1, 2)

    # The same base and target in two questions is one pairing; the reverse is another.
    pairings = b.rows(conn, "SELECT * FROM vw_base_targets WHERE base_expression IN ('beauty : aesthete', 'pleasure : hedonist') "
                            "AND target_expression IN ('beauty : aesthete', 'pleasure : hedonist')")
    assert sorted((p["base_expression"], p["times_offered_as_choice"], p["times_designated_correct"],
                   p["times_designated_incorrect"], p["reverse_base_target_id"] is not None) for p in pairings) == [
        ("beauty : aesthete", 2, 1, 1, True),     # designated correct in WORDS, incorrect in MORE
        ("pleasure : hedonist", 1, 1, 0, True)]
    assert b.count(conn, "tbl_base_target") == b.one(
        conn, "SELECT count(DISTINCT (base_expression_id, target_expression_id)) AS n FROM tbl_base_target")["n"]


def test_a_repeated_choice_stays_repeated_in_its_original_order(conn, benchmarks):
    normalize(conn)
    assert _choices(conn, benchmarks["repeated"]) == [
        (1, None, "a : b", False, None), (2, None, "pleasure : hedonist", True, None), (3, None, "a : b", False, None)]
    pairing = b.one(conn, "SELECT * FROM vw_base_targets WHERE base_expression = 'Beauty : Aesthete' "
                          "AND target_expression = 'a : b'")
    assert (pairing["times_offered_as_choice"], pairing["times_designated_incorrect"]) == (2, 2)


def test_ekar_terms_labels_explanations_and_defects_are_kept(conn, benchmarks):
    normalize(conn)
    exam = _question(conn, benchmarks["exam"])
    assert (exam["base_expression"], exam["source_explanation"], exam["designated_answer"], exam["designated_target"],
            exam["original_record_id"]) == (
        "paddy : rice", '"rice" is a part of the "paddy".', "B", "cotton : cotton seed", "bb6b40-en")
    assert _choices(conn, benchmarks["exam"]) == [
        (1, "A", "walnut : walnut crisp", False, "about A"), (2, "B", "cotton : cotton seed", True, "about B"),
        (3, "C", "\n", False, "about C"),                      # a choice that is only a line break
        (4, "D", "disease :  medicine", False, "about D")]     # the space after the colon belongs to the term
    assert _terms(conn, "disease :  medicine") == ["disease", " medicine"]
    assert _terms(conn, "\n") is None

    three = _question(conn, benchmarks["exam_three"])
    assert (three["base_expression"], three["source_explanation"]) == ("bee : honey : hive", "three terms")
    assert _terms(conn, "bee : honey : hive") == ["bee", "honey", "hive"]
    assert _choices(conn, benchmarks["exam_three"]) == [
        (1, "A", "cow : milk : barn", True, "fits"),
        (2, "B", "paddy : rice", False, "two terms under a three-term question")]
    # paddy : rice is one expression: the base of one question and a choice of the other.
    assert b.one(conn, "SELECT count(*) AS n FROM tbl_expression WHERE content = 'paddy : rice'")["n"] == 1


def test_sentences_and_narratives_are_whole_texts_and_the_proverb_is_the_source_explanation(conn, benchmarks):
    normalize(conn)
    sentences = _question(conn, benchmarks["sentences"])
    assert (sentences["base_expression"], sentences["designated_answer"], sentences["designated_target"],
            sentences["source_explanation"]) == ('He said "go", and left.', "C", "three", None)
    assert _choices(conn, benchmarks["sentences"]) == [
        (1, "A", "One thing. Then another.", False, None), (2, "B", "beauty : aesthete", False, None),
        (3, "C", "three", True, None), (4, "D", "four", False, None)]

    narrative = _question(conn, benchmarks["narrative"])
    assert (narrative["base_expression"], narrative["source_explanation"], narrative["designated_answer"],
            narrative["designated_target"]) == (
        " A farmer waited.\n", "April showers bring forth May flowers", "2", "A student studied.")
    assert _choices(conn, benchmarks["narrative"]) == [
        (1, None, "A sailor waited. ", False, None), (2, None, "A student studied.", True, None)]
    assert _terms(conn, " A farmer waited.\n") is None


def test_a_text_supplied_whole_and_as_terms_is_one_expression_with_the_terms(conn, benchmarks):
    """AnaloBench option B reads "beauty : aesthete", which is also a word pair of WORDS."""
    normalize(conn)
    assert b.one(conn, "SELECT count(*) AS n FROM tbl_expression WHERE content = 'beauty : aesthete'")["n"] == 1
    assert _terms(conn, "beauty : aesthete") == ["beauty", "aesthete"]
    origins = b.rows(conn, "SELECT dataset_name, occurs_as_base, occurs_as_target FROM vw_expression_provenance "
                           "WHERE expression = 'beauty : aesthete' ORDER BY import_record_id")
    assert [(o["dataset_name"], o["occurs_as_base"], o["occurs_as_target"]) for o in origins] == [
        ("WORDS", True, False), ("WORDS", False, True), ("MORE", True, False), ("STORIES", False, True)]


def test_no_assertion_is_made_from_a_designated_answer(conn, benchmarks):
    normalize(conn)
    assert b.count(conn, "tbl_analogy_assertion") == 0
    assert b.count(conn, "tbl_expression_provenance") == 0 and b.count(conn, "tbl_provenance_derivation") == 0
    assert b.one(conn, "SELECT count(*) AS n FROM tbl_analogy_question WHERE analogy_assertion_id IS NOT NULL")["n"] == 0
    assert b.one(conn, "SELECT coalesce(sum(assertions_analogous + assertions_not_analogous), 0) AS n FROM vw_base_targets")["n"] == 0
    assert b.count(conn, "vw_analogy_conflicts") == 0  # a pairing designated both ways is not a conflict of claims
    # Every origin is an imported record; nothing is attributed to us.
    assert {r["provenance_kind"] for r in b.rows(conn, "SELECT provenance_kind FROM tbl_provenance")} == {"source"}


# ---- Repeating, failing, and what is left alone --------------------------------


def test_a_second_run_changes_nothing(conn, benchmarks):
    normalize(conn)
    conn.commit()
    after_first = _contents(conn, ANALOGY_TABLES)
    report = normalize(conn)
    assert not report.changed_anything and not report.created
    assert {f.status for f in report.files} == {ALREADY_NORMALIZED}
    assert _contents(conn, ANALOGY_TABLES) == after_first


def test_normalizing_leaves_the_import_tables_as_they_were(conn, benchmarks):
    before = _contents(conn, IMPORT_TABLES)
    normalize(conn)
    normalize(conn)
    assert _contents(conn, IMPORT_TABLES) == before


def test_records_imported_later_are_normalized_without_touching_the_earlier_ones(conn, benchmarks):
    normalize(conn)
    conn.commit()
    after_first = _contents(conn, ANALOGY_TABLES)
    later = b.import_record(conn, benchmarks["files"]["words"], 4, {
        "stem": ["beauty", "aesthete"], "answer": 0, "prefix": "", "choice": [["pleasure", "hedonist"], ["new", "pair"]]})

    report = normalize(conn)
    assert [(f.stored_path, f.questions_created, f.choices_created) for f in report.files if f.status == NORMALIZED] == [
        ("words/test.jsonl", 1, 2)]
    assert report.created == {"expressions": 1, "expression terms": 2, "pairings": 1, "origins": 1}  # only what is new
    assert _choices(conn, later) == [(1, None, "pleasure : hedonist", True, None), (2, None, "new : pair", False, None)]
    now = _contents(conn, ANALOGY_TABLES)
    for table, rows in after_first.items():
        assert now[table][: len(rows)] == rows, table  # every earlier row is still there, unchanged
    assert _exceptions(conn) == {}


def test_a_record_of_the_wrong_shape_refuses_the_whole_run(conn, benchmarks):
    bad = b.import_record(conn, benchmarks["files"]["narratives"], 2, {**NARRATIVE, "correct_answer": "3"})
    conn.commit()
    with pytest.raises(NormalizationFailure, match=r"stories/narratives\.csv, record 2: the correct answer '3' names 0"):
        normalize(conn)
    # The files before it were read and written first; none of it remains.
    assert all(b.count(conn, table) == 0 for table, _ in ANALOGY_TABLES)

    with conn.cursor() as cur:
        cur.execute("DELETE FROM tbl_import_record WHERE import_record_id = %s", (bad,))
    report = normalize(conn)
    assert report.total("questions_created") == 8 and _exceptions(conn) == {}


def test_a_refusal_by_the_database_refuses_the_whole_run(conn, benchmarks):
    """Where the database itself says no, part-way through, nothing of the run remains."""
    with conn.cursor() as cur:  # a rule the normalization cannot foresee, for this test only
        cur.execute("ALTER TABLE tbl_question_choice ADD CONSTRAINT tbl_question_choice_test_only CHECK (choice_no < 4)")
    try:
        with pytest.raises(NormalizationFailure, match="the database refused the normalization"):
            normalize(conn)
        assert all(b.count(conn, table) == 0 for table, _ in ANALOGY_TABLES)
    finally:
        conn.rollback()  # the test-only rule was never committed
    assert normalize(conn).total("choices_created") == 23


def test_a_different_text_with_the_checksum_of_a_stored_text_is_refused_not_merged(conn, benchmarks, monkeypatch):
    normalize(conn)
    conn.commit()
    stored = b.count(conn, "tbl_expression")
    b.import_record(conn, benchmarks["files"]["words"], 4, {
        "stem": ["beauty", "aesthete"], "answer": 0, "prefix": "", "choice": [["never", "seen"]]})
    conn.commit()

    real_md5 = normalizer._md5
    monkeypatch.setattr(normalizer, "_md5", lambda text: real_md5("pleasure : hedonist"))  # every text "collides"
    with pytest.raises(NormalizationFailure, match="different texts with the same checksum"):
        normalize(conn)
    assert b.count(conn, "tbl_expression") == stored
    assert b.one(conn, "SELECT count(*) AS n FROM tbl_expression WHERE content = 'never : seen'")["n"] == 0
    assert b.count(conn, "tbl_analogy_question") == 8

    monkeypatch.undo()
    assert normalize(conn).created["expressions"] == 1


def test_terms_that_disagree_with_stored_terms_are_refused(conn, benchmarks):
    """An expression stored with other terms than a record supplies for the same text."""
    b.expression(conn, "beauty : aesthete", ["beauty : aesthete", "x"])  # terms that do not render to the text
    conn.commit()
    with pytest.raises(NormalizationFailure, match=r"is stored with the terms \['beauty : aesthete', 'x'\]"):
        normalize(conn)
    assert b.count(conn, "tbl_analogy_question") == 0


def test_a_layout_without_a_procedure_is_reported_and_left_alone(conn, benchmarks):
    other = b.import_file(conn, "OTHER", "other/items.jsonl", "some_future_layout")
    b.import_record(conn, other, 1, {"anything": 1})
    report = normalize(conn)
    assert [(f.stored_path, f.status, f.record_layout, f.questions_created) for f in report.files][-1] == (
        "other/items.jsonl", NO_PROCEDURE, "some_future_layout", 0)
    assert b.one(conn, "SELECT count(*) AS n FROM vw_provenance WHERE dataset_name = 'OTHER'")["n"] == 0
    assert report.total("questions_created") == 8


# ---- Mappings between systems, and the questions computed from them ------------


def _pair_row(source, target, src_word, targ_word, alternatives="", analogy_type="science"):
    return {"source": source, "target": target, "src_word": src_word, "targ_word": targ_word,
            "alternatives": alternatives, "analogy_type": analogy_type}


@pytest.fixture
def systems(conn):
    """A SCAN-like dataset: the authors' rows, a repackaged file, and questions.

    The repackaged file has three records. The first merges two of the authors'
    mappings (solar system -> atom and star -> atom) under one name. The third
    shares the terms sun, planet, nucleus and electron with the first, so that a
    question using only those terms fits both.
    """
    m: dict = {}
    questions = b.import_file(conn, "SYSTEMS", "systems/questions.jsonl", "relbert_question", split_label="test",
                              source="repackager/questions")
    repackaged = b.import_file(conn, "SYSTEMS", "systems/data.jsonl", "scan_mapping", file_role="mappings",
                               source="repackager/mappings")
    authors = b.import_file(conn, "SYSTEMS", "systems/pairs.csv", "scan_term_pair", file_role="mappings",
                            source="authors")
    m["files"] = {"questions": questions, "repackaged": repackaged, "authors": authors}

    m["only_one_fits"] = b.import_record(conn, questions, 1, {  # "atom" stands in the first mapping only
        "stem": ["sun", "planet"], "answer": 1, "prefix": "", "choice": [["atom", "nucleus"], ["nucleus", "electron"]]})
    m["two_fit"] = b.import_record(conn, questions, 2, {  # every term stands in the first and the third
        "stem": ["sun", "planet"], "answer": 0, "prefix": "", "choice": [["nucleus", "electron"], ["electron", "nucleus"]]})
    m["none_fits"] = b.import_record(conn, questions, 3, {
        "stem": ["sun", "moon"], "answer": 0, "prefix": "", "choice": [["nucleus", "electron"]]})
    m["names_and_merged"] = b.import_record(conn, questions, 4, {  # the pair of names with a merged row
        "stem": ["solar system", "star"], "answer": 0, "prefix": "", "choice": [["atom", "proton "], ["proton ", "atom"]]})
    m["war"] = b.import_record(conn, questions, 5, {
        "stem": ["soldier", "victory "], "answer": 1, "prefix": "", "choice": [["argument", "debater"], ["debater", "winning"]]})

    m["solar"] = b.import_record(conn, repackaged, 1, {
        "id": 0, "type": "science", "reference": ["solar system", "atom"],
        "source": ["solar system", "sun", "planet", "gravity", "star"],
        "target": ["atom", "nucleus", "electron", "electromagnetism", "proton "],
        "target_random": ["nucleus", "atom", "proton ", "electron", "electromagnetism"]}, "0")
    m["war_mapping"] = b.import_record(conn, repackaged, 2, {
        "id": 1, "type": "metaphor", "reference": ["war", "argument"],
        "source": ["war", "soldier", "victory "], "target": ["argument", "debater", "winning"],
        "target_random": ["winning", "argument", "debater"]}, "1")
    m["heat"] = b.import_record(conn, repackaged, 3, {
        "id": 2, "type": "science", "reference": ["heat", "energy"],
        "source": ["heat", "sun", "planet"], "target": ["energy", "nucleus", "electron"],
        "target_random": ["electron", "energy", "nucleus"]}, "2")

    rows = [
        _pair_row("solar system", "atom", "sun", "nucleus"),
        _pair_row("solar system", "atom", "planet", "electron", "orb, world"),
        _pair_row("war", "argument", "soldier", "debater", "", "metaphor"),
        _pair_row("solar system", "atom", "gravity", "electromagnetism"),  # the first mapping resumes
        _pair_row("star", "atom", "star", "proton ", " sun ", "metaphor"),  # typed differently by the authors
        _pair_row("war", "argument", "victory ", "winning", "", "metaphor"),
    ]
    m["rows"] = [b.import_record(conn, authors, number, row) for number, row in enumerate(rows, start=1)]
    conn.commit()
    return m


def test_both_scan_files_become_mappings_each_with_its_own_origin(conn, systems):
    report = normalize(conn)
    assert [(f.stored_path, f.status, f.mappings_created, f.correspondences_created) for f in report.files[1:]] == [
        ("systems/data.jsonl", NORMALIZED, 3, 11), ("systems/pairs.csv", NORMALIZED, 3, 6)]

    mappings = b.rows(conn, "SELECT * FROM vw_system_analogies ORDER BY system_analogy_id")
    assert [(m["base_system"], m["target_system"], m["source_analogy_type"], m["correspondence_count"],
             m["correspondence_origins"], m["source_name"], m["import_record_id"]) for m in mappings] == [
        ("solar system", "atom", "science", 5, 1, "repackager/mappings", systems["solar"]),
        ("war", "argument", "metaphor", 3, 1, "repackager/mappings", systems["war_mapping"]),
        ("heat", "energy", "science", 3, 1, "repackager/mappings", systems["heat"]),
        # The authors' mappings, in the order of their first rows; the first row is the mapping's origin.
        ("solar system", "atom", "science", 3, 3, "authors", systems["rows"][0]),
        ("war", "argument", "metaphor", 2, 2, "authors", systems["rows"][2]),
        ("star", "atom", "metaphor", 1, 1, "authors", systems["rows"][4]),
    ]
    # The repackaged record keeps its own type for everything it holds: the star row that the
    # authors type "metaphor" is inside a record typed "science", and neither is corrected.
    assert mappings[0]["correspondences"] == (
        "1. solar system → atom\n2. sun → nucleus\n3. planet → electron\n4. gravity → electromagnetism\n5. star → proton ")
    assert mappings[3]["correspondences"] == (
        "1. sun → nucleus\n2. planet → electron   [alternatives: orb, world]\n3. gravity → electromagnetism")
    assert _exceptions(conn) == {}


def test_authors_correspondences_keep_their_rows_order_and_alternatives(conn, systems):
    normalize(conn)
    found = b.rows(conn, "SELECT * FROM vw_system_correspondences WHERE source_name = 'authors' "
                         "ORDER BY system_analogy_id, correspondence_no")
    assert [(c["base_system"], c["correspondence_no"], c["base_phenomenon"], c["target_phenomenon"],
             c["source_alternatives"], c["import_record_id"]) for c in found] == [
        ("solar system", 1, "sun", "nucleus", None, systems["rows"][0]),
        ("solar system", 2, "planet", "electron", "orb, world", systems["rows"][1]),
        ("solar system", 3, "gravity", "electromagnetism", None, systems["rows"][3]),
        ("war", 1, "soldier", "debater", None, systems["rows"][2]),
        ("war", 2, "victory ", "winning", None, systems["rows"][5]),
        ("star", 1, "star", "proton ", " sun ", systems["rows"][4]),  # the alternatives as the one text supplied
    ]
    # Systems and phenomena are whole texts: no terms, nothing trimmed.
    assert _terms(conn, "victory ") is None and _terms(conn, "solar system") is None
    assert b.one(conn, "SELECT count(*) AS n FROM tbl_expression WHERE content IN ('victory ', 'victory')")["n"] == 1
    # A correspondence is not a pairing and not an assertion.
    assert b.count(conn, "tbl_analogy_assertion") == 0
    assert b.one(conn, "SELECT count(*) AS n FROM vw_base_targets WHERE base_expression = 'sun' AND target_expression = 'nucleus'")["n"] == 0


def test_questions_are_linked_to_the_one_mapping_they_fit_and_the_link_is_ours(conn, systems):
    report = normalize(conn)
    (link,) = report.links
    assert (link.stored_path, link.dataset, link.mappings, link.links_created, link.questions_already_linked,
            link.questions_fitting_no_mapping, link.questions_fitting_several_mappings) == (
        "systems/data.jsonl", "SYSTEMS", 3, 3, 0, 1, 1)

    links = b.rows(conn, "SELECT * FROM vw_system_analogy_questions ORDER BY analogy_question_id")
    assert [(l["import_record_id"], l["base_system"], l["target_system"], l["base_expression"], l["designated_target"])
            for l in links] == [
        (systems["only_one_fits"], "solar system", "atom", "sun : planet", "nucleus : electron"),
        (systems["names_and_merged"], "solar system", "atom", "solar system : star", "atom : proton "),
        (systems["war"], "war", "argument", "soldier : victory ", "debater : winning"),
    ]
    # Every link names one origin of ours that says how the link was established.
    assert {(l["link_provenance_kind"], l["link_agent"]) for l in links} == {("generated", LINK_AGENT)}
    (origin,) = b.rows(conn, "SELECT * FROM tbl_provenance WHERE provenance_kind <> 'source'")
    assert origin["provenance_id"] == links[0]["link_provenance_id"] and origin["import_record_id"] is None
    assert "matching terms" in origin["description"] and "the source does not state it" in origin["description"]
    # All links are to repackaged mappings; the authors' mappings have none.
    assert {l["system_analogy_id"] for l in links} <= {
        r["system_analogy_id"] for r in b.rows(conn, "SELECT system_analogy_id FROM vw_system_analogies WHERE source_name = 'repackager/mappings'")}
    # A linked question is still an ordinary question without an assertion.
    assert b.one(conn, "SELECT count(*) AS n FROM tbl_analogy_question WHERE analogy_assertion_id IS NOT NULL")["n"] == 0
    assert _exceptions(conn) == {}


def test_a_question_that_fits_several_mappings_or_none_gets_no_link(conn, systems):
    normalize(conn)
    for name in ("two_fit", "none_fits"):
        assert b.one(conn, "SELECT count(*) AS n FROM vw_system_analogy_questions WHERE import_record_id = %s",
                     (systems[name],))["n"] == 0
        assert _question(conn, systems[name])["choice_count"] >= 1  # the question itself is normalized all the same


def test_a_second_run_makes_no_links_and_no_origin(conn, systems):
    normalize(conn)
    conn.commit()
    after_first = _contents(conn, ANALOGY_TABLES)
    report = normalize(conn)
    (link,) = report.links
    assert (link.links_created, link.questions_already_linked, link.questions_fitting_no_mapping,
            link.questions_fitting_several_mappings) == (0, 3, 1, 1)
    assert not report.changed_anything
    assert _contents(conn, ANALOGY_TABLES) == after_first


def test_a_question_imported_later_is_linked_by_a_later_run_with_its_own_origin(conn, systems):
    normalize(conn)
    conn.commit()
    later = b.import_record(conn, systems["files"]["questions"], 6, {
        "stem": ["gravity", "sun"], "answer": 0, "prefix": "", "choice": [["electromagnetism", "nucleus"], ["atom", "atom"]]})
    report = normalize(conn)
    assert (report.links[0].links_created, report.links[0].questions_already_linked) == (1, 3)
    origins = b.rows(conn, "SELECT provenance_id FROM tbl_provenance WHERE provenance_kind = 'generated' ORDER BY 1")
    assert len(origins) == 2  # one for each run that made links
    assert b.one(conn, "SELECT link_provenance_id FROM vw_system_analogy_questions WHERE import_record_id = %s",
                 (later,))["link_provenance_id"] == origins[1]["provenance_id"]


def test_questions_of_another_dataset_are_not_matched_against_the_mappings(conn, systems):
    elsewhere = b.import_file(conn, "ELSEWHERE", "elsewhere/test.jsonl", "relbert_question")
    b.import_record(conn, elsewhere, 1, {  # the same terms as a linked question, in another dataset
        "stem": ["sun", "planet"], "answer": 1, "prefix": "", "choice": [["atom", "nucleus"], ["nucleus", "electron"]]})
    report = normalize(conn)
    assert report.links[0].links_created == 3
    assert b.one(conn, "SELECT count(*) AS n FROM vw_system_analogy_questions WHERE dataset_name = 'ELSEWHERE'")["n"] == 0


def test_what_fits_a_mapping():
    solar = MappingTerms(1, ("solar system", "sun", "planet", "sun"), ("atom", "nucleus", "electron", "charge"))
    heat = MappingTerms(2, ("heat", "sun", "planet"), ("energy", "nucleus", "electron"))

    def question(base, designated, *others):
        return QuestionTerms(9, base, (designated,), (designated, *others))

    assert fits(question(("sun", "planet"), ("nucleus", "electron")), solar)
    assert fits(question(("sun", "planet"), ("charge", "electron")), solar)       # sun stands twice; either position
    assert not fits(question(("sun", "planet"), ("electron", "nucleus")), solar)  # the answer at other positions
    assert not fits(question(("sun", "planet"), ("nucleus", "electron"), ("atom", "energy")), solar)  # a foreign choice
    assert not fits(question(("Sun", "planet"), ("nucleus", "electron")), solar)  # identity is exact
    assert not fits(question(("sun", "planet "), ("nucleus", "electron")), solar)
    assert not fits(question(None, ("nucleus", "electron")), solar)               # a base without terms
    assert not fits(question(("sun", "planet", "x"), ("nucleus", "electron")), solar)
    assert not fits(QuestionTerms(9, ("sun", "planet"), (), (("nucleus", "electron"),)), solar)  # nothing designated
    assert not fits(question(("sun", "planet"), ("nucleus", "electron"), None), solar)  # a choice without terms
    assert fitting_mappings(question(("sun", "planet"), ("nucleus", "electron")), [solar, heat]) == [1, 2]
    assert fitting_mappings(question(("sun", "planet"), ("nucleus", "electron"), ("atom", "atom")), [solar, heat]) == [1]


# ---- The verification -----------------------------------------------------------


def test_the_verification_counts_what_the_tables_hold(conn, benchmarks, systems):
    normalize(conn)
    report = verify_normalization(conn)
    assert report.ok and len(report.checks) >= 20
    assert [(d["dataset"], d["files"], d["records"], d["questions"], d["choices"], d["designated_correct"],
             d["linked_to_a_mapping"]) for d in report.by_dataset] == [
        ("WORDS", 1, 3, 3, 8, 3, 0), ("MORE", 1, 1, 1, 3, 1, 0), ("EXAM", 1, 2, 2, 6, 2, 0),
        ("STORIES", 2, 2, 2, 6, 2, 0), ("SYSTEMS", 1, 5, 5, 9, 5, 3)]
    assert [(f["source"], f["records"], f["mappings"], f["correspondences"], f["questions_linked"])
            for f in report.mapping_files] == [("repackager/mappings", 3, 3, 11, 3), ("authors", 6, 3, 6, 0)]
    totals = report.totals
    assert (totals["questions"], totals["choices"], totals["assertions"], totals["expression_origins"]) == (13, 32, 0, 0)
    # The systems and phenomena of the mappings are in the repository but in no question.
    assert totals["expressions"] > totals["expressions_in_questions"]
    assert totals["pairings"] == totals["pairings_in_questions"]
    assert totals["origins"] == totals["origins_from_records"] + 1  # the one origin of the links


@pytest.mark.parametrize("damage, reported", [
    ("UPDATE tbl_question_choice SET is_designated_correct = NOT is_designated_correct WHERE choice_no = 1",
     ["Word-pair questions: each choice", "E-KAR: each choice", "AnaloBench: each choice", "ARN: the two choices"]),
    ("UPDATE tbl_analogy_question SET source_explanation = upper(source_explanation) || ' '",
     ["E-KAR: the base", "ARN: the base"]),
    ("UPDATE tbl_expression SET content = btrim(content) WHERE content <> btrim(content)",  # outer spaces removed
     ["ARN: the base", "ARN: the two choices", "SCAN authors' file: every row", "SCAN repackaged file: every record"]),
    ("UPDATE tbl_expression e SET content = content || '!' WHERE NOT EXISTS "  # every text stored whole
     "(SELECT 1 FROM tbl_expression_term t WHERE t.expression_id = e.expression_id)",
     ["AnaloBench: the base", "AnaloBench: each choice", "ARN: the base", "ARN: the two choices"]),
    ("UPDATE tbl_expression SET content = 'repaired' WHERE content = E'\\n'",  # the choice that is only a line break
     ["E-KAR: each choice"]),
    ("UPDATE tbl_question_choice SET source_explanation = NULL WHERE choice_label = 'C'",
     ["E-KAR: each choice"]),
    ("UPDATE tbl_expression_term SET term = lower(term) WHERE term <> lower(term)",
     ["Word-pair questions: the base", "Every expression with terms"]),
    ("DELETE FROM tbl_question_choice WHERE choice_no = 2 AND analogy_question_id NOT IN "
     "(SELECT analogy_question_id FROM tbl_system_analogy_question)",
     ["Every question has the number of choices"]),
    ("UPDATE tbl_system_correspondence SET source_alternatives = 'orb' WHERE source_alternatives = 'orb, world'",
     ["SCAN authors' file: every row"]),
    ("UPDATE tbl_system_analogy SET source_analogy_type = 'metaphor' WHERE source_analogy_type = 'science'",
     ["SCAN authors' file: every row", "SCAN repackaged file: every record"]),
    ("UPDATE tbl_system_analogy_question l SET provenance_id = q.provenance_id FROM tbl_analogy_question q "
     "WHERE q.analogy_question_id = l.analogy_question_id",
     ["Every link between a question and a mapping names an origin of ours"]),
    ("INSERT INTO tbl_analogy_assertion (base_target_id, base_expression_id, provenance_id, is_analogous) "
     "SELECT c.base_target_id, c.base_expression_id, q.provenance_id, true FROM tbl_question_choice c "
     "JOIN tbl_analogy_question q USING (analogy_question_id) WHERE c.is_designated_correct",
     ["No imported record of the normalized layouts was turned into an assertion"]),
])
def test_the_verification_reports_what_no_longer_agrees_with_the_records(conn, benchmarks, systems, damage, reported):
    normalize(conn)
    assert _exceptions(conn) == {}
    with conn.cursor() as cur:
        cur.execute(damage)
    found = _exceptions(conn)
    for beginning in reported:
        assert any(name.startswith(beginning) for name in found), (beginning, sorted(found))


def test_the_verification_changes_nothing(conn, benchmarks, systems):
    normalize(conn)
    conn.commit()
    before = (_contents(conn, ANALOGY_TABLES), _contents(conn, IMPORT_TABLES))
    verify_normalization(conn)
    assert (_contents(conn, ANALOGY_TABLES), _contents(conn, IMPORT_TABLES)) == before


# ---- The commands ---------------------------------------------------------------


def test_the_commands_normalize_then_verify_then_find_nothing_more_to_do(conn, benchmarks, systems, test_db_url, monkeypatch):
    from analogy_gold.cli import main

    assert "analogy_gold_test" in test_db_url
    monkeypatch.setenv("ANALOGY_GOLD_DATABASE_URL", test_db_url)  # the commands must not reach the working database
    conn.commit()
    runner = CliRunner()

    first = runner.invoke(main, ["normalize"])
    assert first.exit_code == 0, first.output
    assert "13 questions, 32 choices, 6 mappings and 17 correspondences made" in first.output
    assert "No assertions are made." in first.output
    assert "3 linked in this run; 0 were linked already; not linked: 1 fit no mapping, 1 fit several." in first.output

    verified = runner.invoke(main, ["verify-normalization"])
    assert verified.exit_code == 0, verified.output
    assert "PROBLEM" not in verified.output and "found no exceptions, 0 found some" in verified.output
    assert "Benchmark-question material: 13 questions, 32 choices" in verified.output

    again = runner.invoke(main, ["normalize"])
    assert again.exit_code == 0, again.output
    assert "Everything was already normalized. Nothing was changed." in again.output
    assert "0 linked in this run; 3 were linked already" in again.output

    with conn.cursor() as cur:
        cur.execute("UPDATE tbl_question_choice SET choice_label = 'Q' WHERE choice_no = 1")
    conn.commit()
    damaged = runner.invoke(main, ["verify-normalization"])
    assert damaged.exit_code == 1 and "PROBLEM" in damaged.output


def test_the_normalize_command_reports_a_refusal_and_changes_nothing(conn, benchmarks, test_db_url, monkeypatch):
    from analogy_gold.cli import main

    monkeypatch.setenv("ANALOGY_GOLD_DATABASE_URL", test_db_url)
    b.import_record(conn, benchmarks["files"]["words"], 4, {"stem": ["a", "b"], "answer": 5, "choice": [["c", "d"]], "prefix": ""})
    conn.commit()
    result = CliRunner().invoke(main, ["normalize"])
    assert result.exit_code == 1
    assert "Nothing was normalized." in result.output and "words/test.jsonl, record 4" in result.output
    assert all(b.count(conn, table) == 0 for table, _ in ANALOGY_TABLES)
