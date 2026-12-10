-- HISTORICAL. This proposal was approved on 2026-11-25 and established, with
-- the same definitions, as migrations/0005_import_tables.sql. See README.md in
-- this folder.
--
-- analogy_gold: proposed import tables
--
-- Status:    Proposal for review, 2026-11-25. Not a migration. Not applied to
--            the analogy_gold database.
-- Written for PostgreSQL 16.
-- Companion: proposed_import_data_dictionary.md explains every table, column
--            and constraint.
--
-- Four tables:
--   import_source   where a set of files was acquired (one row per acquisition)
--   import_dataset  a named collection of analogy material
--   import_file     one acquired file; joins a source to a dataset
--   import_record   one record of a file, stored whole under its original
--                   field names
--
-- None of these names is used by a table in the existing database.


-- ---------------------------------------------------------------------------
-- import_source: one row per acquisition of files from one place.
-- No uniqueness rule on the descriptive columns: two acquisitions may share a
-- name, and a revision is often unavailable.
-- ---------------------------------------------------------------------------
CREATE TABLE import_source (
    id          bigint GENERATED ALWAYS AS IDENTITY,
    name        text   NOT NULL,   -- short name of the place acquired from
    location    text,              -- web address, where known
    revision    text,              -- pinned version, where the source has one
    citation    text,              -- citation for the source as acquired
    license     text,              -- license stated by the source as acquired
    acquired_on date,              -- date the files were obtained from the source
    notes       text,

    CONSTRAINT import_source_pkey PRIMARY KEY (id)
);


-- ---------------------------------------------------------------------------
-- import_dataset: one row per named collection.
-- Attribution here is for the dataset's original creators, who may differ
-- from the source the files were acquired from.
-- ---------------------------------------------------------------------------
CREATE TABLE import_dataset (
    id          bigint GENERATED ALWAYS AS IDENTITY,
    name        text   NOT NULL,   -- our name for the collection
    description text,
    creators    text,              -- original authors or compilers
    citation    text,              -- original publication or reference
    license     text,              -- license given by the original creators
    notes       text,

    CONSTRAINT import_dataset_pkey     PRIMARY KEY (id),
    CONSTRAINT import_dataset_name_key UNIQUE (name)
);


-- ---------------------------------------------------------------------------
-- import_file: one row per acquired file.
-- ---------------------------------------------------------------------------
CREATE TABLE import_file (
    id              bigint GENERATED ALWAYS AS IDENTITY,
    source_id       bigint NOT NULL,
    dataset_id      bigint NOT NULL,
    path_in_source  text   NOT NULL,   -- the file's path or name at the source
    stored_path     text   NOT NULL,   -- our retained copy, relative to the
                                       -- retained-files folder
    file_role       text   NOT NULL,   -- what the records are: 'questions', 'mappings'
    split_label     text,              -- portion as the source names it: 'test', 'valid', ...
    serialization   text   NOT NULL,   -- how the file is written: 'jsonl', 'csv'
    record_layout   text   NOT NULL,   -- name of the record structure
    record_id_field text,              -- original field holding the record identifier
    byte_size       bigint NOT NULL,
    sha256          text   NOT NULL,   -- checksum of the file content; not unique
    record_count    integer NOT NULL,  -- number of records found in the file
    imported_at     timestamptz NOT NULL DEFAULT now(),
    notes           text,

    CONSTRAINT import_file_pkey PRIMARY KEY (id),
    CONSTRAINT import_file_source_id_fkey
        FOREIGN KEY (source_id) REFERENCES import_source (id),
    CONSTRAINT import_file_dataset_id_fkey
        FOREIGN KEY (dataset_id) REFERENCES import_dataset (id),

    -- One retained file is imported once.
    CONSTRAINT import_file_stored_path_key UNIQUE (stored_path),
    -- Within one acquisition, a path names one file.
    CONSTRAINT import_file_source_path_key UNIQUE (source_id, path_in_source),

    CONSTRAINT import_file_stored_path_relative CHECK (stored_path !~ '^/'),
    CONSTRAINT import_file_sha256_format        CHECK (sha256 ~ '^[0-9a-f]{64}$'),
    CONSTRAINT import_file_byte_size_check      CHECK (byte_size >= 0),
    CONSTRAINT import_file_record_count_check   CHECK (record_count >= 0)
);


-- ---------------------------------------------------------------------------
-- import_record: one row per record of a file.
-- ---------------------------------------------------------------------------
CREATE TABLE import_record (
    id               bigint  GENERATED ALWAYS AS IDENTITY,
    file_id          bigint  NOT NULL,
    record_no        integer NOT NULL,  -- position in the file, counting from 1
    source_record_id text,              -- the source's own identifier, if it has one
    content          jsonb   NOT NULL,  -- the record, under its original field names

    CONSTRAINT import_record_pkey PRIMARY KEY (id),
    CONSTRAINT import_record_file_id_fkey
        FOREIGN KEY (file_id) REFERENCES import_file (id),

    -- A position occurs once per file.
    CONSTRAINT import_record_file_record_no_key UNIQUE (file_id, record_no),
    CONSTRAINT import_record_record_no_check    CHECK (record_no >= 1)
);


-- Indexes: none beyond those PostgreSQL creates for the primary keys and
-- unique constraints above. See the data dictionary, "Indexes".
