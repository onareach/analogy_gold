"""The nine views of the core analogy repository.

Each test writes rows straight into the tables and reads them back through
the views. Two things are checked throughout: that a view has the one row
per thing its description promises, and that a count shown beside another
count is not multiplied by it.
"""

from __future__ import annotations

import pytest

import analogy_builders as b

pytestmark = pytest.mark.db

VIEW_COLUMNS = {
    "vw_provenance": [
        "provenance_id", "provenance_kind", "agent", "dataset_name", "source_name", "split_label", "stored_path",
        "record_no", "original_record_id", "description", "recorded_at", "derived_from_count", "derived_from",
        "import_record_id"],
    "vw_analogy_assertions": [
        "analogy_assertion_id", "base_expression", "target_expression", "asserted", "directionality",
        "source_explanation", "explanation", "provenance_kind", "agent", "dataset_name", "source_name",
        "original_record_id", "derived_from", "is_analogous", "is_bidirectional", "base_target_id",
        "base_expression_id", "target_expression_id", "provenance_id", "import_record_id"],
    "vw_analogy_question_choices": [
        "analogy_question_id", "choice_no", "choice_label", "base_expression", "target_expression",
        "is_designated_correct", "source_explanation", "source_target_relations", "assertions_analogous",
        "assertions_not_analogous", "explanations", "provenance_kind", "agent", "dataset_name", "split_label",
        "stored_path", "record_no", "original_record_id", "analogy_assertion_id", "question_choice_id",
        "base_target_id", "base_expression_id", "target_expression_id", "provenance_id", "import_record_id"],
    "vw_analogy_questions": [
        "analogy_question_id", "base_expression", "choice_count", "choices", "designated_answer",
        "designated_target", "source_explanation", "choice_source_explanations", "explanations",
        "source_classifications", "classifications", "source_base_relations", "choice_source_relations",
        "analogy_assertion_id", "provenance_kind", "agent", "dataset_name", "split_label", "stored_path",
        "record_no", "original_record_id", "base_expression_id", "provenance_id", "import_record_id"],
    "vw_base_targets": [
        "base_target_id", "base_expression", "target_expression", "assertions_analogous",
        "assertions_not_analogous", "times_offered_as_choice", "times_designated_correct",
        "times_designated_incorrect", "reverse_base_target_id", "base_expression_id", "target_expression_id"],
    "vw_analogy_directionality": [
        "first_expression", "second_expression", "first_to_second_analogous", "first_to_second_not_analogous",
        "second_to_first_analogous", "second_to_first_not_analogous", "both_directions_analogous",
        "both_directions_not_analogous", "stated_for_one_direction", "assertions", "first_expression_id",
        "second_expression_id"],
    "vw_analogy_conflicts": [
        "base_expression", "target_expression", "claims_analogous", "claims_not_analogous",
        "claims_from_reverse_direction", "times_designated_correct", "times_designated_incorrect",
        "base_target_id", "base_expression_id", "target_expression_id"],
    "vw_expression_provenance": [
        "expression_id", "expression", "directly_recorded", "occurs_as_base", "occurs_as_target", "questions",
        "assertions", "provenance_kind", "agent", "dataset_name", "source_name", "original_record_id",
        "provenance_id", "import_record_id"],
    "vw_base_target_provenance": [
        "base_target_id", "base_expression", "target_expression", "times_offered_as_choice",
        "times_designated_correct", "times_designated_incorrect", "assertions_analogous",
        "assertions_not_analogous", "provenance_kind", "agent", "dataset_name", "source_name",
        "original_record_id", "base_expression_id", "target_expression_id", "provenance_id", "import_record_id"],
}


def _view_columns(conn, view: str) -> list[str]:
    return [r["column_name"] for r in b.rows(conn, """
        SELECT column_name FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = %s ORDER BY ordinal_position
    """, (view,))]


@pytest.fixture
def material(conn):
    """A small repository in which every kind of multiplication could happen:
    a pairing with four claims that is also offered by three questions, a
    question offering one choice twice, origins that drew on several origins,
    and an expression that one origin both supplies by itself and asks about.
    """
    m: dict = {}
    words = b.import_file(conn, dataset="WORDS", stored_path="words/test.jsonl", split_label="test")
    more = b.import_file(conn, dataset="MORE", stored_path="more/test.jsonl", split_label="valid")
    kb = b.import_file(conn, dataset="KB", stored_path="kb/pairs.jsonl", file_role="pairs")
    m["record"] = {
        "q1": b.import_record(conn, words, 1, original_record_id="w-1"),
        "q2": b.import_record(conn, more, 1),
        "q3": b.import_record(conn, more, 2),
        "kb1": b.import_record(conn, kb, 1),
        "kb2": b.import_record(conn, kb, 2),
    }
    m["origin"] = {name: b.source_origin(conn, record_id) for name, record_id in m["record"].items()}

    e = m["e"] = {
        "stop_go": b.expression(conn, "stop : go", ["stop", "go"]),
        "black_white": b.expression(conn, "black : white", ["black", "white"]),
        "black_gray": b.expression(conn, "black : gray", ["black", "gray"]),
        "hot_cold": b.expression(conn, "hot : cold", ["hot", "cold"]),
        "narrative": b.expression(conn, "All that glitters is not gold."),
    }
    p = m["p"] = {
        "stop_black_white": b.pairing(conn, e["stop_go"], e["black_white"]),
        "stop_black_gray": b.pairing(conn, e["stop_go"], e["black_gray"]),
        "stop_hot_cold": b.pairing(conn, e["stop_go"], e["hot_cold"]),
        "black_white_stop": b.pairing(conn, e["black_white"], e["stop_go"]),
    }

    # Expressions acquired by themselves: two records list black : white, one lists stop : go.
    for expression_id, origin in ((e["black_white"], "kb1"), (e["black_white"], "kb2"), (e["stop_go"], "kb1")):
        b.one(conn, "INSERT INTO tbl_expression_provenance (expression_id, provenance_id) VALUES (%s, %s) "
                    "RETURNING expression_id", (expression_id, m["origin"][origin]))

    # Four claims about stop : go -> black : white, two of them by the same person.
    m["origin"]["model"] = b.our_origin(conn, "gpt-6.1-sol", "generated", "construction",
                                        derived_from=(m["origin"]["kb1"], m["origin"]["kb2"]))
    m["origin"]["person"] = b.our_origin(conn, "D. Long", "authored", "review",
                                         derived_from=(m["origin"]["model"],))
    m["a"] = {
        "model": b.assertion(conn, p["stop_black_white"], m["origin"]["model"],
                             explanation="'Go' is the conventional opposite of 'stop'."),
        "person_for": b.assertion(conn, p["stop_black_white"], m["origin"]["person"],
                                  explanation="Both pairs are plain opposites."),
        "person_against": b.assertion(conn, p["stop_black_white"], m["origin"]["person"], is_analogous=False,
                                      explanation="On reflection: commands against colours."),
        "silent": b.assertion(conn, p["stop_black_white"], m["origin"]["person"]),
        "gray": b.assertion(conn, p["stop_black_gray"], m["origin"]["person"], is_analogous=False,
                            explanation="Gray is not the opposite of black."),
    }

    # q1: three labelled choices, built on the model's assertion, with source explanations.
    q1 = b.question(conn, m["origin"]["q1"], e["stop_go"], analogy_assertion_id=m["a"]["model"],
                    source_explanation="Opposites.")
    b.choice(conn, q1, 1, p["stop_black_gray"], designated=False, label="A", source_explanation="Not opposites.")
    b.choice(conn, q1, 2, p["stop_black_white"], designated=True, label="B", source_explanation="Opposites too.")
    b.choice(conn, q1, 3, p["stop_hot_cold"], designated=False, label="C")
    # q2: no labels; offers black : white twice and designates it once; designates hot : cold as well.
    q2 = b.question(conn, m["origin"]["q2"], e["stop_go"])
    b.choice(conn, q2, 1, p["stop_black_white"], designated=True)
    b.choice(conn, q2, 2, p["stop_black_white"], designated=False)
    b.choice(conn, q2, 3, p["stop_hot_cold"], designated=True)
    # q3: a question with a base and nothing else.
    q3 = b.question(conn, m["origin"]["q3"], e["narrative"])
    m["q"] = {"q1": q1, "q2": q2, "q3": q3}
    conn.commit()
    return m


def test_views_have_the_documented_columns(conn):
    for view, columns in VIEW_COLUMNS.items():
        assert _view_columns(conn, view) == columns, view


def test_views_with_one_row_per_table_row_do_not_multiply(conn, material):
    """Five views promise exactly one row for each row of one table, whatever is joined to it."""
    for view, table, key in (
        ("vw_provenance", "tbl_provenance", "provenance_id"),
        ("vw_analogy_assertions", "tbl_analogy_assertion", "analogy_assertion_id"),
        ("vw_analogy_question_choices", "tbl_question_choice", "question_choice_id"),
        ("vw_analogy_questions", "tbl_analogy_question", "analogy_question_id"),
        ("vw_base_targets", "tbl_base_target", "base_target_id"),
    ):
        in_table = sorted(r[key] for r in b.rows(conn, f"SELECT {key} FROM {table}"))
        in_view = sorted(r[key] for r in b.rows(conn, f"SELECT {key} FROM {view}"))
        assert in_table and in_view == in_table, view


def test_provenance_view_shows_the_record_and_what_an_origin_drew_on(conn, material):
    o = material["origin"]
    source = b.one(conn, "SELECT * FROM vw_provenance WHERE provenance_id = %s", (o["q1"],))
    assert (source["provenance_kind"], source["dataset_name"], source["split_label"], source["stored_path"],
            source["record_no"], source["original_record_id"], source["import_record_id"]) == (
        "source", "WORDS", "test", "words/test.jsonl", 1, "w-1", material["record"]["q1"])
    assert (source["agent"], source["derived_from_count"], source["derived_from"]) == (None, 0, None)

    model = b.one(conn, "SELECT * FROM vw_provenance WHERE provenance_id = %s", (o["model"],))
    assert (model["provenance_kind"], model["agent"], model["description"], model["dataset_name"],
            model["import_record_id"], model["derived_from_count"]) == (
        "generated", "gpt-6.1-sol", "construction", None, None, 2)
    assert model["derived_from"] == (
        f"KB, import record {material['record']['kb1']} (provenance {o['kb1']})\n"
        f"KB, import record {material['record']['kb2']} (provenance {o['kb2']})")
    person = b.one(conn, "SELECT derived_from FROM vw_provenance WHERE provenance_id = %s", (o["person"],))
    assert person["derived_from"] == f"generated, gpt-6.1-sol (provenance {o['model']})"


def test_assertions_view_keeps_every_claim_apart(conn, material):
    claims = b.rows(conn, "SELECT * FROM vw_analogy_assertions WHERE base_target_id = %s ORDER BY analogy_assertion_id",
                    (material["p"]["stop_black_white"],))
    assert [(c["base_expression"], c["target_expression"]) for c in claims] == [("stop : go", "black : white")] * 4
    assert [c["asserted"] for c in claims] == ["analogous", "analogous", "not analogous", "analogous"]
    assert [c["agent"] for c in claims] == ["gpt-6.1-sol", "D. Long", "D. Long", "D. Long"]
    assert [c["explanation"] for c in claims] == [
        "'Go' is the conventional opposite of 'stop'.", "Both pairs are plain opposites.",
        "On reflection: commands against colours.", None]
    assert {c["directionality"] for c in claims} == {"unspecified"}
    assert claims[0]["base_expression_id"] == material["e"]["stop_go"]
    assert claims[0]["target_expression_id"] == material["e"]["black_white"]


def test_assertions_view_words_the_directionality(conn):
    pair = b.pairing(conn, b.expression(conn, "A"), b.expression(conn, "B"))
    origin = b.our_origin(conn, "D. Long")
    for value in (None, True, False):
        b.assertion(conn, pair, origin, is_bidirectional=value)
    assert [r["directionality"] for r in b.rows(
        conn, "SELECT directionality FROM vw_analogy_assertions ORDER BY analogy_assertion_id")] == [
        "unspecified", "both directions", "this direction in particular"]


def test_question_choices_view_is_one_row_per_choice_with_separate_counts(conn, material):
    q = material["q"]
    q1 = b.rows(conn, "SELECT * FROM vw_analogy_question_choices WHERE analogy_question_id = %s ORDER BY choice_no",
                (q["q1"],))
    assert [(c["choice_no"], c["choice_label"], c["base_expression"], c["target_expression"],
             c["is_designated_correct"]) for c in q1] == [
        (1, "A", "stop : go", "black : gray", False),
        (2, "B", "stop : go", "black : white", True),
        (3, "C", "stop : go", "hot : cold", False)]
    assert [c["source_explanation"] for c in q1] == ["Not opposites.", "Opposites too.", None]
    # Claims are counted beside the designation and are not mixed with it.
    assert [(c["assertions_analogous"], c["assertions_not_analogous"]) for c in q1] == [(0, 1), (3, 1), (0, 0)]
    assert q1[1]["explanations"] == (
        "gpt-6.1-sol (analogous): 'Go' is the conventional opposite of 'stop'.\n"
        "D. Long (analogous): Both pairs are plain opposites.\n"
        "D. Long (not analogous): On reflection: commands against colours.")
    assert q1[0]["explanations"] == "D. Long (not analogous): Gray is not the opposite of black."
    assert q1[2]["explanations"] is None
    assert {c["analogy_assertion_id"] for c in q1} == {material["a"]["model"]}
    assert {(c["dataset_name"], c["split_label"], c["original_record_id"]) for c in q1} == {("WORDS", "test", "w-1")}

    # A choice offered twice is two rows, each with the same claims.
    q2 = b.rows(conn, "SELECT * FROM vw_analogy_question_choices WHERE analogy_question_id = %s ORDER BY choice_no",
                (q["q2"],))
    assert [(c["choice_no"], c["choice_label"], c["target_expression"], c["is_designated_correct"],
             c["assertions_analogous"]) for c in q2] == [
        (1, None, "black : white", True, 3), (2, None, "black : white", False, 3), (3, None, "hot : cold", True, 0)]
    assert b.count(conn, "vw_analogy_question_choices") == 6


def test_questions_view_is_one_row_per_question(conn, material):
    q = material["q"]
    q1 = b.one(conn, "SELECT * FROM vw_analogy_questions WHERE analogy_question_id = %s", (q["q1"],))
    assert q1["base_expression"] == "stop : go"
    assert q1["choice_count"] == 3
    assert q1["choices"] == "A. black : gray\nB. black : white\nC. hot : cold"
    assert (q1["designated_answer"], q1["designated_target"]) == ("B", "black : white")
    assert q1["source_explanation"] == "Opposites."
    assert q1["choice_source_explanations"] == "A. Not opposites.\nB. Opposites too."
    # Developed explanations about the base and the designated answer, each once.
    assert q1["explanations"] == (
        "gpt-6.1-sol (analogous): 'Go' is the conventional opposite of 'stop'.\n"
        "D. Long (analogous): Both pairs are plain opposites.\n"
        "D. Long (not analogous): On reflection: commands against colours.")
    assert q1["analogy_assertion_id"] == material["a"]["model"]

    # Without labels the positions stand in for them. Two designated answers are both shown.
    q2 = b.one(conn, "SELECT * FROM vw_analogy_questions WHERE analogy_question_id = %s", (q["q2"],))
    assert q2["choice_count"] == 3
    assert q2["choices"] == "1. black : white\n2. black : white\n3. hot : cold"
    assert (q2["designated_answer"], q2["designated_target"]) == ("1, 3", "black : white\nhot : cold")
    assert q2["explanations"].count("\n") == 2  # the pairing's three explanations, not six
    assert (q2["source_explanation"], q2["choice_source_explanations"], q2["analogy_assertion_id"]) == (None, None, None)

    # A question without choices still shows its base.
    q3 = b.one(conn, "SELECT * FROM vw_analogy_questions WHERE analogy_question_id = %s", (q["q3"],))
    assert (q3["base_expression"], q3["choice_count"], q3["choices"], q3["designated_answer"]) == (
        "All that glitters is not gold.", 0, None, None)
    assert b.one(conn, "SELECT sum(choice_count) AS n FROM vw_analogy_questions")["n"] == b.count(conn, "tbl_question_choice")


def test_base_targets_view_counts_claims_and_choices_separately(conn, material):
    p = material["p"]
    row = b.one(conn, "SELECT * FROM vw_base_targets WHERE base_target_id = %s", (p["stop_black_white"],))
    # Four claims and three offers: neither count is multiplied by the other.
    assert (row["assertions_analogous"], row["assertions_not_analogous"]) == (3, 1)
    assert (row["times_offered_as_choice"], row["times_designated_correct"], row["times_designated_incorrect"]) == (3, 2, 1)
    assert row["reverse_base_target_id"] == p["black_white_stop"]

    reverse = b.one(conn, "SELECT * FROM vw_base_targets WHERE base_target_id = %s", (p["black_white_stop"],))
    assert (reverse["base_expression"], reverse["target_expression"]) == ("black : white", "stop : go")
    assert (reverse["assertions_analogous"], reverse["assertions_not_analogous"], reverse["times_offered_as_choice"]) == (0, 0, 0)
    assert reverse["reverse_base_target_id"] == p["stop_black_white"]

    hot_cold = b.one(conn, "SELECT * FROM vw_base_targets WHERE base_target_id = %s", (p["stop_hot_cold"],))
    assert (hot_cold["times_offered_as_choice"], hot_cold["times_designated_correct"],
            hot_cold["times_designated_incorrect"], hot_cold["reverse_base_target_id"]) == (2, 1, 1, None)

    totals = b.one(conn, """
        SELECT sum(assertions_analogous + assertions_not_analogous) AS claims, sum(times_offered_as_choice) AS offers
        FROM vw_base_targets
    """)
    assert (totals["claims"], totals["offers"]) == (b.count(conn, "tbl_analogy_assertion"), b.count(conn, "tbl_question_choice"))


def test_expression_provenance_view_is_one_row_per_expression_and_origin(conn, material):
    e, o = material["e"], material["origin"]
    found = {(r["expression_id"], r["provenance_id"]): r for r in b.rows(conn, "SELECT * FROM vw_expression_provenance")}
    assert len(found) == b.count(conn, "vw_expression_provenance")  # no pair of expression and origin twice

    # Supplied by itself by two records; a target of two questions; asserted about by two origins of ours.
    black_white = {origin for (expression_id, origin) in found if expression_id == e["black_white"]}
    assert black_white == {o["kb1"], o["kb2"], o["q1"], o["q2"], o["model"], o["person"]}
    direct = found[(e["black_white"], o["kb1"])]
    assert (direct["directly_recorded"], direct["occurs_as_base"], direct["occurs_as_target"],
            direct["questions"], direct["assertions"], direct["dataset_name"]) == (True, False, False, 0, 0, "KB")
    offered_twice = found[(e["black_white"], o["q2"])]
    assert (offered_twice["directly_recorded"], offered_twice["occurs_as_target"], offered_twice["questions"]) == (False, True, 1)
    by_person = found[(e["black_white"], o["person"])]
    assert (by_person["occurs_as_target"], by_person["assertions"], by_person["agent"]) == (True, 3, "D. Long")

    base = found[(e["stop_go"], o["q1"])]
    assert (base["directly_recorded"], base["occurs_as_base"], base["occurs_as_target"], base["questions"]) == (
        False, True, False, 1)
    # An expression that is only the base of a question without choices is still found.
    assert (e["narrative"], o["q3"]) in found
    # An origin that supplies an expression by itself and also uses it is one row, not two.
    b.question(conn, o["kb1"], e["stop_go"])
    both = b.rows(conn, "SELECT * FROM vw_expression_provenance WHERE expression_id = %s AND provenance_id = %s",
                  (e["stop_go"], o["kb1"]))
    assert len(both) == 1
    assert (both[0]["directly_recorded"], both[0]["occurs_as_base"], both[0]["questions"]) == (True, True, 1)


def test_base_target_provenance_view_counts_an_origins_claims(conn, material):
    p, o = material["p"], material["origin"]
    found = {(r["base_target_id"], r["provenance_id"]): r for r in b.rows(conn, "SELECT * FROM vw_base_target_provenance")}
    assert len(found) == b.count(conn, "vw_base_target_provenance")

    person = found[(p["stop_black_white"], o["person"])]
    assert (person["assertions_analogous"], person["assertions_not_analogous"], person["times_offered_as_choice"]) == (2, 1, 0)
    model = found[(p["stop_black_white"], o["model"])]
    assert (model["assertions_analogous"], model["assertions_not_analogous"]) == (1, 0)
    twice = found[(p["stop_black_white"], o["q2"])]
    assert (twice["times_offered_as_choice"], twice["times_designated_correct"], twice["times_designated_incorrect"],
            twice["assertions_analogous"], twice["dataset_name"]) == (2, 1, 1, 0, "MORE")
    assert {origin for (pair, origin) in found if pair == p["stop_black_white"]} == {
        o["model"], o["person"], o["q1"], o["q2"]}
    assert not [key for key in found if key[0] == p["black_white_stop"]]  # a pairing nobody uses has no row


# ---- Direction and conflict ---------------------------------------------------


@pytest.fixture
def two_expressions(conn):
    hills, blanket = b.expression(conn, "Snow-covered hills"), b.expression(conn, "A white blanket")
    return {"hills": hills, "blanket": blanket,
            "hills_to_blanket": b.pairing(conn, hills, blanket),
            "blanket_to_hills": b.pairing(conn, blanket, hills)}


def test_a_claim_for_one_direction_is_not_a_denial_of_the_other(conn, two_expressions):
    t = two_expressions
    b.assertion(conn, t["hills_to_blanket"], b.our_origin(conn, "Source 6"), is_bidirectional=False)
    b.assertion(conn, t["blanket_to_hills"], b.our_origin(conn, "Source 7"))
    assert b.count(conn, "vw_analogy_conflicts") == 0

    direction = b.one(conn, "SELECT * FROM vw_analogy_directionality")
    assert (direction["first_expression"], direction["second_expression"]) == ("Snow-covered hills", "A white blanket")
    assert (direction["first_to_second_analogous"], direction["second_to_first_analogous"],
            direction["both_directions_analogous"], direction["stated_for_one_direction"], direction["assertions"]) == (
        1, 1, 0, 1, 2)
    assert (direction["first_to_second_not_analogous"], direction["second_to_first_not_analogous"],
            direction["both_directions_not_analogous"]) == (0, 0, 0)


def test_only_an_actual_denial_makes_a_conflict(conn, two_expressions):
    t = two_expressions
    b.assertion(conn, t["hills_to_blanket"], b.our_origin(conn, "Source 6"), is_bidirectional=False)
    b.assertion(conn, t["blanket_to_hills"], b.our_origin(conn, "Source 7"))
    b.assertion(conn, t["blanket_to_hills"], b.our_origin(conn, "Source 8"), is_analogous=False)
    conflicts = b.rows(conn, "SELECT * FROM vw_analogy_conflicts")
    assert len(conflicts) == 1
    assert (conflicts[0]["base_expression"], conflicts[0]["target_expression"], conflicts[0]["claims_analogous"],
            conflicts[0]["claims_not_analogous"], conflicts[0]["claims_from_reverse_direction"],
            conflicts[0]["base_target_id"]) == ("A white blanket", "Snow-covered hills", 1, 1, 0, t["blanket_to_hills"])


def test_a_claim_for_both_directions_bears_on_the_reverse(conn, two_expressions):
    t = two_expressions
    b.assertion(conn, t["hills_to_blanket"], b.our_origin(conn, "Source 1"), is_bidirectional=True)
    b.assertion(conn, t["blanket_to_hills"], b.our_origin(conn, "Source 2"), is_analogous=False)
    conflicts = b.rows(conn, "SELECT * FROM vw_analogy_conflicts")
    assert [(c["base_expression"], c["claims_analogous"], c["claims_not_analogous"], c["claims_from_reverse_direction"])
            for c in conflicts] == [("A white blanket", 1, 1, 1)]
    direction = b.one(conn, "SELECT * FROM vw_analogy_directionality")
    assert (direction["both_directions_analogous"], direction["second_to_first_not_analogous"],
            direction["first_to_second_analogous"], direction["assertions"]) == (1, 1, 0, 2)


def test_conflicting_claims_in_one_direction_are_one_row_and_designations_are_not_claims(conn, material):
    conflicts = b.rows(conn, "SELECT * FROM vw_analogy_conflicts")
    assert [(c["base_expression"], c["target_expression"], c["claims_analogous"], c["claims_not_analogous"],
             c["claims_from_reverse_direction"]) for c in conflicts] == [("stop : go", "black : white", 3, 1, 0)]
    # How the pairing fared as an answer choice is shown for information.
    assert (conflicts[0]["times_designated_correct"], conflicts[0]["times_designated_incorrect"]) == (2, 1)
    # hot : cold is designated correct in one question and incorrect in another. That is not a conflict
    # of claims, and no claim was made of it.
    assert b.count(conn, "tbl_analogy_assertion") == 5
    assert b.one(conn, "SELECT assertions_analogous + assertions_not_analogous AS n FROM vw_base_targets "
                       "WHERE base_target_id = %s", (material["p"]["stop_hot_cold"],))["n"] == 0
