-- The core analogy repository: nine tables and nine views.
--
-- Stage 2 of the application: a common form for analogy material. This
-- migration creates the structures only. It puts nothing in them, and it
-- does not touch the four import tables or their contents. The only
-- reference to them is tbl_provenance.import_record_id.
--
--     tbl_expression             the text on either side of an analogy
--     tbl_expression_term        the terms of an expression supplied as separate terms
--     tbl_base_target            a pairing of two expressions, base then target
--     tbl_provenance             an origin: an imported record, a person, a program
--     tbl_provenance_derivation  an origin of ours and an earlier origin it drew on
--     tbl_expression_provenance  an expression acquired in its own right from an origin
--     tbl_analogy_assertion      one claim, by one origin, about one pairing
--     tbl_analogy_question       one question, with its base
--     tbl_question_choice        one answer choice of one question
--
--     vw_provenance                 one row for each origin
--     vw_analogy_assertions         one row for each assertion
--     vw_analogy_question_choices   one row for each answer choice
--     vw_analogy_questions          one row for each question
--     vw_base_targets               one row for each pairing
--     vw_analogy_directionality     one row for each two expressions with an assertion
--     vw_analogy_conflicts          one row for each direction in which claims disagree
--     vw_expression_provenance      one row for each expression and origin
--     vw_base_target_provenance     one row for each pairing and origin
--
-- The definitions are those approved on 2026-11-30
-- (docs/history/proposed_analogy_schema.sql and proposed_analogy_views.sql),
-- with one refinement decided at approval: an assertion carries the base of
-- its pairing, so that a question naming an assertion can be held to an
-- assertion about its own base. docs/analogy_data_dictionary.md explains
-- every table, column, constraint and view.
--
-- Names follow the conventions in docs/architecture.md, section 2. No foreign
-- key deletes or changes anything in another table: a row that is referred to
-- cannot be deleted.
--
-- The structures for analogous systems are a separate migration, 0011. They
-- refer to these tables. Nothing here refers to them.

BEGIN;


-- =====================================================================
-- TABLES
-- =====================================================================


-- ---------------------------------------------------------------------
-- An expression: whatever occupies one side of an analogy. A word pair, a
-- sequence of terms, a phrase, a sentence, a narrative.
-- One row for each different text. Two texts are the same expression only
-- if they are identical, character for character, capitals included.
--
-- content is:
--   for a sentence, a narrative or a single term, the text exactly as supplied;
--   for an expression supplied as separate terms, the terms joined by ' : '.
--     So that different sequences of terms never give the same text, a term
--     that could be mistaken for the joining is marked inside content:
--     a backslash in a term is written \\ and a colon that has a space, or
--     the beginning or end of the term, on each side is written \:
--     The terms themselves are kept unmarked in tbl_expression_term.
-- ---------------------------------------------------------------------
CREATE TABLE tbl_expression (
    expression_id bigint GENERATED ALWAYS AS IDENTITY,
    content       text   NOT NULL,   -- the expression as text

    CONSTRAINT tbl_expression_pkey PRIMARY KEY (expression_id),
    CONSTRAINT tbl_expression_content_not_empty CHECK (content <> '')
);

-- The same text is not stored twice. The rule is kept on a checksum of the
-- text (md5), because PostgreSQL cannot index a very long text directly.
-- What it establishes: two rows never have the same checksum, and so never
-- the same text. A different text that happened to have the checksum of a
-- stored one would be refused with an error; it would not be merged.
CREATE UNIQUE INDEX tbl_expression_content_key
    ON tbl_expression (md5(content));


-- ---------------------------------------------------------------------
-- The terms of an expression, in order, where the source supplies the
-- expression as separate terms: "beauty", "aesthete".
-- An expression that is a sentence, a narrative or a single term has no
-- rows here.
-- This records how the source divided the expression. It says nothing
-- about what the terms mean or how they are related.
-- ---------------------------------------------------------------------
CREATE TABLE tbl_expression_term (
    expression_id bigint  NOT NULL,
    term_no       integer NOT NULL,   -- position in the expression, counting from 1
    term          text    NOT NULL,   -- the term, exactly as supplied

    CONSTRAINT tbl_expression_term_pkey PRIMARY KEY (expression_id, term_no),
    CONSTRAINT tbl_expression_term_expression_id_fkey
        FOREIGN KEY (expression_id) REFERENCES tbl_expression (expression_id),
    CONSTRAINT tbl_expression_term_term_no_check CHECK (term_no >= 1)
);


-- ---------------------------------------------------------------------
-- A pairing of two expressions, in the order presented: base, then target.
-- A pairing is not a claim. It says only that the two were put together,
-- in an assertion or as an answer choice of a question.
-- The same two expressions the other way round are another pairing.
-- An expression may be paired with itself: three imported questions do so.
-- ---------------------------------------------------------------------
CREATE TABLE tbl_base_target (
    base_target_id       bigint GENERATED ALWAYS AS IDENTITY,
    base_expression_id   bigint NOT NULL,
    target_expression_id bigint NOT NULL,

    CONSTRAINT tbl_base_target_pkey PRIMARY KEY (base_target_id),
    CONSTRAINT tbl_base_target_base_expression_id_fkey
        FOREIGN KEY (base_expression_id) REFERENCES tbl_expression (expression_id),
    CONSTRAINT tbl_base_target_target_expression_id_fkey
        FOREIGN KEY (target_expression_id) REFERENCES tbl_expression (expression_id),

    -- One row for each ordered pairing, so that every claim about a pairing
    -- and every use of it as a choice meet at the same row.
    CONSTRAINT tbl_base_target_pairing_key UNIQUE (base_expression_id, target_expression_id),

    -- The pairing together with its base. It adds no rule of its own. It is
    -- what an answer choice and an assertion refer to, so that neither can
    -- name a base that is not its pairing's base.
    CONSTRAINT tbl_base_target_id_base_key UNIQUE (base_target_id, base_expression_id)
);

-- For finding the pairings in which an expression is the target.
CREATE INDEX tbl_base_target_target_expression_id_idx
    ON tbl_base_target (target_expression_id);


-- ---------------------------------------------------------------------
-- An origin: where something came from.
--
--     'source'     taken from an imported record, as the source supplied it
--     'authored'   written, revised or judged by a person
--     'generated'  produced by a program or a model
--
-- A 'source' origin names its imported record, and through it the file,
-- the dataset and the source. Nothing about them is copied here.
-- Anything not 'source' is ours, and names who or what produced it.
-- An origin of ours stands for one act: one person's writing or judging,
-- one run or one call of a program.
-- ---------------------------------------------------------------------
CREATE TABLE tbl_provenance (
    provenance_id    bigint GENERATED ALWAYS AS IDENTITY,
    provenance_kind  text   NOT NULL,
    import_record_id bigint,   -- the imported record, for a 'source' origin
    agent            text,     -- the person, program or model responsible
    description      text,     -- what was done, in a sentence
    recorded_at      timestamptz NOT NULL DEFAULT now(),

    CONSTRAINT tbl_provenance_pkey PRIMARY KEY (provenance_id),
    CONSTRAINT tbl_provenance_import_record_id_fkey
        FOREIGN KEY (import_record_id) REFERENCES tbl_import_record (import_record_id),

    CONSTRAINT tbl_provenance_kind_check
        CHECK (provenance_kind IN ('source', 'authored', 'generated')),
    -- A 'source' origin has an imported record; no other kind has one.
    CONSTRAINT tbl_provenance_source_has_record
        CHECK ((provenance_kind = 'source') = (import_record_id IS NOT NULL)),
    -- Whatever did not come from a source says who or what produced it.
    CONSTRAINT tbl_provenance_ours_has_agent
        CHECK (provenance_kind = 'source' OR agent IS NOT NULL),
    -- One origin for each imported record.
    CONSTRAINT tbl_provenance_import_record_id_key UNIQUE (import_record_id)
);


-- ---------------------------------------------------------------------
-- What an origin of ours drew on: the particular earlier origins whose
-- material was used, where that is known.
-- An analogy constructed from two expressions taken from two records has
-- two rows here. A judgment has one: the origin of what it judges.
-- ---------------------------------------------------------------------
CREATE TABLE tbl_provenance_derivation (
    provenance_id              bigint NOT NULL,   -- the origin that drew on earlier material
    derived_from_provenance_id bigint NOT NULL,   -- the earlier origin it drew on

    CONSTRAINT tbl_provenance_derivation_pkey
        PRIMARY KEY (provenance_id, derived_from_provenance_id),
    CONSTRAINT tbl_provenance_derivation_provenance_id_fkey
        FOREIGN KEY (provenance_id) REFERENCES tbl_provenance (provenance_id),
    CONSTRAINT tbl_provenance_derivation_derived_from_provenance_id_fkey
        FOREIGN KEY (derived_from_provenance_id) REFERENCES tbl_provenance (provenance_id),
    CONSTRAINT tbl_provenance_derivation_not_from_itself
        CHECK (provenance_id <> derived_from_provenance_id)
);

-- For finding everything that drew on a given origin.
CREATE INDEX tbl_provenance_derivation_derived_from_provenance_id_idx
    ON tbl_provenance_derivation (derived_from_provenance_id);


-- ---------------------------------------------------------------------
-- An expression acquired in its own right from an origin, before or apart
-- from any analogy or question: a pair listed in a knowledge base, an
-- expression somebody writes down.
-- An expression that an origin supplies only as part of a question or an
-- assertion has no row here. That occurrence is already recorded by the
-- question or the assertion, and vw_expression_provenance shows both kinds.
-- ---------------------------------------------------------------------
CREATE TABLE tbl_expression_provenance (
    expression_id bigint NOT NULL,
    provenance_id bigint NOT NULL,

    CONSTRAINT tbl_expression_provenance_pkey PRIMARY KEY (expression_id, provenance_id),
    CONSTRAINT tbl_expression_provenance_expression_id_fkey
        FOREIGN KEY (expression_id) REFERENCES tbl_expression (expression_id),
    CONSTRAINT tbl_expression_provenance_provenance_id_fkey
        FOREIGN KEY (provenance_id) REFERENCES tbl_provenance (provenance_id)
);

-- For finding the expressions an origin supplied.
CREATE INDEX tbl_expression_provenance_provenance_id_idx
    ON tbl_expression_provenance (provenance_id);


-- ---------------------------------------------------------------------
-- An assertion: one claim, made by one origin, about one pairing.
-- "Source 1 says that A:B is analogous to C:D."
-- Any number of claims may be made about the same pairing, by different
-- origins or by the same one, and they may disagree. Each claim is its own
-- row. None replaces another.
--
-- is_bidirectional describes what the origin says about direction:
--     true   the claim is stated to hold in both directions
--     false  the claim is stated for the presented direction in particular,
--            for instance because the origin finds it apt for explanation
--            that way round. This is not a denial of the other direction.
--     empty  nothing is stated about the other direction
-- A denial of the other direction is a claim in its own right: a second
-- row, on the reverse pairing, with is_analogous false.
--
-- source_explanation is what a source supplies with its claim.
-- explanation is what we develop: its author is this row's origin.
--
-- base_expression_id is the base of the pairing, repeated here. The first
-- foreign key below holds it to the pairing, so it cannot differ from the
-- pairing's base. It is what a question refers to when it names the
-- assertion it was built on, so that the assertion cannot be about another
-- base than the question's.
-- ---------------------------------------------------------------------
CREATE TABLE tbl_analogy_assertion (
    analogy_assertion_id bigint  GENERATED ALWAYS AS IDENTITY,
    base_target_id       bigint  NOT NULL,   -- the pairing the claim is about
    base_expression_id   bigint  NOT NULL,   -- the base of that pairing
    provenance_id        bigint  NOT NULL,   -- who or what makes the claim
    is_analogous         boolean NOT NULL,   -- true: analogous.  false: not analogous
    is_bidirectional     boolean,            -- see above
    source_explanation   text,               -- explanation supplied by the source of the claim
    explanation          text,               -- explanation developed by us

    CONSTRAINT tbl_analogy_assertion_pkey PRIMARY KEY (analogy_assertion_id),
    CONSTRAINT tbl_analogy_assertion_pairing_base_fkey
        FOREIGN KEY (base_target_id, base_expression_id)
        REFERENCES tbl_base_target (base_target_id, base_expression_id),
    CONSTRAINT tbl_analogy_assertion_provenance_id_fkey
        FOREIGN KEY (provenance_id) REFERENCES tbl_provenance (provenance_id),

    -- The assertion together with its base. It adds no rule of its own. It
    -- is what a question refers to.
    CONSTRAINT tbl_analogy_assertion_id_base_key UNIQUE (analogy_assertion_id, base_expression_id)
);

CREATE INDEX tbl_analogy_assertion_base_target_id_idx
    ON tbl_analogy_assertion (base_target_id);

CREATE INDEX tbl_analogy_assertion_provenance_id_idx
    ON tbl_analogy_assertion (provenance_id);


-- ---------------------------------------------------------------------
-- A question: one multiple-choice question, kept as one unit, with its
-- base. Its choices are in tbl_question_choice.
-- The same question found in two sources is two rows, one for each.
--
-- A question need not name an assertion. Where it names the assertion it
-- was built on, the second foreign key below requires that assertion to be
-- about a pairing with the question's own base. Nothing else is required
-- of the assertion.
-- ---------------------------------------------------------------------
CREATE TABLE tbl_analogy_question (
    analogy_question_id  bigint GENERATED ALWAYS AS IDENTITY,
    provenance_id        bigint NOT NULL,   -- where the question came from
    base_expression_id   bigint NOT NULL,   -- the base the question asks about
    analogy_assertion_id bigint,            -- the assertion the question was built on, where there is one
    source_explanation   text,              -- explanation supplied by the source with the question

    CONSTRAINT tbl_analogy_question_pkey PRIMARY KEY (analogy_question_id),
    CONSTRAINT tbl_analogy_question_provenance_id_fkey
        FOREIGN KEY (provenance_id) REFERENCES tbl_provenance (provenance_id),
    CONSTRAINT tbl_analogy_question_base_expression_id_fkey
        FOREIGN KEY (base_expression_id) REFERENCES tbl_expression (expression_id),
    CONSTRAINT tbl_analogy_question_assertion_base_fkey
        FOREIGN KEY (analogy_assertion_id, base_expression_id)
        REFERENCES tbl_analogy_assertion (analogy_assertion_id, base_expression_id),

    -- The question together with its base. It adds no rule of its own. It
    -- is what an answer choice refers to.
    CONSTRAINT tbl_analogy_question_id_base_key UNIQUE (analogy_question_id, base_expression_id)
);

CREATE INDEX tbl_analogy_question_provenance_id_idx
    ON tbl_analogy_question (provenance_id);

CREATE INDEX tbl_analogy_question_base_expression_id_idx
    ON tbl_analogy_question (base_expression_id);

-- For finding the questions built on an assertion.
CREATE INDEX tbl_analogy_question_analogy_assertion_id_idx
    ON tbl_analogy_question (analogy_assertion_id);


-- ---------------------------------------------------------------------
-- An answer choice: one of the possible targets offered by a question, in
-- its original position, with the answer the question's origin designates.
-- A choice marked incorrect is a fact about this question only. It is not
-- a claim that the two expressions are not analogous.
-- There is no limit on the number of choices: one imported question has 153.
--
-- base_expression_id is the question's base, repeated here so that the two
-- foreign keys below can hold the choice to it:
--     the first says the base is the base of this choice's question;
--     the second says the base is the base of this choice's pairing.
-- Together: every pairing among a question's choices has the question's base.
-- ---------------------------------------------------------------------
CREATE TABLE tbl_question_choice (
    question_choice_id    bigint  GENERATED ALWAYS AS IDENTITY,
    analogy_question_id   bigint  NOT NULL,
    choice_no             integer NOT NULL,   -- position among the choices, counting from 1
    choice_label          text,               -- the label the source gives the choice: 'A', 'B'
    base_target_id        bigint  NOT NULL,   -- the question's base paired with this choice's target
    base_expression_id    bigint  NOT NULL,   -- the question's base
    is_designated_correct boolean,            -- true: the designated answer.  false: not the answer
                                              -- empty: the origin designates nothing
    source_explanation    text,               -- explanation supplied by the source for this choice

    CONSTRAINT tbl_question_choice_pkey PRIMARY KEY (question_choice_id),
    CONSTRAINT tbl_question_choice_question_base_fkey
        FOREIGN KEY (analogy_question_id, base_expression_id)
        REFERENCES tbl_analogy_question (analogy_question_id, base_expression_id),
    CONSTRAINT tbl_question_choice_pairing_base_fkey
        FOREIGN KEY (base_target_id, base_expression_id)
        REFERENCES tbl_base_target (base_target_id, base_expression_id),

    CONSTRAINT tbl_question_choice_question_choice_no_key UNIQUE (analogy_question_id, choice_no),
    CONSTRAINT tbl_question_choice_choice_no_check CHECK (choice_no >= 1)
);

CREATE INDEX tbl_question_choice_base_target_id_idx
    ON tbl_question_choice (base_target_id);


-- =====================================================================
-- VIEWS
--
-- Ordinary views: they store nothing. None is sorted. Each puts the columns
-- for reading first and the identifiers last. Values are shown as stored;
-- config/psqlrc lays them out for reading at a terminal.
--
-- Wherever a view counts two different things about one row, each count is
-- made in a step of its own, so that neither multiplies the other.
-- =====================================================================


-- ---------------------------------------------------------------------
-- Every origin, with the imported record, dataset and source it names,
-- and the earlier origins it drew on.
-- The other views take their provenance columns from this one.
-- One row for each row of tbl_provenance, however many origins it drew on:
-- those are gathered into derived_from, one to a line.
-- ---------------------------------------------------------------------
CREATE VIEW vw_provenance AS
SELECT p.provenance_id,
       p.provenance_kind,
       p.agent,
       r.dataset_name,
       r.source_name,
       r.split_label,
       r.stored_path,
       r.record_no,
       r.original_record_id,
       p.description,
       p.recorded_at,
       coalesce(d.derived_from_count, 0) AS derived_from_count,
       d.derived_from,
       p.import_record_id
FROM tbl_provenance p
LEFT JOIN vw_import_records r ON r.import_record_id = p.import_record_id
LEFT JOIN (
    SELECT pd.provenance_id,
           count(*) AS derived_from_count,
           string_agg(
               CASE WHEN e.provenance_kind = 'source'
                    THEN er.dataset_name || ', import record ' || e.import_record_id
                    ELSE e.provenance_kind || ', ' || e.agent
               END || ' (provenance ' || e.provenance_id || ')',
               E'\n' ORDER BY e.provenance_id) AS derived_from
    FROM tbl_provenance_derivation pd
    JOIN tbl_provenance e          ON e.provenance_id = pd.derived_from_provenance_id
    LEFT JOIN vw_import_records er ON er.import_record_id = e.import_record_id
    GROUP BY pd.provenance_id
) d ON d.provenance_id = p.provenance_id;


-- ---------------------------------------------------------------------
-- Assertions as they are read: base, target, what is claimed, by whom,
-- with both kinds of explanation.
-- One row for each assertion. Two claims about one pairing are two rows,
-- whether or not they come from the same origin.
-- ---------------------------------------------------------------------
CREATE VIEW vw_analogy_assertions AS
SELECT a.analogy_assertion_id,
       b.content AS base_expression,
       t.content AS target_expression,
       CASE WHEN a.is_analogous THEN 'analogous' ELSE 'not analogous' END AS asserted,
       CASE WHEN a.is_bidirectional IS NULL THEN 'unspecified'
            WHEN a.is_bidirectional THEN 'both directions'
            ELSE 'this direction in particular'
       END AS directionality,
       a.source_explanation,
       a.explanation,
       p.provenance_kind,
       p.agent,
       p.dataset_name,
       p.source_name,
       p.original_record_id,
       p.derived_from,
       a.is_analogous,
       a.is_bidirectional,
       a.base_target_id,
       a.base_expression_id,
       bt.target_expression_id,
       a.provenance_id,
       p.import_record_id
FROM tbl_analogy_assertion a
JOIN tbl_base_target bt ON bt.base_target_id = a.base_target_id
JOIN tbl_expression b   ON b.expression_id = bt.base_expression_id
JOIN tbl_expression t   ON t.expression_id = bt.target_expression_id
JOIN vw_provenance p    ON p.provenance_id = a.provenance_id;


-- ---------------------------------------------------------------------
-- Questions for analysis in SQL: every choice, with its question's base.
-- One row for each answer choice.
--
-- is_designated_correct is the designation of the question's origin.
-- assertions_analogous and assertions_not_analogous count the claims made
-- by anyone about the choice's pairing. The two are different things and
-- are shown side by side.
-- source_explanation is what the source supplies for the choice.
-- explanations gathers what we have developed about the choice's pairing,
-- one to a line, each with its author and what the author claims.
-- ---------------------------------------------------------------------
CREATE VIEW vw_analogy_question_choices AS
SELECT c.analogy_question_id,
       c.choice_no,
       c.choice_label,
       b.content AS base_expression,
       t.content AS target_expression,
       c.is_designated_correct,
       c.source_explanation,
       coalesce(x.assertions_analogous, 0)     AS assertions_analogous,
       coalesce(x.assertions_not_analogous, 0) AS assertions_not_analogous,
       x.explanations,
       p.provenance_kind,
       p.agent,
       p.dataset_name,
       p.split_label,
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
) x ON x.base_target_id = c.base_target_id;


-- ---------------------------------------------------------------------
-- Questions as they are read: the base, then the choices in their order,
-- one to a line, then the designated answer.
-- One row for each question, however many choices it has.
--
-- source_explanation is what the source supplies with the question.
-- choice_source_explanations gathers what it supplies with the choices.
-- explanations gathers what we have developed about the question's base
-- paired with its designated answer, one to a line, each with its author
-- and what the author claims.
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
       q.analogy_assertion_id,
       p.provenance_kind,
       p.agent,
       p.dataset_name,
       p.split_label,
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
) x ON x.analogy_question_id = q.analogy_question_id;


-- ---------------------------------------------------------------------
-- Every known target of every base, with what is known of each pairing:
-- how many assertions call it analogous or not, and how often it has been
-- offered as an answer choice and designated correct or incorrect.
-- One row for each pairing.
-- ---------------------------------------------------------------------
CREATE VIEW vw_base_targets AS
SELECT bt.base_target_id,
       b.content AS base_expression,
       t.content AS target_expression,
       coalesce(a.assertions_analogous, 0)       AS assertions_analogous,
       coalesce(a.assertions_not_analogous, 0)   AS assertions_not_analogous,
       coalesce(c.times_offered_as_choice, 0)    AS times_offered_as_choice,
       coalesce(c.times_designated_correct, 0)   AS times_designated_correct,
       coalesce(c.times_designated_incorrect, 0) AS times_designated_incorrect,
       r.base_target_id AS reverse_base_target_id,
       bt.base_expression_id,
       bt.target_expression_id
FROM tbl_base_target bt
JOIN tbl_expression b ON b.expression_id = bt.base_expression_id
JOIN tbl_expression t ON t.expression_id = bt.target_expression_id
LEFT JOIN (
    SELECT base_target_id,
           count(*) FILTER (WHERE is_analogous)     AS assertions_analogous,
           count(*) FILTER (WHERE NOT is_analogous) AS assertions_not_analogous
    FROM tbl_analogy_assertion
    GROUP BY base_target_id
) a ON a.base_target_id = bt.base_target_id
LEFT JOIN (
    SELECT base_target_id,
           count(*) AS times_offered_as_choice,
           count(*) FILTER (WHERE is_designated_correct)     AS times_designated_correct,
           count(*) FILTER (WHERE NOT is_designated_correct) AS times_designated_incorrect
    FROM tbl_question_choice
    GROUP BY base_target_id
) c ON c.base_target_id = bt.base_target_id
LEFT JOIN tbl_base_target r
       ON r.base_expression_id = bt.target_expression_id
      AND r.target_expression_id = bt.base_expression_id;


-- ---------------------------------------------------------------------
-- Assertions by direction. For any two expressions about which there is at
-- least one assertion: how many assertions present them one way round, how
-- many the other way round, and how many are stated to hold both ways.
-- One row for each two expressions, whichever way round they were presented.
-- "First" is the expression with the lower identifier. It means nothing more.
-- Every assertion is counted in exactly one of the six columns that follow
-- the expressions.
-- stated_for_one_direction counts the assertions whose origin states its
-- claim for the presented direction in particular. They are among the
-- assertions already counted. They are not denials of the other direction.
-- ---------------------------------------------------------------------
CREATE VIEW vw_analogy_directionality AS
SELECT f.content AS first_expression,
       s.content AS second_expression,
       x.first_to_second_analogous,
       x.first_to_second_not_analogous,
       x.second_to_first_analogous,
       x.second_to_first_not_analogous,
       x.both_directions_analogous,
       x.both_directions_not_analogous,
       x.stated_for_one_direction,
       x.assertions,
       x.first_expression_id,
       x.second_expression_id
FROM (
    SELECT least(bt.base_expression_id, bt.target_expression_id)    AS first_expression_id,
           greatest(bt.base_expression_id, bt.target_expression_id) AS second_expression_id,
           count(*) FILTER (WHERE a.is_bidirectional IS NOT TRUE AND a.is_analogous
                              AND bt.base_expression_id <= bt.target_expression_id) AS first_to_second_analogous,
           count(*) FILTER (WHERE a.is_bidirectional IS NOT TRUE AND NOT a.is_analogous
                              AND bt.base_expression_id <= bt.target_expression_id) AS first_to_second_not_analogous,
           count(*) FILTER (WHERE a.is_bidirectional IS NOT TRUE AND a.is_analogous
                              AND bt.base_expression_id > bt.target_expression_id)  AS second_to_first_analogous,
           count(*) FILTER (WHERE a.is_bidirectional IS NOT TRUE AND NOT a.is_analogous
                              AND bt.base_expression_id > bt.target_expression_id)  AS second_to_first_not_analogous,
           count(*) FILTER (WHERE a.is_bidirectional AND a.is_analogous)            AS both_directions_analogous,
           count(*) FILTER (WHERE a.is_bidirectional AND NOT a.is_analogous)        AS both_directions_not_analogous,
           count(*) FILTER (WHERE a.is_bidirectional = false)                       AS stated_for_one_direction,
           count(*) AS assertions
    FROM tbl_analogy_assertion a
    JOIN tbl_base_target bt ON bt.base_target_id = a.base_target_id
    GROUP BY 1, 2
) x
JOIN tbl_expression f ON f.expression_id = x.first_expression_id
JOIN tbl_expression s ON s.expression_id = x.second_expression_id;


-- ---------------------------------------------------------------------
-- Contradictory assertions: a base and a target, in that direction, which
-- at least one assertion calls analogous and at least one calls not
-- analogous.
-- One row for each such direction.
--
-- An assertion bears on a direction in one of two ways only:
--     it was presented in that direction;
--     it was presented in the other direction and stated to hold both ways.
-- Nothing else is inferred. An assertion stated for one direction in
-- particular, or silent about the other direction, bears on its own
-- direction and is not counted against the other. The other direction is
-- contradicted only by an assertion that actually says so.
--
-- Answer designations are not counted as claims. A choice marked incorrect
-- in a question is not an assertion. The last two counts show how the
-- pairing has fared as an answer choice, for information.
-- ---------------------------------------------------------------------
CREATE VIEW vw_analogy_conflicts AS
WITH claim AS (
    SELECT bt.base_expression_id, bt.target_expression_id, a.is_analogous,
           false AS from_reverse_direction
    FROM tbl_analogy_assertion a
    JOIN tbl_base_target bt ON bt.base_target_id = a.base_target_id
    UNION ALL
    SELECT bt.target_expression_id, bt.base_expression_id, a.is_analogous, true
    FROM tbl_analogy_assertion a
    JOIN tbl_base_target bt ON bt.base_target_id = a.base_target_id
    WHERE a.is_bidirectional
      AND bt.base_expression_id <> bt.target_expression_id
),
conflict AS (
    SELECT base_expression_id,
           target_expression_id,
           count(*) FILTER (WHERE is_analogous)          AS claims_analogous,
           count(*) FILTER (WHERE NOT is_analogous)      AS claims_not_analogous,
           count(*) FILTER (WHERE from_reverse_direction) AS claims_from_reverse_direction
    FROM claim
    GROUP BY base_expression_id, target_expression_id
    HAVING bool_or(is_analogous) AND bool_or(NOT is_analogous)
)
SELECT b.content AS base_expression,
       t.content AS target_expression,
       k.claims_analogous,
       k.claims_not_analogous,
       k.claims_from_reverse_direction,
       coalesce(c.times_designated_correct, 0)   AS times_designated_correct,
       coalesce(c.times_designated_incorrect, 0) AS times_designated_incorrect,
       bt.base_target_id,
       k.base_expression_id,
       k.target_expression_id
FROM conflict k
JOIN tbl_expression b ON b.expression_id = k.base_expression_id
JOIN tbl_expression t ON t.expression_id = k.target_expression_id
LEFT JOIN tbl_base_target bt
       ON bt.base_expression_id = k.base_expression_id
      AND bt.target_expression_id = k.target_expression_id
LEFT JOIN (
    SELECT base_target_id,
           count(*) FILTER (WHERE is_designated_correct)     AS times_designated_correct,
           count(*) FILTER (WHERE NOT is_designated_correct) AS times_designated_incorrect
    FROM tbl_question_choice
    GROUP BY base_target_id
) c ON c.base_target_id = bt.base_target_id;


-- ---------------------------------------------------------------------
-- Where each expression comes from: every origin that supplied it in its
-- own right, and every origin whose questions or assertions use it.
-- One row for each expression and origin, whichever way the origin has it.
-- An origin that both supplied the expression directly and uses it in a
-- question is still one row: directly_recorded is true and the counts say
-- the rest.
-- An expression with five origins has five rows, so count expressions with
-- count(DISTINCT expression_id).
-- ---------------------------------------------------------------------
CREATE VIEW vw_expression_provenance AS
SELECT e.expression_id,
       e.content AS expression,
       o.directly_recorded,
       o.occurs_as_base,
       o.occurs_as_target,
       o.questions,
       o.assertions,
       p.provenance_kind,
       p.agent,
       p.dataset_name,
       p.source_name,
       p.original_record_id,
       o.provenance_id,
       p.import_record_id
FROM (
    SELECT expression_id,
           provenance_id,
           bool_or(how = 'direct') AS directly_recorded,
           bool_or(how = 'base')   AS occurs_as_base,
           bool_or(how = 'target') AS occurs_as_target,
           count(DISTINCT analogy_question_id)  AS questions,
           count(DISTINCT analogy_assertion_id) AS assertions
    FROM (
        SELECT ep.expression_id, ep.provenance_id, 'direct' AS how,
               NULL::bigint AS analogy_question_id, NULL::bigint AS analogy_assertion_id
        FROM tbl_expression_provenance ep
        UNION ALL
        SELECT q.base_expression_id, q.provenance_id, 'base',
               q.analogy_question_id, NULL::bigint
        FROM tbl_analogy_question q
        UNION ALL
        SELECT bt.target_expression_id, q.provenance_id, 'target',
               q.analogy_question_id, NULL::bigint
        FROM tbl_question_choice c
        JOIN tbl_analogy_question q ON q.analogy_question_id = c.analogy_question_id
        JOIN tbl_base_target bt     ON bt.base_target_id = c.base_target_id
        UNION ALL
        SELECT bt.base_expression_id, a.provenance_id, 'base',
               NULL::bigint, a.analogy_assertion_id
        FROM tbl_analogy_assertion a
        JOIN tbl_base_target bt ON bt.base_target_id = a.base_target_id
        UNION ALL
        SELECT bt.target_expression_id, a.provenance_id, 'target',
               NULL::bigint, a.analogy_assertion_id
        FROM tbl_analogy_assertion a
        JOIN tbl_base_target bt ON bt.base_target_id = a.base_target_id
    ) occurrence
    GROUP BY expression_id, provenance_id
) o
JOIN tbl_expression e ON e.expression_id = o.expression_id
JOIN vw_provenance p  ON p.provenance_id = o.provenance_id;


-- ---------------------------------------------------------------------
-- Where each pairing occurs, and what each origin does with it: offers it
-- as an answer choice, designates it correct or incorrect, or makes
-- assertions about it.
-- One row for each pairing and origin. The assertions are counted, not
-- merged: an origin with two claims about a pairing shows 2, and the
-- claims themselves are in vw_analogy_assertions.
-- Count pairings with count(DISTINCT base_target_id).
-- ---------------------------------------------------------------------
CREATE VIEW vw_base_target_provenance AS
SELECT o.base_target_id,
       b.content AS base_expression,
       t.content AS target_expression,
       o.times_offered_as_choice,
       o.times_designated_correct,
       o.times_designated_incorrect,
       o.assertions_analogous,
       o.assertions_not_analogous,
       p.provenance_kind,
       p.agent,
       p.dataset_name,
       p.source_name,
       p.original_record_id,
       bt.base_expression_id,
       bt.target_expression_id,
       o.provenance_id,
       p.import_record_id
FROM (
    SELECT base_target_id,
           provenance_id,
           count(*) FILTER (WHERE is_choice) AS times_offered_as_choice,
           count(*) FILTER (WHERE is_choice AND is_designated_correct)     AS times_designated_correct,
           count(*) FILTER (WHERE is_choice AND NOT is_designated_correct) AS times_designated_incorrect,
           count(*) FILTER (WHERE NOT is_choice AND is_analogous)          AS assertions_analogous,
           count(*) FILTER (WHERE NOT is_choice AND NOT is_analogous)      AS assertions_not_analogous
    FROM (
        SELECT c.base_target_id, q.provenance_id, true AS is_choice,
               c.is_designated_correct, NULL::boolean AS is_analogous
        FROM tbl_question_choice c
        JOIN tbl_analogy_question q ON q.analogy_question_id = c.analogy_question_id
        UNION ALL
        SELECT a.base_target_id, a.provenance_id, false, NULL::boolean, a.is_analogous
        FROM tbl_analogy_assertion a
    ) occurrence
    GROUP BY base_target_id, provenance_id
) o
JOIN tbl_base_target bt ON bt.base_target_id = o.base_target_id
JOIN tbl_expression b   ON b.expression_id = bt.base_expression_id
JOIN tbl_expression t   ON t.expression_id = bt.target_expression_id
JOIN vw_provenance p    ON p.provenance_id = o.provenance_id;


INSERT INTO tbl_schema_migrations (version, description)
VALUES ('0010_analogy_core', 'The core analogy repository: nine tables and nine views for expressions, pairings, origins, assertions, questions and answer choices')
ON CONFLICT (version) DO NOTHING;

COMMIT;
