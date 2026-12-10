-- Phase 4: timing instrumentation, sem_v3 stages, deadline statuses.

BEGIN;

ALTER TABLE api_calls
    ADD COLUMN IF NOT EXISTS request_started_at TIMESTAMPTZ;

ALTER TABLE api_calls
    ADD COLUMN IF NOT EXISTS request_finished_at TIMESTAMPTZ;

ALTER TABLE api_calls
    ADD COLUMN IF NOT EXISTS duration_ms INTEGER;

ALTER TABLE api_calls
    ADD COLUMN IF NOT EXISTS reasoning_tokens INTEGER;

ALTER TABLE api_calls
    ADD COLUMN IF NOT EXISTS text_tokens INTEGER;

ALTER TABLE api_calls
    ADD COLUMN IF NOT EXISTS timed_out BOOLEAN NOT NULL DEFAULT FALSE;

ALTER TABLE api_calls
    ADD COLUMN IF NOT EXISTS retry_backoff_ms INTEGER NOT NULL DEFAULT 0;

ALTER TABLE analogy_candidates
    ADD COLUMN IF NOT EXISTS elimination_stage TEXT;

ALTER TABLE analogy_candidates DROP CONSTRAINT IF EXISTS analogy_candidates_status_check;
ALTER TABLE analogy_candidates
    ADD CONSTRAINT analogy_candidates_status_check CHECK (
        status IN (
            'sampled', 'rejected_deterministic', 'constructed',
            'validated', 'escalated', 'accepted', 'rejected',
            'needs_human', 'skipped', 'unfinished'
        )
    );

ALTER TABLE pilot_runs DROP CONSTRAINT IF EXISTS pilot_runs_status_check;
ALTER TABLE pilot_runs
    ADD CONSTRAINT pilot_runs_status_check CHECK (
        status IN (
            'planned', 'running', 'paused_cap', 'paused_deadline',
            'completed', 'failed', 'failed_deadline', 'awaiting_approval'
        )
    );

ALTER TABLE semantic_judgments DROP CONSTRAINT IF EXISTS semantic_judgments_stage_check;
ALTER TABLE semantic_judgments
    ADD CONSTRAINT semantic_judgments_stage_check CHECK (
        stage IN (
            'relation_screen', 'screen', 'construction', 'independent_validation',
            'escalation', 'human', 'gate', 'policy_reassess'
        )
    );

INSERT INTO policy_versions (version, description) VALUES
    ('sem_v3', 'Phase 4 staged screen/construct/validate with deadlines')
ON CONFLICT (version) DO NOTHING;

INSERT INTO schema_migrations (version, description)
VALUES ('0004_phase4_fast', 'Phase 4 timing / deadline / screen stage')
ON CONFLICT (version) DO NOTHING;

COMMIT;
