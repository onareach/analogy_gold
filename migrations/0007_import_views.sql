-- Two views over the four import tables, for inspection, verification and
-- reporting without writing the joins each time.
--
-- They are ordinary views: they store nothing and show whatever the tables
-- hold at the moment they are read. They do not interpret the records.
--
-- A column that appears in both views has the same name in both. Columns of
-- tbl_import_file keep their own names; columns of tbl_import_dataset and
-- tbl_import_source are prefixed dataset_ and source_.
--
-- Neither view is sorted. Add ORDER BY when reading, for example
-- ORDER BY file_id, record_no.

BEGIN;

-- ---------------------------------------------------------------------------
-- vw_import_files: one row per imported file, with everything known about
-- its dataset and its source.
--
-- Every file has exactly one dataset and one source (both are required), so
-- the joins neither drop nor repeat a file.
-- ---------------------------------------------------------------------------
CREATE VIEW vw_import_files AS
SELECT
    f.id                 AS file_id,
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
      WHERE r.file_id = f.id)  AS imported_record_count,   -- records now held for the file
    f.imported_at,
    f.notes              AS file_notes,
    f.dataset_id,
    d.description        AS dataset_description,
    d.creators           AS dataset_creators,
    d.citation           AS dataset_citation,
    d.license            AS dataset_license,
    d.notes              AS dataset_notes,
    f.source_id,
    s.location           AS source_location,
    s.revision           AS source_revision,
    s.citation           AS source_citation,
    s.license            AS source_license,
    s.acquired_on        AS source_acquired_on,
    s.notes              AS source_notes
FROM tbl_import_file    f
JOIN tbl_import_dataset d ON d.id = f.dataset_id
JOIN tbl_import_source  s ON s.id = f.source_id;


-- ---------------------------------------------------------------------------
-- vw_import_records: one row per imported record, with the file, dataset and
-- source it came from.
--
-- Every record has exactly one file, so the joins neither drop nor repeat a
-- record. The longer descriptive columns (attribution, licenses, notes) are
-- left to vw_import_files, which shares file_id with this view.
--
-- source_record_id is the record's own identifier as its source gives it. It
-- is a column of tbl_import_record, not of tbl_import_source.
-- content is last because it is by far the widest column.
-- ---------------------------------------------------------------------------
CREATE VIEW vw_import_records AS
SELECT
    r.id                 AS record_id,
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
    r.file_id,
    f.dataset_id,
    f.source_id,
    r.content                               -- the record, whole, under its original field names
FROM tbl_import_record  r
JOIN tbl_import_file    f ON f.id = r.file_id
JOIN tbl_import_dataset d ON d.id = f.dataset_id
JOIN tbl_import_source  s ON s.id = f.source_id;


INSERT INTO tbl_schema_migrations (version, description)
VALUES ('0007_import_views', 'Views vw_import_files and vw_import_records over the four import tables')
ON CONFLICT (version) DO NOTHING;

COMMIT;
