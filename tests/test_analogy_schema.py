"""The nine tables of the core analogy repository: what they accept and what
they refuse, as docs/analogy_data_dictionary.md says.

Each test writes a few rows straight into the tables. A refusal is expected
by the name of the constraint that makes it.
"""

from __future__ import annotations

import pytest
from psycopg import errors

import analogy_builders as b

pytestmark = pytest.mark.db


def _refused(conn, error, constraint: str | None, action) -> None:
    """`action` must be refused by `constraint`. The connection is usable afterwards."""
    conn.commit()
    with pytest.raises(error) as refusal:
        action()
    assert refusal.value.diag.constraint_name == constraint
    conn.rollback()


def _cannot_be_deleted(conn, table: str, key: str, value: int, held_by: set[str]) -> None:
    """The row is referred to, so deleting it is refused by one of the foreign keys in `held_by`."""
    conn.commit()
    with pytest.raises(errors.ForeignKeyViolation) as refusal, conn.cursor() as cur:
        cur.execute(f"DELETE FROM {table} WHERE {key} = %s", (value,))
    assert refusal.value.diag.constraint_name in held_by
    conn.rollback()


@pytest.fixture
def source(conn):
    """A function giving a new origin of the kind 'source', each with its own imported record."""
    file_id = b.import_file(conn)
    numbers = iter(range(1, 1000))

    def new_source_origin() -> int:
        return b.source_origin(conn, b.import_record(conn, file_id, next(numbers)))

    return new_source_origin


# ---- Expressions and their terms --------------------------------------------


def test_expression_identity_is_exact(conn):
    """Capitals, spaces and punctuation all count. Only an identical text is the same expression."""
    for content in ("beauty : aesthete", "Beauty : Aesthete", "beauty : aesthete ", " beauty : aesthete",
                    "beauty: aesthete", "beauty : aesthete.", "sun", "sun ", "\n", " "):
        b.expression(conn, content)
    assert b.count(conn, "tbl_expression") == 10
    _refused(conn, errors.UniqueViolation, "tbl_expression_content_key",
             lambda: b.expression(conn, "Beauty : Aesthete"))
    _refused(conn, errors.UniqueViolation, "tbl_expression_content_key", lambda: b.expression(conn, "sun "))
    _refused(conn, errors.CheckViolation, "tbl_expression_content_not_empty", lambda: b.expression(conn, ""))
    _refused(conn, errors.NotNullViolation, None, lambda: b.expression(conn, None))


def test_a_very_long_text_is_one_expression(conn):
    """The uniqueness rule is kept on a checksum, so a text of any length is accepted, once."""
    narrative = "It was a long road. " * 2000  # 40,000 characters
    expression_id = b.expression(conn, narrative)
    assert b.one(conn, "SELECT content FROM tbl_expression WHERE expression_id = %s", (expression_id,))["content"] == narrative
    b.expression(conn, narrative + ".")
    _refused(conn, errors.UniqueViolation, "tbl_expression_content_key", lambda: b.expression(conn, narrative))


def test_terms_are_kept_as_supplied_and_in_order(conn):
    terms = ["Beirut", "public ", " c", "", "M.S.Dhoni : The Untold Story", "back\\slash", "\n"]
    expression_id = b.expression(conn, "a rendering of seven terms", terms)
    stored = b.rows(conn, "SELECT term_no, term FROM tbl_expression_term WHERE expression_id = %s ORDER BY term_no",
                    (expression_id,))
    assert [r["term_no"] for r in stored] == [1, 2, 3, 4, 5, 6, 7]
    assert [r["term"] for r in stored] == terms


def test_an_expression_needs_no_terms_and_may_have_any_number(conn):
    b.expression(conn, "All that glitters is not gold.")
    b.expression(conn, "paddy : rice", ["paddy", "rice"])
    b.expression(conn, "soldier : doctor : military doctor", ["soldier", "doctor", "military doctor"])
    assert [r["n"] for r in b.rows(conn, """
        SELECT count(t.term_no) AS n FROM tbl_expression e
        LEFT JOIN tbl_expression_term t USING (expression_id) GROUP BY e.expression_id ORDER BY e.expression_id
    """)] == [0, 2, 3]


def test_term_positions(conn):
    expression_id = b.expression(conn, "a : b", ["a", "b"])
    insert = "INSERT INTO tbl_expression_term (expression_id, term_no, term) VALUES (%s, %s, %s) RETURNING term_no"
    _refused(conn, errors.UniqueViolation, "tbl_expression_term_pkey", lambda: b.one(conn, insert, (expression_id, 2, "c")))
    _refused(conn, errors.CheckViolation, "tbl_expression_term_term_no_check",
             lambda: b.one(conn, insert, (expression_id, 0, "c")))
    _refused(conn, errors.NotNullViolation, None, lambda: b.one(conn, insert, (expression_id, 3, None)))
    _refused(conn, errors.ForeignKeyViolation, "tbl_expression_term_expression_id_fkey",
             lambda: b.one(conn, insert, (expression_id + 1000, 1, "c")))


# ---- Pairings ---------------------------------------------------------------


def test_pairings_are_ordered_and_stored_once(conn):
    a, c = b.expression(conn, "A : B"), b.expression(conn, "C : D")
    forward, backward, with_itself = b.pairing(conn, a, c), b.pairing(conn, c, a), b.pairing(conn, a, a)
    assert len({forward, backward, with_itself}) == 3
    _refused(conn, errors.UniqueViolation, "tbl_base_target_pairing_key", lambda: b.pairing(conn, a, c))
    _refused(conn, errors.ForeignKeyViolation, "tbl_base_target_target_expression_id_fkey",
             lambda: b.pairing(conn, a, c + 1000))
    _refused(conn, errors.NotNullViolation, None, lambda: b.pairing(conn, None, c))


# ---- Origins ----------------------------------------------------------------


def test_an_origin_is_a_source_record_or_names_who_produced_it(conn, source):
    source()
    b.our_origin(conn, "D. Long", "authored")
    b.our_origin(conn, "gpt-6.1-sol", "generated", "one call")
    record_id = b.import_record(conn, b.import_file(conn, stored_path="example/more.jsonl"), 1)

    insert = ("INSERT INTO tbl_provenance (provenance_kind, import_record_id, agent) VALUES (%s, %s, %s) "
              "RETURNING provenance_id")
    _refused(conn, errors.CheckViolation, "tbl_provenance_source_has_record",
             lambda: b.one(conn, insert, ("source", None, None)))
    _refused(conn, errors.CheckViolation, "tbl_provenance_source_has_record",
             lambda: b.one(conn, insert, ("authored", record_id, "D. Long")))
    _refused(conn, errors.CheckViolation, "tbl_provenance_ours_has_agent",
             lambda: b.one(conn, insert, ("generated", None, None)))
    _refused(conn, errors.CheckViolation, "tbl_provenance_kind_check",
             lambda: b.one(conn, insert, ("vetted", None, "D. Long")))
    _refused(conn, errors.ForeignKeyViolation, "tbl_provenance_import_record_id_fkey",
             lambda: b.one(conn, insert, ("source", record_id + 1000, None)))

    b.source_origin(conn, record_id)
    _refused(conn, errors.UniqueViolation, "tbl_provenance_import_record_id_key",
             lambda: b.source_origin(conn, record_id))


def test_an_origin_may_draw_on_several_earlier_origins(conn, source):
    first, second, third = source(), source(), source()
    construction = b.our_origin(conn, "D. Long", derived_from=(first, second))
    judgment = b.our_origin(conn, "gpt-6.1-sol", "generated", derived_from=(construction, third))
    assert [r["derived_from_provenance_id"] for r in b.rows(conn, """
        SELECT derived_from_provenance_id FROM tbl_provenance_derivation WHERE provenance_id = %s ORDER BY 1
    """, (construction,))] == [first, second]
    assert b.count(conn, "tbl_provenance_derivation") == 4

    insert = ("INSERT INTO tbl_provenance_derivation (provenance_id, derived_from_provenance_id) VALUES (%s, %s) "
              "RETURNING provenance_id")
    _refused(conn, errors.UniqueViolation, "tbl_provenance_derivation_pkey",
             lambda: b.one(conn, insert, (construction, first)))
    _refused(conn, errors.CheckViolation, "tbl_provenance_derivation_not_from_itself",
             lambda: b.one(conn, insert, (judgment, judgment)))
    _refused(conn, errors.ForeignKeyViolation, "tbl_provenance_derivation_derived_from_provenance_id_fkey",
             lambda: b.one(conn, insert, (judgment, judgment + 1000)))


def test_an_expression_may_have_several_origins_of_its_own(conn, source):
    """An expression acquired by itself from two records has two rows, and one origin supplies many expressions."""
    black_white, stop_go = b.expression(conn, "black : white", ["black", "white"]), b.expression(conn, "stop : go")
    antonym, opposite_of = source(), source()
    insert = "INSERT INTO tbl_expression_provenance (expression_id, provenance_id) VALUES (%s, %s) RETURNING expression_id"
    for expression_id, origin in ((black_white, antonym), (black_white, opposite_of), (stop_go, antonym)):
        b.one(conn, insert, (expression_id, origin))
    assert b.one(conn, "SELECT count(*) AS n FROM tbl_expression_provenance WHERE expression_id = %s",
                 (black_white,))["n"] == 2
    assert b.one(conn, "SELECT count(*) AS n FROM tbl_expression_provenance WHERE provenance_id = %s",
                 (antonym,))["n"] == 2
    _refused(conn, errors.UniqueViolation, "tbl_expression_provenance_pkey",
             lambda: b.one(conn, insert, (black_white, antonym)))


# ---- Assertions -------------------------------------------------------------


def test_any_number_of_claims_about_one_pairing(conn, source):
    """Different origins, the same origin twice, and claims that disagree: each is a row of its own."""
    pair = b.pairing(conn, b.expression(conn, "stop : go"), b.expression(conn, "black : white"))
    model, person = b.our_origin(conn, "gpt-6.1-sol", "generated"), b.our_origin(conn, "D. Long")
    claims = [
        b.assertion(conn, pair, source(), source_explanation="Both are opposites."),
        b.assertion(conn, pair, model, explanation="'Go' is the conventional opposite of 'stop'."),
        b.assertion(conn, pair, person, explanation="Both pairs are plain opposites."),
        b.assertion(conn, pair, person, is_analogous=False, explanation="On reflection: commands against colours."),
    ]
    assert len(set(claims)) == 4
    stored = b.rows(conn, "SELECT is_analogous, source_explanation, explanation FROM tbl_analogy_assertion "
                          "ORDER BY analogy_assertion_id")
    assert [r["is_analogous"] for r in stored] == [True, True, True, False]
    assert [r["source_explanation"] for r in stored] == ["Both are opposites.", None, None, None]
    assert stored[3]["explanation"] == "On reflection: commands against colours."


def test_an_assertion_states_its_claim_and_carries_the_base_of_its_pairing(conn, source):
    a, c, other = b.expression(conn, "A : B"), b.expression(conn, "C : D"), b.expression(conn, "E : F")
    pair, origin = b.pairing(conn, a, c), source()
    for direction in (None, True, False):
        b.assertion(conn, pair, origin, is_bidirectional=direction)
    assert {r["base_expression_id"] for r in b.rows(conn, "SELECT base_expression_id FROM tbl_analogy_assertion")} == {a}

    _refused(conn, errors.NotNullViolation, None, lambda: b.assertion(conn, pair, origin, is_analogous=None))
    # The base written on an assertion must be the base of its pairing: not the target, not anything else.
    _refused(conn, errors.ForeignKeyViolation, "tbl_analogy_assertion_pairing_base_fkey",
             lambda: b.assertion(conn, pair, origin, base_expression_id=c))
    _refused(conn, errors.ForeignKeyViolation, "tbl_analogy_assertion_pairing_base_fkey",
             lambda: b.assertion(conn, pair, origin, base_expression_id=other))
    _refused(conn, errors.ForeignKeyViolation, "tbl_analogy_assertion_provenance_id_fkey",
             lambda: b.assertion(conn, pair, origin + 1000))


# ---- Questions and their choices --------------------------------------------


def test_a_question_must_have_a_base_and_needs_nothing_else(conn, source):
    base = b.expression(conn, "beauty : aesthete")
    question_id = b.question(conn, source(), base)  # no assertion, no choices, no explanation
    assert b.one(conn, "SELECT base_expression_id, analogy_assertion_id, source_explanation FROM tbl_analogy_question "
                       "WHERE analogy_question_id = %s", (question_id,)) == {
        "base_expression_id": base, "analogy_assertion_id": None, "source_explanation": None}
    origin = source()
    _refused(conn, errors.NotNullViolation, None, lambda: b.question(conn, origin, None))
    _refused(conn, errors.NotNullViolation, None, lambda: b.question(conn, None, base))
    _refused(conn, errors.ForeignKeyViolation, "tbl_analogy_question_base_expression_id_fkey",
             lambda: b.question(conn, origin, base + 1000))


def test_every_choice_uses_its_questions_base(conn, source):
    base, other_base = b.expression(conn, "beauty : aesthete"), b.expression(conn, "word : language")
    target = b.expression(conn, "pleasure : hedonist")
    own_pair, foreign_pair = b.pairing(conn, base, target), b.pairing(conn, other_base, target)
    question_id = b.question(conn, source(), base)
    b.choice(conn, question_id, 1, own_pair)

    # A pairing with another base, offered under the question's base.
    _refused(conn, errors.ForeignKeyViolation, "tbl_question_choice_pairing_base_fkey",
             lambda: b.choice(conn, question_id, 2, foreign_pair))
    # The same pairing, with its own base written on the choice: now the choice disagrees with its question.
    _refused(conn, errors.ForeignKeyViolation, "tbl_question_choice_question_base_fkey",
             lambda: b.choice(conn, question_id, 2, foreign_pair, base_expression_id=other_base))
    # The reverse pairing has the target as its base.
    reverse_pair = b.pairing(conn, target, base)
    _refused(conn, errors.ForeignKeyViolation, "tbl_question_choice_pairing_base_fkey",
             lambda: b.choice(conn, question_id, 2, reverse_pair))
    # A question's base cannot be changed from under its choices.
    _refused(conn, errors.ForeignKeyViolation, "tbl_question_choice_question_base_fkey",
             lambda: b.one(conn, "UPDATE tbl_analogy_question SET base_expression_id = %s "
                                 "WHERE analogy_question_id = %s RETURNING analogy_question_id",
                           (other_base, question_id)))
    assert b.count(conn, "tbl_question_choice") == 1


def test_choices_keep_their_order_labels_and_designations(conn, source):
    base = b.expression(conn, "paddy : rice")
    targets = [b.expression(conn, t) for t in ("walnut : walnut crisp", "cotton : cotton seed",
                                                 "watermelon : melon seeds", "\n")]
    question_id = b.question(conn, source(), base, source_explanation='"rice" is a part of the "paddy".')
    for number, (label, target, designated) in enumerate(zip("ABCD", targets, (False, True, False, False)), start=1):
        b.choice(conn, question_id, number, b.pairing(conn, base, target), designated=designated, label=label,
                 source_explanation=f"explanation of {label}")
    stored = b.rows(conn, """
        SELECT c.choice_no, c.choice_label, e.content, c.is_designated_correct, c.source_explanation
        FROM tbl_question_choice c JOIN tbl_base_target bt USING (base_target_id)
        JOIN tbl_expression e ON e.expression_id = bt.target_expression_id
        WHERE c.analogy_question_id = %s ORDER BY c.choice_no
    """, (question_id,))
    assert [(r["choice_no"], r["choice_label"], r["content"], r["is_designated_correct"]) for r in stored] == [
        (1, "A", "walnut : walnut crisp", False), (2, "B", "cotton : cotton seed", True),
        (3, "C", "watermelon : melon seeds", False), (4, "D", "\n", False)]
    assert stored[2]["source_explanation"] == "explanation of C"

    pair = b.one(conn, "SELECT base_target_id FROM tbl_question_choice WHERE analogy_question_id = %s AND choice_no = 1",
                 (question_id,))["base_target_id"]
    _refused(conn, errors.UniqueViolation, "tbl_question_choice_question_choice_no_key",
             lambda: b.choice(conn, question_id, 4, pair))
    _refused(conn, errors.CheckViolation, "tbl_question_choice_choice_no_check",
             lambda: b.choice(conn, question_id, 0, pair))


def test_the_number_of_designated_answers_is_not_constrained(conn, source):
    """None designated, nothing designated at all, several designated, and one choice offered twice."""
    base = b.expression(conn, "king : queen")
    pairs = [b.pairing(conn, base, b.expression(conn, t)) for t in ("man : woman", "boy : girl", "uncle : aunt")]

    none_correct = b.question(conn, source(), base)
    undesignated = b.question(conn, source(), base)
    several_correct = b.question(conn, source(), base)
    repeated = b.question(conn, source(), base)
    for number, pair in enumerate(pairs, start=1):
        b.choice(conn, none_correct, number, pair, designated=False)
        b.choice(conn, undesignated, number, pair, designated=None)
        b.choice(conn, several_correct, number, pair, designated=True)
    for number in (1, 2, 3, 4):  # the same pairing at four positions, designated twice
        b.choice(conn, repeated, number, pairs[0], designated=number in (2, 4))

    designated = {r["analogy_question_id"]: (r["choices"], r["correct"], r["incorrect"]) for r in b.rows(conn, """
        SELECT analogy_question_id, count(*) AS choices,
               count(*) FILTER (WHERE is_designated_correct) AS correct,
               count(*) FILTER (WHERE NOT is_designated_correct) AS incorrect
        FROM tbl_question_choice GROUP BY analogy_question_id
    """)}
    assert designated == {none_correct: (3, 0, 3), undesignated: (3, 0, 0), several_correct: (3, 3, 0),
                          repeated: (4, 2, 2)}
    # The same question from two origins is two questions sharing the base and the pairings.
    assert b.count(conn, "tbl_base_target") == 3


def test_designations_and_assertions_do_not_make_one_another(conn, source):
    """A question with designated answers creates no assertion, and an assertion needs no question."""
    base, target, distractor = (b.expression(conn, t) for t in ("sun : planet", "nucleus : electron", "atom : charge"))
    question_id = b.question(conn, source(), base)
    b.choice(conn, question_id, 1, b.pairing(conn, base, target), designated=True)
    b.choice(conn, question_id, 2, b.pairing(conn, base, distractor), designated=False)
    assert b.count(conn, "tbl_analogy_assertion") == 0

    unasked = b.pairing(conn, b.expression(conn, "stop : go"), b.expression(conn, "black : white"))
    b.assertion(conn, unasked, b.our_origin(conn, "D. Long"))
    assert b.count(conn, "tbl_analogy_assertion") == 1
    assert b.count(conn, "tbl_analogy_question") == 1
    assert b.one(conn, "SELECT count(*) AS n FROM tbl_question_choice WHERE base_target_id = %s", (unasked,))["n"] == 0


def test_a_question_built_on_an_assertion_shares_its_base(conn, source):
    """The optional reference to an assertion: it must be about a pairing with the question's base.
    Nothing more is required of it."""
    stop_go, black_white, hot_cold = (b.expression(conn, t) for t in ("stop : go", "black : white", "hot : cold"))
    person = b.our_origin(conn, "D. Long")
    about_stop_go = b.assertion(conn, b.pairing(conn, stop_go, black_white), person)
    about_hot_cold = b.assertion(conn, b.pairing(conn, hot_cold, black_white), person)
    reverse = b.assertion(conn, b.pairing(conn, black_white, stop_go), person)
    denial = b.assertion(conn, b.pairing(conn, stop_go, hot_cold), person, is_analogous=False)

    # Accepted: an assertion about the question's base; several questions on one assertion; a negative
    # assertion; an assertion whose target is not among the question's choices.
    first = b.question(conn, source(), stop_go, analogy_assertion_id=about_stop_go)
    b.question(conn, source(), stop_go, analogy_assertion_id=about_stop_go)
    b.question(conn, source(), stop_go, analogy_assertion_id=denial)
    assert b.count(conn, "tbl_analogy_question") == 3
    assert b.count(conn, "tbl_question_choice") == 0

    # Refused: an assertion about another base, including the same two expressions the other way round.
    origin = source()
    for foreign in (about_hot_cold, reverse):
        _refused(conn, errors.ForeignKeyViolation, "tbl_analogy_question_assertion_base_fkey",
                 lambda: b.question(conn, origin, stop_go, analogy_assertion_id=foreign))
    _refused(conn, errors.ForeignKeyViolation, "tbl_analogy_question_assertion_base_fkey",
             lambda: b.question(conn, origin, stop_go, analogy_assertion_id=about_stop_go + 1000))
    # An existing question cannot be pointed at such an assertion either.
    _refused(conn, errors.ForeignKeyViolation, "tbl_analogy_question_assertion_base_fkey",
             lambda: b.one(conn, "UPDATE tbl_analogy_question SET analogy_assertion_id = %s "
                                 "WHERE analogy_question_id = %s RETURNING analogy_question_id",
                           (about_hot_cold, first)))
    # The reference can be removed and put back.
    for value in (None, about_stop_go):
        b.one(conn, "UPDATE tbl_analogy_question SET analogy_assertion_id = %s WHERE analogy_question_id = %s "
                    "RETURNING analogy_question_id", (value, first))


# ---- Nothing that is referred to can be deleted -----------------------------


def test_rows_that_are_referred_to_cannot_be_deleted(conn, source):
    base, target = b.expression(conn, "a : b", ["a", "b"]), b.expression(conn, "c : d")
    pair, origin = b.pairing(conn, base, target), source()
    claim = b.assertion(conn, pair, origin)
    question_id = b.question(conn, origin, base, analogy_assertion_id=claim)
    b.choice(conn, question_id, 1, pair, designated=True)
    record_id = b.one(conn, "SELECT import_record_id FROM tbl_provenance WHERE provenance_id = %s",
                      (origin,))["import_record_id"]

    _cannot_be_deleted(conn, "tbl_import_record", "import_record_id", record_id,
                       {"tbl_provenance_import_record_id_fkey"})
    _cannot_be_deleted(conn, "tbl_expression", "expression_id", base,
                       {"tbl_expression_term_expression_id_fkey", "tbl_base_target_base_expression_id_fkey",
                        "tbl_analogy_question_base_expression_id_fkey"})
    _cannot_be_deleted(conn, "tbl_expression", "expression_id", target,
                       {"tbl_base_target_target_expression_id_fkey"})
    _cannot_be_deleted(conn, "tbl_base_target", "base_target_id", pair,
                       {"tbl_analogy_assertion_pairing_base_fkey", "tbl_question_choice_pairing_base_fkey"})
    _cannot_be_deleted(conn, "tbl_analogy_assertion", "analogy_assertion_id", claim,
                       {"tbl_analogy_question_assertion_base_fkey"})
    _cannot_be_deleted(conn, "tbl_analogy_question", "analogy_question_id", question_id,
                       {"tbl_question_choice_question_base_fkey"})
    _cannot_be_deleted(conn, "tbl_provenance", "provenance_id", origin,
                       {"tbl_analogy_assertion_provenance_id_fkey", "tbl_analogy_question_provenance_id_fkey"})
    for table in ("tbl_expression", "tbl_base_target", "tbl_analogy_assertion", "tbl_analogy_question",
                  "tbl_question_choice", "tbl_provenance"):
        assert b.count(conn, table) >= 1
