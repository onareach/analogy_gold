-- Phase 2: semantic pilot runs, candidate analogies, structured judgments, spend ledger.

BEGIN;

CREATE TABLE IF NOT EXISTS pilot_runs (
    id                  BIGSERIAL PRIMARY KEY,
    run_id              TEXT NOT NULL UNIQUE,
    mode                TEXT NOT NULL CHECK (mode IN ('mock', 'live', 'dry_estimate')),
    seed                INTEGER NOT NULL,
    target_n            INTEGER NOT NULL,
    primary_model       TEXT NOT NULL,
    escalation_model    TEXT NOT NULL,
    reasoning_effort    TEXT NOT NULL,
    escalation_effort   TEXT NOT NULL,
    spend_cap_usd       NUMERIC(12, 6) NOT NULL DEFAULT 0,
    spent_usd           NUMERIC(12, 6) NOT NULL DEFAULT 0,
    status              TEXT NOT NULL DEFAULT 'planned'
                            CHECK (status IN ('planned', 'running', 'paused_cap', 'completed', 'failed', 'awaiting_approval')),
    selection_criteria  JSONB NOT NULL DEFAULT '{}'::jsonb,
    cost_estimate_usd   NUMERIC(12, 6),
    notes               TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at         TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS analogy_candidates (
    id                  BIGSERIAL PRIMARY KEY,
    pilot_run_id        BIGINT REFERENCES pilot_runs(id) ON DELETE CASCADE,
    candidate_key       TEXT NOT NULL,
    broad_category      TEXT NOT NULL CHECK (broad_category IN (
                            'encyclopedic', 'lexical_semantic', 'conceptual'
                        )),
    source_relation     TEXT NOT NULL,
    collection          TEXT NOT NULL,
    assertion_ab_id     BIGINT NOT NULL REFERENCES relationship_assertions(id),
    assertion_cd_id     BIGINT NOT NULL REFERENCES relationship_assertions(id),
    pair_ab             TEXT[] NOT NULL CHECK (cardinality(pair_ab) = 2),
    pair_cd             TEXT[] NOT NULL CHECK (cardinality(pair_cd) = 2),
    sampling_seed       INTEGER NOT NULL,
    sampling_rank       INTEGER NOT NULL,
    deterministic_flags JSONB NOT NULL DEFAULT '[]'::jsonb,
    status              TEXT NOT NULL DEFAULT 'sampled'
                            CHECK (status IN (
                                'sampled', 'rejected_deterministic', 'constructed',
                                'validated', 'escalated', 'accepted', 'rejected',
                                'needs_human', 'skipped'
                            )),
    question_id         BIGINT REFERENCES analogy_questions(id),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (pilot_run_id, candidate_key)
);

CREATE INDEX analogy_candidates_run_idx ON analogy_candidates (pilot_run_id, broad_category);
CREATE INDEX analogy_candidates_status_idx ON analogy_candidates (status);

-- Structured multi-axis judgments (append-only; one row per judgment event).
CREATE TABLE IF NOT EXISTS semantic_judgments (
    id                  BIGSERIAL PRIMARY KEY,
    candidate_id        BIGINT REFERENCES analogy_candidates(id) ON DELETE CASCADE,
    question_id         BIGINT REFERENCES analogy_questions(id) ON DELETE SET NULL,
    stage               TEXT NOT NULL CHECK (stage IN (
                            'relation_screen', 'construction', 'independent_validation',
                            'escalation', 'human'
                        )),
    agent_kind          TEXT NOT NULL CHECK (agent_kind IN (
                            'openai', 'mock_openai', 'human', 'deterministic_rule'
                        )),
    model               TEXT,
    prompt_version      TEXT NOT NULL,
    api_call_id         BIGINT REFERENCES api_calls(id) ON DELETE SET NULL,
    decision            TEXT NOT NULL CHECK (decision IN (
                            'accepted', 'rejected', 'flagged', 'needs_review', 'escalate'
                        )),
    factual_validity    JSONB NOT NULL DEFAULT '{}'::jsonb,
    relational_consistency JSONB NOT NULL DEFAULT '{}'::jsonb,
    analogy_quality     JSONB NOT NULL DEFAULT '{}'::jsonb,
    answer_uniqueness   JSONB NOT NULL DEFAULT '{}'::jsonb,
    training_suitability JSONB NOT NULL DEFAULT '{}'::jsonb,
    overall_reason      TEXT NOT NULL,
    raw_structured      JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX semantic_judgments_candidate_idx ON semantic_judgments (candidate_id, stage, created_at);

CREATE TABLE IF NOT EXISTS spend_ledger (
    id                  BIGSERIAL PRIMARY KEY,
    pilot_run_id        BIGINT REFERENCES pilot_runs(id) ON DELETE CASCADE,
    api_call_id         BIGINT REFERENCES api_calls(id) ON DELETE SET NULL,
    stage               TEXT NOT NULL,
    model               TEXT NOT NULL,
    cost_usd            NUMERIC(12, 6) NOT NULL,
    tokens_in           INTEGER NOT NULL DEFAULT 0,
    tokens_out          INTEGER NOT NULL DEFAULT 0,
    note                TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX spend_ledger_run_idx ON spend_ledger (pilot_run_id, created_at);

INSERT INTO schema_migrations (version, description)
VALUES ('0002_phase2_semantic', 'Phase 2 semantic pilot / judgment / spend tables')
ON CONFLICT (version) DO NOTHING;

COMMIT;
