-- Phase 3: relational precision, lifecycle statuses, gate audit fields.

BEGIN;

-- Lifecycle is separate from legacy pilot status (preserved for history).
ALTER TABLE analogy_candidates
    ADD COLUMN IF NOT EXISTS lifecycle_status TEXT NOT NULL DEFAULT 'candidate';

ALTER TABLE analogy_candidates
    ADD COLUMN IF NOT EXISTS policy_version TEXT;

ALTER TABLE analogy_candidates
    ADD COLUMN IF NOT EXISTS model_decision TEXT;

ALTER TABLE analogy_candidates
    ADD COLUMN IF NOT EXISTS gate_decision TEXT;

ALTER TABLE analogy_candidates
    ADD COLUMN IF NOT EXISTS reason_codes TEXT[] NOT NULL DEFAULT '{}';

-- Drop old lifecycle check if present, then add versioned allowed set.
ALTER TABLE analogy_candidates DROP CONSTRAINT IF EXISTS analogy_candidates_lifecycle_status_check;
ALTER TABLE analogy_candidates
    ADD CONSTRAINT analogy_candidates_lifecycle_status_check CHECK (
        lifecycle_status IN (
            'candidate',
            'automated_rejected',
            'automated_accepted',
            'human_review_required',
            'human_approved',
            'human_rejected',
            'released_for_training'
        )
    );

-- Extend semantic_judgments stage set for policy reassessments / gates.
ALTER TABLE semantic_judgments DROP CONSTRAINT IF EXISTS semantic_judgments_stage_check;
ALTER TABLE semantic_judgments
    ADD CONSTRAINT semantic_judgments_stage_check CHECK (
        stage IN (
            'relation_screen', 'construction', 'independent_validation',
            'escalation', 'human', 'gate', 'policy_reassess'
        )
    );

ALTER TABLE semantic_judgments
    ADD COLUMN IF NOT EXISTS policy_version TEXT;

ALTER TABLE semantic_judgments
    ADD COLUMN IF NOT EXISTS relation_ab JSONB NOT NULL DEFAULT '{}'::jsonb;

ALTER TABLE semantic_judgments
    ADD COLUMN IF NOT EXISTS relation_cd JSONB NOT NULL DEFAULT '{}'::jsonb;

ALTER TABLE semantic_judgments
    ADD COLUMN IF NOT EXISTS alignment JSONB NOT NULL DEFAULT '{}'::jsonb;

ALTER TABLE semantic_judgments
    ADD COLUMN IF NOT EXISTS abstraction_class TEXT;

ALTER TABLE semantic_judgments
    ADD COLUMN IF NOT EXISTS model_decision TEXT;

ALTER TABLE semantic_judgments
    ADD COLUMN IF NOT EXISTS gate_decision TEXT;

ALTER TABLE semantic_judgments
    ADD COLUMN IF NOT EXISTS reason_codes TEXT[] NOT NULL DEFAULT '{}';

CREATE TABLE IF NOT EXISTS policy_versions (
    version         TEXT PRIMARY KEY,
    description     TEXT NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO policy_versions (version, description) VALUES
    ('sem_v1', 'Phase 2 initial semantic review'),
    ('sem_v2', 'Phase 3 relational precision + deterministic gates')
ON CONFLICT (version) DO NOTHING;

CREATE TABLE IF NOT EXISTS rejection_codes (
    code            TEXT NOT NULL,
    policy_version  TEXT NOT NULL REFERENCES policy_versions(version),
    description     TEXT NOT NULL,
    PRIMARY KEY (code, policy_version)
);

INSERT INTO rejection_codes (code, policy_version, description) VALUES
    ('RELATION_TYPE_MISMATCH', 'sem_v2', 'Independently characterized relation types do not match'),
    ('ROLE_ALIGNMENT_FAILURE', 'sem_v2', 'Corresponding arguments play inconsistent semantic roles'),
    ('MODALITY_MISMATCH', 'sem_v2', 'Necessity/possibility/definitional status differs materially'),
    ('OVERBROAD_RELATION', 'sem_v2', 'Shared abstraction is too weak (weak_broad_similarity)'),
    ('AMBIGUOUS_FACT', 'sem_v2', 'Unresolved factual uncertainty'),
    ('MULTIPLE_DEFENSIBLE_ANSWERS', 'sem_v2', 'More than one MC option is defensible'),
    ('UNSUPPORTED_SOURCE_ASSERTION', 'sem_v2', 'Source pair not supported under a clear interpretation'),
    ('TRAINING_SHORTCUT', 'sem_v2', 'Solvable by surface cues or obscure recall rather than relation'),
    ('INSUFFICIENT_EVIDENCE', 'sem_v2', 'Not enough evidence for a sound analogy judgment'),
    ('DIRECTION_MISMATCH', 'sem_v2', 'Relationship directions do not align'),
    ('OMITTED_PARTICIPANT', 'sem_v2', 'Omitted participant materially changes the relation')
ON CONFLICT DO NOTHING;

CREATE INDEX IF NOT EXISTS analogy_candidates_lifecycle_idx
    ON analogy_candidates (lifecycle_status);

INSERT INTO schema_migrations (version, description)
VALUES ('0003_phase3_precision', 'Phase 3 relational precision / lifecycle / gate fields')
ON CONFLICT (version) DO NOTHING;

COMMIT;
