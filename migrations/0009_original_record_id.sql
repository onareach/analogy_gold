-- tbl_import_record.source_record_id becomes original_record_id.
--
-- The column holds the identifier a record has in the file it came from,
-- exactly as that file gives it. It is not a key of ours. Under the key naming
-- conventions of migration 0008 the earlier name could be read as referring
-- to tbl_import_source, beside import_source_id. The new name says what the
-- column is: the record's original identifier.
--
-- The view vw_import_records shows the column, and a view keeps the column
-- names it was created with, so its column is renamed as well. Its definition
-- is otherwise that of migration 0008. vw_import_files does not show the
-- column and is not touched.
--
-- Renaming changes names only. No row or value is added, removed or altered.

BEGIN;

ALTER TABLE tbl_import_record RENAME COLUMN source_record_id TO original_record_id;

ALTER VIEW vw_import_records RENAME COLUMN source_record_id TO original_record_id;


INSERT INTO tbl_schema_migrations (version, description)
VALUES ('0009_original_record_id', 'Rename tbl_import_record.source_record_id, and the same column of vw_import_records, to original_record_id')
ON CONFLICT (version) DO NOTHING;

COMMIT;
