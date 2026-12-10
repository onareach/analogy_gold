-- HISTORICAL. This is the schema as it was on 2026-11-24. These tables were
-- removed in the architecture revision of 2026-11-25. The current schema is in
-- docs/database_schema.sql. See README.md in this folder.
--
-- =============================================================================
-- analogy_gold: current database schema (definitions only, no data)
-- =============================================================================
--
-- What this file is
--   A schema-only snapshot of the live `analogy_gold` PostgreSQL database,
--   produced with `pg_dump --schema-only`. Everything below the header is the
--   unedited output of pg_dump. It contains table, sequence, constraint, index,
--   and privilege definitions. It contains no rows.
--
-- Source
--   Database : analogy_gold  (project-local cluster, 127.0.0.1:55432)
--   Server   : PostgreSQL 16.9 (Homebrew)
--   Role     : analogy_gold  (owner of every table and sequence)
--   Captured : 2026-11-24 21:51:25 PST
--   Command  : pg_dump --schema-only <ANALOGY_GOLD_DATABASE_URL>
--              (session forced read-only; the database was not modified)
--
-- Contents
--   1 schema (public); 19 tables; 13 sequences; 19 primary keys;
--   8 unique constraints; 28 foreign keys; 25 check constraints;
--   15 additional indexes (2 of them unique partial indexes).
--   No views, functions, triggers, rules, row-level-security policies,
--   custom types, or extensions other than the built-in plpgsql.
--   No table or column carries a database comment.
--
-- This file is a record, not a migration
--   It is not part of the migration sequence in `migrations/` and is not
--   intended to be executed against the live database. Column order within
--   each table reflects the order in which columns were added by successive
--   migrations.
--
-- Relationship to the migration files (verified 2026-11-24)
--   The four files in `migrations/` were replayed into an empty scratch
--   PostgreSQL 16.9 instance and the result compared with this schema.
--
--   * Replayed the way the application applies them (`db/migrate.py`, which
--     creates `schema_migrations` itself before running any file): the
--     resulting schema is IDENTICAL to this one.
--
--   * Replayed as plain SQL files, in filename order, with nothing else:
--     the resulting schema differs in exactly ONE place:
--
--         live database   : schema_migrations.description text DEFAULT ''::text NOT NULL
--         0001_init.sql   : schema_migrations.description TEXT NOT NULL
--
--     The DEFAULT '' comes from `db/migrate.py`, not from any migration file.
--
--   * Ownership and privileges (the OWNER TO lines and the three GRANT /
--     ALTER DEFAULT PRIVILEGES statements at the end) are established by
--     `scripts/pg_local.sh provision`, not by the migration files.
--
--   See `database_migration_history.md` for the full comparison and
--   `current_database_inventory.md` for a description of every table.
--
-- =============================================================================

--
-- PostgreSQL database dump
--

-- Dumped from database version 16.9 (Homebrew)
-- Dumped by pg_dump version 16.9 (Homebrew)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: analogy_candidates; Type: TABLE; Schema: public; Owner: analogy_gold
--

CREATE TABLE public.analogy_candidates (
    id bigint NOT NULL,
    pilot_run_id bigint,
    candidate_key text NOT NULL,
    broad_category text NOT NULL,
    source_relation text NOT NULL,
    collection text NOT NULL,
    assertion_ab_id bigint NOT NULL,
    assertion_cd_id bigint NOT NULL,
    pair_ab text[] NOT NULL,
    pair_cd text[] NOT NULL,
    sampling_seed integer NOT NULL,
    sampling_rank integer NOT NULL,
    deterministic_flags jsonb DEFAULT '[]'::jsonb NOT NULL,
    status text DEFAULT 'sampled'::text NOT NULL,
    question_id bigint,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    lifecycle_status text DEFAULT 'candidate'::text NOT NULL,
    policy_version text,
    model_decision text,
    gate_decision text,
    reason_codes text[] DEFAULT '{}'::text[] NOT NULL,
    elimination_stage text,
    CONSTRAINT analogy_candidates_broad_category_check CHECK ((broad_category = ANY (ARRAY['encyclopedic'::text, 'lexical_semantic'::text, 'conceptual'::text]))),
    CONSTRAINT analogy_candidates_lifecycle_status_check CHECK ((lifecycle_status = ANY (ARRAY['candidate'::text, 'automated_rejected'::text, 'automated_accepted'::text, 'human_review_required'::text, 'human_approved'::text, 'human_rejected'::text, 'released_for_training'::text]))),
    CONSTRAINT analogy_candidates_pair_ab_check CHECK ((cardinality(pair_ab) = 2)),
    CONSTRAINT analogy_candidates_pair_cd_check CHECK ((cardinality(pair_cd) = 2)),
    CONSTRAINT analogy_candidates_status_check CHECK ((status = ANY (ARRAY['sampled'::text, 'rejected_deterministic'::text, 'constructed'::text, 'validated'::text, 'escalated'::text, 'accepted'::text, 'rejected'::text, 'needs_human'::text, 'skipped'::text, 'unfinished'::text])))
);


ALTER TABLE public.analogy_candidates OWNER TO analogy_gold;

--
-- Name: analogy_candidates_id_seq; Type: SEQUENCE; Schema: public; Owner: analogy_gold
--

CREATE SEQUENCE public.analogy_candidates_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.analogy_candidates_id_seq OWNER TO analogy_gold;

--
-- Name: analogy_candidates_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: analogy_gold
--

ALTER SEQUENCE public.analogy_candidates_id_seq OWNED BY public.analogy_candidates.id;


--
-- Name: analogy_questions; Type: TABLE; Schema: public; Owner: analogy_gold
--

CREATE TABLE public.analogy_questions (
    id bigint NOT NULL,
    stable_key text NOT NULL,
    version integer DEFAULT 1 NOT NULL,
    is_current boolean DEFAULT true NOT NULL,
    supersedes_id bigint,
    assertion_ab_id bigint,
    assertion_cd_id bigint,
    broad_category text,
    source_relation text,
    pair_ab text[] NOT NULL,
    pair_cd text[] NOT NULL,
    stem text[] NOT NULL,
    options text[] NOT NULL,
    answer_index integer NOT NULL,
    answer_letter character(1) NOT NULL,
    answer_text text NOT NULL,
    prompt text NOT NULL,
    distractor_strategies jsonb DEFAULT '{}'::jsonb NOT NULL,
    generator_version text NOT NULL,
    seed integer,
    quality_flags jsonb DEFAULT '[]'::jsonb NOT NULL,
    metadata jsonb DEFAULT '{}'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT analogy_questions_answer_index_check CHECK (((answer_index >= 0) AND (answer_index <= 3))),
    CONSTRAINT analogy_questions_answer_letter_check CHECK ((answer_letter = ANY (ARRAY['A'::bpchar, 'B'::bpchar, 'C'::bpchar, 'D'::bpchar]))),
    CONSTRAINT analogy_questions_options_check CHECK ((cardinality(options) = 4)),
    CONSTRAINT analogy_questions_pair_ab_check CHECK ((cardinality(pair_ab) = 2)),
    CONSTRAINT analogy_questions_pair_cd_check CHECK ((cardinality(pair_cd) = 2))
);


ALTER TABLE public.analogy_questions OWNER TO analogy_gold;

--
-- Name: analogy_questions_id_seq; Type: SEQUENCE; Schema: public; Owner: analogy_gold
--

CREATE SEQUENCE public.analogy_questions_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.analogy_questions_id_seq OWNER TO analogy_gold;

--
-- Name: analogy_questions_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: analogy_gold
--

ALTER SEQUENCE public.analogy_questions_id_seq OWNED BY public.analogy_questions.id;


--
-- Name: api_call_targets; Type: TABLE; Schema: public; Owner: analogy_gold
--

CREATE TABLE public.api_call_targets (
    api_call_id bigint NOT NULL,
    target_id bigint NOT NULL
);


ALTER TABLE public.api_call_targets OWNER TO analogy_gold;

--
-- Name: api_calls; Type: TABLE; Schema: public; Owner: analogy_gold
--

CREATE TABLE public.api_calls (
    id bigint NOT NULL,
    provider text DEFAULT 'openai'::text NOT NULL,
    model text NOT NULL,
    prompt_template text NOT NULL,
    prompt_version text NOT NULL,
    request_params jsonb DEFAULT '{}'::jsonb NOT NULL,
    request_payload jsonb NOT NULL,
    response_payload jsonb,
    request_hash text NOT NULL,
    status text DEFAULT 'pending'::text NOT NULL,
    http_status integer,
    token_prompt integer,
    token_completion integer,
    token_total integer,
    cost_usd_estimate numeric(12,6),
    attempt integer DEFAULT 1 NOT NULL,
    error_message text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    finished_at timestamp with time zone,
    request_started_at timestamp with time zone,
    request_finished_at timestamp with time zone,
    duration_ms integer,
    reasoning_tokens integer,
    text_tokens integer,
    timed_out boolean DEFAULT false NOT NULL,
    retry_backoff_ms integer DEFAULT 0 NOT NULL,
    CONSTRAINT api_calls_status_check CHECK ((status = ANY (ARRAY['pending'::text, 'succeeded'::text, 'failed'::text, 'cached'::text, 'skipped'::text])))
);


ALTER TABLE public.api_calls OWNER TO analogy_gold;

--
-- Name: api_calls_id_seq; Type: SEQUENCE; Schema: public; Owner: analogy_gold
--

CREATE SEQUENCE public.api_calls_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.api_calls_id_seq OWNER TO analogy_gold;

--
-- Name: api_calls_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: analogy_gold
--

ALTER SEQUENCE public.api_calls_id_seq OWNED BY public.api_calls.id;


--
-- Name: dataset_release_items; Type: TABLE; Schema: public; Owner: analogy_gold
--

CREATE TABLE public.dataset_release_items (
    release_id bigint NOT NULL,
    question_id bigint NOT NULL,
    split text NOT NULL,
    assertion_ab_id bigint,
    assertion_cd_id bigint,
    CONSTRAINT dataset_release_items_split_check CHECK ((split = ANY (ARRAY['train'::text, 'valid'::text])))
);


ALTER TABLE public.dataset_release_items OWNER TO analogy_gold;

--
-- Name: dataset_releases; Type: TABLE; Schema: public; Owner: analogy_gold
--

CREATE TABLE public.dataset_releases (
    id bigint NOT NULL,
    release_id text NOT NULL,
    selection_criteria jsonb NOT NULL,
    generator_version text NOT NULL,
    review_policy_version text NOT NULL,
    n_train integer DEFAULT 0 NOT NULL,
    n_valid integer DEFAULT 0 NOT NULL,
    export_path text,
    export_sha256 text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    notes text
);


ALTER TABLE public.dataset_releases OWNER TO analogy_gold;

--
-- Name: dataset_releases_id_seq; Type: SEQUENCE; Schema: public; Owner: analogy_gold
--

CREATE SEQUENCE public.dataset_releases_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.dataset_releases_id_seq OWNER TO analogy_gold;

--
-- Name: dataset_releases_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: analogy_gold
--

ALTER SEQUENCE public.dataset_releases_id_seq OWNED BY public.dataset_releases.id;


--
-- Name: import_batches; Type: TABLE; Schema: public; Owner: analogy_gold
--

CREATE TABLE public.import_batches (
    id bigint NOT NULL,
    source_repo text NOT NULL,
    source_commit text,
    source_filename text NOT NULL,
    source_path text NOT NULL,
    file_sha256 text NOT NULL,
    collection text NOT NULL,
    importer_version text NOT NULL,
    started_at timestamp with time zone DEFAULT now() NOT NULL,
    finished_at timestamp with time zone,
    status text DEFAULT 'running'::text NOT NULL,
    rows_seen bigint DEFAULT 0 NOT NULL,
    rows_imported bigint DEFAULT 0 NOT NULL,
    rows_duplicate bigint DEFAULT 0 NOT NULL,
    rows_malformed bigint DEFAULT 0 NOT NULL,
    error_summary text,
    CONSTRAINT import_batches_collection_check CHECK ((collection = ANY (ARRAY['same_relation_conceptnet'::text, 'same_relation_wikidata'::text, 'analogous_relation_conceptnet'::text, 'analogous_relation_wikidata'::text]))),
    CONSTRAINT import_batches_status_check CHECK ((status = ANY (ARRAY['running'::text, 'succeeded'::text, 'failed'::text, 'partial'::text])))
);


ALTER TABLE public.import_batches OWNER TO analogy_gold;

--
-- Name: import_batches_id_seq; Type: SEQUENCE; Schema: public; Owner: analogy_gold
--

CREATE SEQUENCE public.import_batches_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.import_batches_id_seq OWNER TO analogy_gold;

--
-- Name: import_batches_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: analogy_gold
--

ALTER SEQUENCE public.import_batches_id_seq OWNED BY public.import_batches.id;


--
-- Name: import_errors; Type: TABLE; Schema: public; Owner: analogy_gold
--

CREATE TABLE public.import_errors (
    id bigint NOT NULL,
    batch_id bigint NOT NULL,
    line_number bigint,
    error_kind text NOT NULL,
    message text NOT NULL,
    raw_excerpt text,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.import_errors OWNER TO analogy_gold;

--
-- Name: import_errors_id_seq; Type: SEQUENCE; Schema: public; Owner: analogy_gold
--

CREATE SEQUENCE public.import_errors_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.import_errors_id_seq OWNER TO analogy_gold;

--
-- Name: import_errors_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: analogy_gold
--

ALTER SEQUENCE public.import_errors_id_seq OWNED BY public.import_errors.id;


--
-- Name: pilot_runs; Type: TABLE; Schema: public; Owner: analogy_gold
--

CREATE TABLE public.pilot_runs (
    id bigint NOT NULL,
    run_id text NOT NULL,
    mode text NOT NULL,
    seed integer NOT NULL,
    target_n integer NOT NULL,
    primary_model text NOT NULL,
    escalation_model text NOT NULL,
    reasoning_effort text NOT NULL,
    escalation_effort text NOT NULL,
    spend_cap_usd numeric(12,6) DEFAULT 0 NOT NULL,
    spent_usd numeric(12,6) DEFAULT 0 NOT NULL,
    status text DEFAULT 'planned'::text NOT NULL,
    selection_criteria jsonb DEFAULT '{}'::jsonb NOT NULL,
    cost_estimate_usd numeric(12,6),
    notes text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    finished_at timestamp with time zone,
    CONSTRAINT pilot_runs_mode_check CHECK ((mode = ANY (ARRAY['mock'::text, 'live'::text, 'dry_estimate'::text]))),
    CONSTRAINT pilot_runs_status_check CHECK ((status = ANY (ARRAY['planned'::text, 'running'::text, 'paused_cap'::text, 'paused_deadline'::text, 'completed'::text, 'failed'::text, 'failed_deadline'::text, 'awaiting_approval'::text])))
);


ALTER TABLE public.pilot_runs OWNER TO analogy_gold;

--
-- Name: pilot_runs_id_seq; Type: SEQUENCE; Schema: public; Owner: analogy_gold
--

CREATE SEQUENCE public.pilot_runs_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.pilot_runs_id_seq OWNER TO analogy_gold;

--
-- Name: pilot_runs_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: analogy_gold
--

ALTER SEQUENCE public.pilot_runs_id_seq OWNED BY public.pilot_runs.id;


--
-- Name: policy_versions; Type: TABLE; Schema: public; Owner: analogy_gold
--

CREATE TABLE public.policy_versions (
    version text NOT NULL,
    description text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.policy_versions OWNER TO analogy_gold;

--
-- Name: rejection_codes; Type: TABLE; Schema: public; Owner: analogy_gold
--

CREATE TABLE public.rejection_codes (
    code text NOT NULL,
    policy_version text NOT NULL,
    description text NOT NULL
);


ALTER TABLE public.rejection_codes OWNER TO analogy_gold;

--
-- Name: relationship_assertions; Type: TABLE; Schema: public; Owner: analogy_gold
--

CREATE TABLE public.relationship_assertions (
    id bigint NOT NULL,
    group_id bigint NOT NULL,
    batch_id bigint NOT NULL,
    collection text NOT NULL,
    record_schema text NOT NULL,
    relation_label text NOT NULL,
    wikidata_pid text,
    subject_text text NOT NULL,
    object_text text NOT NULL,
    pivot_text text,
    analogous_side text,
    source_score double precision,
    assertion_ordinal integer NOT NULL,
    assertion_sha256 text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT relationship_assertions_analogous_side_check CHECK (((analogous_side IS NULL) OR (analogous_side = ANY (ARRAY['r1'::text, 'r2'::text]))))
);


ALTER TABLE public.relationship_assertions OWNER TO analogy_gold;

--
-- Name: relationship_assertions_id_seq; Type: SEQUENCE; Schema: public; Owner: analogy_gold
--

CREATE SEQUENCE public.relationship_assertions_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.relationship_assertions_id_seq OWNER TO analogy_gold;

--
-- Name: relationship_assertions_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: analogy_gold
--

ALTER SEQUENCE public.relationship_assertions_id_seq OWNED BY public.relationship_assertions.id;


--
-- Name: review_events; Type: TABLE; Schema: public; Owner: analogy_gold
--

CREATE TABLE public.review_events (
    id bigint NOT NULL,
    target_id bigint NOT NULL,
    previous_event_id bigint,
    agent_kind text NOT NULL,
    agent_name text NOT NULL,
    agent_version text NOT NULL,
    decision text NOT NULL,
    reason text NOT NULL,
    evidence jsonb DEFAULT '{}'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT review_events_agent_kind_check CHECK ((agent_kind = ANY (ARRAY['deterministic_rule'::text, 'openai'::text, 'human'::text, 'mock_openai'::text]))),
    CONSTRAINT review_events_decision_check CHECK ((decision = ANY (ARRAY['accepted'::text, 'rejected'::text, 'flagged'::text, 'needs_review'::text])))
);


ALTER TABLE public.review_events OWNER TO analogy_gold;

--
-- Name: review_events_id_seq; Type: SEQUENCE; Schema: public; Owner: analogy_gold
--

CREATE SEQUENCE public.review_events_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.review_events_id_seq OWNER TO analogy_gold;

--
-- Name: review_events_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: analogy_gold
--

ALTER SEQUENCE public.review_events_id_seq OWNED BY public.review_events.id;


--
-- Name: review_status_current; Type: TABLE; Schema: public; Owner: analogy_gold
--

CREATE TABLE public.review_status_current (
    target_id bigint NOT NULL,
    latest_event_id bigint NOT NULL,
    decision text NOT NULL,
    agent_kind text NOT NULL,
    agent_version text NOT NULL,
    reason text NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.review_status_current OWNER TO analogy_gold;

--
-- Name: review_targets; Type: TABLE; Schema: public; Owner: analogy_gold
--

CREATE TABLE public.review_targets (
    id bigint NOT NULL,
    target_kind text NOT NULL,
    assertion_id bigint,
    question_id bigint,
    group_id bigint,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT review_targets_one_ref CHECK ((((target_kind = 'relationship_assertion'::text) AND (assertion_id IS NOT NULL) AND (question_id IS NULL) AND (group_id IS NULL)) OR ((target_kind = 'analogy_question'::text) AND (question_id IS NOT NULL) AND (assertion_id IS NULL) AND (group_id IS NULL)) OR ((target_kind = 'relation_group'::text) AND (group_id IS NOT NULL) AND (assertion_id IS NULL) AND (question_id IS NULL)))),
    CONSTRAINT review_targets_target_kind_check CHECK ((target_kind = ANY (ARRAY['relationship_assertion'::text, 'analogy_question'::text, 'relation_group'::text])))
);


ALTER TABLE public.review_targets OWNER TO analogy_gold;

--
-- Name: review_targets_id_seq; Type: SEQUENCE; Schema: public; Owner: analogy_gold
--

CREATE SEQUENCE public.review_targets_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.review_targets_id_seq OWNER TO analogy_gold;

--
-- Name: review_targets_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: analogy_gold
--

ALTER SEQUENCE public.review_targets_id_seq OWNED BY public.review_targets.id;


--
-- Name: schema_migrations; Type: TABLE; Schema: public; Owner: analogy_gold
--

CREATE TABLE public.schema_migrations (
    version text NOT NULL,
    applied_at timestamp with time zone DEFAULT now() NOT NULL,
    description text DEFAULT ''::text NOT NULL
);


ALTER TABLE public.schema_migrations OWNER TO analogy_gold;

--
-- Name: semantic_judgments; Type: TABLE; Schema: public; Owner: analogy_gold
--

CREATE TABLE public.semantic_judgments (
    id bigint NOT NULL,
    candidate_id bigint,
    question_id bigint,
    stage text NOT NULL,
    agent_kind text NOT NULL,
    model text,
    prompt_version text NOT NULL,
    api_call_id bigint,
    decision text NOT NULL,
    factual_validity jsonb DEFAULT '{}'::jsonb NOT NULL,
    relational_consistency jsonb DEFAULT '{}'::jsonb NOT NULL,
    analogy_quality jsonb DEFAULT '{}'::jsonb NOT NULL,
    answer_uniqueness jsonb DEFAULT '{}'::jsonb NOT NULL,
    training_suitability jsonb DEFAULT '{}'::jsonb NOT NULL,
    overall_reason text NOT NULL,
    raw_structured jsonb DEFAULT '{}'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    policy_version text,
    relation_ab jsonb DEFAULT '{}'::jsonb NOT NULL,
    relation_cd jsonb DEFAULT '{}'::jsonb NOT NULL,
    alignment jsonb DEFAULT '{}'::jsonb NOT NULL,
    abstraction_class text,
    model_decision text,
    gate_decision text,
    reason_codes text[] DEFAULT '{}'::text[] NOT NULL,
    CONSTRAINT semantic_judgments_agent_kind_check CHECK ((agent_kind = ANY (ARRAY['openai'::text, 'mock_openai'::text, 'human'::text, 'deterministic_rule'::text]))),
    CONSTRAINT semantic_judgments_decision_check CHECK ((decision = ANY (ARRAY['accepted'::text, 'rejected'::text, 'flagged'::text, 'needs_review'::text, 'escalate'::text]))),
    CONSTRAINT semantic_judgments_stage_check CHECK ((stage = ANY (ARRAY['relation_screen'::text, 'screen'::text, 'construction'::text, 'independent_validation'::text, 'escalation'::text, 'human'::text, 'gate'::text, 'policy_reassess'::text])))
);


ALTER TABLE public.semantic_judgments OWNER TO analogy_gold;

--
-- Name: semantic_judgments_id_seq; Type: SEQUENCE; Schema: public; Owner: analogy_gold
--

CREATE SEQUENCE public.semantic_judgments_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.semantic_judgments_id_seq OWNER TO analogy_gold;

--
-- Name: semantic_judgments_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: analogy_gold
--

ALTER SEQUENCE public.semantic_judgments_id_seq OWNED BY public.semantic_judgments.id;


--
-- Name: source_relation_groups; Type: TABLE; Schema: public; Owner: analogy_gold
--

CREATE TABLE public.source_relation_groups (
    id bigint NOT NULL,
    batch_id bigint NOT NULL,
    collection text NOT NULL,
    line_number bigint NOT NULL,
    relation_label text NOT NULL,
    wikidata_pid text,
    relation_label_2 text,
    wikidata_pid_2 text,
    record_schema text NOT NULL,
    pair_count integer DEFAULT 0 NOT NULL,
    raw_payload jsonb NOT NULL,
    content_sha256 text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT source_relation_groups_record_schema_check CHECK ((record_schema = ANY (ARRAY['same_relation_pairs'::text, 'analogous_relation_pair_lists'::text, 'analogous_relation_triples'::text])))
);


ALTER TABLE public.source_relation_groups OWNER TO analogy_gold;

--
-- Name: source_relation_groups_id_seq; Type: SEQUENCE; Schema: public; Owner: analogy_gold
--

CREATE SEQUENCE public.source_relation_groups_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.source_relation_groups_id_seq OWNER TO analogy_gold;

--
-- Name: source_relation_groups_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: analogy_gold
--

ALTER SEQUENCE public.source_relation_groups_id_seq OWNED BY public.source_relation_groups.id;


--
-- Name: spend_ledger; Type: TABLE; Schema: public; Owner: analogy_gold
--

CREATE TABLE public.spend_ledger (
    id bigint NOT NULL,
    pilot_run_id bigint,
    api_call_id bigint,
    stage text NOT NULL,
    model text NOT NULL,
    cost_usd numeric(12,6) NOT NULL,
    tokens_in integer DEFAULT 0 NOT NULL,
    tokens_out integer DEFAULT 0 NOT NULL,
    note text,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.spend_ledger OWNER TO analogy_gold;

--
-- Name: spend_ledger_id_seq; Type: SEQUENCE; Schema: public; Owner: analogy_gold
--

CREATE SEQUENCE public.spend_ledger_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.spend_ledger_id_seq OWNER TO analogy_gold;

--
-- Name: spend_ledger_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: analogy_gold
--

ALTER SEQUENCE public.spend_ledger_id_seq OWNED BY public.spend_ledger.id;


--
-- Name: analogy_candidates id; Type: DEFAULT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.analogy_candidates ALTER COLUMN id SET DEFAULT nextval('public.analogy_candidates_id_seq'::regclass);


--
-- Name: analogy_questions id; Type: DEFAULT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.analogy_questions ALTER COLUMN id SET DEFAULT nextval('public.analogy_questions_id_seq'::regclass);


--
-- Name: api_calls id; Type: DEFAULT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.api_calls ALTER COLUMN id SET DEFAULT nextval('public.api_calls_id_seq'::regclass);


--
-- Name: dataset_releases id; Type: DEFAULT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.dataset_releases ALTER COLUMN id SET DEFAULT nextval('public.dataset_releases_id_seq'::regclass);


--
-- Name: import_batches id; Type: DEFAULT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.import_batches ALTER COLUMN id SET DEFAULT nextval('public.import_batches_id_seq'::regclass);


--
-- Name: import_errors id; Type: DEFAULT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.import_errors ALTER COLUMN id SET DEFAULT nextval('public.import_errors_id_seq'::regclass);


--
-- Name: pilot_runs id; Type: DEFAULT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.pilot_runs ALTER COLUMN id SET DEFAULT nextval('public.pilot_runs_id_seq'::regclass);


--
-- Name: relationship_assertions id; Type: DEFAULT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.relationship_assertions ALTER COLUMN id SET DEFAULT nextval('public.relationship_assertions_id_seq'::regclass);


--
-- Name: review_events id; Type: DEFAULT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.review_events ALTER COLUMN id SET DEFAULT nextval('public.review_events_id_seq'::regclass);


--
-- Name: review_targets id; Type: DEFAULT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.review_targets ALTER COLUMN id SET DEFAULT nextval('public.review_targets_id_seq'::regclass);


--
-- Name: semantic_judgments id; Type: DEFAULT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.semantic_judgments ALTER COLUMN id SET DEFAULT nextval('public.semantic_judgments_id_seq'::regclass);


--
-- Name: source_relation_groups id; Type: DEFAULT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.source_relation_groups ALTER COLUMN id SET DEFAULT nextval('public.source_relation_groups_id_seq'::regclass);


--
-- Name: spend_ledger id; Type: DEFAULT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.spend_ledger ALTER COLUMN id SET DEFAULT nextval('public.spend_ledger_id_seq'::regclass);


--
-- Name: analogy_candidates analogy_candidates_pilot_run_id_candidate_key_key; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.analogy_candidates
    ADD CONSTRAINT analogy_candidates_pilot_run_id_candidate_key_key UNIQUE (pilot_run_id, candidate_key);


--
-- Name: analogy_candidates analogy_candidates_pkey; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.analogy_candidates
    ADD CONSTRAINT analogy_candidates_pkey PRIMARY KEY (id);


--
-- Name: analogy_questions analogy_questions_pkey; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.analogy_questions
    ADD CONSTRAINT analogy_questions_pkey PRIMARY KEY (id);


--
-- Name: analogy_questions analogy_questions_stable_key_version_key; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.analogy_questions
    ADD CONSTRAINT analogy_questions_stable_key_version_key UNIQUE (stable_key, version);


--
-- Name: api_call_targets api_call_targets_pkey; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.api_call_targets
    ADD CONSTRAINT api_call_targets_pkey PRIMARY KEY (api_call_id, target_id);


--
-- Name: api_calls api_calls_pkey; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.api_calls
    ADD CONSTRAINT api_calls_pkey PRIMARY KEY (id);


--
-- Name: dataset_release_items dataset_release_items_pkey; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.dataset_release_items
    ADD CONSTRAINT dataset_release_items_pkey PRIMARY KEY (release_id, question_id);


--
-- Name: dataset_releases dataset_releases_pkey; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.dataset_releases
    ADD CONSTRAINT dataset_releases_pkey PRIMARY KEY (id);


--
-- Name: dataset_releases dataset_releases_release_id_key; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.dataset_releases
    ADD CONSTRAINT dataset_releases_release_id_key UNIQUE (release_id);


--
-- Name: import_batches import_batches_file_sha256_collection_importer_version_key; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.import_batches
    ADD CONSTRAINT import_batches_file_sha256_collection_importer_version_key UNIQUE (file_sha256, collection, importer_version);


--
-- Name: import_batches import_batches_pkey; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.import_batches
    ADD CONSTRAINT import_batches_pkey PRIMARY KEY (id);


--
-- Name: import_errors import_errors_pkey; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.import_errors
    ADD CONSTRAINT import_errors_pkey PRIMARY KEY (id);


--
-- Name: pilot_runs pilot_runs_pkey; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.pilot_runs
    ADD CONSTRAINT pilot_runs_pkey PRIMARY KEY (id);


--
-- Name: pilot_runs pilot_runs_run_id_key; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.pilot_runs
    ADD CONSTRAINT pilot_runs_run_id_key UNIQUE (run_id);


--
-- Name: policy_versions policy_versions_pkey; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.policy_versions
    ADD CONSTRAINT policy_versions_pkey PRIMARY KEY (version);


--
-- Name: rejection_codes rejection_codes_pkey; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.rejection_codes
    ADD CONSTRAINT rejection_codes_pkey PRIMARY KEY (code, policy_version);


--
-- Name: relationship_assertions relationship_assertions_assertion_sha256_key; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.relationship_assertions
    ADD CONSTRAINT relationship_assertions_assertion_sha256_key UNIQUE (assertion_sha256);


--
-- Name: relationship_assertions relationship_assertions_pkey; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.relationship_assertions
    ADD CONSTRAINT relationship_assertions_pkey PRIMARY KEY (id);


--
-- Name: review_events review_events_pkey; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.review_events
    ADD CONSTRAINT review_events_pkey PRIMARY KEY (id);


--
-- Name: review_status_current review_status_current_pkey; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.review_status_current
    ADD CONSTRAINT review_status_current_pkey PRIMARY KEY (target_id);


--
-- Name: review_targets review_targets_pkey; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.review_targets
    ADD CONSTRAINT review_targets_pkey PRIMARY KEY (id);


--
-- Name: schema_migrations schema_migrations_pkey; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.schema_migrations
    ADD CONSTRAINT schema_migrations_pkey PRIMARY KEY (version);


--
-- Name: semantic_judgments semantic_judgments_pkey; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.semantic_judgments
    ADD CONSTRAINT semantic_judgments_pkey PRIMARY KEY (id);


--
-- Name: source_relation_groups source_relation_groups_batch_id_line_number_key; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.source_relation_groups
    ADD CONSTRAINT source_relation_groups_batch_id_line_number_key UNIQUE (batch_id, line_number);


--
-- Name: source_relation_groups source_relation_groups_content_sha256_key; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.source_relation_groups
    ADD CONSTRAINT source_relation_groups_content_sha256_key UNIQUE (content_sha256);


--
-- Name: source_relation_groups source_relation_groups_pkey; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.source_relation_groups
    ADD CONSTRAINT source_relation_groups_pkey PRIMARY KEY (id);


--
-- Name: spend_ledger spend_ledger_pkey; Type: CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.spend_ledger
    ADD CONSTRAINT spend_ledger_pkey PRIMARY KEY (id);


--
-- Name: analogy_candidates_lifecycle_idx; Type: INDEX; Schema: public; Owner: analogy_gold
--

CREATE INDEX analogy_candidates_lifecycle_idx ON public.analogy_candidates USING btree (lifecycle_status);


--
-- Name: analogy_candidates_run_idx; Type: INDEX; Schema: public; Owner: analogy_gold
--

CREATE INDEX analogy_candidates_run_idx ON public.analogy_candidates USING btree (pilot_run_id, broad_category);


--
-- Name: analogy_candidates_status_idx; Type: INDEX; Schema: public; Owner: analogy_gold
--

CREATE INDEX analogy_candidates_status_idx ON public.analogy_candidates USING btree (status);


--
-- Name: analogy_questions_current_idx; Type: INDEX; Schema: public; Owner: analogy_gold
--

CREATE UNIQUE INDEX analogy_questions_current_idx ON public.analogy_questions USING btree (stable_key) WHERE is_current;


--
-- Name: api_calls_cache_idx; Type: INDEX; Schema: public; Owner: analogy_gold
--

CREATE UNIQUE INDEX api_calls_cache_idx ON public.api_calls USING btree (request_hash) WHERE (status = ANY (ARRAY['succeeded'::text, 'cached'::text]));


--
-- Name: relationship_assertions_collection_idx; Type: INDEX; Schema: public; Owner: analogy_gold
--

CREATE INDEX relationship_assertions_collection_idx ON public.relationship_assertions USING btree (collection);


--
-- Name: relationship_assertions_group_idx; Type: INDEX; Schema: public; Owner: analogy_gold
--

CREATE INDEX relationship_assertions_group_idx ON public.relationship_assertions USING btree (group_id);


--
-- Name: relationship_assertions_object_idx; Type: INDEX; Schema: public; Owner: analogy_gold
--

CREATE INDEX relationship_assertions_object_idx ON public.relationship_assertions USING btree (object_text);


--
-- Name: relationship_assertions_relation_idx; Type: INDEX; Schema: public; Owner: analogy_gold
--

CREATE INDEX relationship_assertions_relation_idx ON public.relationship_assertions USING btree (relation_label);


--
-- Name: relationship_assertions_subject_idx; Type: INDEX; Schema: public; Owner: analogy_gold
--

CREATE INDEX relationship_assertions_subject_idx ON public.relationship_assertions USING btree (subject_text);


--
-- Name: review_events_target_idx; Type: INDEX; Schema: public; Owner: analogy_gold
--

CREATE INDEX review_events_target_idx ON public.review_events USING btree (target_id, created_at);


--
-- Name: semantic_judgments_candidate_idx; Type: INDEX; Schema: public; Owner: analogy_gold
--

CREATE INDEX semantic_judgments_candidate_idx ON public.semantic_judgments USING btree (candidate_id, stage, created_at);


--
-- Name: source_relation_groups_collection_idx; Type: INDEX; Schema: public; Owner: analogy_gold
--

CREATE INDEX source_relation_groups_collection_idx ON public.source_relation_groups USING btree (collection);


--
-- Name: source_relation_groups_label_idx; Type: INDEX; Schema: public; Owner: analogy_gold
--

CREATE INDEX source_relation_groups_label_idx ON public.source_relation_groups USING btree (relation_label);


--
-- Name: spend_ledger_run_idx; Type: INDEX; Schema: public; Owner: analogy_gold
--

CREATE INDEX spend_ledger_run_idx ON public.spend_ledger USING btree (pilot_run_id, created_at);


--
-- Name: analogy_candidates analogy_candidates_assertion_ab_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.analogy_candidates
    ADD CONSTRAINT analogy_candidates_assertion_ab_id_fkey FOREIGN KEY (assertion_ab_id) REFERENCES public.relationship_assertions(id);


--
-- Name: analogy_candidates analogy_candidates_assertion_cd_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.analogy_candidates
    ADD CONSTRAINT analogy_candidates_assertion_cd_id_fkey FOREIGN KEY (assertion_cd_id) REFERENCES public.relationship_assertions(id);


--
-- Name: analogy_candidates analogy_candidates_pilot_run_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.analogy_candidates
    ADD CONSTRAINT analogy_candidates_pilot_run_id_fkey FOREIGN KEY (pilot_run_id) REFERENCES public.pilot_runs(id) ON DELETE CASCADE;


--
-- Name: analogy_candidates analogy_candidates_question_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.analogy_candidates
    ADD CONSTRAINT analogy_candidates_question_id_fkey FOREIGN KEY (question_id) REFERENCES public.analogy_questions(id);


--
-- Name: analogy_questions analogy_questions_assertion_ab_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.analogy_questions
    ADD CONSTRAINT analogy_questions_assertion_ab_id_fkey FOREIGN KEY (assertion_ab_id) REFERENCES public.relationship_assertions(id);


--
-- Name: analogy_questions analogy_questions_assertion_cd_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.analogy_questions
    ADD CONSTRAINT analogy_questions_assertion_cd_id_fkey FOREIGN KEY (assertion_cd_id) REFERENCES public.relationship_assertions(id);


--
-- Name: analogy_questions analogy_questions_supersedes_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.analogy_questions
    ADD CONSTRAINT analogy_questions_supersedes_id_fkey FOREIGN KEY (supersedes_id) REFERENCES public.analogy_questions(id);


--
-- Name: api_call_targets api_call_targets_api_call_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.api_call_targets
    ADD CONSTRAINT api_call_targets_api_call_id_fkey FOREIGN KEY (api_call_id) REFERENCES public.api_calls(id) ON DELETE CASCADE;


--
-- Name: api_call_targets api_call_targets_target_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.api_call_targets
    ADD CONSTRAINT api_call_targets_target_id_fkey FOREIGN KEY (target_id) REFERENCES public.review_targets(id) ON DELETE CASCADE;


--
-- Name: dataset_release_items dataset_release_items_question_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.dataset_release_items
    ADD CONSTRAINT dataset_release_items_question_id_fkey FOREIGN KEY (question_id) REFERENCES public.analogy_questions(id);


--
-- Name: dataset_release_items dataset_release_items_release_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.dataset_release_items
    ADD CONSTRAINT dataset_release_items_release_id_fkey FOREIGN KEY (release_id) REFERENCES public.dataset_releases(id) ON DELETE CASCADE;


--
-- Name: import_errors import_errors_batch_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.import_errors
    ADD CONSTRAINT import_errors_batch_id_fkey FOREIGN KEY (batch_id) REFERENCES public.import_batches(id) ON DELETE CASCADE;


--
-- Name: rejection_codes rejection_codes_policy_version_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.rejection_codes
    ADD CONSTRAINT rejection_codes_policy_version_fkey FOREIGN KEY (policy_version) REFERENCES public.policy_versions(version);


--
-- Name: relationship_assertions relationship_assertions_batch_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.relationship_assertions
    ADD CONSTRAINT relationship_assertions_batch_id_fkey FOREIGN KEY (batch_id) REFERENCES public.import_batches(id);


--
-- Name: relationship_assertions relationship_assertions_group_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.relationship_assertions
    ADD CONSTRAINT relationship_assertions_group_id_fkey FOREIGN KEY (group_id) REFERENCES public.source_relation_groups(id) ON DELETE CASCADE;


--
-- Name: review_events review_events_previous_event_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.review_events
    ADD CONSTRAINT review_events_previous_event_id_fkey FOREIGN KEY (previous_event_id) REFERENCES public.review_events(id);


--
-- Name: review_events review_events_target_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.review_events
    ADD CONSTRAINT review_events_target_id_fkey FOREIGN KEY (target_id) REFERENCES public.review_targets(id) ON DELETE CASCADE;


--
-- Name: review_status_current review_status_current_latest_event_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.review_status_current
    ADD CONSTRAINT review_status_current_latest_event_id_fkey FOREIGN KEY (latest_event_id) REFERENCES public.review_events(id);


--
-- Name: review_status_current review_status_current_target_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.review_status_current
    ADD CONSTRAINT review_status_current_target_id_fkey FOREIGN KEY (target_id) REFERENCES public.review_targets(id) ON DELETE CASCADE;


--
-- Name: review_targets review_targets_assertion_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.review_targets
    ADD CONSTRAINT review_targets_assertion_id_fkey FOREIGN KEY (assertion_id) REFERENCES public.relationship_assertions(id) ON DELETE CASCADE;


--
-- Name: review_targets review_targets_group_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.review_targets
    ADD CONSTRAINT review_targets_group_id_fkey FOREIGN KEY (group_id) REFERENCES public.source_relation_groups(id) ON DELETE CASCADE;


--
-- Name: review_targets review_targets_question_fk; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.review_targets
    ADD CONSTRAINT review_targets_question_fk FOREIGN KEY (question_id) REFERENCES public.analogy_questions(id) ON DELETE CASCADE;


--
-- Name: semantic_judgments semantic_judgments_api_call_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.semantic_judgments
    ADD CONSTRAINT semantic_judgments_api_call_id_fkey FOREIGN KEY (api_call_id) REFERENCES public.api_calls(id) ON DELETE SET NULL;


--
-- Name: semantic_judgments semantic_judgments_candidate_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.semantic_judgments
    ADD CONSTRAINT semantic_judgments_candidate_id_fkey FOREIGN KEY (candidate_id) REFERENCES public.analogy_candidates(id) ON DELETE CASCADE;


--
-- Name: semantic_judgments semantic_judgments_question_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.semantic_judgments
    ADD CONSTRAINT semantic_judgments_question_id_fkey FOREIGN KEY (question_id) REFERENCES public.analogy_questions(id) ON DELETE SET NULL;


--
-- Name: source_relation_groups source_relation_groups_batch_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.source_relation_groups
    ADD CONSTRAINT source_relation_groups_batch_id_fkey FOREIGN KEY (batch_id) REFERENCES public.import_batches(id);


--
-- Name: spend_ledger spend_ledger_api_call_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.spend_ledger
    ADD CONSTRAINT spend_ledger_api_call_id_fkey FOREIGN KEY (api_call_id) REFERENCES public.api_calls(id) ON DELETE SET NULL;


--
-- Name: spend_ledger spend_ledger_pilot_run_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: analogy_gold
--

ALTER TABLE ONLY public.spend_ledger
    ADD CONSTRAINT spend_ledger_pilot_run_id_fkey FOREIGN KEY (pilot_run_id) REFERENCES public.pilot_runs(id) ON DELETE CASCADE;


--
-- Name: SCHEMA public; Type: ACL; Schema: -; Owner: pg_database_owner
--

GRANT ALL ON SCHEMA public TO analogy_gold;


--
-- Name: DEFAULT PRIVILEGES FOR SEQUENCES; Type: DEFAULT ACL; Schema: public; Owner: davidlong
--

ALTER DEFAULT PRIVILEGES FOR ROLE davidlong IN SCHEMA public GRANT ALL ON SEQUENCES TO analogy_gold;


--
-- Name: DEFAULT PRIVILEGES FOR TABLES; Type: DEFAULT ACL; Schema: public; Owner: davidlong
--

ALTER DEFAULT PRIVILEGES FOR ROLE davidlong IN SCHEMA public GRANT ALL ON TABLES TO analogy_gold;


--
-- PostgreSQL database dump complete
--

