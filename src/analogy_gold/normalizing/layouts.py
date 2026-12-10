"""What each imported record layout says, read into a common form.

One function for each layout. Each takes the content of imported records, as
stored in tbl_import_record, and returns drafts: a question with its base and
choices, or a mapping between two systems with its correspondences. Nothing
here touches the database.

Two further readers take what a source supplies about a question beyond the
question itself: the label a record gives under a classifying field
(classification_label), and the relation annotations of a record
(RELATION_READERS).

Every text is taken exactly as supplied. Nothing is trimmed, lower-cased,
corrected or left out. A record that does not have the shape its layout
promises is refused with a LayoutError; it is not guessed at.

What stays in the imported record only: the shuffled term list of the
repackaged SCAN file (target_random), which vw_system_analogies shows from
the record, and AnaloBench's Index, which repeats the record's position.
See docs/source_field_audit.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from analogy_gold.normalizing.rendering import Expression, expression_from_terms, expression_from_text


class LayoutError(Exception):
    """A record does not have the shape its layout promises."""


@dataclass(frozen=True)
class ChoiceDraft:
    target: Expression
    label: str | None
    is_designated_correct: bool | None
    source_explanation: str | None


@dataclass(frozen=True)
class QuestionDraft:
    base: Expression
    source_explanation: str | None
    choices: tuple[ChoiceDraft, ...]


@dataclass(frozen=True)
class CorrespondenceDraft:
    base: Expression
    target: Expression
    import_record_id: int  # the record that supplies this correspondence
    source_alternatives: str | None


@dataclass(frozen=True)
class MappingDraft:
    base_system: Expression
    target_system: Expression
    import_record_id: int  # the record that states the mapping
    source_analogy_type: str | None
    correspondences: tuple[CorrespondenceDraft, ...]


@dataclass(frozen=True)
class RelationDraft:
    """One relation annotation of a question record: terms, said to stand in a labelled relation."""

    place: int  # 0: the annotation is of the question's base; n: of the target of choice n
    relation_no: int  # position among the annotations the record gives that place, from 1
    terms: tuple[str, ...]  # the terms, in the order the annotation gives them
    label: str  # the label, as the record writes it


# --------------------------------------------------------------------------
# Reading fields
# --------------------------------------------------------------------------


def _field(content: dict[str, Any], name: str) -> Any:
    if name not in content:
        raise LayoutError(f"has no field {name!r}")
    return content[name]


def _text(content: dict[str, Any], name: str) -> str:
    value = _field(content, name)
    if not isinstance(value, str):
        raise LayoutError(f"field {name!r} is not text")
    return value


def _texts(value: Any, what: str) -> list[str]:
    if not isinstance(value, list) or not value or not all(isinstance(v, str) for v in value):
        raise LayoutError(f"{what} is not a list of texts")
    return value


def _whole(text: str, what: str) -> Expression:
    if text == "":
        raise LayoutError(f"{what} is empty")
    return expression_from_text(text)


def _designations(labels_or_positions: list[str], answer: str, what: str) -> list[bool]:
    """True for the choice the source designates. The answer must name exactly one choice."""
    designated = [value == answer for value in labels_or_positions]
    if sum(designated) != 1:
        raise LayoutError(f"{what} {answer!r} names {sum(designated)} of the choices")
    return designated


# --------------------------------------------------------------------------
# Questions
# --------------------------------------------------------------------------


def relbert_question(content: dict[str, Any]) -> QuestionDraft:
    """SAT, U2, U4, Google, BATS and SCAN as distributed by relbert/analogy_questions.

    {"stem": [a, b], "choice": [[c, d], ...], "answer": position from 0, "prefix": ...}
    The stem and each choice are sequences of terms. The choices have no labels.
    """
    stem = _texts(_field(content, "stem"), "the stem")
    choices = _field(content, "choice")
    if not isinstance(choices, list) or not choices:
        raise LayoutError("field 'choice' is not a list of choices")
    answer = _field(content, "answer")
    if not isinstance(answer, int) or isinstance(answer, bool) or not 0 <= answer < len(choices):
        raise LayoutError(f"the answer {answer!r} is not the position of a choice")
    return QuestionDraft(
        base=expression_from_terms(stem),
        source_explanation=None,
        choices=tuple(
            ChoiceDraft(
                target=expression_from_terms(_texts(terms, f"choice {position + 1}")),
                label=None,
                is_designated_correct=(position == answer),
                source_explanation=None,
            )
            for position, terms in enumerate(choices)
        ),
    )


def _ekar_expression(text: str) -> Expression:
    """E-KAR writes an expression as terms separated by colons: "a:b" or "a:b:c".

    The text is divided at every colon and each term is kept exactly as it
    stands, with any space or line break it has. A text without a colon is
    kept whole.
    """
    if text == "":
        raise LayoutError("an expression is empty")
    return expression_from_terms(text.split(":"))


def ekar_question(content: dict[str, Any]) -> QuestionDraft:
    """E-KAR, English.

    {"question": "a:b", "choices": {"text": [...], "label": ["A", ...]}, "answerKey": "B",
     "explanation": [for the question, for choice 1, for choice 2, ...], ...}
    """
    choices = _field(content, "choices")
    if not isinstance(choices, dict):
        raise LayoutError("field 'choices' is not an object")
    texts = _texts(_field(choices, "text"), "the choice texts")
    labels = _texts(_field(choices, "label"), "the choice labels")
    explanations = _field(content, "explanation")
    if not isinstance(explanations, list) or not all(isinstance(e, str) for e in explanations):
        raise LayoutError("field 'explanation' is not a list of texts")
    if len(labels) != len(texts):
        raise LayoutError(f"{len(texts)} choice texts and {len(labels)} labels")
    if len(explanations) != len(texts) + 1:
        raise LayoutError(f"{len(explanations)} explanations for a question and {len(texts)} choices")
    designated = _designations(labels, _text(content, "answerKey"), "the answer key")
    return QuestionDraft(
        base=_ekar_expression(_text(content, "question")),
        source_explanation=explanations[0] or None,
        choices=tuple(
            ChoiceDraft(_ekar_expression(text), label, is_designated, explanation or None)
            for text, label, is_designated, explanation in zip(texts, labels, designated, explanations[1:])
        ),
    )


def analobench_question(content: dict[str, Any]) -> QuestionDraft:
    """AnaloBench, task 1.

    {"Sentence": ..., "Options": "A. ...\\nB. ...\\nC. ...\\nD. ...", "Label": "C", "Index": ...}
    The sentence is the base. Each line of Options is a one-letter label, a
    full stop, a space, and a sentence.
    """
    labels, sentences = [], []
    for number, line in enumerate(_text(content, "Options").split("\n"), start=1):
        label, separator, sentence = line.partition(". ")
        if not separator or len(label) != 1 or not label.isalpha():
            raise LayoutError(f"line {number} of Options is not a letter, a full stop, a space and a sentence")
        labels.append(label)
        sentences.append(sentence)
    designated = _designations(labels, _text(content, "Label"), "the label")
    return QuestionDraft(
        base=_whole(_text(content, "Sentence"), "the sentence"),
        source_explanation=None,
        choices=tuple(
            ChoiceDraft(_whole(sentence, f"option {label}"), label, is_designated, None)
            for label, sentence, is_designated in zip(labels, sentences, designated)
        ),
    )


def arn_question(content: dict[str, Any]) -> QuestionDraft:
    """ARN.

    {"query_narrative": ..., "first_choice": ..., "second_choice": ..., "correct_answer": "1" or "2",
     "proverb": ..., ...}
    The query narrative is the base and the two choices are narratives, without
    labels. The proverb is what the source supplies to explain the question; it
    is kept in its original wording as the question's source explanation.
    """
    designated = _designations(["1", "2"], _text(content, "correct_answer"), "the correct answer")
    narratives = [_text(content, "first_choice"), _text(content, "second_choice")]
    return QuestionDraft(
        base=_whole(_text(content, "query_narrative"), "the query narrative"),
        source_explanation=_text(content, "proverb") or None,
        choices=tuple(
            ChoiceDraft(_whole(narrative, f"choice {position}"), None, is_designated, None)
            for position, (narrative, is_designated) in enumerate(zip(narratives, designated), start=1)
        ),
    )


QUESTION_READERS: dict[str, Callable[[dict[str, Any]], QuestionDraft]] = {
    "relbert_question": relbert_question,
    "ekar_question": ekar_question,
    "analobench_question": analobench_question,
    "arn_question": arn_question,
}


# --------------------------------------------------------------------------
# What a source supplies about a question: classifications and relations
# --------------------------------------------------------------------------


def classification_label(content: dict[str, Any], name: str) -> str | None:
    """The label a record gives under a classifying field, exactly as written.

    None where the record has no such field, or the field is null or an empty
    text: the source then supplies no label. A value that is not text is
    refused; it is not turned into text.
    """
    value = content.get(name)
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        raise LayoutError(f"field {name!r} is not text")
    return value


def ekar_relations(content: dict[str, Any]) -> list[RelationDraft]:
    """E-KAR's relation annotations.

    {"relation": [for the question, for choice 1, for choice 2, ...], ...}

    The list has one entry for the question and one for each choice, in the
    order of the choices, as "explanation" has. Each entry is a list of
    annotations. Each annotation is a list of texts: one or more terms, then
    a code, as ["clockwork", "alarm clock", "R2.3"]. The terms are kept in the
    order given, whatever order the expression has them in, and are not held
    to the terms of the expression.

    An entry with no annotations, and an annotation with nothing in it,
    supply nothing. An annotation keeps its position in its entry, so the
    positions may have gaps.
    """
    entries = _field(content, "relation")
    choices = _field(content, "choices")
    texts = _field(choices, "text") if isinstance(choices, dict) else None
    if not isinstance(entries, list) or not isinstance(texts, list):
        raise LayoutError("field 'relation' is not a list, or the choices have no list of texts")
    if len(entries) != len(texts) + 1:
        raise LayoutError(f"{len(entries)} relation entries for a question and {len(texts)} choices")
    drafts = []
    for place, entry in enumerate(entries):
        where = "the question" if place == 0 else f"choice {place}"
        if not isinstance(entry, list):
            raise LayoutError(f"the relation entry of {where} is not a list of annotations")
        for relation_no, annotation in enumerate(entry, start=1):
            if not isinstance(annotation, list) or not all(isinstance(part, str) for part in annotation):
                raise LayoutError(f"relation annotation {relation_no} of {where} is not a list of texts")
            if not annotation:
                continue
            if len(annotation) < 2 or annotation[-1] == "":
                raise LayoutError(f"relation annotation {relation_no} of {where} is not terms followed by a code")
            drafts.append(RelationDraft(place, relation_no, tuple(annotation[:-1]), annotation[-1]))
    return drafts


# For each layout that carries relation annotations: the vocabulary its labels
# belong to (tbl_relation_label.relation_vocabulary), and the reader.
RELATION_READERS: dict[str, tuple[str, Callable[[dict[str, Any]], list[RelationDraft]]]] = {
    "ekar_question": ("E-KAR", ekar_relations),
}


# --------------------------------------------------------------------------
# Mappings between systems (SCAN)
# --------------------------------------------------------------------------

Records = list[tuple[int, dict[str, Any]]]  # (import_record_id, content), in file order


def scan_term_pair_mappings(records: Records) -> list[MappingDraft]:
    """SCAN as its authors distribute it: one row for each correspondence.

    {"source": system, "target": system, "src_word": ..., "targ_word": ...,
     "alternatives": ..., "analogy_type": ...}

    The rows that name the same two systems, compared exactly, are one mapping.
    Mappings are taken in the order of their first rows, and a mapping's
    correspondences in the order of its rows. The first row states the
    mapping; each correspondence names its own row. The alternatives are kept
    as the one text supplied, and the type as the source labels it.
    """
    rows_of: dict[tuple[str, str], list[tuple[int, dict[str, Any]]]] = {}
    for record_id, content in records:
        rows_of.setdefault((_text(content, "source"), _text(content, "target")), []).append((record_id, content))

    mappings = []
    for (base_system, target_system), rows in rows_of.items():
        types = {_text(content, "analogy_type") for _, content in rows}
        if len(types) != 1:
            raise LayoutError(
                f"the rows of {base_system!r} -> {target_system!r} give {len(types)} different types: {sorted(types)}"
            )
        mappings.append(
            MappingDraft(
                base_system=_whole(base_system, "a source system"),
                target_system=_whole(target_system, "a target system"),
                import_record_id=rows[0][0],
                source_analogy_type=types.pop() or None,
                correspondences=tuple(
                    CorrespondenceDraft(
                        base=_whole(_text(content, "src_word"), "a source word"),
                        target=_whole(_text(content, "targ_word"), "a target word"),
                        import_record_id=record_id,
                        source_alternatives=_text(content, "alternatives") or None,
                    )
                    for record_id, content in rows
                ),
            )
        )
    return mappings


def scan_mappings(records: Records) -> list[MappingDraft]:
    """SCAN as repackaged by relbert/scientific_and_creative_analogy: one record for each mapping.

    {"reference": [source system, target system], "source": [...], "target": [...], "type": ..., ...}

    The two lists run in parallel: the term at a position of "source" is set
    beside the term at the same position of "target". The record is the origin
    of the mapping and of every one of its correspondences. This file supplies
    no alternatives.
    """
    mappings = []
    for record_id, content in records:
        reference = _texts(_field(content, "reference"), "the reference")
        base_side = _texts(_field(content, "source"), "the source terms")
        target_side = _texts(_field(content, "target"), "the target terms")
        if len(reference) != 2:
            raise LayoutError(f"record {record_id}: the reference names {len(reference)} systems")
        if len(base_side) != len(target_side):
            raise LayoutError(
                f"record {record_id}: {len(base_side)} source terms and {len(target_side)} target terms"
            )
        mappings.append(
            MappingDraft(
                base_system=_whole(reference[0], "a source system"),
                target_system=_whole(reference[1], "a target system"),
                import_record_id=record_id,
                source_analogy_type=_text(content, "type") or None,
                correspondences=tuple(
                    CorrespondenceDraft(_whole(base, "a source term"), _whole(target, "a target term"), record_id, None)
                    for base, target in zip(base_side, target_side)
                ),
            )
        )
    return mappings


MAPPING_READERS: dict[str, Callable[[Records], list[MappingDraft]]] = {
    "scan_term_pair": scan_term_pair_mappings,
    "scan_mapping": scan_mappings,
}
