-- HISTORICAL. This proposal was approved on 2026-12-03, with refinements, and
-- established as migrations/0012_source_information.sql. As built,
-- tbl_expression_relation names the place of an annotation (a question, a
-- choice, or an expression by itself) and not only an expression, and
-- tbl_relation_label has the column interpretation_note. See README.md in
-- this folder. The definitions in force are the migration;
-- ../database_schema.sql shows what the database holds.
--
-- analogy_gold: PROPOSED tables for source-supplied classifications and
-- relation annotations
--
-- A proposal for examination, 2026-12-03. It has not been applied to either
-- database and it is not a migration. Nothing here exists yet.
--
-- The views are in proposed_source_information_views.sql. Both are explained
-- in proposed_source_information_refinement.md. The audit they answer is
-- source_field_audit.md.
--
-- Five tables. They refer to the core analogy repository (migration 0010)
-- and to tbl_import_dataset. No existing table is altered, and nothing in
-- the existing tables refers to these.
--
--     tbl_classification_scheme     one way of classifying questions
--     tbl_question_classification   one label given to one question by one origin
--     tbl_relation_label            one label of one vocabulary of relations
--     tbl_expression_relation       one annotation: an origin says that terms of
--                                   an expression stand in a labelled relation
--     tbl_expression_relation_term  one term named by an annotation
--
-- Classifications of questions and annotations of relations are kept in
-- separate tables because they are different things: the first says
-- something about a question, the second about the terms of an expression.
--
-- Names follow the conventions in architecture.md, section 2. No foreign key
-- deletes or changes anything in another table.


-- =====================================================================
-- CLASSIFICATIONS OF QUESTIONS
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
    scheme_name              text   NOT NULL,   -- our name for the scheme: 'U2 school grade'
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
-- ANNOTATIONS OF RELATIONS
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
-- source_label is the label exactly as the source writes it.
-- relation_name, relation_group and definition are what the vocabulary's
-- own authors say of the label, where they have documented it, and
-- documented_in says where. They are empty where nothing is documented.
-- relation_group is one text, as the authors name the group. It is not a
-- reference to another row: there is no hierarchy of labels.
-- ---------------------------------------------------------------------
CREATE TABLE tbl_relation_label (
    relation_label_id   bigint GENERATED ALWAYS AS IDENTITY,
    relation_vocabulary text   NOT NULL,   -- whose labels these are: 'E-KAR'
    source_label        text   NOT NULL,   -- the label, exactly as the source writes it: 'R3.7'
    relation_name       text,              -- the name its authors give it: 'made_of'
    relation_group      text,              -- the group its authors place it in: 'R3: Intension'
    definition          text,              -- its authors' definition
    documented_in       text,              -- where the name, group and definition were taken from

    CONSTRAINT tbl_relation_label_pkey PRIMARY KEY (relation_label_id),
    CONSTRAINT tbl_relation_label_vocabulary_label_key UNIQUE (relation_vocabulary, source_label),
    CONSTRAINT tbl_relation_label_relation_vocabulary_not_empty CHECK (relation_vocabulary <> ''),
    CONSTRAINT tbl_relation_label_source_label_not_empty CHECK (source_label <> '')
);


-- ---------------------------------------------------------------------
-- A relation annotation: one origin says that terms of one expression
-- stand in one labelled relation. "E-KAR record 8e69db-en: in
-- 'alarm clock : clockwork : time', clockwork and alarm clock, R2.3."
--
-- The annotation is about the expression as that origin presents it. The
-- same expression annotated in two records is annotated twice, and the two
-- need not agree.
--
-- The terms the annotation names are in tbl_expression_relation_term, in
-- the order the origin gives them. An annotation with no rows there is
-- about the expression as a whole, its terms in their own order.
--
-- relation_no is the position of the annotation among those the origin
-- gives the expression, counting from 1. Positions the origin leaves empty
-- are not rows, so the numbers may have gaps.
--
-- An annotation is not an assertion that two expressions are analogous,
-- and it is not a classification of a question.
-- ---------------------------------------------------------------------
CREATE TABLE tbl_expression_relation (
    expression_relation_id bigint  GENERATED ALWAYS AS IDENTITY,
    expression_id          bigint  NOT NULL,   -- the expression whose terms are said to be related
    provenance_id          bigint  NOT NULL,   -- who or what says so
    relation_no            integer NOT NULL,   -- position among the origin's annotations of this expression, from 1
    relation_label_id      bigint  NOT NULL,   -- the relation they are said to stand in

    CONSTRAINT tbl_expression_relation_pkey PRIMARY KEY (expression_relation_id),
    CONSTRAINT tbl_expression_relation_expression_id_fkey
        FOREIGN KEY (expression_id) REFERENCES tbl_expression (expression_id),
    CONSTRAINT tbl_expression_relation_provenance_id_fkey
        FOREIGN KEY (provenance_id) REFERENCES tbl_provenance (provenance_id),
    CONSTRAINT tbl_expression_relation_relation_label_id_fkey
        FOREIGN KEY (relation_label_id) REFERENCES tbl_relation_label (relation_label_id),
    CONSTRAINT tbl_expression_relation_relation_no_check CHECK (relation_no >= 1),
    CONSTRAINT tbl_expression_relation_expression_origin_no_key
        UNIQUE (expression_id, provenance_id, relation_no)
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
-- order than the expression has them, may name one term or three, and in
-- four imported annotations names a term the expression does not have.
-- vw_expression_relations shows, for each annotation, where its terms
-- stand in the expression.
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
