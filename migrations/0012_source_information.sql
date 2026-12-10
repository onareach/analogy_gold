-- Source-supplied classifications and relation annotations: five tables,
-- five views, and four existing views given further columns.
--
-- For what a source supplies about its questions and expressions beyond the
-- questions themselves (docs/architecture.md, section 1.1): the labels it
-- classifies its questions by, and the relations it says the terms of an
-- expression stand in.
--
--     tbl_classification_scheme     one way of classifying questions
--     tbl_question_classification   one label given to one question by one origin
--     tbl_relation_label            one label of one vocabulary of relations
--     tbl_expression_relation       one annotation: an origin says that terms of
--                                   an expression stand in a labelled relation
--     tbl_expression_relation_term  one term named by an annotation
--
--     vw_classification_schemes     one row for each classification scheme
--     vw_question_classifications   one row for each label given to a question
--     vw_relation_labels            one row for each relation label
--     vw_expression_relations       one row for each relation annotation
--     vw_import_fields              one row for each outermost field of each imported file
--
--     vw_analogy_question_choices   + source_target_relations, stored_path, record_no
--     vw_analogy_questions          + source_classifications, classifications,
--                                     source_base_relations, choice_source_relations,
--                                     stored_path, record_no
--     vw_system_analogies           + source_shuffled_targets
--     vw_system_analogy_questions   + source_analogy_type, question_source_classifications
--
-- The tables refer to the core repository of migration 0010 and to
-- tbl_import_dataset. No existing table is altered, and nothing in the
-- existing tables refers to these.
--
-- This migration creates the structures only. It puts nothing in them and
-- changes no row that exists. "analogy-gold normalize" fills them.
--
-- The definitions are those approved on 2026-12-03
-- (docs/history/proposed_source_information_schema.sql and
-- proposed_source_information_views.sql), with the refinements required by
-- the approval:
--   - an annotation names the place its expression stands at: by itself, as
--     the base of one question, or as the target of one choice;
--   - a relation label says what in its row is our reading and not the
--     authors' statement;
--   - where an annotated term stands at more than one position of its
--     expression, every position is shown and the annotation is marked.
-- docs/analogy_data_dictionary.md explains them.

BEGIN;


-- =====================================================================
-- TABLES: CLASSIFICATIONS OF QUESTIONS
-- =====================================================================


-- ---------------------------------------------------------------------
-- A classification scheme: one way of classifying questions, with its own
-- set of labels. "The school grade of a U2 question."
--
-- A scheme whose labels a source supplies names the dataset and the field
-- of its records that holds the label, as the source names the field. One
-- field of one dataset is one scheme: the field 'prefix' holds a school
-- grade in U2 and a kind of analogy in SCAN, and these are two schemes.
-- A scheme of ours names neither.
--
-- scheme_name and description are ours. The labels are not: they are in
-- tbl_question_classification, exactly as given.
-- Schemes are not related to one another. Two schemes with similar labels
-- are two schemes.
-- ---------------------------------------------------------------------
CREATE TABLE tbl_classification_scheme (
    classification_scheme_id bigint GENERATED ALWAYS AS IDENTITY,
    scheme_name              text   NOT NULL,   -- our name for the scheme: 'U2 grade'
    import_dataset_id        bigint,            -- the dataset whose records supply the labels
    source_field_name        text,              -- the field that holds the label, as the source names it: 'prefix'
    description              text,              -- what the labels say, as far as is established, and where

    CONSTRAINT tbl_classification_scheme_pkey PRIMARY KEY (classification_scheme_id),
    CONSTRAINT tbl_classification_scheme_scheme_name_key UNIQUE (scheme_name),
    CONSTRAINT tbl_classification_scheme_import_dataset_id_fkey
        FOREIGN KEY (import_dataset_id) REFERENCES tbl_import_dataset (import_dataset_id),
    CONSTRAINT tbl_classification_scheme_scheme_name_not_empty CHECK (scheme_name <> ''),
    -- A scheme names a dataset and a field together, or neither.
    CONSTRAINT tbl_classification_scheme_dataset_with_field
        CHECK ((import_dataset_id IS NULL) = (source_field_name IS NULL)),
    -- One scheme for each field of each dataset.
    CONSTRAINT tbl_classification_scheme_dataset_field_key UNIQUE (import_dataset_id, source_field_name)
);


-- ---------------------------------------------------------------------
-- A classification: one label, given to one question, under one scheme,
-- by one origin. "The source labels this question 'science'."
--
-- The origin says whose label it is. A label a source supplies has the
-- origin of the question's own imported record. A label of ours has an
-- origin of ours: a person or a program. The two are separate rows, and
-- neither replaces the other. A correction of a source's label is a second
-- row under the same scheme with our origin; the source's row stays.
--
-- label is the wording or code exactly as given. Nothing is trimmed,
-- shortened or translated.
-- ---------------------------------------------------------------------
CREATE TABLE tbl_question_classification (
    question_classification_id bigint GENERATED ALWAYS AS IDENTITY,
    analogy_question_id        bigint NOT NULL,   -- the question classified
    classification_scheme_id   bigint NOT NULL,   -- the scheme the label belongs to
    provenance_id              bigint NOT NULL,   -- who or what gives the label
    label                      text   NOT NULL,   -- the label, exactly as given: 'science', 'grade12'

    CONSTRAINT tbl_question_classification_pkey PRIMARY KEY (question_classification_id),
    CONSTRAINT tbl_question_classification_analogy_question_id_fkey
        FOREIGN KEY (analogy_question_id) REFERENCES tbl_analogy_question (analogy_question_id),
    CONSTRAINT tbl_question_classification_classification_scheme_id_fkey
        FOREIGN KEY (classification_scheme_id) REFERENCES tbl_classification_scheme (classification_scheme_id),
    CONSTRAINT tbl_question_classification_provenance_id_fkey
        FOREIGN KEY (provenance_id) REFERENCES tbl_provenance (provenance_id),
    CONSTRAINT tbl_question_classification_label_not_empty CHECK (label <> ''),
    -- One origin gives a question one label under one scheme.
    CONSTRAINT tbl_question_classification_question_scheme_origin_key
        UNIQUE (analogy_question_id, classification_scheme_id, provenance_id)
);

-- For finding the questions that have a given label.
CREATE INDEX tbl_question_classification_scheme_label_idx
    ON tbl_question_classification (classification_scheme_id, label);

CREATE INDEX tbl_question_classification_provenance_id_idx
    ON tbl_question_classification (provenance_id);


-- =====================================================================
-- TABLES: ANNOTATIONS OF RELATIONS
-- =====================================================================


-- ---------------------------------------------------------------------
-- A relation label: one label of one vocabulary of relations.
-- "E-KAR's R3.7."
--
-- relation_vocabulary says whose labels these are. A label belongs to one
-- vocabulary. Labels of different vocabularies are never the same row,
-- whatever their wording, and nothing here says that one label means the
-- same as, or falls under, another.
--
-- Three kinds of statement are kept apart:
--   source_label         the label as the source's records write it;
--   relation_name, relation_group, definition
--                        what the vocabulary's own authors say, in their
--                        wording, in the document named by documented_in.
--                        Empty where nothing is documented;
--   interpretation_note  what in this row is our reading and not the
--                        authors' statement: how the label was matched to
--                        the documented entry, and whether the label occurs
--                        in the source's records at all. Empty where
--                        nothing in the row is ours.
--
-- relation_group is one text, as the authors name the group. It is not a
-- reference to another row: there is no hierarchy of labels.
-- ---------------------------------------------------------------------
CREATE TABLE tbl_relation_label (
    relation_label_id   bigint GENERATED ALWAYS AS IDENTITY,
    relation_vocabulary text   NOT NULL,   -- whose labels these are: 'E-KAR'
    source_label        text   NOT NULL,   -- the label, as the source's records write it: 'R3.7'
    relation_name       text,              -- the name its authors give it: 'made_of'
    relation_group      text,              -- the group its authors place it in: 'R3: Intension'
    definition          text,              -- its authors' definition
    documented_in       text,              -- where the name, group and definition were taken from
    interpretation_note text,              -- what in this row is our reading, not the authors' statement

    CONSTRAINT tbl_relation_label_pkey PRIMARY KEY (relation_label_id),
    CONSTRAINT tbl_relation_label_vocabulary_label_key UNIQUE (relation_vocabulary, source_label),
    CONSTRAINT tbl_relation_label_relation_vocabulary_not_empty CHECK (relation_vocabulary <> ''),
    CONSTRAINT tbl_relation_label_source_label_not_empty CHECK (source_label <> '')
);


-- ---------------------------------------------------------------------
-- A relation annotation: one origin says that terms of one expression
-- stand in one labelled relation. "E-KAR record 8e69db-en: in the base
-- 'alarm clock : clockwork : time', clockwork and alarm clock, R2.3."
--
-- The annotation belongs to one place where the expression stands, and
-- names that place itself. Exactly one of three columns is filled:
--   analogy_question_id  the expression is the base of this question;
--   question_choice_id   the expression is the target of this choice;
--   expression_id        the expression by itself, with no question.
-- The expression is not stored a second time beside a question or a
-- choice, so an annotation cannot disagree with the place it names.
-- A question that offers the same expression as choices A and C has two
-- choices, and each is annotated in its own right.
--
-- The same expression annotated at two places, or by two origins, is
-- annotated more than once, and the annotations need not agree.
--
-- The terms the annotation names are in tbl_expression_relation_term, in
-- the order the origin gives them. An annotation with no rows there is
-- about the expression as a whole, its terms in their own order.
--
-- relation_no is the position of the annotation among those the origin
-- gives that place, counting from 1. Positions the origin leaves empty
-- are not rows, so the numbers may have gaps.
--
-- An annotation is not an assertion that two expressions are analogous,
-- and it is not a classification of a question.
-- ---------------------------------------------------------------------
CREATE TABLE tbl_expression_relation (
    expression_relation_id bigint  GENERATED ALWAYS AS IDENTITY,
    expression_id          bigint,             -- the expression annotated by itself, outside any question
    analogy_question_id    bigint,             -- or the question whose base is annotated
    question_choice_id     bigint,             -- or the choice whose target is annotated
    provenance_id          bigint  NOT NULL,   -- who or what says so
    relation_no            integer NOT NULL,   -- position among the origin's annotations of that place, from 1
    relation_label_id      bigint  NOT NULL,   -- the relation the terms are said to stand in

    CONSTRAINT tbl_expression_relation_pkey PRIMARY KEY (expression_relation_id),
    CONSTRAINT tbl_expression_relation_expression_id_fkey
        FOREIGN KEY (expression_id) REFERENCES tbl_expression (expression_id),
    CONSTRAINT tbl_expression_relation_analogy_question_id_fkey
        FOREIGN KEY (analogy_question_id) REFERENCES tbl_analogy_question (analogy_question_id),
    CONSTRAINT tbl_expression_relation_question_choice_id_fkey
        FOREIGN KEY (question_choice_id) REFERENCES tbl_question_choice (question_choice_id),
    CONSTRAINT tbl_expression_relation_provenance_id_fkey
        FOREIGN KEY (provenance_id) REFERENCES tbl_provenance (provenance_id),
    CONSTRAINT tbl_expression_relation_relation_label_id_fkey
        FOREIGN KEY (relation_label_id) REFERENCES tbl_relation_label (relation_label_id),
    CONSTRAINT tbl_expression_relation_relation_no_check CHECK (relation_no >= 1),
    -- An annotation names exactly one place.
    CONSTRAINT tbl_expression_relation_one_place
        CHECK (num_nonnulls(expression_id, analogy_question_id, question_choice_id) = 1),
    -- One origin gives one place one annotation at each position.
    CONSTRAINT tbl_expression_relation_expression_origin_no_key
        UNIQUE (expression_id, provenance_id, relation_no),
    CONSTRAINT tbl_expression_relation_question_origin_no_key
        UNIQUE (analogy_question_id, provenance_id, relation_no),
    CONSTRAINT tbl_expression_relation_choice_origin_no_key
        UNIQUE (question_choice_id, provenance_id, relation_no)
);

CREATE INDEX tbl_expression_relation_provenance_id_idx
    ON tbl_expression_relation (provenance_id);

-- For finding the annotations that use a given label.
CREATE INDEX tbl_expression_relation_relation_label_id_idx
    ON tbl_expression_relation (relation_label_id);


-- ---------------------------------------------------------------------
-- The terms an annotation names, in the order the origin gives them.
-- "clockwork", then "alarm clock".
--
-- term is the text exactly as the annotation writes it. It is not held to
-- the terms of the expression: an annotation may give the terms in another
-- order than the expression has them, may name one term or three, may name
-- a term the expression has twice, and may name a term the expression does
-- not have. vw_expression_relations shows, for each annotation, where its
-- terms stand in the expression.
-- ---------------------------------------------------------------------
CREATE TABLE tbl_expression_relation_term (
    expression_relation_id bigint  NOT NULL,
    term_no                integer NOT NULL,   -- position in the annotation, counting from 1
    term                   text    NOT NULL,   -- the term, exactly as the annotation writes it

    CONSTRAINT tbl_expression_relation_term_pkey PRIMARY KEY (expression_relation_id, term_no),
    CONSTRAINT tbl_expression_relation_term_expression_relation_id_fkey
        FOREIGN KEY (expression_relation_id) REFERENCES tbl_expression_relation (expression_relation_id),
    CONSTRAINT tbl_expression_relation_term_term_no_check CHECK (term_no >= 1)
);


-- =====================================================================
-- NEW VIEWS
-- =====================================================================
--
-- The views are ordinary SQL views and are not sorted. Each puts the
-- columns for reading first and the identifiers last. Wherever a view
-- gathers or counts two different things about one row, each is done in a
-- step of its own, so that neither multiplies the other.
--
-- A relation is written on one line as
--     terms as the annotation gives them — label, and its name where documented
--     clockwork : alarm clock — R2.3 part_of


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
-- The relation labels: the label as the source writes it, what its authors
-- say of it, what in the row is our reading, and how often it is used.
-- One row for each row of tbl_relation_label, used or not.
-- ---------------------------------------------------------------------
CREATE VIEW vw_relation_labels AS
SELECT l.relation_vocabulary,
       l.source_label,
       l.relation_name,
       l.relation_group,
       l.definition,
       coalesce(u.annotation_count, 0) AS annotation_count,
       l.documented_in,
       l.interpretation_note,
       l.relation_label_id
FROM tbl_relation_label l
LEFT JOIN (
    SELECT relation_label_id, count(*) AS annotation_count
    FROM tbl_expression_relation
    GROUP BY relation_label_id
) u ON u.relation_label_id = l.relation_label_id;


-- ---------------------------------------------------------------------
-- Relation annotations, for analysis in SQL: the expression, the terms the
-- annotation names, the label, and the place the annotation belongs to.
--
-- One row for each annotation, whatever else its expression is used for.
-- Every join is by a key of the place the annotation itself names, so an
-- annotation is never shown at a place it was not given for.
--
-- question_role is 'base' or 'choice', and empty for an annotation of an
-- expression by itself. choice_no, choice_label and is_designated_correct
-- are those of the choice annotated.
--
-- annotated_terms are the terms as the annotation gives them, in its order.
--
-- term_positions says where each annotated term stands in the expression,
-- in the annotation's order, separated by commas:
--   2            the one position at which the expression has exactly that term;
--   1 or 3       every such position, where the expression has the term more
--                than once. The source does not say which is meant;
--   ?            the expression has no such term.
-- '2, 1' is an annotation that names the expression's two terms the other
-- way round. term_positions_ambiguous is true where any term has more than
-- one possible position. The positions are found by exact comparison with
-- the expression's stored terms and are ours; the annotation does not state
-- them. They are worked out here and stored nowhere.
-- ---------------------------------------------------------------------
CREATE VIEW vw_expression_relations AS
SELECT er.expression_relation_id,
       e.content AS expression,
       CASE WHEN er.analogy_question_id IS NOT NULL THEN 'base'
            WHEN er.question_choice_id IS NOT NULL THEN 'choice'
       END AS question_role,
       c.choice_no,
       c.choice_label,
       c.is_designated_correct,
       er.relation_no,
       t.annotated_terms,
       l.source_label,
       l.relation_name,
       l.relation_group,
       l.relation_vocabulary,
       t.term_positions,
       coalesce(t.term_positions_ambiguous, false) AS term_positions_ambiguous,
       coalesce(t.term_count, 0) AS term_count,
       p.provenance_kind,
       p.agent,
       p.dataset_name,
       p.split_label,
       p.stored_path,
       p.record_no,
       p.original_record_id,
       coalesce(er.analogy_question_id, c.analogy_question_id) AS analogy_question_id,
       er.question_choice_id,
       e.expression_id,
       er.relation_label_id,
       er.provenance_id,
       p.import_record_id
FROM tbl_expression_relation er
LEFT JOIN tbl_analogy_question q ON q.analogy_question_id = er.analogy_question_id
LEFT JOIN tbl_question_choice c  ON c.question_choice_id = er.question_choice_id
LEFT JOIN tbl_base_target bt     ON bt.base_target_id = c.base_target_id
JOIN tbl_expression e            ON e.expression_id = coalesce(er.expression_id, q.base_expression_id,
                                                               bt.target_expression_id)
JOIN tbl_relation_label l        ON l.relation_label_id = er.relation_label_id
JOIN vw_provenance p             ON p.provenance_id = er.provenance_id
LEFT JOIN LATERAL (
    SELECT count(*) AS term_count,
           string_agg(m.term, ' : ' ORDER BY m.term_no) AS annotated_terms,
           string_agg(coalesce(m.positions, '?'), ', ' ORDER BY m.term_no) AS term_positions,
           bool_or(m.position_count > 1) AS term_positions_ambiguous
    FROM (
        SELECT rt.term_no,
               rt.term,
               count(et.term_no) AS position_count,
               string_agg(et.term_no::text, ' or ' ORDER BY et.term_no) AS positions
        FROM tbl_expression_relation_term rt
        LEFT JOIN tbl_expression_term et ON et.expression_id = e.expression_id AND et.term = rt.term
        WHERE rt.expression_relation_id = er.expression_relation_id
        GROUP BY rt.term_no, rt.term
    ) m
) t ON true;


-- ---------------------------------------------------------------------
-- The outermost fields of every imported file: each field's name as the
-- source writes it, what kind of value it holds, and how varied the values
-- are.
-- One row for each outermost field of each file.
--
-- This reads the imported records as they are and interprets nothing.
--
-- It lists the outermost fields ONLY. A field that holds a list or an
-- object is one row, with value_types 'array' or 'object', and nothing is
-- said of what lies inside it. E-KAR's 'relation' and 'choices' are such
-- fields. The view is therefore a first check that no field of a newly
-- imported file has been overlooked; it does not replace reading the
-- nested structures of a source, which the source-field audit requires
-- (docs/source_field_audit.md).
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
-- EXISTING VIEWS, GIVEN FURTHER COLUMNS
-- =====================================================================
--
-- Every column these four views had is kept, under the same name and with
-- the same meaning and values, and each view has the rows it had. A view
-- cannot be given a new column in the middle, so the four are dropped and
-- created again. vw_system_analogy_questions reads vw_analogy_questions;
-- no other view reads any of them.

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
--                            own origin gives this choice, one to a line.
--                            They are the annotations of this choice and
--                            of no other, even where another choice of the
--                            question offers the same expression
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
    SELECT er.question_choice_id,
           er.provenance_id,
           string_agg(coalesce(rt.terms || ' — ', '') || l.source_label || coalesce(' ' || l.relation_name, ''),
                      E'\n' ORDER BY er.relation_no) AS relations
    FROM tbl_expression_relation er
    JOIN tbl_relation_label l ON l.relation_label_id = er.relation_label_id
    LEFT JOIN LATERAL (
        SELECT string_agg(term, ' : ' ORDER BY term_no) AS terms
        FROM tbl_expression_relation_term
        WHERE expression_relation_id = er.expression_relation_id
    ) rt ON true
    WHERE er.question_choice_id IS NOT NULL
    GROUP BY er.question_choice_id, er.provenance_id
) tr ON tr.question_choice_id = c.question_choice_id AND tr.provenance_id = q.provenance_id;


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
--   choice_source_relations  those it gives the choices, one to a line,
--                            each under the choice it was given for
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
                      E'\n' ORDER BY sc.scheme_name, qc.question_classification_id)
               FILTER (WHERE cp.provenance_kind = 'source') AS source_classifications,
           string_agg(sc.scheme_name || ': ' || qc.label || ' (' || coalesce(cp.agent, cp.provenance_kind) || ')',
                      E'\n' ORDER BY sc.scheme_name, qc.question_classification_id)
               FILTER (WHERE cp.provenance_kind <> 'source') AS classifications
    FROM tbl_question_classification qc
    JOIN tbl_classification_scheme sc ON sc.classification_scheme_id = qc.classification_scheme_id
    JOIN tbl_provenance cp            ON cp.provenance_id = qc.provenance_id
    GROUP BY qc.analogy_question_id
) k ON k.analogy_question_id = q.analogy_question_id
LEFT JOIN (
    SELECT er.analogy_question_id,
           er.provenance_id,
           string_agg(coalesce(rt.terms || ' — ', '') || l.source_label || coalesce(' ' || l.relation_name, ''),
                      E'\n' ORDER BY er.relation_no) AS relations
    FROM tbl_expression_relation er
    JOIN tbl_relation_label l ON l.relation_label_id = er.relation_label_id
    LEFT JOIN LATERAL (
        SELECT string_agg(term, ' : ' ORDER BY term_no) AS terms
        FROM tbl_expression_relation_term
        WHERE expression_relation_id = er.expression_relation_id
    ) rt ON true
    WHERE er.analogy_question_id IS NOT NULL
    GROUP BY er.analogy_question_id, er.provenance_id
) br ON br.analogy_question_id = q.analogy_question_id AND br.provenance_id = q.provenance_id
LEFT JOIN (
    SELECT c.analogy_question_id,
           string_agg(coalesce(c.choice_label, c.choice_no::text) || '. '
                          || coalesce(rt.terms || ' — ', '') || l.source_label || coalesce(' ' || l.relation_name, ''),
                      E'\n' ORDER BY c.choice_no, er.relation_no) AS relations
    FROM tbl_expression_relation er
    JOIN tbl_question_choice c   ON c.question_choice_id = er.question_choice_id
    JOIN tbl_analogy_question cq ON cq.analogy_question_id = c.analogy_question_id
                                AND cq.provenance_id = er.provenance_id
    JOIN tbl_relation_label l    ON l.relation_label_id = er.relation_label_id
    LEFT JOIN LATERAL (
        SELECT string_agg(term, ' : ' ORDER BY term_no) AS terms
        FROM tbl_expression_relation_term
        WHERE expression_relation_id = er.expression_relation_id
    ) rt ON true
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


INSERT INTO tbl_schema_migrations (version, description)
VALUES ('0012_source_information', 'Source-supplied classifications and relation annotations: five tables, five views, and further columns in four existing views')
ON CONFLICT (version) DO NOTHING;

COMMIT;
