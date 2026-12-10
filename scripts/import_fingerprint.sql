-- Row counts and fingerprints of the four import tables and the bookkeeping
-- table. Changes nothing.
--
-- The fingerprint of a table is a checksum over every row, whole, in key
-- order. Two runs give the same fingerprint only if the table holds the same
-- rows with the same values. Run it before and after a change that must leave
-- the imported material untouched, and compare the two results:
--
--     psql "$ANALOGY_GOLD_DATABASE_URL" -X -A -F $'\t' -f scripts/import_fingerprint.sql
--
-- tbl_schema_migrations is included for its count only: its fingerprint
-- changes, as it should, whenever a migration is applied.

SELECT 'tbl_import_source' AS table_name, count(*) AS row_count,
       md5(coalesce(string_agg(md5(t::text), '' ORDER BY import_source_id), '')) AS fingerprint
FROM tbl_import_source t
UNION ALL
SELECT 'tbl_import_dataset', count(*),
       md5(coalesce(string_agg(md5(t::text), '' ORDER BY import_dataset_id), ''))
FROM tbl_import_dataset t
UNION ALL
SELECT 'tbl_import_file', count(*),
       md5(coalesce(string_agg(md5(t::text), '' ORDER BY import_file_id), ''))
FROM tbl_import_file t
UNION ALL
SELECT 'tbl_import_record', count(*),
       md5(coalesce(string_agg(md5(t::text), '' ORDER BY import_record_id), ''))
FROM tbl_import_record t
UNION ALL
SELECT 'tbl_schema_migrations', count(*),
       md5(coalesce(string_agg(md5(t::text), '' ORDER BY version), ''))
FROM tbl_schema_migrations t
ORDER BY 1;
