"""Associate questions with the mappings they were computed from.

The repackaged SCAN file gives each mapping as two parallel lists of terms,
and the SCAN questions were computed from those lists. The questions do not
say which mapping they came from. This module finds it by matching terms, and
records each association in tbl_system_analogy_question.

**The association is ours, not the source's.** Every link made here names an
origin of the kind 'generated' whose description states the procedure.

A question fits a mapping when all of this holds, every term compared exactly:

- its base is two terms, and they stand at two positions of the mapping's base side;
- each answer it designates is two terms that stand at the same two positions of the target side;
- every one of its choices is two terms that both stand on the target side.

A question is linked only if exactly one mapping of the file fits. A question
that fits none, or several, is left without a link and reported; no link is
invented for it.

Only the mapping is recorded. Which of the mapping's correspondences a
question rests on is not recorded, because for some questions a term stands
at several positions and there is no single answer.
"""

from __future__ import annotations

from dataclasses import dataclass

import psycopg

MAPPING_LAYOUT = "scan_mapping"
QUESTION_LAYOUT = "relbert_question"

LINK_AGENT = "analogy-gold normalize: term matching"
LINK_DESCRIPTION = (
    "Questions associated with repackaged SCAN mappings by matching terms. A question is linked to a mapping "
    "when its two base terms stand at two positions of the mapping's base side, its designated answer stands at "
    "the same two positions of the target side, every choice is two target-side terms, and no other mapping of "
    "the file fits. The association is established by analogy_gold; the source does not state it."
)

Terms = tuple[str, ...]


@dataclass(frozen=True)
class MappingTerms:
    system_analogy_id: int
    base_side: Terms  # in the order of the correspondences
    target_side: Terms


@dataclass(frozen=True)
class QuestionTerms:
    analogy_question_id: int
    base: Terms | None  # None where the base was not supplied as terms
    designated: tuple[Terms | None, ...]  # the targets of the designated choices
    choices: tuple[Terms | None, ...]  # the targets of all choices


@dataclass
class LinkReport:
    stored_path: str  # the file of mappings
    dataset: str
    mappings: int = 0
    questions_already_linked: int = 0
    links_created: int = 0
    questions_fitting_no_mapping: int = 0
    questions_fitting_several_mappings: int = 0


def fits(question: QuestionTerms, mapping: MappingTerms) -> bool:
    """Whether the question could have been computed from the mapping."""
    if question.base is None or len(question.base) != 2 or not question.designated:
        return False
    first, second = question.base
    positions = [
        (i, j)
        for i, term in enumerate(mapping.base_side) if term == first
        for j, other in enumerate(mapping.base_side) if other == second
    ]
    if not positions:
        return False
    for answer in question.designated:
        if answer is None or len(answer) != 2:
            return False
        if not any(mapping.target_side[i] == answer[0] and mapping.target_side[j] == answer[1] for i, j in positions):
            return False
    on_target_side = set(mapping.target_side)
    return all(
        choice is not None and len(choice) == 2 and choice[0] in on_target_side and choice[1] in on_target_side
        for choice in question.choices
    )


def fitting_mappings(question: QuestionTerms, mappings: list[MappingTerms]) -> list[int]:
    return [m.system_analogy_id for m in mappings if fits(question, m)]


def _mappings_of_file(cur: psycopg.Cursor, import_file_id: int) -> list[MappingTerms]:
    cur.execute(
        """
        SELECT sa.system_analogy_id,
               array_agg(b.content ORDER BY sc.correspondence_no) AS base_side,
               array_agg(t.content ORDER BY sc.correspondence_no) AS target_side
        FROM tbl_system_analogy sa
        JOIN tbl_provenance p ON p.provenance_id = sa.provenance_id
        JOIN tbl_import_record r ON r.import_record_id = p.import_record_id
        JOIN tbl_system_correspondence sc ON sc.system_analogy_id = sa.system_analogy_id
        JOIN tbl_expression b ON b.expression_id = sc.base_expression_id
        JOIN tbl_expression t ON t.expression_id = sc.target_expression_id
        WHERE r.import_file_id = %s
        GROUP BY sa.system_analogy_id
        ORDER BY sa.system_analogy_id
        """,
        (import_file_id,),
    )
    return [
        MappingTerms(row["system_analogy_id"], tuple(row["base_side"]), tuple(row["target_side"]))
        for row in cur.fetchall()
    ]


def _unlinked_questions(cur: psycopg.Cursor, import_dataset_id: int, mapping_ids: list[int]) -> list[QuestionTerms]:
    """The dataset's word-pair questions that have no link to any of these mappings, with their terms."""
    cur.execute(
        """
        SELECT q.analogy_question_id, q.base_expression_id
        FROM tbl_analogy_question q
        JOIN tbl_provenance p ON p.provenance_id = q.provenance_id
        JOIN tbl_import_record r ON r.import_record_id = p.import_record_id
        JOIN tbl_import_file f ON f.import_file_id = r.import_file_id
        WHERE f.import_dataset_id = %s AND f.record_layout = %s
          AND NOT EXISTS (SELECT 1 FROM tbl_system_analogy_question l
                          WHERE l.analogy_question_id = q.analogy_question_id
                            AND l.system_analogy_id = ANY(%s::bigint[]))
        ORDER BY q.analogy_question_id
        """,
        (import_dataset_id, QUESTION_LAYOUT, mapping_ids),
    )
    questions = cur.fetchall()
    if not questions:
        return []
    question_ids = [q["analogy_question_id"] for q in questions]

    cur.execute(
        """
        SELECT c.analogy_question_id, c.is_designated_correct, bt.target_expression_id
        FROM tbl_question_choice c
        JOIN tbl_base_target bt ON bt.base_target_id = c.base_target_id
        WHERE c.analogy_question_id = ANY(%s::bigint[])
        ORDER BY c.analogy_question_id, c.choice_no
        """,
        (question_ids,),
    )
    choices = cur.fetchall()

    expression_ids = {q["base_expression_id"] for q in questions} | {c["target_expression_id"] for c in choices}
    cur.execute(
        "SELECT expression_id, array_agg(term ORDER BY term_no) AS terms FROM tbl_expression_term "
        "WHERE expression_id = ANY(%s::bigint[]) GROUP BY expression_id",
        (list(expression_ids),),
    )
    terms_of: dict[int, Terms] = {row["expression_id"]: tuple(row["terms"]) for row in cur.fetchall()}

    targets: dict[int, list[Terms | None]] = {question_id: [] for question_id in question_ids}
    designated: dict[int, list[Terms | None]] = {question_id: [] for question_id in question_ids}
    for c in choices:
        terms = terms_of.get(c["target_expression_id"])
        targets[c["analogy_question_id"]].append(terms)
        if c["is_designated_correct"]:
            designated[c["analogy_question_id"]].append(terms)
    return [
        QuestionTerms(
            q["analogy_question_id"],
            terms_of.get(q["base_expression_id"]),
            tuple(designated[q["analogy_question_id"]]),
            tuple(targets[q["analogy_question_id"]]),
        )
        for q in questions
    ]


def link_questions_to_mappings(cur: psycopg.Cursor) -> list[LinkReport]:
    """Link each question to the one repackaged mapping it fits, where there is exactly one.

    Questions already linked are passed over, so a second run makes nothing.
    An origin is recorded only when a run makes at least one link.
    """
    cur.execute(
        """
        SELECT f.import_file_id, f.import_dataset_id, f.stored_path, d.name AS dataset_name
        FROM tbl_import_file f
        JOIN tbl_import_dataset d ON d.import_dataset_id = f.import_dataset_id
        WHERE f.record_layout = %s
        ORDER BY f.import_file_id
        """,
        (MAPPING_LAYOUT,),
    )
    reports = []
    for f in cur.fetchall():
        report = LinkReport(f["stored_path"], f["dataset_name"])
        mappings = _mappings_of_file(cur, f["import_file_id"])
        report.mappings = len(mappings)
        mapping_ids = [m.system_analogy_id for m in mappings]
        cur.execute(
            "SELECT count(DISTINCT analogy_question_id) AS n FROM tbl_system_analogy_question "
            "WHERE system_analogy_id = ANY(%s::bigint[])",
            (mapping_ids,),
        )
        report.questions_already_linked = cur.fetchone()["n"]

        links: list[tuple[int, int]] = []
        for question in _unlinked_questions(cur, f["import_dataset_id"], mapping_ids) if mappings else []:
            fitting = fitting_mappings(question, mappings)
            if len(fitting) == 1:
                links.append((fitting[0], question.analogy_question_id))
            elif fitting:
                report.questions_fitting_several_mappings += 1
            else:
                report.questions_fitting_no_mapping += 1

        if links:
            cur.execute(
                "INSERT INTO tbl_provenance (provenance_kind, agent, description) VALUES ('generated', %s, %s) "
                "RETURNING provenance_id",
                (LINK_AGENT, LINK_DESCRIPTION),
            )
            origin = cur.fetchone()["provenance_id"]
            cur.execute(
                """
                INSERT INTO tbl_system_analogy_question (system_analogy_id, analogy_question_id, provenance_id)
                SELECT system_analogy_id, analogy_question_id, %s
                FROM unnest(%s::bigint[], %s::bigint[]) AS new (system_analogy_id, analogy_question_id)
                """,
                (origin, [m for m, _ in links], [q for _, q in links]),
            )
            report.links_created = len(links)
        reports.append(report)
    return reports
