-- Naming convention adopted 2026-11-26: every table name begins with tbl_
-- (and every view name with vw_; the first views are in migration 0007).
--
-- This migration renames the five existing tables and, with them, their
-- identity sequences, constraints and the indexes behind those constraints.
-- Renaming changes names only. No row, identifier, column, relationship or
-- rule is added, removed or altered.
--
-- The bookkeeping table is renamed here too. The migration runner
-- (src/analogy_gold/db/migrate.py) expects that: it uses tbl_schema_migrations
-- where it exists and the earlier name schema_migrations where it does not.

BEGIN;

-- ---------------------------------------------------------------------------
-- Tables
-- ---------------------------------------------------------------------------
ALTER TABLE import_source     RENAME TO tbl_import_source;
ALTER TABLE import_dataset    RENAME TO tbl_import_dataset;
ALTER TABLE import_file       RENAME TO tbl_import_file;
ALTER TABLE import_record     RENAME TO tbl_import_record;
ALTER TABLE schema_migrations RENAME TO tbl_schema_migrations;

-- ---------------------------------------------------------------------------
-- Sequences that generate the id columns
-- ---------------------------------------------------------------------------
ALTER SEQUENCE import_source_id_seq  RENAME TO tbl_import_source_id_seq;
ALTER SEQUENCE import_dataset_id_seq RENAME TO tbl_import_dataset_id_seq;
ALTER SEQUENCE import_file_id_seq    RENAME TO tbl_import_file_id_seq;
ALTER SEQUENCE import_record_id_seq  RENAME TO tbl_import_record_id_seq;

-- ---------------------------------------------------------------------------
-- Constraints. Renaming a primary-key or unique constraint also renames the
-- index that enforces it. There are no other indexes.
-- ---------------------------------------------------------------------------
ALTER TABLE tbl_import_source
    RENAME CONSTRAINT import_source_pkey TO tbl_import_source_pkey;

ALTER TABLE tbl_import_dataset
    RENAME CONSTRAINT import_dataset_pkey TO tbl_import_dataset_pkey;
ALTER TABLE tbl_import_dataset
    RENAME CONSTRAINT import_dataset_name_key TO tbl_import_dataset_name_key;

ALTER TABLE tbl_import_file
    RENAME CONSTRAINT import_file_pkey TO tbl_import_file_pkey;
ALTER TABLE tbl_import_file
    RENAME CONSTRAINT import_file_source_id_fkey TO tbl_import_file_source_id_fkey;
ALTER TABLE tbl_import_file
    RENAME CONSTRAINT import_file_dataset_id_fkey TO tbl_import_file_dataset_id_fkey;
ALTER TABLE tbl_import_file
    RENAME CONSTRAINT import_file_stored_path_key TO tbl_import_file_stored_path_key;
ALTER TABLE tbl_import_file
    RENAME CONSTRAINT import_file_source_path_key TO tbl_import_file_source_path_key;
ALTER TABLE tbl_import_file
    RENAME CONSTRAINT import_file_stored_path_relative TO tbl_import_file_stored_path_relative;
ALTER TABLE tbl_import_file
    RENAME CONSTRAINT import_file_sha256_format TO tbl_import_file_sha256_format;
ALTER TABLE tbl_import_file
    RENAME CONSTRAINT import_file_byte_size_check TO tbl_import_file_byte_size_check;
ALTER TABLE tbl_import_file
    RENAME CONSTRAINT import_file_record_count_check TO tbl_import_file_record_count_check;

ALTER TABLE tbl_import_record
    RENAME CONSTRAINT import_record_pkey TO tbl_import_record_pkey;
ALTER TABLE tbl_import_record
    RENAME CONSTRAINT import_record_file_id_fkey TO tbl_import_record_file_id_fkey;
ALTER TABLE tbl_import_record
    RENAME CONSTRAINT import_record_file_record_no_key TO tbl_import_record_file_record_no_key;
ALTER TABLE tbl_import_record
    RENAME CONSTRAINT import_record_record_no_check TO tbl_import_record_record_no_check;

ALTER TABLE tbl_schema_migrations
    RENAME CONSTRAINT schema_migrations_pkey TO tbl_schema_migrations_pkey;


INSERT INTO tbl_schema_migrations (version, description)
VALUES ('0006_table_name_prefix', 'Rename the five tables, with their sequences, constraints and indexes, to begin with tbl_')
ON CONFLICT (version) DO NOTHING;

COMMIT;
