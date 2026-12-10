"""Compare the analogy tables with the imported records they were made from.

This is a check on the normalization, so it does not use the normalization's
readers. Every check is one SQL query that reads the imported record itself
(the jsonb content in tbl_import_record) and compares it with what the analogy
tables hold. Each query returns the number of exceptions it finds; a sound
database gives 0 for every one.

A text is compared as the record gives it. Where a record gives a text whole
(a sentence, a narrative, a text without a colon), only the text is compared:
if the same text is given elsewhere as separate terms, it is one expression
and has those terms, which is as designed.

The information a source supplies about its questions is checked in the same
way, in both directions: every label and every relation annotation that an
imported record holds must be stored, at the place the record gives it, and
nothing may be stored as a source's that its record does not hold.

It also counts what the tables hold, by dataset, by classification scheme, by
relation vocabulary and for SCAN's two files, so that the totals can be
reconciled with the imported material.

Nothing is changed.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import psycopg

from analogy_gold.normalizing.layouts import MAPPING_READERS, QUESTION_READERS, RELATION_READERS
from analogy_gold.normalizing.source_information import SourceInformation, load_source_information

_QUESTION_LAYOUTS = ", ".join(f"'{name}'" for name in QUESTION_READERS)
_ALL_LAYOUTS = ", ".join(f"'{name}'" for name in (*QUESTION_READERS, *MAPPING_READERS))

# Each question with the imported record it came from.
_QUESTIONS = """
    questions AS (
        SELECT q.analogy_question_id, q.base_expression_id, q.source_explanation, q.analogy_assertion_id,
               r.import_record_id, r.content, f.record_layout
        FROM tbl_analogy_question q
        JOIN tbl_provenance p ON p.provenance_id = q.provenance_id
        JOIN tbl_import_record r ON r.import_record_id = p.import_record_id
        JOIN tbl_import_file f ON f.import_file_id = r.import_file_id
    )"""

# The terms of each expression that has terms, as a JSON list in order.
_TERMS = """
    terms AS (
        SELECT expression_id, jsonb_agg(term ORDER BY term_no) AS terms
        FROM tbl_expression_term GROUP BY expression_id
    )"""

# Each choice with its question's record, and its target's text and terms.
_CHOICES = """
    choices AS (
        SELECT q.record_layout, q.content, c.choice_no, c.choice_label, c.is_designated_correct,
               c.source_explanation, e.content AS target, t.terms AS target_terms
        FROM questions q
        JOIN tbl_question_choice c ON c.analogy_question_id = q.analogy_question_id
        JOIN tbl_base_target bt ON bt.base_target_id = c.base_target_id
        JOIN tbl_expression e ON e.expression_id = bt.target_expression_id
        LEFT JOIN terms t ON t.expression_id = bt.target_expression_id
    )"""

# E-KAR's relation annotations, as its records give them. The field 'relation'
# is a list with one entry for the question and one for each choice, in order;
# each entry is a list of annotations; each annotation is a list of texts, terms
# and then a code. An annotation with nothing in it supplies nothing.
_RECORD_RELATIONS = """
    record_relations AS (
        SELECT q.analogy_question_id, p.provenance_id, g.entry_no, a.relation_no, a.annotation
        FROM tbl_analogy_question q
        JOIN tbl_provenance p ON p.provenance_id = q.provenance_id
        JOIN tbl_import_record r ON r.import_record_id = p.import_record_id
        JOIN tbl_import_file f ON f.import_file_id = r.import_file_id
        CROSS JOIN LATERAL jsonb_array_elements(r.content->'relation') WITH ORDINALITY AS g (entry, entry_no)
        CROSS JOIN LATERAL jsonb_array_elements(g.entry) WITH ORDINALITY AS a (annotation, relation_no)
        WHERE f.record_layout = 'ekar_question'
          AND jsonb_array_length(a.annotation) > 0
    )"""

# The annotations stored under a source's origin, each written as a record
# would write it (terms in order, then the label), with the question it belongs
# to and its place there: entry 1 for the base, entry n + 1 for choice n.
_STORED_RELATIONS = """
    stored_relations AS (
        SELECT er.expression_relation_id, er.provenance_id, er.relation_no,
               coalesce(er.analogy_question_id, c.analogy_question_id) AS analogy_question_id,
               CASE WHEN er.analogy_question_id IS NOT NULL THEN 1 ELSE c.choice_no + 1 END AS entry_no,
               l.relation_vocabulary,
               coalesce((SELECT jsonb_agg(t.term ORDER BY t.term_no) FROM tbl_expression_relation_term t
                         WHERE t.expression_relation_id = er.expression_relation_id), '[]'::jsonb)
                   || to_jsonb(l.source_label) AS annotation
        FROM tbl_expression_relation er
        JOIN tbl_provenance p ON p.provenance_id = er.provenance_id
        JOIN tbl_relation_label l ON l.relation_label_id = er.relation_label_id
        LEFT JOIN tbl_question_choice c ON c.question_choice_id = er.question_choice_id
        WHERE p.provenance_kind = 'source'
    )"""

# The questions of a dataset that has repackaged mappings, each with its base terms.
_LINKS = """
    links AS (
        SELECT l.system_analogy_id, l.analogy_question_id, q.base_expression_id
        FROM tbl_system_analogy_question l
        JOIN tbl_analogy_question q ON q.analogy_question_id = l.analogy_question_id
    ),
    sides AS (
        SELECT sc.system_analogy_id, sc.correspondence_no, b.content AS base_term, t.content AS target_term
        FROM tbl_system_correspondence sc
        JOIN tbl_expression b ON b.expression_id = sc.base_expression_id
        JOIN tbl_expression t ON t.expression_id = sc.target_expression_id
    )"""

CHECKS: list[tuple[str, str]] = [
    # ---- questions and their records ------------------------------------
    (
        "Every imported question record has exactly one question",
        f"""
        SELECT count(*) FROM (
            SELECT r.import_record_id
            FROM tbl_import_record r
            JOIN tbl_import_file f ON f.import_file_id = r.import_file_id
            LEFT JOIN tbl_provenance p ON p.import_record_id = r.import_record_id
            LEFT JOIN tbl_analogy_question q ON q.provenance_id = p.provenance_id
            WHERE f.record_layout IN ({_QUESTION_LAYOUTS})
            GROUP BY r.import_record_id
            HAVING count(q.analogy_question_id) <> 1
        ) x
        """,
    ),
    (
        "Every question names an imported question record as its source",
        f"""
        SELECT count(*)
        FROM tbl_analogy_question q
        JOIN tbl_provenance p ON p.provenance_id = q.provenance_id
        LEFT JOIN tbl_import_record r ON r.import_record_id = p.import_record_id
        LEFT JOIN tbl_import_file f ON f.import_file_id = r.import_file_id
        WHERE (p.provenance_kind = 'source' AND f.record_layout IN ({_QUESTION_LAYOUTS})) IS NOT TRUE
        """,
    ),
    (
        "Every question has the number of choices its record has, at positions 1, 2, 3 ...",
        f"""
        WITH {_QUESTIONS}
        SELECT count(*) FROM (
            SELECT q.analogy_question_id,
                   CASE q.record_layout
                       WHEN 'relbert_question' THEN jsonb_array_length(q.content->'choice')
                       WHEN 'ekar_question' THEN jsonb_array_length(q.content->'choices'->'text')
                       WHEN 'analobench_question' THEN cardinality(string_to_array(q.content->>'Options', E'\\n'))
                       WHEN 'arn_question' THEN 2
                   END AS expected,
                   count(c.question_choice_id) AS stored, min(c.choice_no) AS first, max(c.choice_no) AS last
            FROM questions q
            LEFT JOIN tbl_question_choice c ON c.analogy_question_id = q.analogy_question_id
            GROUP BY q.analogy_question_id, q.record_layout, q.content
        ) x
        WHERE (stored = expected AND first = 1 AND last = expected) IS NOT TRUE
        """,
    ),
    # ---- the word-pair benchmarks ---------------------------------------
    (
        "Word-pair questions: the base is the record's stem, term for term",
        f"""
        WITH {_QUESTIONS}, {_TERMS}
        SELECT count(*)
        FROM questions q
        LEFT JOIN terms t ON t.expression_id = q.base_expression_id
        WHERE q.record_layout = 'relbert_question'
          AND (t.terms = q.content->'stem' AND q.source_explanation IS NULL) IS NOT TRUE
        """,
    ),
    (
        "Word-pair questions: each choice is the record's choice at that position, with the record's answer",
        f"""
        WITH {_QUESTIONS}, {_TERMS}, {_CHOICES}
        SELECT count(*)
        FROM choices c
        WHERE c.record_layout = 'relbert_question'
          AND (c.target_terms = c.content->'choice'->(c.choice_no - 1)
               AND c.is_designated_correct = (c.choice_no - 1 = (c.content->>'answer')::integer)
               AND c.choice_label IS NULL AND c.source_explanation IS NULL) IS NOT TRUE
        """,
    ),
    # ---- E-KAR -----------------------------------------------------------
    (
        "E-KAR: the base is the record's question divided at its colons, with the record's first explanation",
        f"""
        WITH {_QUESTIONS}, {_TERMS}
        SELECT count(*)
        FROM questions q
        JOIN tbl_expression e ON e.expression_id = q.base_expression_id
        LEFT JOIN terms t ON t.expression_id = q.base_expression_id
        WHERE q.record_layout = 'ekar_question'
          AND (CASE WHEN position(':' IN q.content->>'question') = 0
                    THEN e.content = q.content->>'question'
                    ELSE t.terms = to_jsonb(string_to_array(q.content->>'question', ':')) END
               AND q.source_explanation = q.content->'explanation'->>0) IS NOT TRUE
        """,
    ),
    (
        "E-KAR: each choice is the record's text, label, answer key and explanation at that position",
        f"""
        WITH {_QUESTIONS}, {_TERMS}, {_CHOICES},
        expected AS (
            SELECT c.*, c.content->'choices'->'text'->>(c.choice_no - 1) AS source_text
            FROM choices c WHERE c.record_layout = 'ekar_question'
        )
        SELECT count(*)
        FROM expected c
        WHERE (CASE WHEN position(':' IN c.source_text) = 0
                    THEN c.target = c.source_text
                    ELSE c.target_terms = to_jsonb(string_to_array(c.source_text, ':')) END
               AND c.choice_label = c.content->'choices'->'label'->>(c.choice_no - 1)
               AND c.is_designated_correct = (c.choice_label = c.content->>'answerKey')
               AND c.source_explanation = c.content->'explanation'->>c.choice_no) IS NOT TRUE
        """,
    ),
    # ---- AnaloBench ------------------------------------------------------
    (
        "AnaloBench: the base is the record's sentence, whole",
        f"""
        WITH {_QUESTIONS}
        SELECT count(*)
        FROM questions q
        JOIN tbl_expression e ON e.expression_id = q.base_expression_id
        WHERE q.record_layout = 'analobench_question'
          AND (e.content = q.content->>'Sentence' AND q.source_explanation IS NULL) IS NOT TRUE
        """,
    ),
    (
        "AnaloBench: each choice's label and sentence make the record's option line, with the record's label",
        f"""
        WITH {_QUESTIONS}, {_TERMS}, {_CHOICES}
        SELECT count(*)
        FROM choices c
        WHERE c.record_layout = 'analobench_question'
          AND (c.choice_label || '. ' || c.target = split_part(c.content->>'Options', E'\\n', c.choice_no)
               AND c.is_designated_correct = (c.choice_label = c.content->>'Label')
               AND c.source_explanation IS NULL) IS NOT TRUE
        """,
    ),
    # ---- ARN -------------------------------------------------------------
    (
        "ARN: the base is the record's query narrative, and the source explanation is its proverb, word for word",
        f"""
        WITH {_QUESTIONS}
        SELECT count(*)
        FROM questions q
        JOIN tbl_expression e ON e.expression_id = q.base_expression_id
        WHERE q.record_layout = 'arn_question'
          AND (e.content = q.content->>'query_narrative'
               AND q.source_explanation = q.content->>'proverb') IS NOT TRUE
        """,
    ),
    (
        "ARN: the two choices are the record's first and second choice, with the record's answer",
        f"""
        WITH {_QUESTIONS}, {_TERMS}, {_CHOICES}
        SELECT count(*)
        FROM choices c
        WHERE c.record_layout = 'arn_question'
          AND (c.target = CASE c.choice_no WHEN 1 THEN c.content->>'first_choice'
                                           WHEN 2 THEN c.content->>'second_choice' END
               AND c.is_designated_correct = (c.choice_no::text = c.content->>'correct_answer')
               AND c.choice_label IS NULL AND c.source_explanation IS NULL) IS NOT TRUE
        """,
    ),
    # ---- expressions -----------------------------------------------------
    (
        "Every expression with terms has two or more, at positions 1, 2, 3 ..., and its text is the terms joined by the rendering rule",
        r"""
        SELECT count(*)
        FROM tbl_expression e
        JOIN (
            SELECT expression_id, count(*) AS n, min(term_no) AS first, max(term_no) AS last,
                   string_agg(regexp_replace(replace(term, '\', '\\'), '(?<!\S):(?!\S)', '\\:', 'g'),
                              ' : ' ORDER BY term_no) AS rendered
            FROM tbl_expression_term GROUP BY expression_id
        ) t ON t.expression_id = e.expression_id
        WHERE (t.n >= 2 AND t.first = 1 AND t.last = t.n AND e.content = t.rendered) IS NOT TRUE
        """,
    ),
    # ---- what must not have been made -------------------------------------
    (
        "No imported record of the normalized layouts was turned into an assertion",
        f"""
        SELECT count(*)
        FROM tbl_analogy_assertion a
        JOIN tbl_provenance p ON p.provenance_id = a.provenance_id
        JOIN tbl_import_record r ON r.import_record_id = p.import_record_id
        JOIN tbl_import_file f ON f.import_file_id = r.import_file_id
        WHERE f.record_layout IN ({_ALL_LAYOUTS})
        """,
    ),
    (
        "No question from an imported record is said to be built on an assertion",
        f"""
        WITH {_QUESTIONS}
        SELECT count(*) FROM questions WHERE analogy_assertion_id IS NOT NULL
        """,
    ),
    # ---- SCAN, the authors' file ------------------------------------------
    (
        "SCAN authors' file: every row is one correspondence, in its mapping, at its position, exactly as supplied",
        """
        WITH source_rows AS (
            SELECT r.import_record_id, r.content,
                   row_number() OVER mapping AS position,
                   first_value(r.import_record_id) OVER mapping AS first_record
            FROM tbl_import_record r
            JOIN tbl_import_file f ON f.import_file_id = r.import_file_id
            WHERE f.record_layout = 'scan_term_pair'
            WINDOW mapping AS (PARTITION BY r.import_file_id, r.content->>'source', r.content->>'target'
                               ORDER BY r.record_no)
        )
        SELECT count(*)
        FROM source_rows s
        LEFT JOIN tbl_provenance p ON p.import_record_id = s.import_record_id
        LEFT JOIN tbl_system_correspondence sc ON sc.provenance_id = p.provenance_id
        LEFT JOIN tbl_system_analogy sa ON sa.system_analogy_id = sc.system_analogy_id
        LEFT JOIN tbl_provenance stated ON stated.provenance_id = sa.provenance_id
        LEFT JOIN tbl_expression b ON b.expression_id = sc.base_expression_id
        LEFT JOIN tbl_expression t ON t.expression_id = sc.target_expression_id
        LEFT JOIN tbl_expression sb ON sb.expression_id = sa.base_expression_id
        LEFT JOIN tbl_expression st ON st.expression_id = sa.target_expression_id
        WHERE (sc.correspondence_no = s.position
               AND b.content = s.content->>'src_word' AND t.content = s.content->>'targ_word'
               AND sb.content = s.content->>'source' AND st.content = s.content->>'target'
               AND sc.source_alternatives IS NOT DISTINCT FROM nullif(s.content->>'alternatives', '')
               AND sa.source_analogy_type IS NOT DISTINCT FROM nullif(s.content->>'analogy_type', '')
               AND stated.import_record_id = s.first_record) IS NOT TRUE
        """,
    ),
    (
        "SCAN authors' file: as many correspondences as rows, and as many mappings as pairs of systems",
        """
        WITH source_rows AS (
            SELECT r.import_record_id, r.content
            FROM tbl_import_record r JOIN tbl_import_file f ON f.import_file_id = r.import_file_id
            WHERE f.record_layout = 'scan_term_pair'
        ),
        stored AS (
            SELECT sc.system_analogy_id
            FROM tbl_system_correspondence sc
            JOIN tbl_provenance p ON p.provenance_id = sc.provenance_id
            JOIN source_rows s ON s.import_record_id = p.import_record_id
        )
        SELECT abs((SELECT count(*) FROM source_rows) - (SELECT count(*) FROM stored))
             + abs((SELECT count(DISTINCT (content->>'source', content->>'target')) FROM source_rows)
                   - (SELECT count(DISTINCT system_analogy_id) FROM stored))
        """,
    ),
    # ---- SCAN, the repackaged file ----------------------------------------
    (
        "SCAN repackaged file: every record is one mapping with the record's systems, type and two lists of terms, in order",
        """
        WITH source_records AS (
            SELECT r.import_record_id, r.content
            FROM tbl_import_record r JOIN tbl_import_file f ON f.import_file_id = r.import_file_id
            WHERE f.record_layout = 'scan_mapping'
        ),
        stored AS (
            SELECT p.import_record_id, sa.system_analogy_id, sa.source_analogy_type,
                   sb.content AS base_system, st.content AS target_system,
                   (SELECT count(*) FROM tbl_system_analogy other WHERE other.provenance_id = sa.provenance_id) AS mappings,
                   c.base_side, c.target_side, c.odd
            FROM tbl_system_analogy sa
            JOIN tbl_provenance p ON p.provenance_id = sa.provenance_id
            JOIN tbl_expression sb ON sb.expression_id = sa.base_expression_id
            JOIN tbl_expression st ON st.expression_id = sa.target_expression_id
            LEFT JOIN LATERAL (
                SELECT jsonb_agg(b.content ORDER BY sc.correspondence_no) AS base_side,
                       jsonb_agg(t.content ORDER BY sc.correspondence_no) AS target_side,
                       count(*) FILTER (WHERE sc.provenance_id <> sa.provenance_id
                                           OR sc.source_alternatives IS NOT NULL) AS odd
                FROM tbl_system_correspondence sc
                JOIN tbl_expression b ON b.expression_id = sc.base_expression_id
                JOIN tbl_expression t ON t.expression_id = sc.target_expression_id
                WHERE sc.system_analogy_id = sa.system_analogy_id
            ) c ON true
        )
        SELECT count(*)
        FROM source_records s
        LEFT JOIN stored m ON m.import_record_id = s.import_record_id
        WHERE (m.mappings = 1
               AND m.base_system = s.content->'reference'->>0 AND m.target_system = s.content->'reference'->>1
               AND m.source_analogy_type IS NOT DISTINCT FROM nullif(s.content->>'type', '')
               AND m.base_side = s.content->'source' AND m.target_side = s.content->'target'
               AND m.odd = 0) IS NOT TRUE
        """,
    ),
    (
        "Every mapping names an imported mapping record as its source, and every correspondence a record of the same file",
        """
        SELECT (SELECT count(*)
                FROM tbl_system_analogy sa
                JOIN tbl_provenance p ON p.provenance_id = sa.provenance_id
                LEFT JOIN tbl_import_record r ON r.import_record_id = p.import_record_id
                LEFT JOIN tbl_import_file f ON f.import_file_id = r.import_file_id
                WHERE (f.record_layout IN ('scan_term_pair', 'scan_mapping')) IS NOT TRUE)
             + (SELECT count(*)
                FROM tbl_system_correspondence sc
                JOIN tbl_system_analogy sa ON sa.system_analogy_id = sc.system_analogy_id
                JOIN tbl_provenance pa ON pa.provenance_id = sa.provenance_id
                JOIN tbl_import_record ra ON ra.import_record_id = pa.import_record_id
                JOIN tbl_provenance pc ON pc.provenance_id = sc.provenance_id
                LEFT JOIN tbl_import_record rc ON rc.import_record_id = pc.import_record_id
                WHERE (rc.import_file_id = ra.import_file_id) IS NOT TRUE)
        """,
    ),
    # ---- links between questions and mappings ------------------------------
    (
        "Every link between a question and a mapping names an origin of ours, never a source",
        """
        SELECT count(*)
        FROM tbl_system_analogy_question l
        JOIN tbl_provenance p ON p.provenance_id = l.provenance_id
        WHERE p.provenance_kind = 'source' OR p.agent IS NULL OR p.description IS NULL
        """,
    ),
    (
        "No question is linked to more than one mapping, and every link joins a question and a mapping of one dataset",
        """
        SELECT (SELECT count(*) FROM (SELECT analogy_question_id FROM tbl_system_analogy_question
                                      GROUP BY analogy_question_id HAVING count(*) > 1) x)
             + (SELECT count(*)
                FROM tbl_system_analogy_question l
                JOIN tbl_analogy_question q ON q.analogy_question_id = l.analogy_question_id
                JOIN tbl_provenance pq ON pq.provenance_id = q.provenance_id
                JOIN tbl_import_record rq ON rq.import_record_id = pq.import_record_id
                JOIN tbl_import_file fq ON fq.import_file_id = rq.import_file_id
                JOIN tbl_system_analogy sa ON sa.system_analogy_id = l.system_analogy_id
                JOIN tbl_provenance pm ON pm.provenance_id = sa.provenance_id
                JOIN tbl_import_record rm ON rm.import_record_id = pm.import_record_id
                JOIN tbl_import_file fm ON fm.import_file_id = rm.import_file_id
                WHERE fq.import_dataset_id <> fm.import_dataset_id OR fm.record_layout <> 'scan_mapping')
        """,
    ),
    (
        "Every linked question's base terms stand on its mapping's base side, with its designated answer at the same positions of the target side",
        f"""
        WITH {_LINKS}
        SELECT count(*)
        FROM links l
        JOIN tbl_question_choice c ON c.analogy_question_id = l.analogy_question_id AND c.is_designated_correct
        JOIN tbl_base_target bt ON bt.base_target_id = c.base_target_id
        WHERE NOT EXISTS (
            SELECT 1
            FROM sides one
            JOIN sides two ON two.system_analogy_id = one.system_analogy_id
            JOIN tbl_expression_term b1 ON b1.expression_id = l.base_expression_id AND b1.term_no = 1
            JOIN tbl_expression_term b2 ON b2.expression_id = l.base_expression_id AND b2.term_no = 2
            JOIN tbl_expression_term a1 ON a1.expression_id = bt.target_expression_id AND a1.term_no = 1
            JOIN tbl_expression_term a2 ON a2.expression_id = bt.target_expression_id AND a2.term_no = 2
            WHERE one.system_analogy_id = l.system_analogy_id
              AND one.base_term = b1.term AND two.base_term = b2.term
              AND one.target_term = a1.term AND two.target_term = a2.term
        )
        """,
    ),
    (
        "Every term of every choice of a linked question stands on its mapping's target side",
        f"""
        WITH {_LINKS}
        SELECT count(*)
        FROM links l
        JOIN tbl_question_choice c ON c.analogy_question_id = l.analogy_question_id
        JOIN tbl_base_target bt ON bt.base_target_id = c.base_target_id
        JOIN tbl_expression_term term ON term.expression_id = bt.target_expression_id
        WHERE NOT EXISTS (SELECT 1 FROM sides s
                          WHERE s.system_analogy_id = l.system_analogy_id AND s.target_term = term.term)
        """,
    ),
    # ---- what the sources supply about their questions --------------------
    (
        "Every classifying field of a question's record is stored as that question's label, exactly as written, under the record's origin",
        """
        SELECT count(*)
        FROM tbl_analogy_question q
        JOIN tbl_provenance p ON p.provenance_id = q.provenance_id
        JOIN tbl_import_record r ON r.import_record_id = p.import_record_id
        JOIN tbl_import_file f ON f.import_file_id = r.import_file_id
        JOIN tbl_classification_scheme s ON s.import_dataset_id = f.import_dataset_id
        LEFT JOIN tbl_question_classification qc ON qc.analogy_question_id = q.analogy_question_id
                                                AND qc.classification_scheme_id = s.classification_scheme_id
                                                AND qc.provenance_id = q.provenance_id
        WHERE qc.label IS DISTINCT FROM
                  CASE WHEN jsonb_typeof(r.content->s.source_field_name) = 'string'
                       THEN nullif(r.content->>s.source_field_name, '') END
           OR jsonb_typeof(r.content->s.source_field_name) NOT IN ('string', 'null')
        """,
    ),
    (
        "Every label stored as a source's is the value of its scheme's field in the question's own record",
        """
        SELECT count(*)
        FROM tbl_question_classification qc
        JOIN tbl_provenance p ON p.provenance_id = qc.provenance_id
        JOIN tbl_classification_scheme s ON s.classification_scheme_id = qc.classification_scheme_id
        JOIN tbl_analogy_question q ON q.analogy_question_id = qc.analogy_question_id
        LEFT JOIN tbl_import_record r ON r.import_record_id = p.import_record_id
        LEFT JOIN tbl_import_file f ON f.import_file_id = r.import_file_id
        WHERE p.provenance_kind = 'source'
          AND (qc.provenance_id = q.provenance_id
               AND f.import_dataset_id = s.import_dataset_id
               AND jsonb_typeof(r.content->s.source_field_name) = 'string'
               AND qc.label = r.content->>s.source_field_name) IS NOT TRUE
        """,
    ),
    (
        "E-KAR: every relation annotation of a record is stored at its own place (the base, or that choice), with its terms in order and its code",
        f"""
        WITH {_RECORD_RELATIONS}, {_STORED_RELATIONS}
        SELECT count(*)
        FROM record_relations r
        LEFT JOIN stored_relations s ON s.analogy_question_id = r.analogy_question_id
                                    AND s.provenance_id = r.provenance_id
                                    AND s.entry_no = r.entry_no
                                    AND s.relation_no = r.relation_no
        WHERE (s.annotation = r.annotation AND s.relation_vocabulary = 'E-KAR') IS NOT TRUE
        """,
    ),
    (
        "Every relation annotation stored as a source's is one that the record of its own question gives for that place",
        f"""
        WITH {_RECORD_RELATIONS}, {_STORED_RELATIONS}
        SELECT count(*)
        FROM stored_relations s
        LEFT JOIN record_relations r ON r.analogy_question_id = s.analogy_question_id
                                    AND r.provenance_id = s.provenance_id
                                    AND r.entry_no = s.entry_no
                                    AND r.relation_no = s.relation_no
        WHERE r.analogy_question_id IS NULL
        """,
    ),
    (
        "The terms of every relation annotation are at positions 1, 2, 3 ...",
        """
        SELECT count(*) FROM (
            SELECT expression_relation_id
            FROM tbl_expression_relation_term
            GROUP BY expression_relation_id
            HAVING min(term_no) <> 1 OR max(term_no) <> count(*)
        ) x
        """,
    ),
    # ---- explanations ------------------------------------------------------
    (
        "No assertion from a source carries a developed explanation, and none of ours a source explanation",
        """
        SELECT count(*)
        FROM tbl_analogy_assertion a
        JOIN tbl_provenance p ON p.provenance_id = a.provenance_id
        WHERE (p.provenance_kind = 'source' AND a.explanation IS NOT NULL)
           OR (p.provenance_kind <> 'source' AND a.source_explanation IS NOT NULL)
        """,
    ),
]

COUNTS_BY_DATASET = f"""
    SELECT d.name AS dataset,
           count(DISTINCT f.import_file_id) AS files,
           count(DISTINCT r.import_record_id) AS records,
           count(DISTINCT q.analogy_question_id) AS questions,
           count(c.question_choice_id) AS choices,
           count(c.question_choice_id) FILTER (WHERE c.is_designated_correct) AS designated_correct,
           count(DISTINCT l.analogy_question_id) AS linked_to_a_mapping
    FROM tbl_import_file f
    JOIN tbl_import_dataset d ON d.import_dataset_id = f.import_dataset_id
    JOIN tbl_import_record r ON r.import_file_id = f.import_file_id
    LEFT JOIN tbl_provenance p ON p.import_record_id = r.import_record_id
    LEFT JOIN tbl_analogy_question q ON q.provenance_id = p.provenance_id
    LEFT JOIN tbl_question_choice c ON c.analogy_question_id = q.analogy_question_id
    LEFT JOIN (SELECT DISTINCT analogy_question_id FROM tbl_system_analogy_question) l
           ON l.analogy_question_id = q.analogy_question_id
    WHERE f.record_layout IN ({_QUESTION_LAYOUTS})
    GROUP BY d.name
    ORDER BY min(f.import_file_id)
"""

COUNTS_OF_MAPPINGS = """
    SELECT d.name AS dataset, s.name AS source, f.stored_path,
           (SELECT count(*) FROM tbl_import_record r WHERE r.import_file_id = f.import_file_id) AS records,
           (SELECT count(*) FROM tbl_system_analogy sa
             JOIN tbl_provenance p ON p.provenance_id = sa.provenance_id
             JOIN tbl_import_record r ON r.import_record_id = p.import_record_id
            WHERE r.import_file_id = f.import_file_id) AS mappings,
           (SELECT count(*) FROM tbl_system_correspondence sc
             JOIN tbl_provenance p ON p.provenance_id = sc.provenance_id
             JOIN tbl_import_record r ON r.import_record_id = p.import_record_id
            WHERE r.import_file_id = f.import_file_id) AS correspondences,
           (SELECT count(*) FROM tbl_system_analogy_question l
             JOIN tbl_system_analogy sa ON sa.system_analogy_id = l.system_analogy_id
             JOIN tbl_provenance p ON p.provenance_id = sa.provenance_id
             JOIN tbl_import_record r ON r.import_record_id = p.import_record_id
            WHERE r.import_file_id = f.import_file_id) AS questions_linked
    FROM tbl_import_file f
    JOIN tbl_import_dataset d ON d.import_dataset_id = f.import_dataset_id
    JOIN tbl_import_source s ON s.import_source_id = f.import_source_id
    WHERE f.record_layout IN ('scan_term_pair', 'scan_mapping')
    ORDER BY f.import_file_id
"""

COUNTS_BY_SCHEME = """
    SELECT s.scheme_name AS scheme, d.name AS dataset, s.source_field_name AS field,
           count(qc.question_classification_id) FILTER (WHERE p.provenance_kind = 'source') AS from_source,
           count(qc.question_classification_id) FILTER (WHERE p.provenance_kind <> 'source') AS ours,
           count(DISTINCT qc.label) AS different_labels
    FROM tbl_classification_scheme s
    LEFT JOIN tbl_import_dataset d ON d.import_dataset_id = s.import_dataset_id
    LEFT JOIN tbl_question_classification qc ON qc.classification_scheme_id = s.classification_scheme_id
    LEFT JOIN tbl_provenance p ON p.provenance_id = qc.provenance_id
    GROUP BY s.classification_scheme_id, s.scheme_name, d.name, s.source_field_name
    ORDER BY s.classification_scheme_id
"""

COUNTS_BY_VOCABULARY = """
    SELECT l.relation_vocabulary AS vocabulary,
           count(*) AS labels,
           count(*) FILTER (WHERE l.definition IS NOT NULL) AS documented,
           count(*) FILTER (WHERE u.annotations > 0) AS used,
           coalesce(sum(u.annotations), 0)::bigint AS annotations,
           coalesce(sum(u.of_bases), 0)::bigint AS of_bases,
           coalesce(sum(u.of_choices), 0)::bigint AS of_choices,
           coalesce(sum(u.of_expressions_alone), 0)::bigint AS of_expressions_alone
    FROM tbl_relation_label l
    LEFT JOIN (
        SELECT relation_label_id, count(*) AS annotations,
               count(analogy_question_id) AS of_bases, count(question_choice_id) AS of_choices,
               count(expression_id) AS of_expressions_alone
        FROM tbl_expression_relation
        GROUP BY relation_label_id
    ) u ON u.relation_label_id = l.relation_label_id
    GROUP BY l.relation_vocabulary
    ORDER BY l.relation_vocabulary
"""

# Benchmark-question material is what questions use: their bases, and the targets of
# their choices. The repository as a whole also holds the systems and phenomena of
# the mappings, and whatever is added later.
TOTALS = """
    SELECT (SELECT count(*) FROM tbl_analogy_question) AS questions,
           (SELECT count(*) FROM tbl_question_choice) AS choices,
           (SELECT count(*) FROM (SELECT base_expression_id FROM tbl_analogy_question
                                  UNION
                                  SELECT bt.target_expression_id
                                  FROM tbl_question_choice c
                                  JOIN tbl_base_target bt ON bt.base_target_id = c.base_target_id) x)
               AS expressions_in_questions,
           (SELECT count(DISTINCT base_target_id) FROM tbl_question_choice) AS pairings_in_questions,
           (SELECT count(*) FROM tbl_expression) AS expressions,
           (SELECT count(*) FROM tbl_expression_term) AS expression_terms,
           (SELECT count(*) FROM tbl_base_target) AS pairings,
           (SELECT count(*) FROM tbl_provenance) AS origins,
           (SELECT count(*) FROM tbl_provenance WHERE provenance_kind = 'source') AS origins_from_records,
           (SELECT count(*) FROM tbl_provenance_derivation) AS derivations,
           (SELECT count(*) FROM tbl_expression_provenance) AS expression_origins,
           (SELECT count(*) FROM tbl_analogy_assertion) AS assertions,
           (SELECT count(*) FROM tbl_system_analogy) AS system_analogies,
           (SELECT count(*) FROM tbl_system_correspondence) AS system_correspondences,
           (SELECT count(*) FROM tbl_system_analogy_question) AS system_analogy_questions,
           (SELECT count(*) FROM tbl_classification_scheme) AS classification_schemes,
           (SELECT count(*) FROM tbl_question_classification) AS question_classifications,
           (SELECT count(*) FROM tbl_question_classification qc
             JOIN tbl_provenance p ON p.provenance_id = qc.provenance_id
            WHERE p.provenance_kind = 'source') AS source_question_classifications,
           (SELECT count(*) FROM tbl_relation_label) AS relation_labels,
           (SELECT count(*) FROM tbl_expression_relation) AS relation_annotations,
           (SELECT count(*) FROM tbl_expression_relation er
             JOIN tbl_provenance p ON p.provenance_id = er.provenance_id
            WHERE p.provenance_kind = 'source') AS source_relation_annotations,
           (SELECT count(*) FROM tbl_expression_relation_term) AS relation_annotation_terms
"""


@dataclass
class Check:
    name: str
    exceptions: int

    @property
    def ok(self) -> bool:
        return self.exceptions == 0


@dataclass
class VerificationReport:
    checks: list[Check] = field(default_factory=list)
    by_dataset: list[dict] = field(default_factory=list)
    mapping_files: list[dict] = field(default_factory=list)
    by_scheme: list[dict] = field(default_factory=list)
    by_vocabulary: list[dict] = field(default_factory=list)
    totals: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return all(check.ok for check in self.checks)


CONFIGURED_CHECK = (
    "Every classification scheme and documented relation label that the configuration lists for normalized "
    "questions is stored as listed"
)


def _configured_but_not_stored(cur: psycopg.Cursor, information: SourceInformation) -> int:
    """How many configured schemes and documented labels are missing, or stored otherwise than listed.

    The checks above compare what is stored with the records, scheme by scheme.
    They cannot see a scheme that was never stored. This one can: it counts
    the schemes listed for datasets that have questions, and the labels
    documented for vocabularies whose layouts have questions, that the tables
    do not hold as the configuration lists them.
    """
    cur.execute(
        """
        SELECT DISTINCT d.name AS dataset, f.record_layout
        FROM tbl_analogy_question q
        JOIN tbl_provenance p ON p.provenance_id = q.provenance_id
        JOIN tbl_import_record r ON r.import_record_id = p.import_record_id
        JOIN tbl_import_file f ON f.import_file_id = r.import_file_id
        JOIN tbl_import_dataset d ON d.import_dataset_id = f.import_dataset_id
        """
    )
    with_questions = cur.fetchall()
    datasets = {row["dataset"] for row in with_questions}
    vocabularies = {RELATION_READERS[row["record_layout"]][0] for row in with_questions
                    if row["record_layout"] in RELATION_READERS}

    cur.execute(
        "SELECT d.name AS dataset, s.source_field_name, s.scheme_name, s.description FROM tbl_classification_scheme s "
        "JOIN tbl_import_dataset d ON d.import_dataset_id = s.import_dataset_id"
    )
    schemes = {tuple(row.values()) for row in cur.fetchall()}
    cur.execute(
        "SELECT relation_vocabulary, source_label, relation_name, relation_group, definition, documented_in, "
        "interpretation_note FROM tbl_relation_label"
    )
    labels = {tuple(row.values()) for row in cur.fetchall()}

    missing = sum(
        1 for s in information.classification_schemes
        if s.dataset in datasets and (s.dataset, s.field, s.name, s.description) not in schemes
    )
    for vocabulary in information.relation_vocabularies:
        if vocabulary.name in vocabularies:
            missing += sum(
                1 for entry in vocabulary.labels
                if (vocabulary.name, entry.source_label, entry.relation_name, entry.relation_group, entry.definition,
                    vocabulary.documented_in, entry.interpretation_note or vocabulary.interpretation_note)
                not in labels
            )
    return missing


def verify_normalization(conn: psycopg.Connection, information: SourceInformation | None = None) -> VerificationReport:
    """Run every check and count what the analogy tables hold. Changes nothing.

    information is the source-information configuration; where none is given,
    config/source_information.toml is read.
    """
    if information is None:
        information = load_source_information()
    report = VerificationReport()
    with conn.cursor() as cur:
        for name, query in CHECKS:
            cur.execute(query)
            report.checks.append(Check(name, next(iter(cur.fetchone().values()))))
        report.checks.append(Check(CONFIGURED_CHECK, _configured_but_not_stored(cur, information)))
        cur.execute(COUNTS_BY_DATASET)
        report.by_dataset = cur.fetchall()
        cur.execute(COUNTS_OF_MAPPINGS)
        report.mapping_files = cur.fetchall()
        cur.execute(COUNTS_BY_SCHEME)
        report.by_scheme = cur.fetchall()
        cur.execute(COUNTS_BY_VOCABULARY)
        report.by_vocabulary = cur.fetchall()
        cur.execute(TOTALS)
        report.totals = cur.fetchone()
    return report
