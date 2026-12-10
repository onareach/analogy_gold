-- Supporting structures for analogous systems: three tables and four views.
--
-- For what a source supplies about an analogy between two systems: the
-- systems, the phenomena it names in each, and which phenomenon it sets
-- beside which. Nothing is recorded about the relationships inside a
-- system, because the sources in hand supply none.
--
--     tbl_system_analogy           one mapping between two systems, from one origin
--     tbl_system_correspondence    one correspondence between two phenomena in a mapping
--     tbl_system_analogy_question  a question derived from a mapping
--
--     vw_system_analogies           one row for each system-level analogy
--     vw_system_correspondences     one row for each correspondence
--     vw_system_phenomena           one row for each phenomenon of a system in one analogy
--     vw_system_analogy_questions   one row for each question derived from an analogy
--
-- A system and a phenomenon are expressions, stored once in tbl_expression
-- like any other text. These tables refer to the core repository of
-- migration 0010 (tbl_expression, tbl_provenance, tbl_analogy_question).
-- Nothing in the core refers to them: an ordinary assertion or question
-- needs none of these tables, and the core views read nothing from them.
--
-- This migration creates the structures only. It puts nothing in them and
-- changes nothing that exists.
--
-- The definitions are those approved on 2026-11-30, unchanged
-- (docs/history/proposed_analogy_schema.sql and proposed_analogy_views.sql,
-- Part 2). docs/analogy_data_dictionary.md explains them.

BEGIN;


-- =====================================================================
-- TABLES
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


-- =====================================================================
-- VIEWS
-- =====================================================================


-- ---------------------------------------------------------------------
-- A system-level analogy in a form that can be read: the two systems, the
-- correspondences in their order, one to a line, and where it comes from.
-- One row for each system-level analogy.
-- correspondence_origins is the number of different records that supply
-- its correspondences: 1 where one record gives the whole mapping, more
-- where each correspondence is a record of its own.
-- ---------------------------------------------------------------------
CREATE VIEW vw_system_analogies AS
SELECT sa.system_analogy_id,
       b.content AS base_system,
       t.content AS target_system,
       sa.source_analogy_type,
       coalesce(c.correspondence_count, 0) AS correspondence_count,
       c.correspondences,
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
) q ON q.system_analogy_id = sa.system_analogy_id;


-- ---------------------------------------------------------------------
-- Two systems and their correspondences, for analysis in SQL.
-- One row for each correspondence, with the record that supplies it.
-- ---------------------------------------------------------------------
CREATE VIEW vw_system_correspondences AS
SELECT sc.system_analogy_id,
       b.content  AS base_system,
       t.content  AS target_system,
       sc.correspondence_no,
       cb.content AS base_phenomenon,
       ct.content AS target_phenomenon,
       sc.source_alternatives,
       sa.source_analogy_type,
       p.provenance_kind,
       p.agent,
       p.dataset_name,
       p.source_name,
       p.stored_path,
       p.record_no,
       p.original_record_id,
       sc.base_expression_id,
       sc.target_expression_id,
       sc.provenance_id,
       p.import_record_id,
       sa.provenance_id AS system_analogy_provenance_id
FROM tbl_system_correspondence sc
JOIN tbl_system_analogy sa ON sa.system_analogy_id = sc.system_analogy_id
JOIN tbl_expression b      ON b.expression_id = sa.base_expression_id
JOIN tbl_expression t      ON t.expression_id = sa.target_expression_id
JOIN tbl_expression cb     ON cb.expression_id = sc.base_expression_id
JOIN tbl_expression ct     ON ct.expression_id = sc.target_expression_id
JOIN vw_provenance p       ON p.provenance_id = sc.provenance_id;


-- ---------------------------------------------------------------------
-- A system and its phenomena. A system is described only through the
-- mappings it takes part in, and each mapping selects its own phenomena,
-- so the phenomena are listed for each mapping separately.
-- One row for each phenomenon of one system in one system-level analogy.
-- A phenomenon set beside several phenomena of the other system is one
-- row: corresponds_to lists them, one to a line.
-- To see everything said of a system, select on system. To see one
-- representation of it, select on system_analogy_id as well.
-- ---------------------------------------------------------------------
CREATE VIEW vw_system_phenomena AS
SELECT s.content  AS system,
       x.system_role,
       ph.content AS phenomenon,
       x.correspondence_count,
       x.corresponds_to,
       o.content  AS other_system,
       p.provenance_kind,
       p.agent,
       p.dataset_name,
       p.source_name,
       x.first_correspondence_no,
       x.system_analogy_id,
       x.system_expression_id,
       x.phenomenon_expression_id,
       x.other_system_expression_id,
       sa.provenance_id AS system_analogy_provenance_id
FROM (
    SELECT sc.system_analogy_id,
           'base' AS system_role,
           sa.base_expression_id   AS system_expression_id,
           sa.target_expression_id AS other_system_expression_id,
           sc.base_expression_id   AS phenomenon_expression_id,
           count(*) AS correspondence_count,
           min(sc.correspondence_no) AS first_correspondence_no,
           string_agg(e.content, E'\n' ORDER BY sc.correspondence_no) AS corresponds_to
    FROM tbl_system_correspondence sc
    JOIN tbl_system_analogy sa ON sa.system_analogy_id = sc.system_analogy_id
    JOIN tbl_expression e      ON e.expression_id = sc.target_expression_id
    GROUP BY sc.system_analogy_id, sa.base_expression_id, sa.target_expression_id, sc.base_expression_id
    UNION ALL
    SELECT sc.system_analogy_id,
           'target',
           sa.target_expression_id,
           sa.base_expression_id,
           sc.target_expression_id,
           count(*),
           min(sc.correspondence_no),
           string_agg(e.content, E'\n' ORDER BY sc.correspondence_no)
    FROM tbl_system_correspondence sc
    JOIN tbl_system_analogy sa ON sa.system_analogy_id = sc.system_analogy_id
    JOIN tbl_expression e      ON e.expression_id = sc.base_expression_id
    GROUP BY sc.system_analogy_id, sa.target_expression_id, sa.base_expression_id, sc.target_expression_id
) x
JOIN tbl_system_analogy sa ON sa.system_analogy_id = x.system_analogy_id
JOIN tbl_expression s      ON s.expression_id = x.system_expression_id
JOIN tbl_expression ph     ON ph.expression_id = x.phenomenon_expression_id
JOIN tbl_expression o      ON o.expression_id = x.other_system_expression_id
JOIN vw_provenance p       ON p.provenance_id = sa.provenance_id;


-- ---------------------------------------------------------------------
-- The questions derived from each system-level analogy.
-- One row for each question and system-level analogy linked in
-- tbl_system_analogy_question.
-- The question's own columns are those of vw_analogy_questions. The link's
-- origin says who or what established that the question derives from the
-- mapping.
-- ---------------------------------------------------------------------
CREATE VIEW vw_system_analogy_questions AS
SELECT l.system_analogy_id,
       b.content AS base_system,
       t.content AS target_system,
       q.base_expression,
       q.designated_target,
       q.choice_count,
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
VALUES ('0011_analogy_systems', 'Supporting structures for analogous systems: three tables and four views for system-level analogies, their correspondences and the questions derived from them')
ON CONFLICT (version) DO NOTHING;

COMMIT;
