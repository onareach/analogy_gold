-- Row counts and fingerprints of the seventeen tables of the analogy
-- repository: the twelve of migrations 0010 and 0011, and the five for
-- source-supplied classifications and relation annotations of migration 0012.
-- Changes nothing.
--
-- The fingerprint of a table is a checksum over every row, whole, in key
-- order. Two runs give the same fingerprint only if the table holds the same
-- rows with the same values, identifiers and times of recording included. Run
-- it before and after a second "analogy-gold normalize" to show that the
-- second run changed nothing:
--
--     psql "$ANALOGY_GOLD_DATABASE_URL" -X -A -F $'\t' -f scripts/analogy_fingerprint.sql
--
-- scripts/import_fingerprint.sql does the same for the import tables.

SELECT 'tbl_expression' AS table_name, count(*) AS row_count,
       md5(coalesce(string_agg(md5(t::text), '' ORDER BY expression_id), '')) AS fingerprint
FROM tbl_expression t
UNION ALL
SELECT 'tbl_expression_term', count(*),
       md5(coalesce(string_agg(md5(t::text), '' ORDER BY expression_id, term_no), ''))
FROM tbl_expression_term t
UNION ALL
SELECT 'tbl_base_target', count(*),
       md5(coalesce(string_agg(md5(t::text), '' ORDER BY base_target_id), ''))
FROM tbl_base_target t
UNION ALL
SELECT 'tbl_provenance', count(*),
       md5(coalesce(string_agg(md5(t::text), '' ORDER BY provenance_id), ''))
FROM tbl_provenance t
UNION ALL
SELECT 'tbl_provenance_derivation', count(*),
       md5(coalesce(string_agg(md5(t::text), '' ORDER BY provenance_id, derived_from_provenance_id), ''))
FROM tbl_provenance_derivation t
UNION ALL
SELECT 'tbl_expression_provenance', count(*),
       md5(coalesce(string_agg(md5(t::text), '' ORDER BY expression_id, provenance_id), ''))
FROM tbl_expression_provenance t
UNION ALL
SELECT 'tbl_analogy_assertion', count(*),
       md5(coalesce(string_agg(md5(t::text), '' ORDER BY analogy_assertion_id), ''))
FROM tbl_analogy_assertion t
UNION ALL
SELECT 'tbl_analogy_question', count(*),
       md5(coalesce(string_agg(md5(t::text), '' ORDER BY analogy_question_id), ''))
FROM tbl_analogy_question t
UNION ALL
SELECT 'tbl_question_choice', count(*),
       md5(coalesce(string_agg(md5(t::text), '' ORDER BY question_choice_id), ''))
FROM tbl_question_choice t
UNION ALL
SELECT 'tbl_system_analogy', count(*),
       md5(coalesce(string_agg(md5(t::text), '' ORDER BY system_analogy_id), ''))
FROM tbl_system_analogy t
UNION ALL
SELECT 'tbl_system_correspondence', count(*),
       md5(coalesce(string_agg(md5(t::text), '' ORDER BY system_analogy_id, correspondence_no), ''))
FROM tbl_system_correspondence t
UNION ALL
SELECT 'tbl_system_analogy_question', count(*),
       md5(coalesce(string_agg(md5(t::text), '' ORDER BY system_analogy_id, analogy_question_id), ''))
FROM tbl_system_analogy_question t
UNION ALL
SELECT 'tbl_classification_scheme', count(*),
       md5(coalesce(string_agg(md5(t::text), '' ORDER BY classification_scheme_id), ''))
FROM tbl_classification_scheme t
UNION ALL
SELECT 'tbl_question_classification', count(*),
       md5(coalesce(string_agg(md5(t::text), '' ORDER BY question_classification_id), ''))
FROM tbl_question_classification t
UNION ALL
SELECT 'tbl_relation_label', count(*),
       md5(coalesce(string_agg(md5(t::text), '' ORDER BY relation_label_id), ''))
FROM tbl_relation_label t
UNION ALL
SELECT 'tbl_expression_relation', count(*),
       md5(coalesce(string_agg(md5(t::text), '' ORDER BY expression_relation_id), ''))
FROM tbl_expression_relation t
UNION ALL
SELECT 'tbl_expression_relation_term', count(*),
       md5(coalesce(string_agg(md5(t::text), '' ORDER BY expression_relation_id, term_no), ''))
FROM tbl_expression_relation_term t
ORDER BY 1;
