-- HISTORICAL. This proposal was approved on 2026-12-03, with refinements, and
-- established as migrations/0012_source_information.sql. As built, the views
-- reach an annotation through the place it names, and vw_expression_relations
-- shows every position at which an annotated term stands, not the first. See
-- README.md in this folder. The definitions in force are the migration;
-- ../database_schema.sql shows what the database holds.
--
-- analogy_gold: PROPOSED views for source-supplied classifications and
-- relation annotations, and revisions of four existing views
--
-- A proposal for examination, 2026-12-03. It has not been applied to either
-- database and it is not a migration. Nothing here exists yet.
--
-- The tables are in proposed_source_information_schema.sql. Both are
-- explained in proposed_source_information_refinement.md.
--
-- PART 1. Five new views:
--
--     vw_classification_schemes     one row for each classification scheme
--     vw_question_classifications   one row for each label given to a question
--     vw_relation_labels            one row for each relation label
--     vw_expression_relations       one row for each relation annotation, at each
--                                   place its expression stands in its origin's question
--     vw_import_fields              one row for each field of each imported file
--
-- PART 2. Four existing views, revised. Every column they have now is kept,
-- under the same name and with the same meaning. Columns are added:
--
--     vw_analogy_question_choices   + source_target_relations, stored_path, record_no
--     vw_analogy_questions          + source_classifications, classifications,
--                                     source_base_relations, choice_source_relations,
--                                     stored_path, record_no
--     vw_system_analogies           + source_shuffled_targets
--     vw_system_analogy_questions   + source_analogy_type, question_source_classifications
--
-- A view cannot be given a new column in the middle, so the four are dropped
-- and created again. No other view reads from them.
--
-- The views are ordinary SQL views and are not sorted. Each puts the columns
-- for reading first and the identifiers last. Wherever a view gathers or
-- counts two different things about one row, each is done in a step of its
-- own, so that neither multiplies the other.
--
-- A relation is written on one line as
--     terms as the annotation gives them — label, and its name where documented
--     clockwork : alarm clock — R2.3 part_of


-- =====================================================================
-- PART 1. NEW VIEWS
-- =====================================================================


-- ---------------------------------------------------------------------
-- The classification schemes: what each is, where its labels come from,
-- and how much it is used. This is the place to look for what
-- classifications there are.
-- One row for each scheme.
-- ---------------------------------------------------------------------
CREATE VIEW vw_classification_schemes AS
SELECT s.scheme_name,
       d.name AS dataset_name,
       s.source_field_name,
       s.description,
       coalesce(c.question_count, 0)         AS question_count,
       coalesce(c.label_count, 0)            AS label_count,
       coalesce(c.source_classifications, 0) AS source_classifications,
       coalesce(c.our_classifications, 0)    AS our_classifications,
       s.classification_scheme_id,
       s.import_dataset_id
FROM tbl_classification_scheme s
LEFT JOIN tbl_import_dataset d ON d.import_dataset_id = s.import_dataset_id
LEFT JOIN (
    SELECT qc.classification_scheme_id,
           count(DISTINCT qc.analogy_question_id) AS question_count,
           count(DISTINCT qc.label)               AS label_count,
           count(*) FILTER (WHERE p.provenance_kind = 'source')  AS source_classifications,
           count(*) FILTER (WHERE p.provenance_kind <> 'source') AS our_classifications
    FROM tbl_question_classification qc
    JOIN tbl_provenance p ON p.provenance_id = qc.provenance_id
    GROUP BY qc.classification_scheme_id
) c ON c.classification_scheme_id = s.classification_scheme_id;


-- ---------------------------------------------------------------------
-- The labels given to questions, for analysis in SQL.
-- One row for each row of tbl_question_classification: one label, of one
-- scheme, given to one question by one origin.
--
-- provenance_kind and agent say whose label it is: 'source' for a label the
-- question's source supplies, otherwise the person or program of ours.
-- The dataset, file and record columns are those of the question.
-- ---------------------------------------------------------------------
CREATE VIEW vw_question_classifications AS
SELECT qc.analogy_question_id,
       s.scheme_name,
       qc.label,
       p.provenance_kind,
       p.agent,
       b.content AS base_expression,
       qp.dataset_name,
       qp.split_label,
       qp.stored_path,
       qp.record_no,
       qp.original_record_id,
       s.source_field_name,
       qc.question_classification_id,
       qc.classification_scheme_id,
       qc.provenance_id,
       q.provenance_id AS question_provenance_id,
       qp.import_record_id
FROM tbl_question_classification qc
JOIN tbl_classification_scheme s ON s.classification_scheme_id = qc.classification_scheme_id
JOIN tbl_analogy_question q      ON q.analogy_question_id = qc.analogy_question_id
JOIN tbl_expression b            ON b.expression_id = q.base_expression_id
JOIN tbl_provenance p            ON p.provenance_id = qc.provenance_id
JOIN vw_provenance qp            ON qp.provenance_id = q.provenance_id;


-- ---------------------------------------------------------------------
-- The relation labels, with what their authors say of them and how often
-- each is used.
-- One row for each row of tbl_relation_label.
-- ---------------------------------------------------------------------
CREATE VIEW vw_relation_labels AS
SELECT l.relation_vocabulary,
       l.source_label,
       l.relation_name,
       l.relation_group,
       l.definition,
       coalesce(u.annotation_count, 0) AS annotation_count,
       l.documented_in,
       l.relation_label_id
FROM tbl_relation_label l
LEFT JOIN (
    SELECT relation_label_id, count(*) AS annotation_count
    FROM tbl_expression_relation
    GROUP BY relation_label_id
) u ON u.relation_label_id = l.relation_label_id;


-- ---------------------------------------------------------------------
-- Relation annotations, for analysis in SQL: the expression, the terms the
-- annotation names, the label, and where the expression stands in the
-- question of the annotation's origin.
--
-- One row for each annotation, at each place its expression stands in that
-- question. In the imported material an expression stands at one place in a
-- question, so this is one row for each annotation. An annotation whose
-- origin has no question has one row, with the question columns empty.
--
-- question_role is 'base' or 'choice'. choice_no, choice_label and
-- is_designated_correct are those of the choice.
--
-- annotated_terms are the terms as the annotation gives them, in its order.
-- term_positions says where each stands in the expression: the first
-- position at which the expression has exactly that term, or '?' where it
-- has none. '2, 1' is an annotation that names the expression's two terms
-- the other way round. The positions are found by exact comparison and are
-- ours; the annotation does not state them.
-- ---------------------------------------------------------------------
CREATE VIEW vw_expression_relations AS
SELECT er.expression_relation_id,
       e.content AS expression,
       w.question_role,
       w.choice_no,
       w.choice_label,
       w.is_designated_correct,
       er.relation_no,
       t.annotated_terms,
       l.source_label,
       l.relation_name,
       l.relation_group,
       l.relation_vocabulary,
       t.term_positions,
       coalesce(t.term_count, 0) AS term_count,
       p.provenance_kind,
       p.agent,
       p.dataset_name,
       p.split_label,
       p.stored_path,
       p.record_no,
       p.original_record_id,
       w.analogy_question_id,
       er.expression_id,
       er.relation_label_id,
       er.provenance_id,
       p.import_record_id
FROM tbl_expression_relation er
JOIN tbl_expression e     ON e.expression_id = er.expression_id
JOIN tbl_relation_label l ON l.relation_label_id = er.relation_label_id
JOIN vw_provenance p      ON p.provenance_id = er.provenance_id
LEFT JOIN (
    SELECT rt.expression_relation_id,
           count(*) AS term_count,
           string_agg(rt.term, ' : ' ORDER BY rt.term_no) AS annotated_terms,
           string_agg(coalesce(m.first_term_no::text, '?'), ', ' ORDER BY rt.term_no) AS term_positions
    FROM tbl_expression_relation_term rt
    JOIN tbl_expression_relation r ON r.expression_relation_id = rt.expression_relation_id
    LEFT JOIN (
        SELECT expression_id, term, min(term_no) AS first_term_no
        FROM tbl_expression_term
        GROUP BY expression_id, term
    ) m ON m.expression_id = r.expression_id AND m.term = rt.term
    GROUP BY rt.expression_relation_id
) t ON t.expression_relation_id = er.expression_relation_id
LEFT JOIN (
    SELECT q.provenance_id,
           q.base_expression_id AS expression_id,
           q.analogy_question_id,
           'base' AS question_role,
           NULL::integer AS choice_no,
           NULL::text    AS choice_label,
           NULL::boolean AS is_designated_correct
    FROM tbl_analogy_question q
    UNION ALL
    SELECT q.provenance_id,
           bt.target_expression_id,
           q.analogy_question_id,
           'choice',
           c.choice_no,
           c.choice_label,
           c.is_designated_correct
    FROM tbl_question_choice c
    JOIN tbl_analogy_question q ON q.analogy_question_id = c.analogy_question_id
    JOIN tbl_base_target bt     ON bt.base_target_id = c.base_target_id
) w ON w.provenance_id = er.provenance_id AND w.expression_id = er.expression_id;


-- ---------------------------------------------------------------------
-- Every field of every imported file: its name as the source writes it,
-- what kind of value it holds, and how varied the values are.
-- One row for each field of each file.
--
-- This reads the imported records as they are and interprets nothing. It
-- shows the outermost fields only: a field that holds a list or an object
-- is one row, with value_types 'array' or 'object'.
-- It is the standing check that nothing a source supplies has been
-- overlooked: a field of a newly imported file appears here at once.
-- ---------------------------------------------------------------------
CREATE VIEW vw_import_fields AS
SELECT d.name AS dataset_name,
       f.stored_path,
       f.record_layout,
       k.field_name,
       string_agg(DISTINCT jsonb_typeof(k.value), ', ') AS value_types,
       count(*) AS records_with_field,
       count(*) FILTER (WHERE k.value IN ('""'::jsonb, '[]'::jsonb, '{}'::jsonb, 'null'::jsonb)) AS empty_values,
       count(DISTINCT k.value) AS distinct_values,
       left(min(k.value::text), 120) AS example_value,
       f.import_file_id,
       f.import_dataset_id
FROM tbl_import_record r
JOIN tbl_import_file f    ON f.import_file_id = r.import_file_id
JOIN tbl_import_dataset d ON d.import_dataset_id = f.import_dataset_id
CROSS JOIN LATERAL jsonb_each(r.content) AS k(field_name, value)
GROUP BY d.name, f.stored_path, f.record_layout, k.field_name, f.import_file_id, f.import_dataset_id;


-- =====================================================================
-- PART 2. EXISTING VIEWS, REVISED
-- =====================================================================

DROP VIEW vw_system_analogy_questions;
DROP VIEW vw_system_analogies;
DROP VIEW vw_analogy_questions;
DROP VIEW vw_analogy_question_choices;


-- ---------------------------------------------------------------------
-- Questions for analysis in SQL: every choice, with its question's base.
-- One row for each answer choice.
--
-- As established by migration 0010, with three columns added:
--   source_target_relations  the relation annotations that the question's
--                            own origin gives this choice's target, one to
--                            a line
--   stored_path, record_no   the file the question's record is in, and the
--                            record's position in it
-- ---------------------------------------------------------------------
CREATE VIEW vw_analogy_question_choices AS
SELECT c.analogy_question_id,
       c.choice_no,
       c.choice_label,
       b.content AS base_expression,
       t.content AS target_expression,
       c.is_designated_correct,
       c.source_explanation,
       tr.relations AS source_target_relations,
       coalesce(x.assertions_analogous, 0)     AS assertions_analogous,
       coalesce(x.assertions_not_analogous, 0) AS assertions_not_analogous,
       x.explanations,
       p.provenance_kind,
       p.agent,
       p.dataset_name,
       p.split_label,
       p.stored_path,
       p.record_no,
       p.original_record_id,
       q.analogy_assertion_id,
       c.question_choice_id,
       c.base_target_id,
       c.base_expression_id,
       bt.target_expression_id,
       q.provenance_id,
       p.import_record_id
FROM tbl_question_choice c
JOIN tbl_analogy_question q ON q.analogy_question_id = c.analogy_question_id
JOIN tbl_base_target bt     ON bt.base_target_id = c.base_target_id
JOIN tbl_expression b       ON b.expression_id = c.base_expression_id
JOIN tbl_expression t       ON t.expression_id = bt.target_expression_id
JOIN vw_provenance p        ON p.provenance_id = q.provenance_id
LEFT JOIN (
    SELECT a.base_target_id,
           count(*) FILTER (WHERE a.is_analogous)     AS assertions_analogous,
           count(*) FILTER (WHERE NOT a.is_analogous) AS assertions_not_analogous,
           string_agg(coalesce(ap.agent, ap.provenance_kind)
                          || CASE WHEN a.is_analogous THEN ' (analogous): ' ELSE ' (not analogous): ' END
                          || a.explanation,
                      E'\n' ORDER BY a.analogy_assertion_id)
               FILTER (WHERE a.explanation IS NOT NULL) AS explanations
    FROM tbl_analogy_assertion a
    JOIN tbl_provenance ap ON ap.provenance_id = a.provenance_id
    GROUP BY a.base_target_id
) x ON x.base_target_id = c.base_target_id
LEFT JOIN (
    SELECT er.provenance_id,
           er.expression_id,
           string_agg(coalesce(rt.terms || ' — ', '') || l.source_label || coalesce(' ' || l.relation_name, ''),
                      E'\n' ORDER BY er.relation_no) AS relations
    FROM tbl_expression_relation er
    JOIN tbl_relation_label l ON l.relation_label_id = er.relation_label_id
    LEFT JOIN (
        SELECT expression_relation_id, string_agg(term, ' : ' ORDER BY term_no) AS terms
        FROM tbl_expression_relation_term
        GROUP BY expression_relation_id
    ) rt ON rt.expression_relation_id = er.expression_relation_id
    GROUP BY er.provenance_id, er.expression_id
) tr ON tr.provenance_id = q.provenance_id AND tr.expression_id = bt.target_expression_id;


-- ---------------------------------------------------------------------
-- Questions as they are read: the base, then the choices in their order,
-- one to a line, then the designated answer.
-- One row for each question, however many choices it has.
--
-- As established by migration 0010, with six columns added:
--   source_classifications   the labels the question's source supplies,
--                            one to a line: scheme, then label
--   classifications          the labels we have given it, one to a line:
--                            scheme, label, and who gave it
--   source_base_relations    the relation annotations that the question's
--                            own origin gives its base, one to a line
--   choice_source_relations  those it gives the choices' targets, one to a
--                            line, each with its choice
--   stored_path, record_no   the file the question's record is in, and the
--                            record's position in it
-- ---------------------------------------------------------------------
CREATE VIEW vw_analogy_questions AS
SELECT q.analogy_question_id,
       b.content AS base_expression,
       coalesce(s.choice_count, 0) AS choice_count,
       s.choices,
       s.designated_answer,
       s.designated_target,
       q.source_explanation,
       s.choice_source_explanations,
       x.explanations,
       k.source_classifications,
       k.classifications,
       br.relations AS source_base_relations,
       cr.relations AS choice_source_relations,
       q.analogy_assertion_id,
       p.provenance_kind,
       p.agent,
       p.dataset_name,
       p.split_label,
       p.stored_path,
       p.record_no,
       p.original_record_id,
       q.base_expression_id,
       q.provenance_id,
       p.import_record_id
FROM tbl_analogy_question q
JOIN tbl_expression b ON b.expression_id = q.base_expression_id
JOIN vw_provenance p  ON p.provenance_id = q.provenance_id
LEFT JOIN (
    SELECT c.analogy_question_id,
           count(*) AS choice_count,
           string_agg(coalesce(c.choice_label, c.choice_no::text) || '. ' || t.content,
                      E'\n' ORDER BY c.choice_no) AS choices,
           string_agg(coalesce(c.choice_label, c.choice_no::text),
                      ', ' ORDER BY c.choice_no)
               FILTER (WHERE c.is_designated_correct) AS designated_answer,
           string_agg(t.content, E'\n' ORDER BY c.choice_no)
               FILTER (WHERE c.is_designated_correct) AS designated_target,
           string_agg(coalesce(c.choice_label, c.choice_no::text) || '. ' || c.source_explanation,
                      E'\n' ORDER BY c.choice_no)
               FILTER (WHERE c.source_explanation IS NOT NULL) AS choice_source_explanations
    FROM tbl_question_choice c
    JOIN tbl_base_target bt ON bt.base_target_id = c.base_target_id
    JOIN tbl_expression t   ON t.expression_id = bt.target_expression_id
    GROUP BY c.analogy_question_id
) s ON s.analogy_question_id = q.analogy_question_id
LEFT JOIN (
    SELECT d.analogy_question_id,
           string_agg(coalesce(ap.agent, ap.provenance_kind)
                          || CASE WHEN a.is_analogous THEN ' (analogous): ' ELSE ' (not analogous): ' END
                          || a.explanation,
                      E'\n' ORDER BY a.analogy_assertion_id) AS explanations
    FROM (
        SELECT DISTINCT analogy_question_id, base_target_id
        FROM tbl_question_choice
        WHERE is_designated_correct
    ) d
    JOIN tbl_analogy_assertion a ON a.base_target_id = d.base_target_id
    JOIN tbl_provenance ap       ON ap.provenance_id = a.provenance_id
    WHERE a.explanation IS NOT NULL
    GROUP BY d.analogy_question_id
) x ON x.analogy_question_id = q.analogy_question_id
LEFT JOIN (
    SELECT qc.analogy_question_id,
           string_agg(sc.scheme_name || ': ' || qc.label,
                      E'\n' ORDER BY sc.scheme_name)
               FILTER (WHERE cp.provenance_kind = 'source') AS source_classifications,
           string_agg(sc.scheme_name || ': ' || qc.label || ' (' || cp.agent || ')',
                      E'\n' ORDER BY sc.scheme_name, qc.question_classification_id)
               FILTER (WHERE cp.provenance_kind <> 'source') AS classifications
    FROM tbl_question_classification qc
    JOIN tbl_classification_scheme sc ON sc.classification_scheme_id = qc.classification_scheme_id
    JOIN tbl_provenance cp            ON cp.provenance_id = qc.provenance_id
    GROUP BY qc.analogy_question_id
) k ON k.analogy_question_id = q.analogy_question_id
LEFT JOIN (
    SELECT er.provenance_id,
           er.expression_id,
           string_agg(coalesce(rt.terms || ' — ', '') || l.source_label || coalesce(' ' || l.relation_name, ''),
                      E'\n' ORDER BY er.relation_no) AS relations
    FROM tbl_expression_relation er
    JOIN tbl_relation_label l ON l.relation_label_id = er.relation_label_id
    LEFT JOIN (
        SELECT expression_relation_id, string_agg(term, ' : ' ORDER BY term_no) AS terms
        FROM tbl_expression_relation_term
        GROUP BY expression_relation_id
    ) rt ON rt.expression_relation_id = er.expression_relation_id
    GROUP BY er.provenance_id, er.expression_id
) br ON br.provenance_id = q.provenance_id AND br.expression_id = q.base_expression_id
LEFT JOIN (
    SELECT c.analogy_question_id,
           string_agg(coalesce(c.choice_label, c.choice_no::text) || '. '
                          || coalesce(rt.terms || ' — ', '') || l.source_label || coalesce(' ' || l.relation_name, ''),
                      E'\n' ORDER BY c.choice_no, er.relation_no) AS relations
    FROM tbl_question_choice c
    JOIN tbl_analogy_question cq    ON cq.analogy_question_id = c.analogy_question_id
    JOIN tbl_base_target bt         ON bt.base_target_id = c.base_target_id
    JOIN tbl_expression_relation er ON er.provenance_id = cq.provenance_id
                                   AND er.expression_id = bt.target_expression_id
    JOIN tbl_relation_label l       ON l.relation_label_id = er.relation_label_id
    LEFT JOIN (
        SELECT expression_relation_id, string_agg(term, ' : ' ORDER BY term_no) AS terms
        FROM tbl_expression_relation_term
        GROUP BY expression_relation_id
    ) rt ON rt.expression_relation_id = er.expression_relation_id
    GROUP BY c.analogy_question_id
) cr ON cr.analogy_question_id = q.analogy_question_id;


-- ---------------------------------------------------------------------
-- A system-level analogy in a form that can be read.
-- One row for each system-level analogy.
--
-- As established by migration 0011, with one column added:
--   source_shuffled_targets  the list that the imported record of the
--                            mapping holds in its field target_random, one
--                            term to a line, in the order given. Empty
--                            where the record has no such field.
-- The column is read from the imported record each time; it is not stored
-- a second time. In the material in hand the list holds the mapping's
-- target terms in another order. What the source made it for is not
-- documented in the material retained.
-- ---------------------------------------------------------------------
CREATE VIEW vw_system_analogies AS
SELECT sa.system_analogy_id,
       b.content AS base_system,
       t.content AS target_system,
       sa.source_analogy_type,
       coalesce(c.correspondence_count, 0) AS correspondence_count,
       c.correspondences,
       sh.source_shuffled_targets,
       coalesce(q.question_count, 0) AS question_count,
       p.provenance_kind,
       p.agent,
       p.dataset_name,
       p.source_name,
       p.stored_path,
       p.record_no,
       p.original_record_id,
       coalesce(c.correspondence_origins, 0) AS correspondence_origins,
       sa.base_expression_id,
       sa.target_expression_id,
       sa.provenance_id,
       p.import_record_id
FROM tbl_system_analogy sa
JOIN tbl_expression b ON b.expression_id = sa.base_expression_id
JOIN tbl_expression t ON t.expression_id = sa.target_expression_id
JOIN vw_provenance p  ON p.provenance_id = sa.provenance_id
LEFT JOIN (
    SELECT sc.system_analogy_id,
           count(*) AS correspondence_count,
           count(DISTINCT sc.provenance_id) AS correspondence_origins,
           string_agg(sc.correspondence_no || '. ' || cb.content || ' → ' || ct.content
                          || coalesce('   [alternatives: ' || sc.source_alternatives || ']', ''),
                      E'\n' ORDER BY sc.correspondence_no) AS correspondences
    FROM tbl_system_correspondence sc
    JOIN tbl_expression cb ON cb.expression_id = sc.base_expression_id
    JOIN tbl_expression ct ON ct.expression_id = sc.target_expression_id
    GROUP BY sc.system_analogy_id
) c ON c.system_analogy_id = sa.system_analogy_id
LEFT JOIN (
    SELECT system_analogy_id, count(*) AS question_count
    FROM tbl_system_analogy_question
    GROUP BY system_analogy_id
) q ON q.system_analogy_id = sa.system_analogy_id
LEFT JOIN LATERAL (
    SELECT string_agg(x.term, E'\n' ORDER BY x.position) AS source_shuffled_targets
    FROM tbl_import_record ir
    CROSS JOIN LATERAL jsonb_array_elements_text(
        CASE WHEN jsonb_typeof(ir.content -> 'target_random') = 'array'
             THEN ir.content -> 'target_random'
             ELSE '[]'::jsonb
        END
    ) WITH ORDINALITY AS x(term, position)
    WHERE ir.import_record_id = p.import_record_id
) sh ON true;


-- ---------------------------------------------------------------------
-- The questions derived from each system-level analogy.
-- One row for each question and system-level analogy linked in
-- tbl_system_analogy_question.
--
-- As established by migration 0011, with two columns added, so that the
-- two classifications can be read side by side without being merged:
--   source_analogy_type              the kind of analogy as the mapping's
--                                    source labels the mapping
--   question_source_classifications  the labels the question's source
--                                    supplies with the question
-- ---------------------------------------------------------------------
CREATE VIEW vw_system_analogy_questions AS
SELECT l.system_analogy_id,
       b.content AS base_system,
       t.content AS target_system,
       sa.source_analogy_type,
       q.base_expression,
       q.designated_target,
       q.choice_count,
       q.source_classifications AS question_source_classifications,
       q.dataset_name,
       q.split_label,
       lp.provenance_kind AS link_provenance_kind,
       lp.agent           AS link_agent,
       l.analogy_question_id,
       q.import_record_id,
       sa.provenance_id AS system_analogy_provenance_id,
       l.provenance_id  AS link_provenance_id
FROM tbl_system_analogy_question l
JOIN tbl_system_analogy sa  ON sa.system_analogy_id = l.system_analogy_id
JOIN tbl_expression b       ON b.expression_id = sa.base_expression_id
JOIN tbl_expression t       ON t.expression_id = sa.target_expression_id
JOIN vw_analogy_questions q ON q.analogy_question_id = l.analogy_question_id
JOIN tbl_provenance lp      ON lp.provenance_id = l.provenance_id;
