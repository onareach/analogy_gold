-- analogy_gold: current database schema
--
-- Taken from the live database "analogy_gold" on 2026-12-03, after migration
-- 0012 (source information: classifications and relation annotations), with:
--     pg_dump --schema-only --no-owner --no-privileges
-- The test database "analogy_gold_test" produced an identical dump.
--
-- This file is a record for reading. It is not applied to anything. The
-- definitions that build the schema are the migrations in migrations/,
-- 0005 to 0012, applied in order.
-- All objects are owned by the role "analogy_gold".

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
-- Name: tbl_analogy_assertion; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tbl_analogy_assertion (
    analogy_assertion_id bigint NOT NULL,
    base_target_id bigint NOT NULL,
    base_expression_id bigint NOT NULL,
    provenance_id bigint NOT NULL,
    is_analogous boolean NOT NULL,
    is_bidirectional boolean,
    source_explanation text,
    explanation text
);


--
-- Name: tbl_analogy_assertion_analogy_assertion_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.tbl_analogy_assertion ALTER COLUMN analogy_assertion_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.tbl_analogy_assertion_analogy_assertion_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: tbl_analogy_question; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tbl_analogy_question (
    analogy_question_id bigint NOT NULL,
    provenance_id bigint NOT NULL,
    base_expression_id bigint NOT NULL,
    analogy_assertion_id bigint,
    source_explanation text
);


--
-- Name: tbl_analogy_question_analogy_question_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.tbl_analogy_question ALTER COLUMN analogy_question_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.tbl_analogy_question_analogy_question_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: tbl_base_target; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tbl_base_target (
    base_target_id bigint NOT NULL,
    base_expression_id bigint NOT NULL,
    target_expression_id bigint NOT NULL
);


--
-- Name: tbl_base_target_base_target_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.tbl_base_target ALTER COLUMN base_target_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.tbl_base_target_base_target_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: tbl_classification_scheme; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tbl_classification_scheme (
    classification_scheme_id bigint NOT NULL,
    scheme_name text NOT NULL,
    import_dataset_id bigint,
    source_field_name text,
    description text,
    CONSTRAINT tbl_classification_scheme_dataset_with_field CHECK (((import_dataset_id IS NULL) = (source_field_name IS NULL))),
    CONSTRAINT tbl_classification_scheme_scheme_name_not_empty CHECK ((scheme_name <> ''::text))
);


--
-- Name: tbl_classification_scheme_classification_scheme_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.tbl_classification_scheme ALTER COLUMN classification_scheme_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.tbl_classification_scheme_classification_scheme_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: tbl_expression; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tbl_expression (
    expression_id bigint NOT NULL,
    content text NOT NULL,
    CONSTRAINT tbl_expression_content_not_empty CHECK ((content <> ''::text))
);


--
-- Name: tbl_expression_expression_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.tbl_expression ALTER COLUMN expression_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.tbl_expression_expression_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: tbl_expression_provenance; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tbl_expression_provenance (
    expression_id bigint NOT NULL,
    provenance_id bigint NOT NULL
);


--
-- Name: tbl_expression_relation; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tbl_expression_relation (
    expression_relation_id bigint NOT NULL,
    expression_id bigint,
    analogy_question_id bigint,
    question_choice_id bigint,
    provenance_id bigint NOT NULL,
    relation_no integer NOT NULL,
    relation_label_id bigint NOT NULL,
    CONSTRAINT tbl_expression_relation_one_place CHECK ((num_nonnulls(expression_id, analogy_question_id, question_choice_id) = 1)),
    CONSTRAINT tbl_expression_relation_relation_no_check CHECK ((relation_no >= 1))
);


--
-- Name: tbl_expression_relation_expression_relation_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.tbl_expression_relation ALTER COLUMN expression_relation_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.tbl_expression_relation_expression_relation_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: tbl_expression_relation_term; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tbl_expression_relation_term (
    expression_relation_id bigint NOT NULL,
    term_no integer NOT NULL,
    term text NOT NULL,
    CONSTRAINT tbl_expression_relation_term_term_no_check CHECK ((term_no >= 1))
);


--
-- Name: tbl_expression_term; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tbl_expression_term (
    expression_id bigint NOT NULL,
    term_no integer NOT NULL,
    term text NOT NULL,
    CONSTRAINT tbl_expression_term_term_no_check CHECK ((term_no >= 1))
);


--
-- Name: tbl_import_dataset; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tbl_import_dataset (
    import_dataset_id bigint NOT NULL,
    name text NOT NULL,
    description text,
    creators text,
    citation text,
    license text,
    notes text
);


--
-- Name: tbl_import_dataset_import_dataset_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.tbl_import_dataset ALTER COLUMN import_dataset_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.tbl_import_dataset_import_dataset_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: tbl_import_file; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tbl_import_file (
    import_file_id bigint NOT NULL,
    import_source_id bigint NOT NULL,
    import_dataset_id bigint NOT NULL,
    path_in_source text NOT NULL,
    stored_path text NOT NULL,
    file_role text NOT NULL,
    split_label text,
    serialization text NOT NULL,
    record_layout text NOT NULL,
    record_id_field text,
    byte_size bigint NOT NULL,
    sha256 text NOT NULL,
    record_count integer NOT NULL,
    imported_at timestamp with time zone DEFAULT now() NOT NULL,
    notes text,
    CONSTRAINT tbl_import_file_byte_size_check CHECK ((byte_size >= 0)),
    CONSTRAINT tbl_import_file_record_count_check CHECK ((record_count >= 0)),
    CONSTRAINT tbl_import_file_sha256_format CHECK ((sha256 ~ '^[0-9a-f]{64}$'::text)),
    CONSTRAINT tbl_import_file_stored_path_relative CHECK ((stored_path !~ '^/'::text))
);


--
-- Name: tbl_import_file_import_file_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.tbl_import_file ALTER COLUMN import_file_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.tbl_import_file_import_file_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: tbl_import_record; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tbl_import_record (
    import_record_id bigint NOT NULL,
    import_file_id bigint NOT NULL,
    record_no integer NOT NULL,
    original_record_id text,
    content jsonb NOT NULL,
    CONSTRAINT tbl_import_record_record_no_check CHECK ((record_no >= 1))
);


--
-- Name: tbl_import_record_import_record_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.tbl_import_record ALTER COLUMN import_record_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.tbl_import_record_import_record_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: tbl_import_source; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tbl_import_source (
    import_source_id bigint NOT NULL,
    name text NOT NULL,
    location text,
    revision text,
    citation text,
    license text,
    acquired_on date,
    notes text
);


--
-- Name: tbl_import_source_import_source_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.tbl_import_source ALTER COLUMN import_source_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.tbl_import_source_import_source_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: tbl_provenance; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tbl_provenance (
    provenance_id bigint NOT NULL,
    provenance_kind text NOT NULL,
    import_record_id bigint,
    agent text,
    description text,
    recorded_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT tbl_provenance_kind_check CHECK ((provenance_kind = ANY (ARRAY['source'::text, 'authored'::text, 'generated'::text]))),
    CONSTRAINT tbl_provenance_ours_has_agent CHECK (((provenance_kind = 'source'::text) OR (agent IS NOT NULL))),
    CONSTRAINT tbl_provenance_source_has_record CHECK (((provenance_kind = 'source'::text) = (import_record_id IS NOT NULL)))
);


--
-- Name: tbl_provenance_derivation; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tbl_provenance_derivation (
    provenance_id bigint NOT NULL,
    derived_from_provenance_id bigint NOT NULL,
    CONSTRAINT tbl_provenance_derivation_not_from_itself CHECK ((provenance_id <> derived_from_provenance_id))
);


--
-- Name: tbl_provenance_provenance_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.tbl_provenance ALTER COLUMN provenance_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.tbl_provenance_provenance_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: tbl_question_choice; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tbl_question_choice (
    question_choice_id bigint NOT NULL,
    analogy_question_id bigint NOT NULL,
    choice_no integer NOT NULL,
    choice_label text,
    base_target_id bigint NOT NULL,
    base_expression_id bigint NOT NULL,
    is_designated_correct boolean,
    source_explanation text,
    CONSTRAINT tbl_question_choice_choice_no_check CHECK ((choice_no >= 1))
);


--
-- Name: tbl_question_choice_question_choice_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.tbl_question_choice ALTER COLUMN question_choice_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.tbl_question_choice_question_choice_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: tbl_question_classification; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tbl_question_classification (
    question_classification_id bigint NOT NULL,
    analogy_question_id bigint NOT NULL,
    classification_scheme_id bigint NOT NULL,
    provenance_id bigint NOT NULL,
    label text NOT NULL,
    CONSTRAINT tbl_question_classification_label_not_empty CHECK ((label <> ''::text))
);


--
-- Name: tbl_question_classification_question_classification_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.tbl_question_classification ALTER COLUMN question_classification_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.tbl_question_classification_question_classification_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: tbl_relation_label; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tbl_relation_label (
    relation_label_id bigint NOT NULL,
    relation_vocabulary text NOT NULL,
    source_label text NOT NULL,
    relation_name text,
    relation_group text,
    definition text,
    documented_in text,
    interpretation_note text,
    CONSTRAINT tbl_relation_label_relation_vocabulary_not_empty CHECK ((relation_vocabulary <> ''::text)),
    CONSTRAINT tbl_relation_label_source_label_not_empty CHECK ((source_label <> ''::text))
);


--
-- Name: tbl_relation_label_relation_label_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.tbl_relation_label ALTER COLUMN relation_label_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.tbl_relation_label_relation_label_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: tbl_schema_migrations; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tbl_schema_migrations (
    version text NOT NULL,
    applied_at timestamp with time zone DEFAULT now() NOT NULL,
    description text DEFAULT ''::text NOT NULL
);


--
-- Name: tbl_system_analogy; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tbl_system_analogy (
    system_analogy_id bigint NOT NULL,
    base_expression_id bigint NOT NULL,
    target_expression_id bigint NOT NULL,
    provenance_id bigint NOT NULL,
    source_analogy_type text
);


--
-- Name: tbl_system_analogy_question; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tbl_system_analogy_question (
    system_analogy_id bigint NOT NULL,
    analogy_question_id bigint NOT NULL,
    provenance_id bigint NOT NULL
);


--
-- Name: tbl_system_analogy_system_analogy_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.tbl_system_analogy ALTER COLUMN system_analogy_id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.tbl_system_analogy_system_analogy_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: tbl_system_correspondence; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tbl_system_correspondence (
    system_analogy_id bigint NOT NULL,
    correspondence_no integer NOT NULL,
    base_expression_id bigint NOT NULL,
    target_expression_id bigint NOT NULL,
    provenance_id bigint NOT NULL,
    source_alternatives text,
    CONSTRAINT tbl_system_correspondence_correspondence_no_check CHECK ((correspondence_no >= 1))
);


--
-- Name: vw_import_records; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_import_records AS
 SELECT r.import_record_id,
    d.name AS dataset_name,
    f.stored_path,
    f.split_label,
    r.record_no,
    r.original_record_id,
    f.file_role,
    f.record_layout,
    f.serialization,
    f.record_id_field,
    f.path_in_source,
    f.sha256,
    f.imported_at,
    s.name AS source_name,
    s.location AS source_location,
    s.revision AS source_revision,
    s.acquired_on AS source_acquired_on,
    r.import_file_id,
    f.import_dataset_id,
    f.import_source_id,
    r.content
   FROM (((public.tbl_import_record r
     JOIN public.tbl_import_file f ON ((f.import_file_id = r.import_file_id)))
     JOIN public.tbl_import_dataset d ON ((d.import_dataset_id = f.import_dataset_id)))
     JOIN public.tbl_import_source s ON ((s.import_source_id = f.import_source_id)));


--
-- Name: vw_provenance; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_provenance AS
 SELECT p.provenance_id,
    p.provenance_kind,
    p.agent,
    r.dataset_name,
    r.source_name,
    r.split_label,
    r.stored_path,
    r.record_no,
    r.original_record_id,
    p.description,
    p.recorded_at,
    COALESCE(d.derived_from_count, (0)::bigint) AS derived_from_count,
    d.derived_from,
    p.import_record_id
   FROM ((public.tbl_provenance p
     LEFT JOIN public.vw_import_records r ON ((r.import_record_id = p.import_record_id)))
     LEFT JOIN ( SELECT pd.provenance_id,
            count(*) AS derived_from_count,
            string_agg((((
                CASE
                    WHEN (e.provenance_kind = 'source'::text) THEN ((er.dataset_name || ', import record '::text) || e.import_record_id)
                    ELSE ((e.provenance_kind || ', '::text) || e.agent)
                END || ' (provenance '::text) || e.provenance_id) || ')'::text), '
'::text ORDER BY e.provenance_id) AS derived_from
           FROM ((public.tbl_provenance_derivation pd
             JOIN public.tbl_provenance e ON ((e.provenance_id = pd.derived_from_provenance_id)))
             LEFT JOIN public.vw_import_records er ON ((er.import_record_id = e.import_record_id)))
          GROUP BY pd.provenance_id) d ON ((d.provenance_id = p.provenance_id)));


--
-- Name: vw_analogy_assertions; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_analogy_assertions AS
 SELECT a.analogy_assertion_id,
    b.content AS base_expression,
    t.content AS target_expression,
        CASE
            WHEN a.is_analogous THEN 'analogous'::text
            ELSE 'not analogous'::text
        END AS asserted,
        CASE
            WHEN (a.is_bidirectional IS NULL) THEN 'unspecified'::text
            WHEN a.is_bidirectional THEN 'both directions'::text
            ELSE 'this direction in particular'::text
        END AS directionality,
    a.source_explanation,
    a.explanation,
    p.provenance_kind,
    p.agent,
    p.dataset_name,
    p.source_name,
    p.original_record_id,
    p.derived_from,
    a.is_analogous,
    a.is_bidirectional,
    a.base_target_id,
    a.base_expression_id,
    bt.target_expression_id,
    a.provenance_id,
    p.import_record_id
   FROM ((((public.tbl_analogy_assertion a
     JOIN public.tbl_base_target bt ON ((bt.base_target_id = a.base_target_id)))
     JOIN public.tbl_expression b ON ((b.expression_id = bt.base_expression_id)))
     JOIN public.tbl_expression t ON ((t.expression_id = bt.target_expression_id)))
     JOIN public.vw_provenance p ON ((p.provenance_id = a.provenance_id)));


--
-- Name: vw_analogy_conflicts; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_analogy_conflicts AS
 WITH claim AS (
         SELECT bt_1.base_expression_id,
            bt_1.target_expression_id,
            a.is_analogous,
            false AS from_reverse_direction
           FROM (public.tbl_analogy_assertion a
             JOIN public.tbl_base_target bt_1 ON ((bt_1.base_target_id = a.base_target_id)))
        UNION ALL
         SELECT bt_1.target_expression_id,
            bt_1.base_expression_id,
            a.is_analogous,
            true
           FROM (public.tbl_analogy_assertion a
             JOIN public.tbl_base_target bt_1 ON ((bt_1.base_target_id = a.base_target_id)))
          WHERE (a.is_bidirectional AND (bt_1.base_expression_id <> bt_1.target_expression_id))
        ), conflict AS (
         SELECT claim.base_expression_id,
            claim.target_expression_id,
            count(*) FILTER (WHERE claim.is_analogous) AS claims_analogous,
            count(*) FILTER (WHERE (NOT claim.is_analogous)) AS claims_not_analogous,
            count(*) FILTER (WHERE claim.from_reverse_direction) AS claims_from_reverse_direction
           FROM claim
          GROUP BY claim.base_expression_id, claim.target_expression_id
         HAVING (bool_or(claim.is_analogous) AND bool_or((NOT claim.is_analogous)))
        )
 SELECT b.content AS base_expression,
    t.content AS target_expression,
    k.claims_analogous,
    k.claims_not_analogous,
    k.claims_from_reverse_direction,
    COALESCE(c.times_designated_correct, (0)::bigint) AS times_designated_correct,
    COALESCE(c.times_designated_incorrect, (0)::bigint) AS times_designated_incorrect,
    bt.base_target_id,
    k.base_expression_id,
    k.target_expression_id
   FROM ((((conflict k
     JOIN public.tbl_expression b ON ((b.expression_id = k.base_expression_id)))
     JOIN public.tbl_expression t ON ((t.expression_id = k.target_expression_id)))
     LEFT JOIN public.tbl_base_target bt ON (((bt.base_expression_id = k.base_expression_id) AND (bt.target_expression_id = k.target_expression_id))))
     LEFT JOIN ( SELECT tbl_question_choice.base_target_id,
            count(*) FILTER (WHERE tbl_question_choice.is_designated_correct) AS times_designated_correct,
            count(*) FILTER (WHERE (NOT tbl_question_choice.is_designated_correct)) AS times_designated_incorrect
           FROM public.tbl_question_choice
          GROUP BY tbl_question_choice.base_target_id) c ON ((c.base_target_id = bt.base_target_id)));


--
-- Name: vw_analogy_directionality; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_analogy_directionality AS
 SELECT f.content AS first_expression,
    s.content AS second_expression,
    x.first_to_second_analogous,
    x.first_to_second_not_analogous,
    x.second_to_first_analogous,
    x.second_to_first_not_analogous,
    x.both_directions_analogous,
    x.both_directions_not_analogous,
    x.stated_for_one_direction,
    x.assertions,
    x.first_expression_id,
    x.second_expression_id
   FROM ((( SELECT LEAST(bt.base_expression_id, bt.target_expression_id) AS first_expression_id,
            GREATEST(bt.base_expression_id, bt.target_expression_id) AS second_expression_id,
            count(*) FILTER (WHERE ((a.is_bidirectional IS NOT TRUE) AND a.is_analogous AND (bt.base_expression_id <= bt.target_expression_id))) AS first_to_second_analogous,
            count(*) FILTER (WHERE ((a.is_bidirectional IS NOT TRUE) AND (NOT a.is_analogous) AND (bt.base_expression_id <= bt.target_expression_id))) AS first_to_second_not_analogous,
            count(*) FILTER (WHERE ((a.is_bidirectional IS NOT TRUE) AND a.is_analogous AND (bt.base_expression_id > bt.target_expression_id))) AS second_to_first_analogous,
            count(*) FILTER (WHERE ((a.is_bidirectional IS NOT TRUE) AND (NOT a.is_analogous) AND (bt.base_expression_id > bt.target_expression_id))) AS second_to_first_not_analogous,
            count(*) FILTER (WHERE (a.is_bidirectional AND a.is_analogous)) AS both_directions_analogous,
            count(*) FILTER (WHERE (a.is_bidirectional AND (NOT a.is_analogous))) AS both_directions_not_analogous,
            count(*) FILTER (WHERE (a.is_bidirectional = false)) AS stated_for_one_direction,
            count(*) AS assertions
           FROM (public.tbl_analogy_assertion a
             JOIN public.tbl_base_target bt ON ((bt.base_target_id = a.base_target_id)))
          GROUP BY LEAST(bt.base_expression_id, bt.target_expression_id), GREATEST(bt.base_expression_id, bt.target_expression_id)) x
     JOIN public.tbl_expression f ON ((f.expression_id = x.first_expression_id)))
     JOIN public.tbl_expression s ON ((s.expression_id = x.second_expression_id)));


--
-- Name: vw_analogy_question_choices; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_analogy_question_choices AS
 SELECT c.analogy_question_id,
    c.choice_no,
    c.choice_label,
    b.content AS base_expression,
    t.content AS target_expression,
    c.is_designated_correct,
    c.source_explanation,
    tr.relations AS source_target_relations,
    COALESCE(x.assertions_analogous, (0)::bigint) AS assertions_analogous,
    COALESCE(x.assertions_not_analogous, (0)::bigint) AS assertions_not_analogous,
    x.explanations,
    p.provenance_kind,
    p.agent,
    p.dataset_name,
    p.split_label,
    p.stored_path,
    p.record_no,
    p.original_record_id,
    q.analogy_assertion_id,
    c.question_choice_id,
    c.base_target_id,
    c.base_expression_id,
    bt.target_expression_id,
    q.provenance_id,
    p.import_record_id
   FROM (((((((public.tbl_question_choice c
     JOIN public.tbl_analogy_question q ON ((q.analogy_question_id = c.analogy_question_id)))
     JOIN public.tbl_base_target bt ON ((bt.base_target_id = c.base_target_id)))
     JOIN public.tbl_expression b ON ((b.expression_id = c.base_expression_id)))
     JOIN public.tbl_expression t ON ((t.expression_id = bt.target_expression_id)))
     JOIN public.vw_provenance p ON ((p.provenance_id = q.provenance_id)))
     LEFT JOIN ( SELECT a.base_target_id,
            count(*) FILTER (WHERE a.is_analogous) AS assertions_analogous,
            count(*) FILTER (WHERE (NOT a.is_analogous)) AS assertions_not_analogous,
            string_agg(((COALESCE(ap.agent, ap.provenance_kind) ||
                CASE
                    WHEN a.is_analogous THEN ' (analogous): '::text
                    ELSE ' (not analogous): '::text
                END) || a.explanation), '
'::text ORDER BY a.analogy_assertion_id) FILTER (WHERE (a.explanation IS NOT NULL)) AS explanations
           FROM (public.tbl_analogy_assertion a
             JOIN public.tbl_provenance ap ON ((ap.provenance_id = a.provenance_id)))
          GROUP BY a.base_target_id) x ON ((x.base_target_id = c.base_target_id)))
     LEFT JOIN ( SELECT er.question_choice_id,
            er.provenance_id,
            string_agg(((COALESCE((rt.terms || ' — '::text), ''::text) || l.source_label) || COALESCE((' '::text || l.relation_name), ''::text)), '
'::text ORDER BY er.relation_no) AS relations
           FROM ((public.tbl_expression_relation er
             JOIN public.tbl_relation_label l ON ((l.relation_label_id = er.relation_label_id)))
             LEFT JOIN LATERAL ( SELECT string_agg(tbl_expression_relation_term.term, ' : '::text ORDER BY tbl_expression_relation_term.term_no) AS terms
                   FROM public.tbl_expression_relation_term
                  WHERE (tbl_expression_relation_term.expression_relation_id = er.expression_relation_id)) rt ON (true))
          WHERE (er.question_choice_id IS NOT NULL)
          GROUP BY er.question_choice_id, er.provenance_id) tr ON (((tr.question_choice_id = c.question_choice_id) AND (tr.provenance_id = q.provenance_id))));


--
-- Name: vw_analogy_questions; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_analogy_questions AS
 SELECT q.analogy_question_id,
    b.content AS base_expression,
    COALESCE(s.choice_count, (0)::bigint) AS choice_count,
    s.choices,
    s.designated_answer,
    s.designated_target,
    q.source_explanation,
    s.choice_source_explanations,
    x.explanations,
    k.source_classifications,
    k.classifications,
    br.relations AS source_base_relations,
    cr.relations AS choice_source_relations,
    q.analogy_assertion_id,
    p.provenance_kind,
    p.agent,
    p.dataset_name,
    p.split_label,
    p.stored_path,
    p.record_no,
    p.original_record_id,
    q.base_expression_id,
    q.provenance_id,
    p.import_record_id
   FROM (((((((public.tbl_analogy_question q
     JOIN public.tbl_expression b ON ((b.expression_id = q.base_expression_id)))
     JOIN public.vw_provenance p ON ((p.provenance_id = q.provenance_id)))
     LEFT JOIN ( SELECT c.analogy_question_id,
            count(*) AS choice_count,
            string_agg(((COALESCE(c.choice_label, (c.choice_no)::text) || '. '::text) || t.content), '
'::text ORDER BY c.choice_no) AS choices,
            string_agg(COALESCE(c.choice_label, (c.choice_no)::text), ', '::text ORDER BY c.choice_no) FILTER (WHERE c.is_designated_correct) AS designated_answer,
            string_agg(t.content, '
'::text ORDER BY c.choice_no) FILTER (WHERE c.is_designated_correct) AS designated_target,
            string_agg(((COALESCE(c.choice_label, (c.choice_no)::text) || '. '::text) || c.source_explanation), '
'::text ORDER BY c.choice_no) FILTER (WHERE (c.source_explanation IS NOT NULL)) AS choice_source_explanations
           FROM ((public.tbl_question_choice c
             JOIN public.tbl_base_target bt ON ((bt.base_target_id = c.base_target_id)))
             JOIN public.tbl_expression t ON ((t.expression_id = bt.target_expression_id)))
          GROUP BY c.analogy_question_id) s ON ((s.analogy_question_id = q.analogy_question_id)))
     LEFT JOIN ( SELECT d.analogy_question_id,
            string_agg(((COALESCE(ap.agent, ap.provenance_kind) ||
                CASE
                    WHEN a.is_analogous THEN ' (analogous): '::text
                    ELSE ' (not analogous): '::text
                END) || a.explanation), '
'::text ORDER BY a.analogy_assertion_id) AS explanations
           FROM ((( SELECT DISTINCT tbl_question_choice.analogy_question_id,
                    tbl_question_choice.base_target_id
                   FROM public.tbl_question_choice
                  WHERE tbl_question_choice.is_designated_correct) d
             JOIN public.tbl_analogy_assertion a ON ((a.base_target_id = d.base_target_id)))
             JOIN public.tbl_provenance ap ON ((ap.provenance_id = a.provenance_id)))
          WHERE (a.explanation IS NOT NULL)
          GROUP BY d.analogy_question_id) x ON ((x.analogy_question_id = q.analogy_question_id)))
     LEFT JOIN ( SELECT qc.analogy_question_id,
            string_agg(((sc.scheme_name || ': '::text) || qc.label), '
'::text ORDER BY sc.scheme_name, qc.question_classification_id) FILTER (WHERE (cp.provenance_kind = 'source'::text)) AS source_classifications,
            string_agg((((((sc.scheme_name || ': '::text) || qc.label) || ' ('::text) || COALESCE(cp.agent, cp.provenance_kind)) || ')'::text), '
'::text ORDER BY sc.scheme_name, qc.question_classification_id) FILTER (WHERE (cp.provenance_kind <> 'source'::text)) AS classifications
           FROM ((public.tbl_question_classification qc
             JOIN public.tbl_classification_scheme sc ON ((sc.classification_scheme_id = qc.classification_scheme_id)))
             JOIN public.tbl_provenance cp ON ((cp.provenance_id = qc.provenance_id)))
          GROUP BY qc.analogy_question_id) k ON ((k.analogy_question_id = q.analogy_question_id)))
     LEFT JOIN ( SELECT er.analogy_question_id,
            er.provenance_id,
            string_agg(((COALESCE((rt.terms || ' — '::text), ''::text) || l.source_label) || COALESCE((' '::text || l.relation_name), ''::text)), '
'::text ORDER BY er.relation_no) AS relations
           FROM ((public.tbl_expression_relation er
             JOIN public.tbl_relation_label l ON ((l.relation_label_id = er.relation_label_id)))
             LEFT JOIN LATERAL ( SELECT string_agg(tbl_expression_relation_term.term, ' : '::text ORDER BY tbl_expression_relation_term.term_no) AS terms
                   FROM public.tbl_expression_relation_term
                  WHERE (tbl_expression_relation_term.expression_relation_id = er.expression_relation_id)) rt ON (true))
          WHERE (er.analogy_question_id IS NOT NULL)
          GROUP BY er.analogy_question_id, er.provenance_id) br ON (((br.analogy_question_id = q.analogy_question_id) AND (br.provenance_id = q.provenance_id))))
     LEFT JOIN ( SELECT c.analogy_question_id,
            string_agg(((((COALESCE(c.choice_label, (c.choice_no)::text) || '. '::text) || COALESCE((rt.terms || ' — '::text), ''::text)) || l.source_label) || COALESCE((' '::text || l.relation_name), ''::text)), '
'::text ORDER BY c.choice_no, er.relation_no) AS relations
           FROM ((((public.tbl_expression_relation er
             JOIN public.tbl_question_choice c ON ((c.question_choice_id = er.question_choice_id)))
             JOIN public.tbl_analogy_question cq ON (((cq.analogy_question_id = c.analogy_question_id) AND (cq.provenance_id = er.provenance_id))))
             JOIN public.tbl_relation_label l ON ((l.relation_label_id = er.relation_label_id)))
             LEFT JOIN LATERAL ( SELECT string_agg(tbl_expression_relation_term.term, ' : '::text ORDER BY tbl_expression_relation_term.term_no) AS terms
                   FROM public.tbl_expression_relation_term
                  WHERE (tbl_expression_relation_term.expression_relation_id = er.expression_relation_id)) rt ON (true))
          GROUP BY c.analogy_question_id) cr ON ((cr.analogy_question_id = q.analogy_question_id)));


--
-- Name: vw_base_target_provenance; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_base_target_provenance AS
 SELECT o.base_target_id,
    b.content AS base_expression,
    t.content AS target_expression,
    o.times_offered_as_choice,
    o.times_designated_correct,
    o.times_designated_incorrect,
    o.assertions_analogous,
    o.assertions_not_analogous,
    p.provenance_kind,
    p.agent,
    p.dataset_name,
    p.source_name,
    p.original_record_id,
    bt.base_expression_id,
    bt.target_expression_id,
    o.provenance_id,
    p.import_record_id
   FROM ((((( SELECT occurrence.base_target_id,
            occurrence.provenance_id,
            count(*) FILTER (WHERE occurrence.is_choice) AS times_offered_as_choice,
            count(*) FILTER (WHERE (occurrence.is_choice AND occurrence.is_designated_correct)) AS times_designated_correct,
            count(*) FILTER (WHERE (occurrence.is_choice AND (NOT occurrence.is_designated_correct))) AS times_designated_incorrect,
            count(*) FILTER (WHERE ((NOT occurrence.is_choice) AND occurrence.is_analogous)) AS assertions_analogous,
            count(*) FILTER (WHERE ((NOT occurrence.is_choice) AND (NOT occurrence.is_analogous))) AS assertions_not_analogous
           FROM ( SELECT c.base_target_id,
                    q.provenance_id,
                    true AS is_choice,
                    c.is_designated_correct,
                    NULL::boolean AS is_analogous
                   FROM (public.tbl_question_choice c
                     JOIN public.tbl_analogy_question q ON ((q.analogy_question_id = c.analogy_question_id)))
                UNION ALL
                 SELECT a.base_target_id,
                    a.provenance_id,
                    false,
                    NULL::boolean AS bool,
                    a.is_analogous
                   FROM public.tbl_analogy_assertion a) occurrence
          GROUP BY occurrence.base_target_id, occurrence.provenance_id) o
     JOIN public.tbl_base_target bt ON ((bt.base_target_id = o.base_target_id)))
     JOIN public.tbl_expression b ON ((b.expression_id = bt.base_expression_id)))
     JOIN public.tbl_expression t ON ((t.expression_id = bt.target_expression_id)))
     JOIN public.vw_provenance p ON ((p.provenance_id = o.provenance_id)));


--
-- Name: vw_base_targets; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_base_targets AS
 SELECT bt.base_target_id,
    b.content AS base_expression,
    t.content AS target_expression,
    COALESCE(a.assertions_analogous, (0)::bigint) AS assertions_analogous,
    COALESCE(a.assertions_not_analogous, (0)::bigint) AS assertions_not_analogous,
    COALESCE(c.times_offered_as_choice, (0)::bigint) AS times_offered_as_choice,
    COALESCE(c.times_designated_correct, (0)::bigint) AS times_designated_correct,
    COALESCE(c.times_designated_incorrect, (0)::bigint) AS times_designated_incorrect,
    r.base_target_id AS reverse_base_target_id,
    bt.base_expression_id,
    bt.target_expression_id
   FROM (((((public.tbl_base_target bt
     JOIN public.tbl_expression b ON ((b.expression_id = bt.base_expression_id)))
     JOIN public.tbl_expression t ON ((t.expression_id = bt.target_expression_id)))
     LEFT JOIN ( SELECT tbl_analogy_assertion.base_target_id,
            count(*) FILTER (WHERE tbl_analogy_assertion.is_analogous) AS assertions_analogous,
            count(*) FILTER (WHERE (NOT tbl_analogy_assertion.is_analogous)) AS assertions_not_analogous
           FROM public.tbl_analogy_assertion
          GROUP BY tbl_analogy_assertion.base_target_id) a ON ((a.base_target_id = bt.base_target_id)))
     LEFT JOIN ( SELECT tbl_question_choice.base_target_id,
            count(*) AS times_offered_as_choice,
            count(*) FILTER (WHERE tbl_question_choice.is_designated_correct) AS times_designated_correct,
            count(*) FILTER (WHERE (NOT tbl_question_choice.is_designated_correct)) AS times_designated_incorrect
           FROM public.tbl_question_choice
          GROUP BY tbl_question_choice.base_target_id) c ON ((c.base_target_id = bt.base_target_id)))
     LEFT JOIN public.tbl_base_target r ON (((r.base_expression_id = bt.target_expression_id) AND (r.target_expression_id = bt.base_expression_id))));


--
-- Name: vw_classification_schemes; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_classification_schemes AS
 SELECT s.scheme_name,
    d.name AS dataset_name,
    s.source_field_name,
    s.description,
    COALESCE(c.question_count, (0)::bigint) AS question_count,
    COALESCE(c.label_count, (0)::bigint) AS label_count,
    COALESCE(c.source_classifications, (0)::bigint) AS source_classifications,
    COALESCE(c.our_classifications, (0)::bigint) AS our_classifications,
    s.classification_scheme_id,
    s.import_dataset_id
   FROM ((public.tbl_classification_scheme s
     LEFT JOIN public.tbl_import_dataset d ON ((d.import_dataset_id = s.import_dataset_id)))
     LEFT JOIN ( SELECT qc.classification_scheme_id,
            count(DISTINCT qc.analogy_question_id) AS question_count,
            count(DISTINCT qc.label) AS label_count,
            count(*) FILTER (WHERE (p.provenance_kind = 'source'::text)) AS source_classifications,
            count(*) FILTER (WHERE (p.provenance_kind <> 'source'::text)) AS our_classifications
           FROM (public.tbl_question_classification qc
             JOIN public.tbl_provenance p ON ((p.provenance_id = qc.provenance_id)))
          GROUP BY qc.classification_scheme_id) c ON ((c.classification_scheme_id = s.classification_scheme_id)));


--
-- Name: vw_expression_provenance; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_expression_provenance AS
 SELECT e.expression_id,
    e.content AS expression,
    o.directly_recorded,
    o.occurs_as_base,
    o.occurs_as_target,
    o.questions,
    o.assertions,
    p.provenance_kind,
    p.agent,
    p.dataset_name,
    p.source_name,
    p.original_record_id,
    o.provenance_id,
    p.import_record_id
   FROM ((( SELECT occurrence.expression_id,
            occurrence.provenance_id,
            bool_or((occurrence.how = 'direct'::text)) AS directly_recorded,
            bool_or((occurrence.how = 'base'::text)) AS occurs_as_base,
            bool_or((occurrence.how = 'target'::text)) AS occurs_as_target,
            count(DISTINCT occurrence.analogy_question_id) AS questions,
            count(DISTINCT occurrence.analogy_assertion_id) AS assertions
           FROM ( SELECT ep.expression_id,
                    ep.provenance_id,
                    'direct'::text AS how,
                    NULL::bigint AS analogy_question_id,
                    NULL::bigint AS analogy_assertion_id
                   FROM public.tbl_expression_provenance ep
                UNION ALL
                 SELECT q.base_expression_id,
                    q.provenance_id,
                    'base'::text,
                    q.analogy_question_id,
                    NULL::bigint AS int8
                   FROM public.tbl_analogy_question q
                UNION ALL
                 SELECT bt.target_expression_id,
                    q.provenance_id,
                    'target'::text,
                    q.analogy_question_id,
                    NULL::bigint AS int8
                   FROM ((public.tbl_question_choice c
                     JOIN public.tbl_analogy_question q ON ((q.analogy_question_id = c.analogy_question_id)))
                     JOIN public.tbl_base_target bt ON ((bt.base_target_id = c.base_target_id)))
                UNION ALL
                 SELECT bt.base_expression_id,
                    a.provenance_id,
                    'base'::text,
                    NULL::bigint AS int8,
                    a.analogy_assertion_id
                   FROM (public.tbl_analogy_assertion a
                     JOIN public.tbl_base_target bt ON ((bt.base_target_id = a.base_target_id)))
                UNION ALL
                 SELECT bt.target_expression_id,
                    a.provenance_id,
                    'target'::text,
                    NULL::bigint AS int8,
                    a.analogy_assertion_id
                   FROM (public.tbl_analogy_assertion a
                     JOIN public.tbl_base_target bt ON ((bt.base_target_id = a.base_target_id)))) occurrence
          GROUP BY occurrence.expression_id, occurrence.provenance_id) o
     JOIN public.tbl_expression e ON ((e.expression_id = o.expression_id)))
     JOIN public.vw_provenance p ON ((p.provenance_id = o.provenance_id)));


--
-- Name: vw_expression_relations; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_expression_relations AS
 SELECT er.expression_relation_id,
    e.content AS expression,
        CASE
            WHEN (er.analogy_question_id IS NOT NULL) THEN 'base'::text
            WHEN (er.question_choice_id IS NOT NULL) THEN 'choice'::text
            ELSE NULL::text
        END AS question_role,
    c.choice_no,
    c.choice_label,
    c.is_designated_correct,
    er.relation_no,
    t.annotated_terms,
    l.source_label,
    l.relation_name,
    l.relation_group,
    l.relation_vocabulary,
    t.term_positions,
    COALESCE(t.term_positions_ambiguous, false) AS term_positions_ambiguous,
    COALESCE(t.term_count, (0)::bigint) AS term_count,
    p.provenance_kind,
    p.agent,
    p.dataset_name,
    p.split_label,
    p.stored_path,
    p.record_no,
    p.original_record_id,
    COALESCE(er.analogy_question_id, c.analogy_question_id) AS analogy_question_id,
    er.question_choice_id,
    e.expression_id,
    er.relation_label_id,
    er.provenance_id,
    p.import_record_id
   FROM (((((((public.tbl_expression_relation er
     LEFT JOIN public.tbl_analogy_question q ON ((q.analogy_question_id = er.analogy_question_id)))
     LEFT JOIN public.tbl_question_choice c ON ((c.question_choice_id = er.question_choice_id)))
     LEFT JOIN public.tbl_base_target bt ON ((bt.base_target_id = c.base_target_id)))
     JOIN public.tbl_expression e ON ((e.expression_id = COALESCE(er.expression_id, q.base_expression_id, bt.target_expression_id))))
     JOIN public.tbl_relation_label l ON ((l.relation_label_id = er.relation_label_id)))
     JOIN public.vw_provenance p ON ((p.provenance_id = er.provenance_id)))
     LEFT JOIN LATERAL ( SELECT count(*) AS term_count,
            string_agg(m.term, ' : '::text ORDER BY m.term_no) AS annotated_terms,
            string_agg(COALESCE(m.positions, '?'::text), ', '::text ORDER BY m.term_no) AS term_positions,
            bool_or((m.position_count > 1)) AS term_positions_ambiguous
           FROM ( SELECT rt.term_no,
                    rt.term,
                    count(et.term_no) AS position_count,
                    string_agg((et.term_no)::text, ' or '::text ORDER BY et.term_no) AS positions
                   FROM (public.tbl_expression_relation_term rt
                     LEFT JOIN public.tbl_expression_term et ON (((et.expression_id = e.expression_id) AND (et.term = rt.term))))
                  WHERE (rt.expression_relation_id = er.expression_relation_id)
                  GROUP BY rt.term_no, rt.term) m) t ON (true));


--
-- Name: vw_import_fields; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_import_fields AS
 SELECT d.name AS dataset_name,
    f.stored_path,
    f.record_layout,
    k.field_name,
    string_agg(DISTINCT jsonb_typeof(k.value), ', '::text) AS value_types,
    count(*) AS records_with_field,
    count(*) FILTER (WHERE (k.value = ANY (ARRAY['""'::jsonb, '[]'::jsonb, '{}'::jsonb, 'null'::jsonb]))) AS empty_values,
    count(DISTINCT k.value) AS distinct_values,
    "left"(min((k.value)::text), 120) AS example_value,
    f.import_file_id,
    f.import_dataset_id
   FROM (((public.tbl_import_record r
     JOIN public.tbl_import_file f ON ((f.import_file_id = r.import_file_id)))
     JOIN public.tbl_import_dataset d ON ((d.import_dataset_id = f.import_dataset_id)))
     CROSS JOIN LATERAL jsonb_each(r.content) k(field_name, value))
  GROUP BY d.name, f.stored_path, f.record_layout, k.field_name, f.import_file_id, f.import_dataset_id;


--
-- Name: vw_import_files; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_import_files AS
 SELECT f.import_file_id,
    d.name AS dataset_name,
    s.name AS source_name,
    f.stored_path,
    f.path_in_source,
    f.file_role,
    f.split_label,
    f.serialization,
    f.record_layout,
    f.record_id_field,
    f.byte_size,
    f.sha256,
    f.record_count,
    ( SELECT count(*) AS count
           FROM public.tbl_import_record r
          WHERE (r.import_file_id = f.import_file_id)) AS imported_record_count,
    f.imported_at,
    f.notes AS file_notes,
    f.import_dataset_id,
    d.description AS dataset_description,
    d.creators AS dataset_creators,
    d.citation AS dataset_citation,
    d.license AS dataset_license,
    d.notes AS dataset_notes,
    f.import_source_id,
    s.location AS source_location,
    s.revision AS source_revision,
    s.citation AS source_citation,
    s.license AS source_license,
    s.acquired_on AS source_acquired_on,
    s.notes AS source_notes
   FROM ((public.tbl_import_file f
     JOIN public.tbl_import_dataset d ON ((d.import_dataset_id = f.import_dataset_id)))
     JOIN public.tbl_import_source s ON ((s.import_source_id = f.import_source_id)));


--
-- Name: vw_question_classifications; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_question_classifications AS
 SELECT qc.analogy_question_id,
    s.scheme_name,
    qc.label,
    p.provenance_kind,
    p.agent,
    b.content AS base_expression,
    qp.dataset_name,
    qp.split_label,
    qp.stored_path,
    qp.record_no,
    qp.original_record_id,
    s.source_field_name,
    qc.question_classification_id,
    qc.classification_scheme_id,
    qc.provenance_id,
    q.provenance_id AS question_provenance_id,
    qp.import_record_id
   FROM (((((public.tbl_question_classification qc
     JOIN public.tbl_classification_scheme s ON ((s.classification_scheme_id = qc.classification_scheme_id)))
     JOIN public.tbl_analogy_question q ON ((q.analogy_question_id = qc.analogy_question_id)))
     JOIN public.tbl_expression b ON ((b.expression_id = q.base_expression_id)))
     JOIN public.tbl_provenance p ON ((p.provenance_id = qc.provenance_id)))
     JOIN public.vw_provenance qp ON ((qp.provenance_id = q.provenance_id)));


--
-- Name: vw_relation_labels; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_relation_labels AS
 SELECT l.relation_vocabulary,
    l.source_label,
    l.relation_name,
    l.relation_group,
    l.definition,
    COALESCE(u.annotation_count, (0)::bigint) AS annotation_count,
    l.documented_in,
    l.interpretation_note,
    l.relation_label_id
   FROM (public.tbl_relation_label l
     LEFT JOIN ( SELECT tbl_expression_relation.relation_label_id,
            count(*) AS annotation_count
           FROM public.tbl_expression_relation
          GROUP BY tbl_expression_relation.relation_label_id) u ON ((u.relation_label_id = l.relation_label_id)));


--
-- Name: vw_system_analogies; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_system_analogies AS
 SELECT sa.system_analogy_id,
    b.content AS base_system,
    t.content AS target_system,
    sa.source_analogy_type,
    COALESCE(c.correspondence_count, (0)::bigint) AS correspondence_count,
    c.correspondences,
    sh.source_shuffled_targets,
    COALESCE(q.question_count, (0)::bigint) AS question_count,
    p.provenance_kind,
    p.agent,
    p.dataset_name,
    p.source_name,
    p.stored_path,
    p.record_no,
    p.original_record_id,
    COALESCE(c.correspondence_origins, (0)::bigint) AS correspondence_origins,
    sa.base_expression_id,
    sa.target_expression_id,
    sa.provenance_id,
    p.import_record_id
   FROM ((((((public.tbl_system_analogy sa
     JOIN public.tbl_expression b ON ((b.expression_id = sa.base_expression_id)))
     JOIN public.tbl_expression t ON ((t.expression_id = sa.target_expression_id)))
     JOIN public.vw_provenance p ON ((p.provenance_id = sa.provenance_id)))
     LEFT JOIN ( SELECT sc.system_analogy_id,
            count(*) AS correspondence_count,
            count(DISTINCT sc.provenance_id) AS correspondence_origins,
            string_agg((((((sc.correspondence_no || '. '::text) || cb.content) || ' → '::text) || ct.content) || COALESCE((('   [alternatives: '::text || sc.source_alternatives) || ']'::text), ''::text)), '
'::text ORDER BY sc.correspondence_no) AS correspondences
           FROM ((public.tbl_system_correspondence sc
             JOIN public.tbl_expression cb ON ((cb.expression_id = sc.base_expression_id)))
             JOIN public.tbl_expression ct ON ((ct.expression_id = sc.target_expression_id)))
          GROUP BY sc.system_analogy_id) c ON ((c.system_analogy_id = sa.system_analogy_id)))
     LEFT JOIN ( SELECT tbl_system_analogy_question.system_analogy_id,
            count(*) AS question_count
           FROM public.tbl_system_analogy_question
          GROUP BY tbl_system_analogy_question.system_analogy_id) q ON ((q.system_analogy_id = sa.system_analogy_id)))
     LEFT JOIN LATERAL ( SELECT string_agg(x.term, '
'::text ORDER BY x."position") AS source_shuffled_targets
           FROM (public.tbl_import_record ir
             CROSS JOIN LATERAL jsonb_array_elements_text(
                CASE
                    WHEN (jsonb_typeof((ir.content -> 'target_random'::text)) = 'array'::text) THEN (ir.content -> 'target_random'::text)
                    ELSE '[]'::jsonb
                END) WITH ORDINALITY x(term, "position"))
          WHERE (ir.import_record_id = p.import_record_id)) sh ON (true));


--
-- Name: vw_system_analogy_questions; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_system_analogy_questions AS
 SELECT l.system_analogy_id,
    b.content AS base_system,
    t.content AS target_system,
    sa.source_analogy_type,
    q.base_expression,
    q.designated_target,
    q.choice_count,
    q.source_classifications AS question_source_classifications,
    q.dataset_name,
    q.split_label,
    lp.provenance_kind AS link_provenance_kind,
    lp.agent AS link_agent,
    l.analogy_question_id,
    q.import_record_id,
    sa.provenance_id AS system_analogy_provenance_id,
    l.provenance_id AS link_provenance_id
   FROM (((((public.tbl_system_analogy_question l
     JOIN public.tbl_system_analogy sa ON ((sa.system_analogy_id = l.system_analogy_id)))
     JOIN public.tbl_expression b ON ((b.expression_id = sa.base_expression_id)))
     JOIN public.tbl_expression t ON ((t.expression_id = sa.target_expression_id)))
     JOIN public.vw_analogy_questions q ON ((q.analogy_question_id = l.analogy_question_id)))
     JOIN public.tbl_provenance lp ON ((lp.provenance_id = l.provenance_id)));


--
-- Name: vw_system_correspondences; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_system_correspondences AS
 SELECT sc.system_analogy_id,
    b.content AS base_system,
    t.content AS target_system,
    sc.correspondence_no,
    cb.content AS base_phenomenon,
    ct.content AS target_phenomenon,
    sc.source_alternatives,
    sa.source_analogy_type,
    p.provenance_kind,
    p.agent,
    p.dataset_name,
    p.source_name,
    p.stored_path,
    p.record_no,
    p.original_record_id,
    sc.base_expression_id,
    sc.target_expression_id,
    sc.provenance_id,
    p.import_record_id,
    sa.provenance_id AS system_analogy_provenance_id
   FROM ((((((public.tbl_system_correspondence sc
     JOIN public.tbl_system_analogy sa ON ((sa.system_analogy_id = sc.system_analogy_id)))
     JOIN public.tbl_expression b ON ((b.expression_id = sa.base_expression_id)))
     JOIN public.tbl_expression t ON ((t.expression_id = sa.target_expression_id)))
     JOIN public.tbl_expression cb ON ((cb.expression_id = sc.base_expression_id)))
     JOIN public.tbl_expression ct ON ((ct.expression_id = sc.target_expression_id)))
     JOIN public.vw_provenance p ON ((p.provenance_id = sc.provenance_id)));


--
-- Name: vw_system_phenomena; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.vw_system_phenomena AS
 SELECT s.content AS system,
    x.system_role,
    ph.content AS phenomenon,
    x.correspondence_count,
    x.corresponds_to,
    o.content AS other_system,
    p.provenance_kind,
    p.agent,
    p.dataset_name,
    p.source_name,
    x.first_correspondence_no,
    x.system_analogy_id,
    x.system_expression_id,
    x.phenomenon_expression_id,
    x.other_system_expression_id,
    sa.provenance_id AS system_analogy_provenance_id
   FROM (((((( SELECT sc.system_analogy_id,
            'base'::text AS system_role,
            sa_1.base_expression_id AS system_expression_id,
            sa_1.target_expression_id AS other_system_expression_id,
            sc.base_expression_id AS phenomenon_expression_id,
            count(*) AS correspondence_count,
            min(sc.correspondence_no) AS first_correspondence_no,
            string_agg(e.content, '
'::text ORDER BY sc.correspondence_no) AS corresponds_to
           FROM ((public.tbl_system_correspondence sc
             JOIN public.tbl_system_analogy sa_1 ON ((sa_1.system_analogy_id = sc.system_analogy_id)))
             JOIN public.tbl_expression e ON ((e.expression_id = sc.target_expression_id)))
          GROUP BY sc.system_analogy_id, sa_1.base_expression_id, sa_1.target_expression_id, sc.base_expression_id
        UNION ALL
         SELECT sc.system_analogy_id,
            'target'::text,
            sa_1.target_expression_id,
            sa_1.base_expression_id,
            sc.target_expression_id,
            count(*) AS count,
            min(sc.correspondence_no) AS min,
            string_agg(e.content, '
'::text ORDER BY sc.correspondence_no) AS string_agg
           FROM ((public.tbl_system_correspondence sc
             JOIN public.tbl_system_analogy sa_1 ON ((sa_1.system_analogy_id = sc.system_analogy_id)))
             JOIN public.tbl_expression e ON ((e.expression_id = sc.base_expression_id)))
          GROUP BY sc.system_analogy_id, sa_1.target_expression_id, sa_1.base_expression_id, sc.target_expression_id) x
     JOIN public.tbl_system_analogy sa ON ((sa.system_analogy_id = x.system_analogy_id)))
     JOIN public.tbl_expression s ON ((s.expression_id = x.system_expression_id)))
     JOIN public.tbl_expression ph ON ((ph.expression_id = x.phenomenon_expression_id)))
     JOIN public.tbl_expression o ON ((o.expression_id = x.other_system_expression_id)))
     JOIN public.vw_provenance p ON ((p.provenance_id = sa.provenance_id)));


--
-- Name: tbl_analogy_assertion tbl_analogy_assertion_id_base_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_analogy_assertion
    ADD CONSTRAINT tbl_analogy_assertion_id_base_key UNIQUE (analogy_assertion_id, base_expression_id);


--
-- Name: tbl_analogy_assertion tbl_analogy_assertion_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_analogy_assertion
    ADD CONSTRAINT tbl_analogy_assertion_pkey PRIMARY KEY (analogy_assertion_id);


--
-- Name: tbl_analogy_question tbl_analogy_question_id_base_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_analogy_question
    ADD CONSTRAINT tbl_analogy_question_id_base_key UNIQUE (analogy_question_id, base_expression_id);


--
-- Name: tbl_analogy_question tbl_analogy_question_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_analogy_question
    ADD CONSTRAINT tbl_analogy_question_pkey PRIMARY KEY (analogy_question_id);


--
-- Name: tbl_base_target tbl_base_target_id_base_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_base_target
    ADD CONSTRAINT tbl_base_target_id_base_key UNIQUE (base_target_id, base_expression_id);


--
-- Name: tbl_base_target tbl_base_target_pairing_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_base_target
    ADD CONSTRAINT tbl_base_target_pairing_key UNIQUE (base_expression_id, target_expression_id);


--
-- Name: tbl_base_target tbl_base_target_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_base_target
    ADD CONSTRAINT tbl_base_target_pkey PRIMARY KEY (base_target_id);


--
-- Name: tbl_classification_scheme tbl_classification_scheme_dataset_field_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_classification_scheme
    ADD CONSTRAINT tbl_classification_scheme_dataset_field_key UNIQUE (import_dataset_id, source_field_name);


--
-- Name: tbl_classification_scheme tbl_classification_scheme_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_classification_scheme
    ADD CONSTRAINT tbl_classification_scheme_pkey PRIMARY KEY (classification_scheme_id);


--
-- Name: tbl_classification_scheme tbl_classification_scheme_scheme_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_classification_scheme
    ADD CONSTRAINT tbl_classification_scheme_scheme_name_key UNIQUE (scheme_name);


--
-- Name: tbl_expression tbl_expression_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_expression
    ADD CONSTRAINT tbl_expression_pkey PRIMARY KEY (expression_id);


--
-- Name: tbl_expression_provenance tbl_expression_provenance_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_expression_provenance
    ADD CONSTRAINT tbl_expression_provenance_pkey PRIMARY KEY (expression_id, provenance_id);


--
-- Name: tbl_expression_relation tbl_expression_relation_choice_origin_no_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_expression_relation
    ADD CONSTRAINT tbl_expression_relation_choice_origin_no_key UNIQUE (question_choice_id, provenance_id, relation_no);


--
-- Name: tbl_expression_relation tbl_expression_relation_expression_origin_no_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_expression_relation
    ADD CONSTRAINT tbl_expression_relation_expression_origin_no_key UNIQUE (expression_id, provenance_id, relation_no);


--
-- Name: tbl_expression_relation tbl_expression_relation_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_expression_relation
    ADD CONSTRAINT tbl_expression_relation_pkey PRIMARY KEY (expression_relation_id);


--
-- Name: tbl_expression_relation tbl_expression_relation_question_origin_no_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_expression_relation
    ADD CONSTRAINT tbl_expression_relation_question_origin_no_key UNIQUE (analogy_question_id, provenance_id, relation_no);


--
-- Name: tbl_expression_relation_term tbl_expression_relation_term_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_expression_relation_term
    ADD CONSTRAINT tbl_expression_relation_term_pkey PRIMARY KEY (expression_relation_id, term_no);


--
-- Name: tbl_expression_term tbl_expression_term_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_expression_term
    ADD CONSTRAINT tbl_expression_term_pkey PRIMARY KEY (expression_id, term_no);


--
-- Name: tbl_import_dataset tbl_import_dataset_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_import_dataset
    ADD CONSTRAINT tbl_import_dataset_name_key UNIQUE (name);


--
-- Name: tbl_import_dataset tbl_import_dataset_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_import_dataset
    ADD CONSTRAINT tbl_import_dataset_pkey PRIMARY KEY (import_dataset_id);


--
-- Name: tbl_import_file tbl_import_file_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_import_file
    ADD CONSTRAINT tbl_import_file_pkey PRIMARY KEY (import_file_id);


--
-- Name: tbl_import_file tbl_import_file_source_path_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_import_file
    ADD CONSTRAINT tbl_import_file_source_path_key UNIQUE (import_source_id, path_in_source);


--
-- Name: tbl_import_file tbl_import_file_stored_path_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_import_file
    ADD CONSTRAINT tbl_import_file_stored_path_key UNIQUE (stored_path);


--
-- Name: tbl_import_record tbl_import_record_file_record_no_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_import_record
    ADD CONSTRAINT tbl_import_record_file_record_no_key UNIQUE (import_file_id, record_no);


--
-- Name: tbl_import_record tbl_import_record_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_import_record
    ADD CONSTRAINT tbl_import_record_pkey PRIMARY KEY (import_record_id);


--
-- Name: tbl_import_source tbl_import_source_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_import_source
    ADD CONSTRAINT tbl_import_source_pkey PRIMARY KEY (import_source_id);


--
-- Name: tbl_provenance_derivation tbl_provenance_derivation_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_provenance_derivation
    ADD CONSTRAINT tbl_provenance_derivation_pkey PRIMARY KEY (provenance_id, derived_from_provenance_id);


--
-- Name: tbl_provenance tbl_provenance_import_record_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_provenance
    ADD CONSTRAINT tbl_provenance_import_record_id_key UNIQUE (import_record_id);


--
-- Name: tbl_provenance tbl_provenance_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_provenance
    ADD CONSTRAINT tbl_provenance_pkey PRIMARY KEY (provenance_id);


--
-- Name: tbl_question_choice tbl_question_choice_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_question_choice
    ADD CONSTRAINT tbl_question_choice_pkey PRIMARY KEY (question_choice_id);


--
-- Name: tbl_question_choice tbl_question_choice_question_choice_no_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_question_choice
    ADD CONSTRAINT tbl_question_choice_question_choice_no_key UNIQUE (analogy_question_id, choice_no);


--
-- Name: tbl_question_classification tbl_question_classification_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_question_classification
    ADD CONSTRAINT tbl_question_classification_pkey PRIMARY KEY (question_classification_id);


--
-- Name: tbl_question_classification tbl_question_classification_question_scheme_origin_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_question_classification
    ADD CONSTRAINT tbl_question_classification_question_scheme_origin_key UNIQUE (analogy_question_id, classification_scheme_id, provenance_id);


--
-- Name: tbl_relation_label tbl_relation_label_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_relation_label
    ADD CONSTRAINT tbl_relation_label_pkey PRIMARY KEY (relation_label_id);


--
-- Name: tbl_relation_label tbl_relation_label_vocabulary_label_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_relation_label
    ADD CONSTRAINT tbl_relation_label_vocabulary_label_key UNIQUE (relation_vocabulary, source_label);


--
-- Name: tbl_schema_migrations tbl_schema_migrations_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_schema_migrations
    ADD CONSTRAINT tbl_schema_migrations_pkey PRIMARY KEY (version);


--
-- Name: tbl_system_analogy tbl_system_analogy_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_system_analogy
    ADD CONSTRAINT tbl_system_analogy_pkey PRIMARY KEY (system_analogy_id);


--
-- Name: tbl_system_analogy_question tbl_system_analogy_question_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_system_analogy_question
    ADD CONSTRAINT tbl_system_analogy_question_pkey PRIMARY KEY (system_analogy_id, analogy_question_id);


--
-- Name: tbl_system_correspondence tbl_system_correspondence_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_system_correspondence
    ADD CONSTRAINT tbl_system_correspondence_pkey PRIMARY KEY (system_analogy_id, correspondence_no);


--
-- Name: tbl_analogy_assertion_base_target_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX tbl_analogy_assertion_base_target_id_idx ON public.tbl_analogy_assertion USING btree (base_target_id);


--
-- Name: tbl_analogy_assertion_provenance_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX tbl_analogy_assertion_provenance_id_idx ON public.tbl_analogy_assertion USING btree (provenance_id);


--
-- Name: tbl_analogy_question_analogy_assertion_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX tbl_analogy_question_analogy_assertion_id_idx ON public.tbl_analogy_question USING btree (analogy_assertion_id);


--
-- Name: tbl_analogy_question_base_expression_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX tbl_analogy_question_base_expression_id_idx ON public.tbl_analogy_question USING btree (base_expression_id);


--
-- Name: tbl_analogy_question_provenance_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX tbl_analogy_question_provenance_id_idx ON public.tbl_analogy_question USING btree (provenance_id);


--
-- Name: tbl_base_target_target_expression_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX tbl_base_target_target_expression_id_idx ON public.tbl_base_target USING btree (target_expression_id);


--
-- Name: tbl_expression_content_key; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX tbl_expression_content_key ON public.tbl_expression USING btree (md5(content));


--
-- Name: tbl_expression_provenance_provenance_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX tbl_expression_provenance_provenance_id_idx ON public.tbl_expression_provenance USING btree (provenance_id);


--
-- Name: tbl_expression_relation_provenance_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX tbl_expression_relation_provenance_id_idx ON public.tbl_expression_relation USING btree (provenance_id);


--
-- Name: tbl_expression_relation_relation_label_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX tbl_expression_relation_relation_label_id_idx ON public.tbl_expression_relation USING btree (relation_label_id);


--
-- Name: tbl_provenance_derivation_derived_from_provenance_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX tbl_provenance_derivation_derived_from_provenance_id_idx ON public.tbl_provenance_derivation USING btree (derived_from_provenance_id);


--
-- Name: tbl_question_choice_base_target_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX tbl_question_choice_base_target_id_idx ON public.tbl_question_choice USING btree (base_target_id);


--
-- Name: tbl_question_classification_provenance_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX tbl_question_classification_provenance_id_idx ON public.tbl_question_classification USING btree (provenance_id);


--
-- Name: tbl_question_classification_scheme_label_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX tbl_question_classification_scheme_label_idx ON public.tbl_question_classification USING btree (classification_scheme_id, label);


--
-- Name: tbl_system_analogy_base_expression_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX tbl_system_analogy_base_expression_id_idx ON public.tbl_system_analogy USING btree (base_expression_id);


--
-- Name: tbl_system_analogy_provenance_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX tbl_system_analogy_provenance_id_idx ON public.tbl_system_analogy USING btree (provenance_id);


--
-- Name: tbl_system_analogy_question_analogy_question_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX tbl_system_analogy_question_analogy_question_id_idx ON public.tbl_system_analogy_question USING btree (analogy_question_id);


--
-- Name: tbl_system_analogy_target_expression_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX tbl_system_analogy_target_expression_id_idx ON public.tbl_system_analogy USING btree (target_expression_id);


--
-- Name: tbl_system_correspondence_base_expression_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX tbl_system_correspondence_base_expression_id_idx ON public.tbl_system_correspondence USING btree (base_expression_id);


--
-- Name: tbl_system_correspondence_provenance_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX tbl_system_correspondence_provenance_id_idx ON public.tbl_system_correspondence USING btree (provenance_id);


--
-- Name: tbl_system_correspondence_target_expression_id_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX tbl_system_correspondence_target_expression_id_idx ON public.tbl_system_correspondence USING btree (target_expression_id);


--
-- Name: tbl_analogy_assertion tbl_analogy_assertion_pairing_base_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_analogy_assertion
    ADD CONSTRAINT tbl_analogy_assertion_pairing_base_fkey FOREIGN KEY (base_target_id, base_expression_id) REFERENCES public.tbl_base_target(base_target_id, base_expression_id);


--
-- Name: tbl_analogy_assertion tbl_analogy_assertion_provenance_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_analogy_assertion
    ADD CONSTRAINT tbl_analogy_assertion_provenance_id_fkey FOREIGN KEY (provenance_id) REFERENCES public.tbl_provenance(provenance_id);


--
-- Name: tbl_analogy_question tbl_analogy_question_assertion_base_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_analogy_question
    ADD CONSTRAINT tbl_analogy_question_assertion_base_fkey FOREIGN KEY (analogy_assertion_id, base_expression_id) REFERENCES public.tbl_analogy_assertion(analogy_assertion_id, base_expression_id);


--
-- Name: tbl_analogy_question tbl_analogy_question_base_expression_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_analogy_question
    ADD CONSTRAINT tbl_analogy_question_base_expression_id_fkey FOREIGN KEY (base_expression_id) REFERENCES public.tbl_expression(expression_id);


--
-- Name: tbl_analogy_question tbl_analogy_question_provenance_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_analogy_question
    ADD CONSTRAINT tbl_analogy_question_provenance_id_fkey FOREIGN KEY (provenance_id) REFERENCES public.tbl_provenance(provenance_id);


--
-- Name: tbl_base_target tbl_base_target_base_expression_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_base_target
    ADD CONSTRAINT tbl_base_target_base_expression_id_fkey FOREIGN KEY (base_expression_id) REFERENCES public.tbl_expression(expression_id);


--
-- Name: tbl_base_target tbl_base_target_target_expression_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_base_target
    ADD CONSTRAINT tbl_base_target_target_expression_id_fkey FOREIGN KEY (target_expression_id) REFERENCES public.tbl_expression(expression_id);


--
-- Name: tbl_classification_scheme tbl_classification_scheme_import_dataset_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_classification_scheme
    ADD CONSTRAINT tbl_classification_scheme_import_dataset_id_fkey FOREIGN KEY (import_dataset_id) REFERENCES public.tbl_import_dataset(import_dataset_id);


--
-- Name: tbl_expression_provenance tbl_expression_provenance_expression_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_expression_provenance
    ADD CONSTRAINT tbl_expression_provenance_expression_id_fkey FOREIGN KEY (expression_id) REFERENCES public.tbl_expression(expression_id);


--
-- Name: tbl_expression_provenance tbl_expression_provenance_provenance_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_expression_provenance
    ADD CONSTRAINT tbl_expression_provenance_provenance_id_fkey FOREIGN KEY (provenance_id) REFERENCES public.tbl_provenance(provenance_id);


--
-- Name: tbl_expression_relation tbl_expression_relation_analogy_question_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_expression_relation
    ADD CONSTRAINT tbl_expression_relation_analogy_question_id_fkey FOREIGN KEY (analogy_question_id) REFERENCES public.tbl_analogy_question(analogy_question_id);


--
-- Name: tbl_expression_relation tbl_expression_relation_expression_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_expression_relation
    ADD CONSTRAINT tbl_expression_relation_expression_id_fkey FOREIGN KEY (expression_id) REFERENCES public.tbl_expression(expression_id);


--
-- Name: tbl_expression_relation tbl_expression_relation_provenance_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_expression_relation
    ADD CONSTRAINT tbl_expression_relation_provenance_id_fkey FOREIGN KEY (provenance_id) REFERENCES public.tbl_provenance(provenance_id);


--
-- Name: tbl_expression_relation tbl_expression_relation_question_choice_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_expression_relation
    ADD CONSTRAINT tbl_expression_relation_question_choice_id_fkey FOREIGN KEY (question_choice_id) REFERENCES public.tbl_question_choice(question_choice_id);


--
-- Name: tbl_expression_relation tbl_expression_relation_relation_label_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_expression_relation
    ADD CONSTRAINT tbl_expression_relation_relation_label_id_fkey FOREIGN KEY (relation_label_id) REFERENCES public.tbl_relation_label(relation_label_id);


--
-- Name: tbl_expression_relation_term tbl_expression_relation_term_expression_relation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_expression_relation_term
    ADD CONSTRAINT tbl_expression_relation_term_expression_relation_id_fkey FOREIGN KEY (expression_relation_id) REFERENCES public.tbl_expression_relation(expression_relation_id);


--
-- Name: tbl_expression_term tbl_expression_term_expression_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_expression_term
    ADD CONSTRAINT tbl_expression_term_expression_id_fkey FOREIGN KEY (expression_id) REFERENCES public.tbl_expression(expression_id);


--
-- Name: tbl_import_file tbl_import_file_import_dataset_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_import_file
    ADD CONSTRAINT tbl_import_file_import_dataset_id_fkey FOREIGN KEY (import_dataset_id) REFERENCES public.tbl_import_dataset(import_dataset_id);


--
-- Name: tbl_import_file tbl_import_file_import_source_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_import_file
    ADD CONSTRAINT tbl_import_file_import_source_id_fkey FOREIGN KEY (import_source_id) REFERENCES public.tbl_import_source(import_source_id);


--
-- Name: tbl_import_record tbl_import_record_import_file_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_import_record
    ADD CONSTRAINT tbl_import_record_import_file_id_fkey FOREIGN KEY (import_file_id) REFERENCES public.tbl_import_file(import_file_id);


--
-- Name: tbl_provenance_derivation tbl_provenance_derivation_derived_from_provenance_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_provenance_derivation
    ADD CONSTRAINT tbl_provenance_derivation_derived_from_provenance_id_fkey FOREIGN KEY (derived_from_provenance_id) REFERENCES public.tbl_provenance(provenance_id);


--
-- Name: tbl_provenance_derivation tbl_provenance_derivation_provenance_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_provenance_derivation
    ADD CONSTRAINT tbl_provenance_derivation_provenance_id_fkey FOREIGN KEY (provenance_id) REFERENCES public.tbl_provenance(provenance_id);


--
-- Name: tbl_provenance tbl_provenance_import_record_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_provenance
    ADD CONSTRAINT tbl_provenance_import_record_id_fkey FOREIGN KEY (import_record_id) REFERENCES public.tbl_import_record(import_record_id);


--
-- Name: tbl_question_choice tbl_question_choice_pairing_base_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_question_choice
    ADD CONSTRAINT tbl_question_choice_pairing_base_fkey FOREIGN KEY (base_target_id, base_expression_id) REFERENCES public.tbl_base_target(base_target_id, base_expression_id);


--
-- Name: tbl_question_choice tbl_question_choice_question_base_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_question_choice
    ADD CONSTRAINT tbl_question_choice_question_base_fkey FOREIGN KEY (analogy_question_id, base_expression_id) REFERENCES public.tbl_analogy_question(analogy_question_id, base_expression_id);


--
-- Name: tbl_question_classification tbl_question_classification_analogy_question_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_question_classification
    ADD CONSTRAINT tbl_question_classification_analogy_question_id_fkey FOREIGN KEY (analogy_question_id) REFERENCES public.tbl_analogy_question(analogy_question_id);


--
-- Name: tbl_question_classification tbl_question_classification_classification_scheme_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_question_classification
    ADD CONSTRAINT tbl_question_classification_classification_scheme_id_fkey FOREIGN KEY (classification_scheme_id) REFERENCES public.tbl_classification_scheme(classification_scheme_id);


--
-- Name: tbl_question_classification tbl_question_classification_provenance_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_question_classification
    ADD CONSTRAINT tbl_question_classification_provenance_id_fkey FOREIGN KEY (provenance_id) REFERENCES public.tbl_provenance(provenance_id);


--
-- Name: tbl_system_analogy tbl_system_analogy_base_expression_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_system_analogy
    ADD CONSTRAINT tbl_system_analogy_base_expression_id_fkey FOREIGN KEY (base_expression_id) REFERENCES public.tbl_expression(expression_id);


--
-- Name: tbl_system_analogy tbl_system_analogy_provenance_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_system_analogy
    ADD CONSTRAINT tbl_system_analogy_provenance_id_fkey FOREIGN KEY (provenance_id) REFERENCES public.tbl_provenance(provenance_id);


--
-- Name: tbl_system_analogy_question tbl_system_analogy_question_analogy_question_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_system_analogy_question
    ADD CONSTRAINT tbl_system_analogy_question_analogy_question_id_fkey FOREIGN KEY (analogy_question_id) REFERENCES public.tbl_analogy_question(analogy_question_id);


--
-- Name: tbl_system_analogy_question tbl_system_analogy_question_provenance_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_system_analogy_question
    ADD CONSTRAINT tbl_system_analogy_question_provenance_id_fkey FOREIGN KEY (provenance_id) REFERENCES public.tbl_provenance(provenance_id);


--
-- Name: tbl_system_analogy_question tbl_system_analogy_question_system_analogy_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_system_analogy_question
    ADD CONSTRAINT tbl_system_analogy_question_system_analogy_id_fkey FOREIGN KEY (system_analogy_id) REFERENCES public.tbl_system_analogy(system_analogy_id);


--
-- Name: tbl_system_analogy tbl_system_analogy_target_expression_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_system_analogy
    ADD CONSTRAINT tbl_system_analogy_target_expression_id_fkey FOREIGN KEY (target_expression_id) REFERENCES public.tbl_expression(expression_id);


--
-- Name: tbl_system_correspondence tbl_system_correspondence_base_expression_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_system_correspondence
    ADD CONSTRAINT tbl_system_correspondence_base_expression_id_fkey FOREIGN KEY (base_expression_id) REFERENCES public.tbl_expression(expression_id);


--
-- Name: tbl_system_correspondence tbl_system_correspondence_provenance_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_system_correspondence
    ADD CONSTRAINT tbl_system_correspondence_provenance_id_fkey FOREIGN KEY (provenance_id) REFERENCES public.tbl_provenance(provenance_id);


--
-- Name: tbl_system_correspondence tbl_system_correspondence_system_analogy_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_system_correspondence
    ADD CONSTRAINT tbl_system_correspondence_system_analogy_id_fkey FOREIGN KEY (system_analogy_id) REFERENCES public.tbl_system_analogy(system_analogy_id);


--
-- Name: tbl_system_correspondence tbl_system_correspondence_target_expression_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tbl_system_correspondence
    ADD CONSTRAINT tbl_system_correspondence_target_expression_id_fkey FOREIGN KEY (target_expression_id) REFERENCES public.tbl_expression(expression_id);


--
-- PostgreSQL database dump complete
--

