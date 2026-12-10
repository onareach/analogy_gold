"""The rendering rule, the readers of the six record layouts, and the readers
of what a source supplies about a question.

No database is used. Each test gives a reader the content of imported records
and looks at the drafts it returns.
"""

from __future__ import annotations

import itertools

import pytest

from analogy_gold.normalizing import Expression, LayoutError, expression_from_terms, expression_from_text, render_terms
from analogy_gold.normalizing.layouts import (
    MAPPING_READERS,
    QUESTION_READERS,
    RELATION_READERS,
    RelationDraft,
    analobench_question,
    arn_question,
    classification_label,
    ekar_question,
    ekar_relations,
    relbert_question,
    scan_mappings,
    scan_term_pair_mappings,
)

# ---- The rendering rule ----------------------------------------------------


def test_terms_are_joined_by_a_colon_between_spaces():
    assert render_terms(["beauty", "aesthete"]) == "beauty : aesthete"
    assert render_terms(["humans", "run", "a dog"]) == "humans : run : a dog"


def test_an_expression_from_terms_keeps_the_terms_unmarked():
    e = expression_from_terms(["M.S.Dhoni : The Untold Story", "Neeraj Pandey"])
    assert e.content == "M.S.Dhoni \\: The Untold Story : Neeraj Pandey"
    assert e.terms == ("M.S.Dhoni : The Untold Story", "Neeraj Pandey")


@pytest.mark.parametrize("term, written", [
    ("Star Wars: Episode IV", "Star Wars: Episode IV"),  # an ordinary colon is left alone
    ("a:b", "a:b"),
    ("10:30", "10:30"),
    ("a : b", "a \\: b"),          # a space on each side
    (":", "\\:"),                  # the edges of the term on each side
    ("x :", "x \\:"),              # a space before, the end after
    (": y", "\\: y"),              # the beginning before, a space after
    ("a :b", "a :b"),              # a letter after: not marked
    ("a: b", "a: b"),              # a letter before: not marked
    ("a\\b", "a\\\\b"),            # a backslash is doubled
    ("a \\: b", "a \\\\: b"),      # a term that already looks marked: its backslash is doubled, and the
                                   # colon, which has no space before it, is left alone
    ("a\t:\nb", "a\t\\:\nb"),      # any white space counts as a space
])
def test_what_is_marked_inside_a_term(term, written):
    assert render_terms([term, "z"]) == written + " : z"


def test_different_sequences_of_terms_never_give_the_same_text():
    """Every way of cutting these awkward pieces into two to four terms gives its own text."""
    pieces = ["A", "B", ":", " : ", "A : B", "B : C", "A :", ": B", "\\", "\\:", " ", "", "A \\: B", "C"]
    texts: dict[str, tuple[str, ...]] = {}
    for length in (2, 3):
        for terms in itertools.product(pieces, repeat=length):
            text = render_terms(terms)
            assert texts.setdefault(text, terms) == terms, (texts[text], terms)
    assert len(texts) == len(pieces) ** 2 + len(pieces) ** 3


def test_a_single_term_and_a_whole_text_are_kept_exactly_and_have_no_terms():
    assert expression_from_terms(["sun "]) == Expression("sun ", None)
    assert expression_from_text("He said: go : now \\ ") == Expression("He said: go : now \\ ", None)
    with pytest.raises(ValueError):
        expression_from_terms([])


# ---- Word-pair questions ---------------------------------------------------


def test_relbert_question():
    draft = relbert_question({
        "stem": ["Beauty", "aesthete "], "answer": 1, "prefix": "sat/x",
        "choice": [["pleasure", "hedonist"], ["emotion", " demagogue"], ["pleasure", "hedonist"]],
    })
    assert draft.base == Expression("Beauty : aesthete ", ("Beauty", "aesthete "))  # capitals and spaces kept
    assert draft.source_explanation is None
    assert [c.target.content for c in draft.choices] == [
        "pleasure : hedonist", "emotion :  demagogue", "pleasure : hedonist"]  # a repeated choice stays repeated
    assert [c.target.terms for c in draft.choices][1] == ("emotion", " demagogue")
    assert [c.is_designated_correct for c in draft.choices] == [False, True, False]
    assert {c.label for c in draft.choices} == {None} and {c.source_explanation for c in draft.choices} == {None}


@pytest.mark.parametrize("change, message", [
    ({"answer": 3}, "not the position of a choice"),
    ({"answer": -1}, "not the position of a choice"),
    ({"answer": "0"}, "not the position of a choice"),
    ({"answer": True}, "not the position of a choice"),
    ({"stem": "a b"}, "the stem is not a list of texts"),
    ({"stem": ["a", 1]}, "the stem is not a list of texts"),
    ({"choice": []}, "not a list of choices"),
    ({"choice": [["a", "b"], "c d", ["e", "f"]]}, "choice 2 is not a list of texts"),
])
def test_relbert_question_refuses_a_record_of_another_shape(change, message):
    content = {"stem": ["a", "b"], "answer": 0, "choice": [["c", "d"], ["e", "f"], ["g", "h"]], "prefix": ""}
    with pytest.raises(LayoutError, match=message):
        relbert_question({**content, **change})
    with pytest.raises(LayoutError, match="has no field 'answer'"):
        relbert_question({k: v for k, v in content.items() if k != "answer"})


# ---- E-KAR -----------------------------------------------------------------

EKAR = {
    "id": "bb6b40-en", "question": "paddy:rice", "answerKey": "B", "relation": [],
    "choices": {"label": ["A", "B", "C", "D"],
                "text": ["walnut:walnut crisp", "cotton:cotton seed", "watermelon:melon seeds", "peanut:peanut butter"]},
    "explanation": ["about the question", "about A", "about B", "about C", "about D"],
}


def test_ekar_question():
    draft = ekar_question(EKAR)
    assert draft.base == Expression("paddy : rice", ("paddy", "rice"))
    assert draft.source_explanation == "about the question"
    assert [(c.label, c.target.content, c.is_designated_correct, c.source_explanation) for c in draft.choices] == [
        ("A", "walnut : walnut crisp", False, "about A"),
        ("B", "cotton : cotton seed", True, "about B"),
        ("C", "watermelon : melon seeds", False, "about C"),
        ("D", "peanut : peanut butter", False, "about D"),
    ]


def test_ekar_irregular_texts_are_kept_as_they_stand():
    """Three terms, a choice of another length than its question, a space after a colon,
    line breaks at the end, and a choice that is only a line break: none is repaired."""
    draft = ekar_question({
        **EKAR, "question": "bee:honey:hive",
        "choices": {"label": ["A", "B", "C", "D"],
                    "text": ["cow:milk", "disease: medicine", "\n", "dance:rap:ballet\n\n"]},
    })
    assert draft.base.terms == ("bee", "honey", "hive")
    a, b, c, d = (choice.target for choice in draft.choices)
    assert a == Expression("cow : milk", ("cow", "milk"))  # two terms under a three-term question
    assert b == Expression("disease :  medicine", ("disease", " medicine"))  # the space belongs to the term
    assert c == Expression("\n", None)  # no colon: kept whole, without terms
    assert d == Expression("dance : rap : ballet\n\n", ("dance", "rap", "ballet\n\n"))


@pytest.mark.parametrize("change, message", [
    ({"answerKey": "E"}, "the answer key 'E' names 0 of the choices"),
    ({"explanation": ["only", "four", "of", "them"]}, "4 explanations for a question and 4 choices"),
    ({"choices": {"label": ["A", "B"], "text": ["a:b"]}}, "1 choice texts and 2 labels"),
    ({"choices": {"label": ["A", "A", "C", "D"], "text": ["a:b", "c:d", "e:f", "g:h"]}, "answerKey": "A"},
     "names 2 of the choices"),
    ({"question": ""}, "an expression is empty"),
    ({"choices": ["a:b"]}, "field 'choices' is not an object"),
])
def test_ekar_question_refuses_a_record_of_another_shape(change, message):
    with pytest.raises(LayoutError, match=message):
        ekar_question({**EKAR, **change})


def test_ekar_relations_keep_their_place_their_position_and_their_terms_as_given():
    """One entry for the question and one for each choice. An annotation is terms and then a code."""
    drafts = ekar_relations({**EKAR, "relation": [
        [["rice", "paddy", "R2.3"]],                              # the question: terms in another order than the expression
        [],                                                       # choice A: nothing
        [["cotton", "cotton seed", "R2.3"], ["cotton", "R3.1"]],  # choice B: two annotations, the second of one term
        [[], ["a", "b", "c", "R3.10"]],                           # choice C: an empty annotation, then one of three terms
        [[]],                                                     # choice D: an empty annotation only
    ]})
    assert drafts == [
        RelationDraft(place=0, relation_no=1, terms=("rice", "paddy"), label="R2.3"),
        RelationDraft(place=2, relation_no=1, terms=("cotton", "cotton seed"), label="R2.3"),
        RelationDraft(place=2, relation_no=2, terms=("cotton",), label="R3.1"),
        RelationDraft(place=3, relation_no=2, terms=("a", "b", "c"), label="R3.10"),  # it keeps its position
    ]
    assert ekar_relations({**EKAR, "relation": [[], [], [], [], []]}) == []


def test_ekar_relations_do_not_hold_the_terms_to_the_expression():
    """A term the expression lacks, a term given twice, a space kept: all as supplied."""
    drafts = ekar_relations({**EKAR, "relation": [
        [["paddy", "paddy", "R2.8"]], [["swan", " walnut", "R2.8"]], [], [], []]})
    assert [d.terms for d in drafts] == [("paddy", "paddy"), ("swan", " walnut")]


@pytest.mark.parametrize("change, message", [
    ({"relation": [[["paddy", "rice", "R3.7"]]]}, "1 relation entries for a question and 4 choices"),
    ({"relation": []}, "0 relation entries for a question and 4 choices"),
    ({"relation": "R3.7"}, "field 'relation' is not a list"),
    ({"relation": [[], "R3.7", [], [], []]}, "the relation entry of choice 1 is not a list of annotations"),
    ({"relation": [[["paddy", 7]], [], [], [], []]}, "relation annotation 1 of the question is not a list of texts"),
    ({"relation": [[], [], [[], "R3.7"], [], []]}, "relation annotation 2 of choice 2 is not a list of texts"),
    ({"relation": [[["R3.7"]], [], [], [], []]}, "relation annotation 1 of the question is not terms followed by a code"),
    ({"relation": [[["paddy", "rice", ""]], [], [], [], []]}, "is not terms followed by a code"),
])
def test_ekar_relations_refuse_a_record_of_another_shape(change, message):
    with pytest.raises(LayoutError, match=message):
        ekar_relations({**EKAR, **change})


def test_ekar_relations_refuse_a_record_without_the_field():
    with pytest.raises(LayoutError, match="has no field 'relation'"):
        ekar_relations({k: v for k, v in EKAR.items() if k != "relation"})


# ---- Classifying fields ------------------------------------------------------


def test_a_classification_label_is_the_field_exactly_as_written():
    assert classification_label({"prefix": " grade4/Unit 2 "}, "prefix") == " grade4/Unit 2 "
    assert classification_label({"prefix": "FAR"}, "prefix") == "FAR"


@pytest.mark.parametrize("content", [{}, {"prefix": ""}, {"prefix": None}, {"other": "x"}])
def test_a_record_without_a_value_supplies_no_label(content):
    assert classification_label(content, "prefix") is None


@pytest.mark.parametrize("value", [3, 0, True, ["science"], {"a": "b"}])
def test_a_classifying_value_that_is_not_text_is_refused(value):
    with pytest.raises(LayoutError, match="field 'prefix' is not text"):
        classification_label({"prefix": value}, "prefix")


# ---- AnaloBench ------------------------------------------------------------


def test_analobench_question():
    draft = analobench_question({
        "Index": 12, "Label": "C", "Sentence": 'He said "go", and left.',
        "Options": "A. One thing. Then another.\nB.  two \nC. three: 3 : III\nD. four",
    })
    assert draft.base == Expression('He said "go", and left.', None)
    assert [(c.label, c.target.content, c.is_designated_correct) for c in draft.choices] == [
        ("A", "One thing. Then another.", False),  # only the first full stop and space divide label from sentence
        ("B", " two ", False),                      # spaces kept
        ("C", "three: 3 : III", True),              # a sentence is never marked
        ("D", "four", False),
    ]
    assert {c.target.terms for c in draft.choices} == {None} and draft.source_explanation is None


@pytest.mark.parametrize("change, message", [
    ({"Options": "A. one\nB two"}, "line 2 of Options is not a letter, a full stop, a space and a sentence"),
    ({"Options": "A. one\nMr. Smith left\nC. three"}, "line 2 of Options"),
    ({"Options": "A. one\nB. two\nwhich continues\nC. three"}, "line 3 of Options"),
    ({"Label": "E"}, "the label 'E' names 0 of the choices"),
    ({"Options": "A. one\nB. "}, "option B is empty"),
    ({"Sentence": ""}, "the sentence is empty"),
])
def test_analobench_question_refuses_a_record_of_another_shape(change, message):
    content = {"Index": 0, "Label": "A", "Sentence": "s", "Options": "A. one\nB. two"}
    with pytest.raises(LayoutError, match=message):
        analobench_question({**content, **change})


# ---- ARN -------------------------------------------------------------------

ARN = {
    "id": "n1", "proverb": "April showers bring forth May flowers", "analogy_level": "far",
    "distractor_similarity": "near", "correct_answer": "2",
    "query_narrative": " A farmer waited.\n", "first_choice": "A sailor waited. ", "second_choice": "A student studied.",
}


def test_arn_question_keeps_the_proverb_as_the_source_explanation():
    draft = arn_question(ARN)
    assert draft.base == Expression(" A farmer waited.\n", None)  # outer spaces and the line break kept
    assert draft.source_explanation == "April showers bring forth May flowers"
    assert [(c.label, c.target.content, c.is_designated_correct) for c in draft.choices] == [
        (None, "A sailor waited. ", False), (None, "A student studied.", True)]
    assert [c.is_designated_correct for c in arn_question({**ARN, "correct_answer": "1"}).choices] == [True, False]


@pytest.mark.parametrize("change, message", [
    ({"correct_answer": "3"}, "the correct answer '3' names 0 of the choices"),
    ({"correct_answer": 2}, "field 'correct_answer' is not text"),
    ({"second_choice": ""}, "choice 2 is empty"),
])
def test_arn_question_refuses_a_record_of_another_shape(change, message):
    with pytest.raises(LayoutError, match=message):
        arn_question({**ARN, **change})


# ---- SCAN: the authors' file -----------------------------------------------


def _row(source, target, src_word, targ_word, alternatives="", analogy_type="science"):
    return {"source": source, "target": target, "src_word": src_word, "targ_word": targ_word,
            "alternatives": alternatives, "analogy_type": analogy_type}


def test_scan_rows_that_name_the_same_two_systems_are_one_mapping():
    mappings = scan_term_pair_mappings([
        (101, _row("solar system", "atom", "sun", "nucleus")),
        (102, _row("solar system", "atom", "planet", "electron", "orb, world")),
        (103, _row("war", "argument", "soldier", "debater", analogy_type="metaphor")),
        (104, _row("solar system", "atom", "attracts", "attracts")),          # the mapping resumes after another
        (105, _row("war ", "argument", "victory ", "winning", "", "metaphor")),  # "war " is not "war"
        (106, _row("solar system", "atom", "sun", "charge")),                   # a word may stand twice
    ])
    assert [(m.base_system.content, m.target_system.content, m.import_record_id, m.source_analogy_type)
            for m in mappings] == [
        ("solar system", "atom", 101, "science"), ("war", "argument", 103, "metaphor"),
        ("war ", "argument", 105, "metaphor")]  # in the order of their first rows
    solar = mappings[0]
    assert [(c.base.content, c.target.content, c.import_record_id, c.source_alternatives)
            for c in solar.correspondences] == [
        ("sun", "nucleus", 101, None), ("planet", "electron", 102, "orb, world"),
        ("attracts", "attracts", 104, None), ("sun", "charge", 106, None)]  # in file order; each names its row
    assert mappings[2].correspondences[0].base == Expression("victory ", None)  # kept exactly, as one text
    assert solar.base_system.terms is None


def test_scan_alternatives_and_types_are_kept_as_supplied():
    (mapping,) = scan_term_pair_mappings([
        (1, _row("theatre", "life", "role", "fate", " script , part", "Metaphor ")),
        (2, _row("theatre", "life", "stage", "world", "", "Metaphor ")),
    ])
    assert mapping.source_analogy_type == "Metaphor "  # not corrected, not trimmed
    assert [c.source_alternatives for c in mapping.correspondences] == [" script , part", None]  # one text; none is none


def test_scan_rows_of_one_mapping_with_different_types_are_refused():
    with pytest.raises(LayoutError, match="'a' -> 'b' give 2 different types"):
        scan_term_pair_mappings([(1, _row("a", "b", "x", "y", "", "science")), (2, _row("a", "b", "p", "q", "", "metaphor"))])
    with pytest.raises(LayoutError, match="a source word is empty"):
        scan_term_pair_mappings([(1, _row("a", "b", "", "y"))])


# ---- SCAN: the repackaged file ---------------------------------------------


def test_scan_repackaged_record_is_one_mapping_with_parallel_terms():
    (mapping,) = scan_mappings([(9727, {
        "id": 3, "type": "science", "reference": ["solar system", "atom"],
        "source": ["solar system", "sun", "planet ", "sun"], "target": ["atom", "nucleus", "electron", "charge"],
        "target_random": ["charge", "atom", "electron", "nucleus"],
    })])
    assert (mapping.base_system.content, mapping.target_system.content, mapping.import_record_id,
            mapping.source_analogy_type) == ("solar system", "atom", 9727, "science")
    assert [(c.base.content, c.target.content, c.import_record_id, c.source_alternatives)
            for c in mapping.correspondences] == [
        ("solar system", "atom", 9727, None), ("sun", "nucleus", 9727, None),
        ("planet ", "electron", 9727, None), ("sun", "charge", 9727, None)]  # every one names the record


@pytest.mark.parametrize("change, message", [
    ({"target": ["atom"]}, "2 source terms and 1 target terms"),
    ({"reference": ["solar system"]}, "the reference names 1 systems"),
    ({"source": "solar system"}, "the source terms is not a list of texts"),
    ({"type": 1}, "field 'type' is not text"),
])
def test_scan_repackaged_record_of_another_shape_is_refused(change, message):
    content = {"id": 0, "type": "science", "reference": ["solar system", "atom"],
               "source": ["solar system", "sun"], "target": ["atom", "nucleus"], "target_random": []}
    with pytest.raises(LayoutError, match=message):
        scan_mappings([(1, {**content, **change})])


def test_the_layouts_with_a_procedure():
    assert set(QUESTION_READERS) == {"relbert_question", "ekar_question", "analobench_question", "arn_question"}
    assert set(MAPPING_READERS) == {"scan_term_pair", "scan_mapping"}
    assert {layout: vocabulary for layout, (vocabulary, _) in RELATION_READERS.items()} == {"ekar_question": "E-KAR"}
    assert set(RELATION_READERS) <= set(QUESTION_READERS)
