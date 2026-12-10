-- analogy_gold schema v0.1.0
-- Append-only review history; immutable source payloads; versioned questions & releases.

BEGIN;

CREATE TABLE IF NOT EXISTS schema_migrations (
    version      TEXT PRIMARY KEY,
    applied_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    description  TEXT NOT NULL
);

-- ---------------------------------------------------------------------------
-- Source imports
-- ---------------------------------------------------------------------------

CREATE TABLE import_batches (
    id              BIGSERIAL PRIMARY KEY,
    source_repo     TEXT NOT NULL,
    source_commit   TEXT,
    source_filename TEXT NOT NULL,
    source_path     TEXT NOT NULL,
    file_sha256     TEXT NOT NULL,
    collection      TEXT NOT NULL CHECK (collection IN (
                        'same_relation_conceptnet',
                        'same_relation_wikidata',
                        'analogous_relation_conceptnet',
                        'analogous_relation_wikidata'
                    )),
    importer_version TEXT NOT NULL,
    started_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at     TIMESTAMPTZ,
    status          TEXT NOT NULL DEFAULT 'running'
                        CHECK (status IN ('running', 'succeeded', 'failed', 'partial')),
    rows_seen       BIGINT NOT NULL DEFAULT 0,
    rows_imported   BIGINT NOT NULL DEFAULT 0,
    rows_duplicate  BIGINT NOT NULL DEFAULT 0,
    rows_malformed  BIGINT NOT NULL DEFAULT 0,
    error_summary   TEXT,
    UNIQUE (file_sha256, collection, importer_version)
);

CREATE TABLE import_errors (
    id              BIGSERIAL PRIMARY KEY,
    batch_id        BIGINT NOT NULL REFERENCES import_batches(id) ON DELETE CASCADE,
    line_number     BIGINT,
    error_kind      TEXT NOT NULL,
    message         TEXT NOT NULL,
    raw_excerpt     TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- Original relationship records (never silently rewritten)
-- ---------------------------------------------------------------------------

-- One row per source JSONL line (a relation / relation-group record).
CREATE TABLE source_relation_groups (
    id              BIGSERIAL PRIMARY KEY,
    batch_id        BIGINT NOT NULL REFERENCES import_batches(id),
    collection      TEXT NOT NULL,
    line_number     BIGINT NOT NULL,
    -- Human / machine relation label as in the source (e.g. IsA, ["P36","capital"]).
    relation_label  TEXT NOT NULL,
    -- Optional Wikidata property id when present.
    wikidata_pid    TEXT,
    -- For analogous pair-schema: the paired relation label / pid.
    relation_label_2 TEXT,
    wikidata_pid_2  TEXT,
    -- Schema discriminant for this line.
    record_schema   TEXT NOT NULL CHECK (record_schema IN (
                        'same_relation_pairs',
                        'analogous_relation_pair_lists',
                        'analogous_relation_triples'
                    )),
    pair_count      INTEGER NOT NULL DEFAULT 0,
    raw_payload     JSONB NOT NULL,
    content_sha256  TEXT NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (batch_id, line_number),
    UNIQUE (content_sha256)
);

CREATE INDEX source_relation_groups_label_idx ON source_relation_groups (relation_label);
CREATE INDEX source_relation_groups_collection_idx ON source_relation_groups (collection);

-- Atomic assertions extracted from a group, preserving provenance.
-- For same-relation: subject → object under relation_label.
-- For analogous triples (X,Y,Z): subject=X, object=Z, pivot=Y (shared third).
-- For analogous pair-lists: one assertion per pair in tuple_r1 / tuple_r2 with side mark.
CREATE TABLE relationship_assertions (
    id                  BIGSERIAL PRIMARY KEY,
    group_id            BIGINT NOT NULL REFERENCES source_relation_groups(id) ON DELETE CASCADE,
    batch_id            BIGINT NOT NULL REFERENCES import_batches(id),
    collection          TEXT NOT NULL,
    record_schema       TEXT NOT NULL,
    relation_label      TEXT NOT NULL,
    wikidata_pid        TEXT,
    subject_text        TEXT NOT NULL,
    object_text         TEXT NOT NULL,
    -- Optional third element (ConceptNet analogous triples; pivot concept).
    pivot_text          TEXT,
    -- 'r1' / 'r2' for analogous Wikidata pair-list members; NULL otherwise.
    analogous_side      TEXT CHECK (analogous_side IS NULL OR analogous_side IN ('r1', 'r2')),
    -- Source weight (ConceptNet) or page views (Wikidata), when present.
    source_score        DOUBLE PRECISION,
    assertion_ordinal   INTEGER NOT NULL,
    assertion_sha256    TEXT NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (assertion_sha256)
);

CREATE INDEX relationship_assertions_relation_idx ON relationship_assertions (relation_label);
CREATE INDEX relationship_assertions_subject_idx ON relationship_assertions (subject_text);
CREATE INDEX relationship_assertions_object_idx ON relationship_assertions (object_text);
CREATE INDEX relationship_assertions_collection_idx ON relationship_assertions (collection);
CREATE INDEX relationship_assertions_group_idx ON relationship_assertions (group_id);

-- ---------------------------------------------------------------------------
-- Review (append-only events + derived current status)
-- ---------------------------------------------------------------------------

CREATE TABLE review_targets (
    id              BIGSERIAL PRIMARY KEY,
    target_kind     TEXT NOT NULL CHECK (target_kind IN (
                        'relationship_assertion', 'analogy_question', 'relation_group'
                    )),
    -- Exactly one of these set, matching target_kind.
    assertion_id    BIGINT REFERENCES relationship_assertions(id) ON DELETE CASCADE,
    question_id     BIGINT,  -- FK added after analogy_questions exists
    group_id        BIGINT REFERENCES source_relation_groups(id) ON DELETE CASCADE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT review_targets_one_ref CHECK (
        (target_kind = 'relationship_assertion' AND assertion_id IS NOT NULL AND question_id IS NULL AND group_id IS NULL)
        OR (target_kind = 'analogy_question' AND question_id IS NOT NULL AND assertion_id IS NULL AND group_id IS NULL)
        OR (target_kind = 'relation_group' AND group_id IS NOT NULL AND assertion_id IS NULL AND question_id IS NULL)
    )
);

CREATE TABLE review_events (
    id              BIGSERIAL PRIMARY KEY,
    target_id       BIGINT NOT NULL REFERENCES review_targets(id) ON DELETE CASCADE,
    previous_event_id BIGINT REFERENCES review_events(id),
    agent_kind      TEXT NOT NULL CHECK (agent_kind IN ('deterministic_rule', 'openai', 'human', 'mock_openai')),
    agent_name      TEXT NOT NULL,
    agent_version   TEXT NOT NULL,
    decision        TEXT NOT NULL CHECK (decision IN ('accepted', 'rejected', 'flagged', 'needs_review')),
    reason          TEXT NOT NULL,
    evidence        JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX review_events_target_idx ON review_events (target_id, created_at);

-- Current status is derived; maintained by application upsert after each event.
CREATE TABLE review_status_current (
    target_id       BIGINT PRIMARY KEY REFERENCES review_targets(id) ON DELETE CASCADE,
    latest_event_id BIGINT NOT NULL REFERENCES review_events(id),
    decision        TEXT NOT NULL,
    agent_kind      TEXT NOT NULL,
    agent_version   TEXT NOT NULL,
    reason          TEXT NOT NULL,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- API audit (prepared; unused until OpenAI is authorized)
-- ---------------------------------------------------------------------------

CREATE TABLE api_calls (
    id              BIGSERIAL PRIMARY KEY,
    provider        TEXT NOT NULL DEFAULT 'openai',
    model           TEXT NOT NULL,
    prompt_template TEXT NOT NULL,
    prompt_version  TEXT NOT NULL,
    request_params  JSONB NOT NULL DEFAULT '{}'::jsonb,
    request_payload JSONB NOT NULL,
    response_payload JSONB,
    request_hash    TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'pending'
                        CHECK (status IN ('pending', 'succeeded', 'failed', 'cached', 'skipped')),
    http_status     INTEGER,
    token_prompt    INTEGER,
    token_completion INTEGER,
    token_total     INTEGER,
    cost_usd_estimate NUMERIC(12, 6),
    attempt         INTEGER NOT NULL DEFAULT 1,
    error_message   TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at     TIMESTAMPTZ
);

CREATE UNIQUE INDEX api_calls_cache_idx ON api_calls (request_hash) WHERE status IN ('succeeded', 'cached');

CREATE TABLE api_call_targets (
    api_call_id     BIGINT NOT NULL REFERENCES api_calls(id) ON DELETE CASCADE,
    target_id       BIGINT NOT NULL REFERENCES review_targets(id) ON DELETE CASCADE,
    PRIMARY KEY (api_call_id, target_id)
);

-- ---------------------------------------------------------------------------
-- Analogy questions (separate from facts; versioned)
-- ---------------------------------------------------------------------------

CREATE TABLE analogy_questions (
    id              BIGSERIAL PRIMARY KEY,
    stable_key      TEXT NOT NULL,           -- identity across revisions
    version         INTEGER NOT NULL DEFAULT 1,
    is_current      BOOLEAN NOT NULL DEFAULT TRUE,
    supersedes_id   BIGINT REFERENCES analogy_questions(id),
    assertion_ab_id BIGINT REFERENCES relationship_assertions(id),
    assertion_cd_id BIGINT REFERENCES relationship_assertions(id),
    broad_category  TEXT,
    source_relation TEXT,
    pair_ab         TEXT[] NOT NULL CHECK (cardinality(pair_ab) = 2),
    pair_cd         TEXT[] NOT NULL CHECK (cardinality(pair_cd) = 2),
    stem            TEXT[] NOT NULL,
    options         TEXT[] NOT NULL CHECK (cardinality(options) = 4),
    answer_index    INTEGER NOT NULL CHECK (answer_index BETWEEN 0 AND 3),
    answer_letter   CHAR(1) NOT NULL CHECK (answer_letter IN ('A', 'B', 'C', 'D')),
    answer_text     TEXT NOT NULL,
    prompt          TEXT NOT NULL,
    distractor_strategies JSONB NOT NULL DEFAULT '{}'::jsonb,
    generator_version TEXT NOT NULL,
    seed            INTEGER,
    quality_flags   JSONB NOT NULL DEFAULT '[]'::jsonb,
    metadata        JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (stable_key, version)
);

CREATE UNIQUE INDEX analogy_questions_current_idx
    ON analogy_questions (stable_key) WHERE is_current;

ALTER TABLE review_targets
    ADD CONSTRAINT review_targets_question_fk
    FOREIGN KEY (question_id) REFERENCES analogy_questions(id) ON DELETE CASCADE;

-- ---------------------------------------------------------------------------
-- Dataset releases (immutable)
-- ---------------------------------------------------------------------------

CREATE TABLE dataset_releases (
    id              BIGSERIAL PRIMARY KEY,
    release_id      TEXT NOT NULL UNIQUE,
    selection_criteria JSONB NOT NULL,
    generator_version TEXT NOT NULL,
    review_policy_version TEXT NOT NULL,
    n_train         INTEGER NOT NULL DEFAULT 0,
    n_valid         INTEGER NOT NULL DEFAULT 0,
    export_path     TEXT,
    export_sha256   TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    notes           TEXT
);

CREATE TABLE dataset_release_items (
    release_id      BIGINT NOT NULL REFERENCES dataset_releases(id) ON DELETE CASCADE,
    question_id     BIGINT NOT NULL REFERENCES analogy_questions(id),
    split           TEXT NOT NULL CHECK (split IN ('train', 'valid')),
    assertion_ab_id BIGINT,
    assertion_cd_id BIGINT,
    PRIMARY KEY (release_id, question_id)
);

INSERT INTO schema_migrations (version, description)
VALUES ('0001_init', 'Initial analogy_gold schema')
ON CONFLICT (version) DO NOTHING;

COMMIT;
