-- Naming convention adopted 2026-11-26, in addition to tbl_ and vw_:
--
--   Primary key:  <table name without tbl_>_id
--                 tbl_import_file has the primary key import_file_id.
--   Foreign key:  ordinarily the name of the primary key it refers to.
--                 tbl_import_record.import_file_id refers to
--                 tbl_import_file.import_file_id.
--                 Where a foreign key serves a particular role, that name is
--                 prefixed with the role, for example base_expression_id and
--                 target_expression_id. No present column needs a role.
--
-- This migration renames the four primary-key columns named id and the three
-- foreign-key columns that refer to them. Renaming changes names only. No row,
-- identifier value, relationship or rule is added, removed or altered.
--
-- Not renamed:
--   tbl_schema_migrations.version  already a descriptive key.
--   source_record_id               not a key of ours: it is the record's own
--                                  identifier as its source gives it.
--
-- The two views are dropped and created again, because a view keeps the
-- column names it was created with. Their key columns now carry the same
-- names as in the tables. Nothing else about them changes.

BEGIN;

DROP VIEW vw_import_records;
DROP VIEW vw_import_files;

-- ---------------------------------------------------------------------------
-- Primary keys
-- ---------------------------------------------------------------------------
ALTER TABLE tbl_import_source  RENAME COLUMN id TO import_source_id;
ALTER TABLE tbl_import_dataset RENAME COLUMN id TO import_dataset_id;
ALTER TABLE tbl_import_file    RENAME COLUMN id TO import_file_id;
ALTER TABLE tbl_import_record  RENAME COLUMN id TO import_record_id;

-- ---------------------------------------------------------------------------
-- Foreign keys
-- ---------------------------------------------------------------------------
ALTER TABLE tbl_import_file    RENAME COLUMN source_id  TO import_source_id;
ALTER TABLE tbl_import_file    RENAME COLUMN dataset_id TO import_dataset_id;
ALTER TABLE tbl_import_record  RENAME COLUMN file_id    TO import_file_id;

-- ---------------------------------------------------------------------------
-- Names that PostgreSQL forms from a column name: the three foreign-key
-- constraints and the four sequences that generate the primary keys. They are
-- renamed to what PostgreSQL would call them had the columns been created
-- under their present names, so that these tables and later ones agree.
-- ---------------------------------------------------------------------------
ALTER TABLE tbl_import_file
    RENAME CONSTRAINT tbl_import_file_source_id_fkey TO tbl_import_file_import_source_id_fkey;
ALTER TABLE tbl_import_file
    RENAME CONSTRAINT tbl_import_file_dataset_id_fkey TO tbl_import_file_import_dataset_id_fkey;
ALTER TABLE tbl_import_record
    RENAME CONSTRAINT tbl_import_record_file_id_fkey TO tbl_import_record_import_file_id_fkey;

ALTER SEQUENCE tbl_import_source_id_seq  RENAME TO tbl_import_source_import_source_id_seq;
ALTER SEQUENCE tbl_import_dataset_id_seq RENAME TO tbl_import_dataset_import_dataset_id_seq;
ALTER SEQUENCE tbl_import_file_id_seq    RENAME TO tbl_import_file_import_file_id_seq;
ALTER SEQUENCE tbl_import_record_id_seq  RENAME TO tbl_import_record_import_record_id_seq;


-- ---------------------------------------------------------------------------
-- vw_import_files: one row per imported file, with everything known about
-- its dataset and its source.
--
-- Every file has exactly one dataset and one source (both are required), so
-- the joins neither drop nor repeat a file.
--
-- In both views, a column that appears in both has the same name in both.
-- Key columns have the names they have in the tables. Other columns of
-- tbl_import_file keep their own names; other columns of tbl_import_dataset
-- and tbl_import_source are prefixed dataset_ and source_.
--
-- Neither view is sorted. Add ORDER BY when reading, for example
-- ORDER BY import_file_id, record_no.
-- ---------------------------------------------------------------------------
CREATE VIEW vw_import_files AS
SELECT
    f.import_file_id,
    d.name               AS dataset_name,
    s.name               AS source_name,
    f.stored_path,                          -- our retained copy, relative to data/raw/
    f.path_in_source,                       -- the file's path or name at the source
    f.file_role,
    f.split_label,
    f.serialization,
    f.record_layout,
    f.record_id_field,
    f.byte_size,
    f.sha256,
    f.record_count,                         -- records counted in the file when it was imported
    (SELECT count(*)
       FROM tbl_import_record r
      WHERE r.import_file_id = f.import_file_id)  AS imported_record_count,   -- records now held for the file
    f.imported_at,
    f.notes              AS file_notes,
    f.import_dataset_id,
    d.description        AS dataset_description,
    d.creators           AS dataset_creators,
    d.citation           AS dataset_citation,
    d.license            AS dataset_license,
    d.notes              AS dataset_notes,
    f.import_source_id,
    s.location           AS source_location,
    s.revision           AS source_revision,
    s.citation           AS source_citation,
    s.license            AS source_license,
    s.acquired_on        AS source_acquired_on,
    s.notes              AS source_notes
FROM tbl_import_file    f
JOIN tbl_import_dataset d ON d.import_dataset_id = f.import_dataset_id
JOIN tbl_import_source  s ON s.import_source_id  = f.import_source_id;


-- ---------------------------------------------------------------------------
-- vw_import_records: one row per imported record, with the file, dataset and
-- source it came from.
--
-- Every record has exactly one file, so the joins neither drop nor repeat a
-- record. The longer descriptive columns (attribution, licenses, notes) are
-- left to vw_import_files, which shares import_file_id with this view.
--
-- source_record_id is the record's own identifier as its source gives it. It
-- is not a key of ours and does not refer to tbl_import_source.
-- content is last because it is by far the widest column.
-- ---------------------------------------------------------------------------
CREATE VIEW vw_import_records AS
SELECT
    r.import_record_id,
    d.name               AS dataset_name,
    f.stored_path,
    f.split_label,
    r.record_no,                            -- position in the file, counting from 1
    r.source_record_id,
    f.file_role,
    f.record_layout,
    f.serialization,
    f.record_id_field,
    f.path_in_source,
    f.sha256,
    f.imported_at,
    s.name               AS source_name,
    s.location           AS source_location,
    s.revision           AS source_revision,
    s.acquired_on        AS source_acquired_on,
    r.import_file_id,
    f.import_dataset_id,
    f.import_source_id,
    r.content                               -- the record, whole, under its original field names
FROM tbl_import_record  r
JOIN tbl_import_file    f ON f.import_file_id    = r.import_file_id
JOIN tbl_import_dataset d ON d.import_dataset_id = f.import_dataset_id
JOIN tbl_import_source  s ON s.import_source_id  = f.import_source_id;


INSERT INTO tbl_schema_migrations (version, description)
VALUES ('0008_descriptive_key_names', 'Rename primary keys to <table>_id and foreign keys to match; recreate the two views with the same key names')
ON CONFLICT (version) DO NOTHING;

COMMIT;
