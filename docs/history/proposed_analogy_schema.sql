-- HISTORICAL. This proposal was approved on 2026-11-30 and established as
-- migrations/0010_analogy_core.sql (Part 1) and 0011_analogy_systems.sql
-- (Part 2), with one refinement decided at approval: an assertion carries
-- the base of its pairing. See README.md in this folder. The definitions in
-- force are the migrations; ../database_schema.sql shows what the database
-- holds.
--
-- analogy_gold: PROPOSED tables for analogical assertions and questions
--
-- A proposal for examination, revised 2026-11-26. It has not been applied to
-- either database and it is not a migration. Nothing here exists yet.
--
-- Explained in proposed_analogy_data_dictionary.md. The views are in
-- proposed_analogy_views.sql.
--
-- PART 1. The core analogy repository (Priority 1). Nine tables:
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
-- PART 2. Supporting structures for analogous systems (Priority 2). Three tables:
--
--     tbl_system_analogy           one mapping between two systems, from one origin
--     tbl_system_correspondence    one correspondence between two phenomena in a mapping
--     tbl_system_analogy_question  a question derived from a mapping
--
-- Part 2 refers to Part 1. Nothing in Part 1 refers to Part 2, so Part 1 can
-- be established and used without it.
--
-- The four import tables are not changed. The only reference to them is
-- tbl_provenance.import_record_id.
--
-- Names follow the conventions in architecture.md, section 2. No foreign key
-- deletes or changes anything in another table: a row that is referred to
-- cannot be deleted.


-- =====================================================================
-- PART 1. THE CORE ANALOGY REPOSITORY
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
    -- what an answer choice refers to, so that a choice cannot name a
    -- pairing whose base is not its question's base.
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
-- ---------------------------------------------------------------------
CREATE TABLE tbl_analogy_assertion (
    analogy_assertion_id bigint  GENERATED ALWAYS AS IDENTITY,
    base_target_id       bigint  NOT NULL,   -- the pairing the claim is about
    provenance_id        bigint  NOT NULL,   -- who or what makes the claim
    is_analogous         boolean NOT NULL,   -- true: analogous.  false: not analogous
    is_bidirectional     boolean,            -- see above
    source_explanation   text,               -- explanation supplied by the source of the claim
    explanation          text,               -- explanation developed by us

    CONSTRAINT tbl_analogy_assertion_pkey PRIMARY KEY (analogy_assertion_id),
    CONSTRAINT tbl_analogy_assertion_base_target_id_fkey
        FOREIGN KEY (base_target_id) REFERENCES tbl_base_target (base_target_id),
    CONSTRAINT tbl_analogy_assertion_provenance_id_fkey
        FOREIGN KEY (provenance_id) REFERENCES tbl_provenance (provenance_id)
);

CREATE INDEX tbl_analogy_assertion_base_target_id_idx
    ON tbl_analogy_assertion (base_target_id);

CREATE INDEX tbl_analogy_assertion_provenance_id_idx
    ON tbl_analogy_assertion (provenance_id);


-- ---------------------------------------------------------------------
-- A question: one multiple-choice question, kept as one unit, with its
-- base. Its choices are in tbl_question_choice.
-- The same question found in two sources is two rows, one for each.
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
    CONSTRAINT tbl_analogy_question_analogy_assertion_id_fkey
        FOREIGN KEY (analogy_assertion_id) REFERENCES tbl_analogy_assertion (analogy_assertion_id),

    -- The question together with its base. It adds no rule of its own. It
    -- is what an answer choice refers to.
    CONSTRAINT tbl_analogy_question_id_base_key UNIQUE (analogy_question_id, base_expression_id)
);

CREATE INDEX tbl_analogy_question_provenance_id_idx
    ON tbl_analogy_question (provenance_id);

CREATE INDEX tbl_analogy_question_base_expression_id_idx
    ON tbl_analogy_question (base_expression_id);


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
-- PART 2. SUPPORTING STRUCTURES FOR ANALOGOUS SYSTEMS
--
-- For what a source supplies about an analogy between two systems: the
-- systems, the phenomena it names in each, and which phenomenon it sets
-- beside which. Nothing is recorded about the relationships inside a
-- system, because the source supplies none.
--
-- A system and a phenomenon are expressions, stored once in tbl_expression
-- like any other text. An ordinary assertion or question needs none of
-- these tables.
-- =====================================================================


-- ---------------------------------------------------------------------
-- A system-level analogy: one mapping between two systems, as one origin
-- gives it. "SCAN maps the solar system onto the atom."
-- The same two systems mapped by another origin, or by the same origin
-- with another selection of phenomena, are another row.
-- The origin is the record that states the mapping. Where a source states
-- a mapping only through its correspondence records, it is the first of
-- them.
-- ---------------------------------------------------------------------
CREATE TABLE tbl_system_analogy (
    system_analogy_id    bigint GENERATED ALWAYS AS IDENTITY,
    base_expression_id   bigint NOT NULL,   -- the system mapped from: 'solar system'
    target_expression_id bigint NOT NULL,   -- the system mapped onto: 'atom'
    provenance_id        bigint NOT NULL,   -- who or what gives the mapping
    source_analogy_type  text,              -- the kind of analogy as the source labels it: 'science'

    CONSTRAINT tbl_system_analogy_pkey PRIMARY KEY (system_analogy_id),
    CONSTRAINT tbl_system_analogy_base_expression_id_fkey
        FOREIGN KEY (base_expression_id) REFERENCES tbl_expression (expression_id),
    CONSTRAINT tbl_system_analogy_target_expression_id_fkey
        FOREIGN KEY (target_expression_id) REFERENCES tbl_expression (expression_id),
    CONSTRAINT tbl_system_analogy_provenance_id_fkey
        FOREIGN KEY (provenance_id) REFERENCES tbl_provenance (provenance_id)
);

CREATE INDEX tbl_system_analogy_base_expression_id_idx
    ON tbl_system_analogy (base_expression_id);

CREATE INDEX tbl_system_analogy_target_expression_id_idx
    ON tbl_system_analogy (target_expression_id);

CREATE INDEX tbl_system_analogy_provenance_id_idx
    ON tbl_system_analogy (provenance_id);


-- ---------------------------------------------------------------------
-- A correspondence: within one system-level analogy, a phenomenon of the
-- base system set beside a phenomenon of the target system. "sun" beside
-- "nucleus".
-- A correspondence is not a claim that the two phenomena are analogous on
-- their own. It is a part of the mapping it belongs to.
-- The same phenomenon may stand in several correspondences of a mapping.
-- ---------------------------------------------------------------------
CREATE TABLE tbl_system_correspondence (
    system_analogy_id    bigint  NOT NULL,
    correspondence_no    integer NOT NULL,   -- position in the mapping as the origin gives it, counting from 1
    base_expression_id   bigint  NOT NULL,   -- the phenomenon of the base system
    target_expression_id bigint  NOT NULL,   -- the phenomenon of the target system
    provenance_id        bigint  NOT NULL,   -- the record that supplies this correspondence
    source_alternatives  text,               -- alternative terms the source lists with it, as supplied

    CONSTRAINT tbl_system_correspondence_pkey PRIMARY KEY (system_analogy_id, correspondence_no),
    CONSTRAINT tbl_system_correspondence_system_analogy_id_fkey
        FOREIGN KEY (system_analogy_id) REFERENCES tbl_system_analogy (system_analogy_id),
    CONSTRAINT tbl_system_correspondence_base_expression_id_fkey
        FOREIGN KEY (base_expression_id) REFERENCES tbl_expression (expression_id),
    CONSTRAINT tbl_system_correspondence_target_expression_id_fkey
        FOREIGN KEY (target_expression_id) REFERENCES tbl_expression (expression_id),
    CONSTRAINT tbl_system_correspondence_provenance_id_fkey
        FOREIGN KEY (provenance_id) REFERENCES tbl_provenance (provenance_id),
    CONSTRAINT tbl_system_correspondence_correspondence_no_check CHECK (correspondence_no >= 1)
);

CREATE INDEX tbl_system_correspondence_base_expression_id_idx
    ON tbl_system_correspondence (base_expression_id);

CREATE INDEX tbl_system_correspondence_target_expression_id_idx
    ON tbl_system_correspondence (target_expression_id);

CREATE INDEX tbl_system_correspondence_provenance_id_idx
    ON tbl_system_correspondence (provenance_id);


-- ---------------------------------------------------------------------
-- A question derived from a system-level analogy.
-- This is not the question's analogy_assertion_id, which names an assertion
-- about the question's own base and target. Here the question is traced to
-- the mapping whose correspondences it was computed from.
-- The origin says who or what established the link. For SCAN it is ours:
-- the questions do not name their mappings, and the link is found by
-- matching terms.
-- ---------------------------------------------------------------------
CREATE TABLE tbl_system_analogy_question (
    system_analogy_id   bigint NOT NULL,
    analogy_question_id bigint NOT NULL,
    provenance_id       bigint NOT NULL,   -- who or what established the link

    CONSTRAINT tbl_system_analogy_question_pkey PRIMARY KEY (system_analogy_id, analogy_question_id),
    CONSTRAINT tbl_system_analogy_question_system_analogy_id_fkey
        FOREIGN KEY (system_analogy_id) REFERENCES tbl_system_analogy (system_analogy_id),
    CONSTRAINT tbl_system_analogy_question_analogy_question_id_fkey
        FOREIGN KEY (analogy_question_id) REFERENCES tbl_analogy_question (analogy_question_id),
    CONSTRAINT tbl_system_analogy_question_provenance_id_fkey
        FOREIGN KEY (provenance_id) REFERENCES tbl_provenance (provenance_id)
);

CREATE INDEX tbl_system_analogy_question_analogy_question_id_idx
    ON tbl_system_analogy_question (analogy_question_id);
