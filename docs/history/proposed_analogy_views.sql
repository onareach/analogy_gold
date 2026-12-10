-- HISTORICAL. This proposal was approved on 2026-11-30 and established as
-- migrations/0010_analogy_core.sql (Part 1) and 0011_analogy_systems.sql
-- (Part 2), with one refinement decided at approval: an assertion carries
-- the base of its pairing. See README.md in this folder. The definitions in
-- force are the migrations; ../database_schema.sql shows what the database
-- holds.
--
-- analogy_gold: PROPOSED views over the proposed analogy tables
--
-- A proposal for examination, revised 2026-11-26. It has not been applied to
-- either database and it is not a migration. Nothing here exists yet.
--
-- The tables are in proposed_analogy_schema.sql. Both are explained in
-- proposed_analogy_data_dictionary.md, which gives the purpose of each view
-- and what one row of it stands for.
--
-- PART 1. The core analogy repository. Nine views:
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
-- PART 2. Supporting structures for analogous systems. Four views:
--
--     vw_system_analogies           one row for each system-level analogy
--     vw_system_correspondences     one row for each correspondence
--     vw_system_phenomena           one row for each phenomenon of a system in one analogy
--     vw_system_analogy_questions   one row for each question derived from an analogy
--
-- The views of Part 1 read nothing from Part 2.
--
-- The views are ordinary SQL views and are not sorted. Each puts the columns
-- for reading first and the identifiers last. Values are shown as stored;
-- config/psqlrc lays them out for reading at a terminal.
--
-- Wherever a view counts two different things about one row, each count is
-- made in a step of its own, so that neither multiplies the other.


-- =====================================================================
-- PART 1. THE CORE ANALOGY REPOSITORY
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
       bt.base_expression_id,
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


-- =====================================================================
-- PART 2. SUPPORTING STRUCTURES FOR ANALOGOUS SYSTEMS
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
