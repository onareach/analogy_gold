"""Normalize imported records into the analogy repository.

The procedure reads the import tables and writes the analogy tables. It reads
nothing else: not the retained files, and nothing of AEH. It never changes an
import table.

For every imported file, in the order the files were imported:

- a file of questions becomes, for each record, one origin, one question with
  its base, and its answer choices in their original order, with the source's
  designation, labels and explanations;
- a file of mappings between systems becomes mappings and correspondences.

Expressions and pairings are stored once and reused. Then the questions of a
dataset that has repackaged mappings are associated with those mappings (see
linking.py).

For every file of questions, what the source supplies about each question
beyond the question itself is then added: the labels it classifies the
question by, and the relations it says the terms of the base and of the
choices stand in. This step reads every question of the file, those
normalized in earlier runs included, and adds only what is not yet stored. It
writes to the five tables of migration 0012 and to no other table.

No assertion is made. A designated answer stays a designation: it is not
turned into a claim that a pairing is, or is not, analogous. A classification
or a relation annotation is not an assertion either.

A run is one transaction: it completes, or the database is left exactly as it
was. Running it again adds nothing, because what is already normalized is
recognized: a record that already has a question, or a mapping, is passed
over, and a classification or annotation that is already stored is not
stored again. Nothing that is stored is changed or removed by a run.
"""

from __future__ import annotations

import hashlib
from collections import Counter
from dataclasses import dataclass, field
from typing import Iterable

import psycopg

from analogy_gold.normalizing.layouts import (
    MAPPING_READERS,
    QUESTION_READERS,
    RELATION_READERS,
    LayoutError,
    MappingDraft,
    QuestionDraft,
    RelationDraft,
    classification_label,
)
from analogy_gold.normalizing.linking import LinkReport, link_questions_to_mappings
from analogy_gold.normalizing.rendering import Expression
from analogy_gold.normalizing.source_information import (
    SourceInformation,
    SourceInformationError,
    load_source_information,
)

# Every table the normalization writes to.
WRITTEN_TABLES = (
    "tbl_expression", "tbl_expression_term", "tbl_base_target", "tbl_provenance", "tbl_analogy_question",
    "tbl_question_choice", "tbl_system_analogy", "tbl_system_correspondence", "tbl_system_analogy_question",
    "tbl_classification_scheme", "tbl_question_classification", "tbl_relation_label", "tbl_expression_relation",
    "tbl_expression_relation_term",
)

NORMALIZED = "normalized"
INFORMATION_ADDED = "information added"  # the questions were normalized already; source information was added
ALREADY_NORMALIZED = "already normalized"
NO_PROCEDURE = "NO PROCEDURE"


class NormalizationFailure(Exception):
    """The normalization was refused. Nothing was written to the database."""


@dataclass
class FileOutcome:
    stored_path: str
    dataset: str
    record_layout: str
    status: str  # NORMALIZED, INFORMATION_ADDED, ALREADY_NORMALIZED or NO_PROCEDURE
    records: int
    questions_created: int = 0
    choices_created: int = 0
    mappings_created: int = 0
    correspondences_created: int = 0
    classifications_created: int = 0
    relations_created: int = 0


@dataclass
class NormalizationReport:
    files: list[FileOutcome] = field(default_factory=list)
    created: Counter = field(default_factory=Counter)  # rows added to the shared tables, by kind
    information_created: Counter = field(default_factory=Counter)  # rows of source information added, by kind
    links: list[LinkReport] = field(default_factory=list)

    def total(self, name: str) -> int:
        return sum(getattr(f, name) for f in self.files)

    @property
    def changed_anything(self) -> bool:
        return bool(
            sum(self.created.values())
            or sum(self.information_created.values())
            or any(f.status == NORMALIZED for f in self.files)
            or any(link.links_created for link in self.links)
        )


def _md5(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()


class _Repository:
    """Finds or makes the rows that are shared: expressions, pairings and origins.

    Each is stored once. What has been found or made in this run is remembered,
    so that a text is looked up in the database once only.
    """

    def __init__(self, cur: psycopg.Cursor) -> None:
        self.cur = cur
        self.created: Counter = Counter()
        self._expression_ids: dict[str, int] = {}
        self._terms: dict[int, tuple[str, ...] | None] = {}
        self._pairing_ids: dict[tuple[int, int], int] = {}
        self._origin_ids: dict[int, int] = {}

    # ---- expressions ------------------------------------------------------

    def expression_id(self, expression: Expression) -> int:
        return self._expression_ids[expression.content]

    def need_expressions(self, expressions: Iterable[Expression]) -> None:
        """Make sure every one of these expressions is stored, with its terms."""
        # The same text may be supplied whole by one record and as terms by another:
        # it is one expression, and the terms are kept.
        wanted: dict[str, tuple[str, ...] | None] = {}
        for e in expressions:
            terms = wanted.get(e.content)
            if terms is None:
                wanted[e.content] = e.terms
            elif e.terms is not None and e.terms != terms:
                raise NormalizationFailure(
                    f"two different sequences of terms are written as the same text {e.content!r}: "
                    f"{list(terms)} and {list(e.terms)}"
                )

        unknown = [content for content in wanted if content not in self._expression_ids]
        if unknown:
            self._find_expressions(unknown)
            self._insert_expressions([c for c in unknown if c not in self._expression_ids])
        self._need_terms({self._expression_ids[c]: (c, terms) for c, terms in wanted.items() if terms is not None})

    def _find_expressions(self, contents: list[str]) -> None:
        """Look texts up by checksum, then compare the text itself.

        Equal texts always have equal checksums, so every stored text is found.
        A different text that happened to have the same checksum is not taken
        for the one sought: the run is refused.
        """
        sought: dict[str, list[str]] = {}
        for content in contents:
            sought.setdefault(_md5(content), []).append(content)
        self.cur.execute(
            "SELECT expression_id, content FROM tbl_expression WHERE md5(content) = ANY(%s::text[])",
            (list(sought),),
        )
        found = self.cur.fetchall()
        for row in found:
            for content in sought[_md5(row["content"])]:
                if content != row["content"]:
                    raise NormalizationFailure(
                        f"expression {row['expression_id']} and the text {content!r} are different texts with the "
                        "same checksum. They are not the same expression, and the second cannot be stored."
                    )
            self._expression_ids[row["content"]] = row["expression_id"]
        if found:
            self.cur.execute(
                "SELECT expression_id, array_agg(term ORDER BY term_no) AS terms FROM tbl_expression_term "
                "WHERE expression_id = ANY(%s::bigint[]) GROUP BY expression_id",
                ([row["expression_id"] for row in found],),
            )
            stored_terms = {row["expression_id"]: tuple(row["terms"]) for row in self.cur.fetchall()}
            for row in found:
                self._terms[row["expression_id"]] = stored_terms.get(row["expression_id"])

    def _insert_expressions(self, contents: list[str]) -> None:
        if not contents:
            return
        self.cur.execute(
            """
            INSERT INTO tbl_expression (content)
            SELECT content FROM unnest(%s::text[]) WITH ORDINALITY AS new (content, position)
            ORDER BY position
            RETURNING expression_id, content
            """,
            (contents,),
        )
        for row in self.cur.fetchall():
            self._expression_ids[row["content"]] = row["expression_id"]
            self._terms[row["expression_id"]] = None
        self.created["expressions"] += len(contents)

    def _need_terms(self, with_terms: dict[int, tuple[str, tuple[str, ...]]]) -> None:
        """Store the terms of expressions supplied as terms; refuse terms that disagree with stored ones."""
        ids, numbers, terms = [], [], []
        for expression_id, (content, supplied) in with_terms.items():
            stored = self._terms[expression_id]
            if stored is None:
                for number, term in enumerate(supplied, start=1):
                    ids.append(expression_id)
                    numbers.append(number)
                    terms.append(term)
                self._terms[expression_id] = supplied
            elif stored != supplied:
                raise NormalizationFailure(
                    f"expression {expression_id} ({content!r}) is stored with the terms {list(stored)}; "
                    f"a record supplies {list(supplied)}"
                )
        if ids:
            self.cur.execute(
                "INSERT INTO tbl_expression_term (expression_id, term_no, term) "
                "SELECT * FROM unnest(%s::bigint[], %s::integer[], %s::text[])",
                (ids, numbers, terms),
            )
            self.created["expression terms"] += len(ids)

    # ---- pairings ---------------------------------------------------------

    def pairing_id(self, base: Expression, target: Expression) -> int:
        return self._pairing_ids[(self.expression_id(base), self.expression_id(target))]

    def need_pairings(self, pairs: Iterable[tuple[Expression, Expression]]) -> None:
        """Make sure every one of these ordered pairings (base, target) is stored."""
        wanted = dict.fromkeys((self.expression_id(b), self.expression_id(t)) for b, t in pairs)
        unknown = [pair for pair in wanted if pair not in self._pairing_ids]
        if not unknown:
            return
        arrays = ([b for b, _ in unknown], [t for _, t in unknown])
        self.cur.execute(
            """
            SELECT bt.base_target_id, bt.base_expression_id, bt.target_expression_id
            FROM tbl_base_target bt
            JOIN unnest(%s::bigint[], %s::bigint[]) AS wanted (base_id, target_id)
              ON bt.base_expression_id = wanted.base_id AND bt.target_expression_id = wanted.target_id
            """,
            arrays,
        )
        for row in self.cur.fetchall():
            self._pairing_ids[(row["base_expression_id"], row["target_expression_id"])] = row["base_target_id"]
        missing = [pair for pair in unknown if pair not in self._pairing_ids]
        if missing:
            self.cur.execute(
                """
                INSERT INTO tbl_base_target (base_expression_id, target_expression_id)
                SELECT base_id, target_id
                FROM unnest(%s::bigint[], %s::bigint[]) WITH ORDINALITY AS new (base_id, target_id, position)
                ORDER BY position
                RETURNING base_target_id, base_expression_id, target_expression_id
                """,
                ([b for b, _ in missing], [t for _, t in missing]),
            )
            for row in self.cur.fetchall():
                self._pairing_ids[(row["base_expression_id"], row["target_expression_id"])] = row["base_target_id"]
            self.created["pairings"] += len(missing)

    # ---- origins ----------------------------------------------------------

    def origin_id(self, import_record_id: int) -> int:
        return self._origin_ids[import_record_id]

    def need_source_origins(self, import_record_ids: Iterable[int]) -> None:
        """Make sure each of these imported records has its one origin of the kind 'source'."""
        unknown = [r for r in dict.fromkeys(import_record_ids) if r not in self._origin_ids]
        if not unknown:
            return
        self.cur.execute(
            "SELECT provenance_id, import_record_id FROM tbl_provenance WHERE import_record_id = ANY(%s::bigint[])",
            (unknown,),
        )
        for row in self.cur.fetchall():
            self._origin_ids[row["import_record_id"]] = row["provenance_id"]
        missing = [r for r in unknown if r not in self._origin_ids]
        if missing:
            self.cur.execute(
                """
                INSERT INTO tbl_provenance (provenance_kind, import_record_id)
                SELECT 'source', import_record_id
                FROM unnest(%s::bigint[]) WITH ORDINALITY AS new (import_record_id, position)
                ORDER BY position
                RETURNING provenance_id, import_record_id
                """,
                (missing,),
            )
            for row in self.cur.fetchall():
                self._origin_ids[row["import_record_id"]] = row["provenance_id"]
            self.created["origins"] += len(missing)


# --------------------------------------------------------------------------
# Questions
# --------------------------------------------------------------------------


def _normalize_questions(repository: _Repository, f: dict, outcome: FileOutcome) -> None:
    cur = repository.cur
    cur.execute(
        """
        SELECT r.import_record_id, r.record_no, r.content
        FROM tbl_import_record r
        WHERE r.import_file_id = %s
          AND NOT EXISTS (SELECT 1 FROM tbl_provenance p
                          JOIN tbl_analogy_question q ON q.provenance_id = p.provenance_id
                          WHERE p.import_record_id = r.import_record_id)
        ORDER BY r.record_no
        """,
        (f["import_file_id"],),
    )
    records = cur.fetchall()
    if not records:
        return

    read = QUESTION_READERS[f["record_layout"]]
    drafts: list[tuple[int, QuestionDraft]] = []
    for record in records:
        try:
            drafts.append((record["import_record_id"], read(record["content"])))
        except LayoutError as exc:
            raise NormalizationFailure(f"{f['stored_path']}, record {record['record_no']}: {exc}") from exc

    repository.need_expressions(
        e for _, draft in drafts for e in (draft.base, *(choice.target for choice in draft.choices))
    )
    repository.need_pairings((draft.base, choice.target) for _, draft in drafts for choice in draft.choices)
    repository.need_source_origins(record_id for record_id, _ in drafts)

    cur.execute(
        """
        INSERT INTO tbl_analogy_question (provenance_id, base_expression_id, source_explanation)
        SELECT provenance_id, base_expression_id, source_explanation
        FROM unnest(%s::bigint[], %s::bigint[], %s::text[])
             WITH ORDINALITY AS new (provenance_id, base_expression_id, source_explanation, position)
        ORDER BY position
        RETURNING analogy_question_id, provenance_id
        """,
        (
            [repository.origin_id(record_id) for record_id, _ in drafts],
            [repository.expression_id(draft.base) for _, draft in drafts],
            [draft.source_explanation for _, draft in drafts],
        ),
    )
    question_of_origin = {row["provenance_id"]: row["analogy_question_id"] for row in cur.fetchall()}

    columns: tuple[list, ...] = ([], [], [], [], [], [], [])
    for record_id, draft in drafts:
        question_id = question_of_origin[repository.origin_id(record_id)]
        base_id = repository.expression_id(draft.base)
        for number, choice in enumerate(draft.choices, start=1):
            for column, value in zip(columns, (
                question_id, number, choice.label, repository.pairing_id(draft.base, choice.target), base_id,
                choice.is_designated_correct, choice.source_explanation,
            )):
                column.append(value)
    cur.execute(
        """
        INSERT INTO tbl_question_choice
            (analogy_question_id, choice_no, choice_label, base_target_id, base_expression_id,
             is_designated_correct, source_explanation)
        SELECT analogy_question_id, choice_no, choice_label, base_target_id, base_expression_id,
               is_designated_correct, source_explanation
        FROM unnest(%s::bigint[], %s::integer[], %s::text[], %s::bigint[], %s::bigint[], %s::boolean[], %s::text[])
             WITH ORDINALITY AS new (analogy_question_id, choice_no, choice_label, base_target_id,
                                     base_expression_id, is_designated_correct, source_explanation, position)
        ORDER BY position
        """,
        columns,
    )
    if len(question_of_origin) != len(drafts) or cur.rowcount != len(columns[0]):
        raise NormalizationFailure(
            f"{f['stored_path']}: {len(question_of_origin):,} questions and {cur.rowcount:,} choices were stored; "
            f"{len(drafts):,} and {len(columns[0]):,} were read"
        )
    outcome.questions_created = len(drafts)
    outcome.choices_created = len(columns[0])


# --------------------------------------------------------------------------
# Mappings between systems
# --------------------------------------------------------------------------


def _normalize_mappings(repository: _Repository, f: dict, outcome: FileOutcome) -> None:
    cur = repository.cur
    cur.execute(
        "SELECT import_record_id, record_no, content FROM tbl_import_record WHERE import_file_id = %s ORDER BY record_no",
        (f["import_file_id"],),
    )
    records = [(row["import_record_id"], row["content"]) for row in cur.fetchall()]
    try:
        every_mapping: list[MappingDraft] = MAPPING_READERS[f["record_layout"]](records)
    except LayoutError as exc:
        raise NormalizationFailure(f"{f['stored_path']}: {exc}") from exc

    # A mapping is already normalized if a mapping exists whose origin is the record that states it.
    cur.execute(
        """
        SELECT p.import_record_id
        FROM tbl_system_analogy sa
        JOIN tbl_provenance p ON p.provenance_id = sa.provenance_id
        WHERE p.import_record_id = ANY(%s::bigint[])
        """,
        ([m.import_record_id for m in every_mapping],),
    )
    already = {row["import_record_id"] for row in cur.fetchall()}
    mappings = [m for m in every_mapping if m.import_record_id not in already]
    if not mappings:
        return

    repository.need_expressions(
        e
        for m in mappings
        for e in (m.base_system, m.target_system, *(x for c in m.correspondences for x in (c.base, c.target)))
    )
    repository.need_source_origins(
        record_id for m in mappings for record_id in (m.import_record_id, *(c.import_record_id for c in m.correspondences))
    )

    cur.execute(
        """
        INSERT INTO tbl_system_analogy (base_expression_id, target_expression_id, provenance_id, source_analogy_type)
        SELECT base_expression_id, target_expression_id, provenance_id, source_analogy_type
        FROM unnest(%s::bigint[], %s::bigint[], %s::bigint[], %s::text[])
             WITH ORDINALITY AS new (base_expression_id, target_expression_id, provenance_id, source_analogy_type, position)
        ORDER BY position
        RETURNING system_analogy_id, provenance_id
        """,
        (
            [repository.expression_id(m.base_system) for m in mappings],
            [repository.expression_id(m.target_system) for m in mappings],
            [repository.origin_id(m.import_record_id) for m in mappings],
            [m.source_analogy_type for m in mappings],
        ),
    )
    mapping_of_origin = {row["provenance_id"]: row["system_analogy_id"] for row in cur.fetchall()}

    columns: tuple[list, ...] = ([], [], [], [], [], [])
    for m in mappings:
        system_analogy_id = mapping_of_origin[repository.origin_id(m.import_record_id)]
        for number, c in enumerate(m.correspondences, start=1):
            for column, value in zip(columns, (
                system_analogy_id, number, repository.expression_id(c.base), repository.expression_id(c.target),
                repository.origin_id(c.import_record_id), c.source_alternatives,
            )):
                column.append(value)
    cur.execute(
        """
        INSERT INTO tbl_system_correspondence
            (system_analogy_id, correspondence_no, base_expression_id, target_expression_id, provenance_id,
             source_alternatives)
        SELECT * FROM unnest(%s::bigint[], %s::integer[], %s::bigint[], %s::bigint[], %s::bigint[], %s::text[])
        """,
        columns,
    )
    if len(mapping_of_origin) != len(mappings) or cur.rowcount != len(columns[0]):
        raise NormalizationFailure(
            f"{f['stored_path']}: {len(mapping_of_origin):,} mappings and {cur.rowcount:,} correspondences were "
            f"stored; {len(mappings):,} and {len(columns[0]):,} were read"
        )
    outcome.mappings_created = len(mappings)
    outcome.correspondences_created = len(columns[0])


# --------------------------------------------------------------------------
# What a source supplies about its questions: classifications and relations
# --------------------------------------------------------------------------


class _SourceInformationWriter:
    """Adds the labels a source classifies its questions by, and its relation annotations.

    It writes to the five tables of migration 0012 and to no other. For a file
    of questions it reads every question the file has, however long ago it was
    normalized, works out from the imported record what the source supplies,
    and stores whatever of that is not stored yet. A row that is stored is
    never changed, so a second run adds nothing.

    A label a source supplies, and an annotation it gives, carry the origin of
    the question's own record.
    """

    def __init__(self, cur: psycopg.Cursor, information: SourceInformation) -> None:
        self.cur = cur
        self.information = information
        self.created: Counter = Counter()
        self._schemes: dict[int, list[tuple[int, str]]] = {}
        self._label_ids: dict[str, dict[str, int]] = {}

    def add_for_file(self, f: dict, outcome: FileOutcome) -> None:
        schemes = self._schemes_of(f)
        relations = RELATION_READERS.get(f["record_layout"])
        if not schemes and relations is None:
            return
        self.cur.execute(
            """
            SELECT q.analogy_question_id, q.provenance_id, r.record_no, r.content
            FROM tbl_import_record r
            JOIN tbl_provenance p ON p.import_record_id = r.import_record_id
            JOIN tbl_analogy_question q ON q.provenance_id = p.provenance_id
            WHERE r.import_file_id = %s
            ORDER BY r.record_no
            """,
            (f["import_file_id"],),
        )
        questions = self.cur.fetchall()
        if not questions:
            return
        if schemes:
            outcome.classifications_created = self._add_classifications(f, questions, schemes)
        if relations is not None:
            outcome.relations_created = self._add_relations(f, questions, *relations)

    # ---- classifications --------------------------------------------------

    def _schemes_of(self, f: dict) -> list[tuple[int, str]]:
        """The schemes whose labels this file's dataset supplies: (scheme, field), configured ones stored first."""
        dataset_id = f["import_dataset_id"]
        if dataset_id in self._schemes:
            return self._schemes[dataset_id]
        self.cur.execute(
            "SELECT classification_scheme_id, source_field_name, scheme_name FROM tbl_classification_scheme "
            "WHERE import_dataset_id = %s ORDER BY classification_scheme_id",
            (dataset_id,),
        )
        stored = {row["source_field_name"]: row for row in self.cur.fetchall()}
        for entry in self.information.schemes_of(f["dataset_name"]):
            row = stored.get(entry.field)
            if row is None:
                self.cur.execute(
                    "INSERT INTO tbl_classification_scheme (scheme_name, import_dataset_id, source_field_name, description) "
                    "VALUES (%s, %s, %s, %s) RETURNING classification_scheme_id, source_field_name, scheme_name",
                    (entry.name, dataset_id, entry.field, entry.description),
                )
                stored[entry.field] = self.cur.fetchone()
                self.created["classification schemes"] += 1
            elif row["scheme_name"] != entry.name:
                raise NormalizationFailure(
                    f"the field {entry.field!r} of {f['dataset_name']} is stored as the scheme {row['scheme_name']!r}; "
                    f"the configuration names it {entry.name!r}. A stored scheme is not renamed by normalization."
                )
        self._schemes[dataset_id] = [(row["classification_scheme_id"], name) for name, row in stored.items()]
        return self._schemes[dataset_id]

    def _add_classifications(self, f: dict, questions: list[dict], schemes: list[tuple[int, str]]) -> int:
        wanted: list[tuple[int, int, int, str]] = []
        for q in questions:
            for scheme_id, name in schemes:
                try:
                    label = classification_label(q["content"], name)
                except LayoutError as exc:
                    raise NormalizationFailure(f"{f['stored_path']}, record {q['record_no']}: {exc}") from exc
                if label is not None:
                    wanted.append((q["analogy_question_id"], scheme_id, q["provenance_id"], label))
        self.cur.execute(
            "SELECT analogy_question_id, classification_scheme_id, provenance_id FROM tbl_question_classification "
            "WHERE analogy_question_id = ANY(%s::bigint[])",
            ([q["analogy_question_id"] for q in questions],),
        )
        present = {
            (row["analogy_question_id"], row["classification_scheme_id"], row["provenance_id"])
            for row in self.cur.fetchall()
        }
        missing = [w for w in wanted if w[:3] not in present]
        if not missing:
            return 0
        self.cur.execute(
            """
            INSERT INTO tbl_question_classification (analogy_question_id, classification_scheme_id, provenance_id, label)
            SELECT analogy_question_id, classification_scheme_id, provenance_id, label
            FROM unnest(%s::bigint[], %s::bigint[], %s::bigint[], %s::text[])
                 WITH ORDINALITY AS new (analogy_question_id, classification_scheme_id, provenance_id, label, position)
            ORDER BY position
            """,
            tuple([w[i] for w in missing] for i in range(4)),
        )
        if self.cur.rowcount != len(missing):
            raise NormalizationFailure(
                f"{f['stored_path']}: {self.cur.rowcount:,} classifications were stored; {len(missing):,} were read"
            )
        self.created["question classifications"] += len(missing)
        return len(missing)

    # ---- relation annotations ---------------------------------------------

    def _labels(self, vocabulary: str, used: Iterable[str]) -> dict[str, int]:
        """The stored labels of a vocabulary, by label.

        The first time a vocabulary is met in a run, every label its authors
        have documented is stored, used or not. A label that a record uses and
        that is not documented is stored with the label alone.
        """
        ids = self._label_ids.get(vocabulary)
        if ids is None:
            self.cur.execute(
                "SELECT relation_label_id, source_label FROM tbl_relation_label WHERE relation_vocabulary = %s",
                (vocabulary,),
            )
            ids = self._label_ids[vocabulary] = {
                row["source_label"]: row["relation_label_id"] for row in self.cur.fetchall()
            }
            documented = self.information.vocabulary(vocabulary)
            if documented is not None:
                self._insert_labels(vocabulary, [
                    (entry.source_label, entry.relation_name, entry.relation_group, entry.definition,
                     documented.documented_in, entry.interpretation_note or documented.interpretation_note)
                    for entry in documented.labels if entry.source_label not in ids
                ])
        self._insert_labels(vocabulary, [
            (label, None, None, None, None, None) for label in dict.fromkeys(used) if label not in ids
        ])
        return ids

    def _insert_labels(self, vocabulary: str, rows: list[tuple]) -> None:
        if not rows:
            return
        self.cur.execute(
            """
            INSERT INTO tbl_relation_label
                (relation_vocabulary, source_label, relation_name, relation_group, definition, documented_in,
                 interpretation_note)
            SELECT %s, source_label, relation_name, relation_group, definition, documented_in, interpretation_note
            FROM unnest(%s::text[], %s::text[], %s::text[], %s::text[], %s::text[], %s::text[])
                 WITH ORDINALITY AS new (source_label, relation_name, relation_group, definition, documented_in,
                                         interpretation_note, position)
            ORDER BY position
            RETURNING relation_label_id, source_label
            """,
            (vocabulary, *([row[i] for row in rows] for i in range(6))),
        )
        for row in self.cur.fetchall():
            self._label_ids[vocabulary][row["source_label"]] = row["relation_label_id"]
        self.created["relation labels"] += len(rows)

    def _add_relations(self, f: dict, questions: list[dict], vocabulary: str, read) -> int:
        drafts: list[tuple[dict, list[RelationDraft]]] = []
        for q in questions:
            try:
                drafts.append((q, read(q["content"])))
            except LayoutError as exc:
                raise NormalizationFailure(f"{f['stored_path']}, record {q['record_no']}: {exc}") from exc
        label_ids = self._labels(vocabulary, (d.label for _, annotations in drafts for d in annotations))

        # An annotation belongs to a place: the base of its question, or one choice of it.
        question_ids = [q["analogy_question_id"] for q in questions]
        self.cur.execute(
            "SELECT question_choice_id, analogy_question_id, choice_no FROM tbl_question_choice "
            "WHERE analogy_question_id = ANY(%s::bigint[])",
            (question_ids,),
        )
        choice_ids = {(row["analogy_question_id"], row["choice_no"]): row["question_choice_id"] for row in self.cur.fetchall()}
        self.cur.execute(
            """
            SELECT analogy_question_id, question_choice_id, provenance_id, relation_no
            FROM tbl_expression_relation
            WHERE analogy_question_id = ANY(%s::bigint[]) OR question_choice_id = ANY(%s::bigint[])
            """,
            (question_ids, list(choice_ids.values())),
        )
        present = {
            (row["analogy_question_id"], row["question_choice_id"], row["provenance_id"], row["relation_no"])
            for row in self.cur.fetchall()
        }

        missing: list[tuple[int | None, int | None, int, RelationDraft]] = []
        for q, annotations in drafts:
            for d in annotations:
                if d.place == 0:
                    question_id, choice_id = q["analogy_question_id"], None
                else:
                    question_id, choice_id = None, choice_ids.get((q["analogy_question_id"], d.place))
                    if choice_id is None:
                        raise NormalizationFailure(
                            f"{f['stored_path']}, record {q['record_no']}: an annotation is given for choice "
                            f"{d.place}, and the question has no such choice"
                        )
                if (question_id, choice_id, q["provenance_id"], d.relation_no) not in present:
                    missing.append((question_id, choice_id, q["provenance_id"], d))
        if not missing:
            return 0

        self.cur.execute(
            """
            INSERT INTO tbl_expression_relation
                (analogy_question_id, question_choice_id, provenance_id, relation_no, relation_label_id)
            SELECT analogy_question_id, question_choice_id, provenance_id, relation_no, relation_label_id
            FROM unnest(%s::bigint[], %s::bigint[], %s::bigint[], %s::integer[], %s::bigint[])
                 WITH ORDINALITY AS new (analogy_question_id, question_choice_id, provenance_id, relation_no,
                                         relation_label_id, position)
            ORDER BY position
            RETURNING expression_relation_id, analogy_question_id, question_choice_id, relation_no
            """,
            (
                [m[0] for m in missing],
                [m[1] for m in missing],
                [m[2] for m in missing],
                [m[3].relation_no for m in missing],
                [label_ids[m[3].label] for m in missing],
            ),
        )
        annotation_ids = {
            (row["analogy_question_id"], row["question_choice_id"], row["relation_no"]): row["expression_relation_id"]
            for row in self.cur.fetchall()
        }
        columns: tuple[list, ...] = ([], [], [])
        for question_id, choice_id, _, d in missing:
            for number, term in enumerate(d.terms, start=1):
                for column, value in zip(columns, (annotation_ids[(question_id, choice_id, d.relation_no)], number, term)):
                    column.append(value)
        self.cur.execute(
            "INSERT INTO tbl_expression_relation_term (expression_relation_id, term_no, term) "
            "SELECT * FROM unnest(%s::bigint[], %s::integer[], %s::text[])",
            columns,
        )
        if len(annotation_ids) != len(missing) or self.cur.rowcount != len(columns[0]):
            raise NormalizationFailure(
                f"{f['stored_path']}: {len(annotation_ids):,} relation annotations and {self.cur.rowcount:,} terms "
                f"were stored; {len(missing):,} and {len(columns[0]):,} were read"
            )
        self.created["relation annotations"] += len(missing)
        self.created["relation annotation terms"] += len(columns[0])
        return len(missing)


# --------------------------------------------------------------------------
# The run
# --------------------------------------------------------------------------


def normalize(conn: psycopg.Connection, information: SourceInformation | None = None) -> NormalizationReport:
    """Normalize every imported record that is not yet normalized, and add
    the source information that is not yet stored.

    information is the source-information configuration; where none is given,
    config/source_information.toml is read.

    Raises NormalizationFailure, having written nothing, if any record or any
    database step is not as expected. A file whose layout has no procedure is
    reported and left alone.
    """
    if information is None:
        try:
            information = load_source_information()
        except SourceInformationError as exc:
            raise NormalizationFailure(f"the source-information configuration cannot be used:\n{exc}") from exc
    report = NormalizationReport()
    try:
        with conn.transaction(), conn.cursor() as cur:
            # Keep PostgreSQL's background maintenance (autovacuum) off these tables until the run
            # is committed. A run writes many rows that nothing else can see until then. If the
            # maintenance examines a table meanwhile, it records that the table has pages and no
            # rows, and the look-ups later in the same run are then planned for an empty table and
            # can take minutes instead of seconds. This lock is the one that maintenance itself
            # takes; it does not keep anyone from reading or writing the tables.
            cur.execute(f"LOCK TABLE {', '.join(WRITTEN_TABLES)} IN SHARE UPDATE EXCLUSIVE MODE")
            repository = _Repository(cur)
            source_information = _SourceInformationWriter(cur, information)
            cur.execute(
                """
                SELECT f.import_file_id, f.stored_path, f.record_layout, f.record_count, f.import_dataset_id,
                       d.name AS dataset_name
                FROM tbl_import_file f
                JOIN tbl_import_dataset d ON d.import_dataset_id = f.import_dataset_id
                ORDER BY f.import_file_id
                """
            )
            for f in cur.fetchall():
                outcome = FileOutcome(
                    f["stored_path"], f["dataset_name"], f["record_layout"], ALREADY_NORMALIZED, f["record_count"]
                )
                if f["record_layout"] in QUESTION_READERS:
                    _normalize_questions(repository, f, outcome)
                    source_information.add_for_file(f, outcome)
                elif f["record_layout"] in MAPPING_READERS:
                    _normalize_mappings(repository, f, outcome)
                else:
                    outcome.status = NO_PROCEDURE
                if outcome.questions_created or outcome.mappings_created:
                    outcome.status = NORMALIZED
                elif outcome.classifications_created or outcome.relations_created:
                    outcome.status = INFORMATION_ADDED
                report.files.append(outcome)

            report.links = link_questions_to_mappings(cur)
            report.created = repository.created
            report.information_created = source_information.created
    except psycopg.Error as exc:
        raise NormalizationFailure(f"the database refused the normalization: {exc}") from exc
    return report
