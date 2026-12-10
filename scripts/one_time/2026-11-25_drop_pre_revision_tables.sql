-- One-time procedure. Run on 2026-11-25 against analogy_gold and
-- analogy_gold_test. Kept as a record of what was removed.
--
-- This is not a migration. The migration runner does not read this folder.
--
-- It removes the 19 tables of the pre-revision architecture, created by
-- migrations 0001-0004 (now in migrations/archive/), together with their
-- contents, indexes and sequences. The removal was explicitly authorized.
-- The contents are preserved in the verified backup
-- backups_analogy_gold/analogykb_gold_pre_rename_20261118.dump.
--
-- Every table is named. There is no CASCADE and no IF EXISTS, so the script
-- fails and changes nothing if a table is missing or if anything outside
-- this list depends on one of them. For the same reason it cannot be run
-- twice: on a database already cleared it stops at the first missing table.
--
-- How it was run:
--   psql -v ON_ERROR_STOP=1 -f scripts/one_time/2026-11-25_drop_pre_revision_tables.sql <database url>

BEGIN;

DROP TABLE
    -- review pipeline
    spend_ledger,
    semantic_judgments,
    analogy_candidates,
    pilot_runs,
    api_call_targets,
    api_calls,
    review_status_current,
    review_events,
    review_targets,
    rejection_codes,
    policy_versions,
    -- questions and releases
    dataset_release_items,
    dataset_releases,
    analogy_questions,
    -- AnalogyKB import
    relationship_assertions,
    source_relation_groups,
    import_errors,
    import_batches,
    -- record of migrations 0001-0004; the runner recreates this table
    schema_migrations;

COMMIT;
