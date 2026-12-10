# analogy_gold: Database Migration History

> **Historical document.** It describes migrations `0001` to `0004`, now in `migrations/archive/`, and the database they built, which was removed in the architecture revision of 2026-11-25. See `README.md` in this folder. The current schema is described in `../import_data_dictionary.md`.

Prepared 2026-11-24 from the migration files, the `schema_migrations` table in the live database, the git history of `analogy_gold`, the project's phase documents, and the application code. Nothing was modified in preparing it.

Companion files: `current_database_inventory.md` (what each table holds today) and `current_database_schema.sql` (the exact current definitions).

## 1. Summary

- There are **four migrations**, numbered 0001 to 0004. **All four have been applied** to the live database and to the test database.
- All four were written and applied on **one day, 2026-11-17**, over about six hours. Each corresponds to one phase of development.
- The migrations only ever **add**. No migration removes a table, a column, or an index. The only things replaced are four lists of permitted values, each widened to allow more.
- Replaying the migrations reproduces the live schema exactly, with one small exception that originates in the migration runner (Section 5.1).
- The schema grew from 13 tables to 19. The six later tables and all 21 later columns serve the language-model pipeline. The tables for source import, review history, questions, and releases have not changed since the first migration.

| # | Identifier | Applied (Pacific time) | Applied? | In one sentence |
|---|---|---|---|---|
| 1 | `0001_init` | 2026-11-17 15:43:29 | Yes | Creates the workbench: source import, review history, API audit, questions, releases. |
| 2 | `0002_phase2_semantic` | 2026-11-17 16:25:19 | Yes | Adds pilot runs, candidate analogies, model judgments, and a spending ledger. |
| 3 | `0003_phase3_precision` | 2026-11-17 18:15:04 | Yes | Adds a second status scheme, gate and reason-code fields, and two lookup tables. |
| 4 | `0004_phase4_fast` | 2026-11-17 21:59:56 | Yes | Adds request timing fields and the values needed by a faster, time-limited pipeline. |

## 2. How to read this document

Two kinds of statement appear, and they are kept apart.

- **Documented** means the statement can be read directly in a migration file, a commit message, a project document, or a database row. The source is named.
- **Inferred** means the statement is a conclusion drawn from how the code behaves or what the data contains. No record states it.

Section 7 gathers the documented intentions and the inferences side by side. Section 8 lists what could not be determined.

**How migrations work in this project.** A migration is a file of SQL statements in `analogy_gold/migrations/`. The command `analogy-gold migrate` runs `src/analogy_gold/db/migrate.py`, which looks in the `schema_migrations` table to see which files have already been applied and runs the remaining ones in file-name order. Each file adds its own row to `schema_migrations` when it finishes. Migrations run in one direction only; there are no "down" or rollback files.

## 3. Timeline

Database events are in the left column and code events in the right, so the order in which things happened is visible. All times are Pacific, 2026-11-17 unless a date is given. Database times come from row timestamps; commit times come from git.

| Time | Database | Code (git commit) |
|---|---|---|
| 15:43:29 | **Migration 0001 applied** | |
| 15:43:35 – 15:47:08 | AnalogyKB imported: 4 files, 943 groups, 1,224,360 assertions | |
| 15:47:48 | Migration 0001 applied to the test database | |
| 15:47:54 – 15:47:58 | 501 review targets registered; 1 mock review recorded; 2 demo questions created; demo release exported | |
| 16:04:38 | | `6e86e52` Initial scaffold. Contains 0001. |
| 16:25:19 | **Migration 0002 applied** | |
| 16:26:03 – 16:26:13 | Run 1: mock pilot, 30 candidates | |
| 16:29:05 – 17:14:25 | Run 2: first live pilot, 30 candidates, `sem_v1` | |
| 18:15:04 | **Migration 0003 applied** | |
| 18:15:36 | Run 2 reassessed under `sem_v2` (10 rule-based judgments) | |
| 18:15:36 – 21:34:32 | Run 3: second live pilot, 50 candidates, `sem_v2`; stopped by hand after 34 | |
| 18:16:41 | | `27d8eb4` Phase 3. Contains both 0002 and 0003. |
| 21:41:33 | | `eeee39d` Diagnostic of run 3's slowness (document only) |
| 21:52:50 | | `b9641fb` Phase 4 plan (document only) |
| 21:59:56 | **Migration 0004 applied** | |
| 21:59:59 – 22:00:20 | Test and debugging runs write into the live database (inventory, Section 7.2) | |
| 22:00:55 – 22:02:54 | Run 4: fast live pilot, 6 candidates, `sem_v3` | |
| 22:01:12 | | `f180f8c` Phase 4 implementation. Contains 0004. |
| 22:02:54 | Last row written to the database | |
| 22:03:28 | | `fee7934` Run 4 results (document only) |
| 11-18 08:00:28 | Backup taken; database and role renamed from `analogykb_gold` to `analogy_gold` | |
| 11-18 08:04:35 | | `b9c7e33` Rename. Edits two lines of 0001. |

Two things follow from the timeline. Every migration was applied to the live database before the commit that contains it. And migration 0002 was applied about two hours before it was committed, in the same commit as 0003, so git holds no separate record of the Phase 2 state of the code.

## 4. The migrations one by one

### 4.1 `0001_init` — the initial workbench

| | |
|---|---|
| File | `migrations/0001_init.sql` |
| Applied | 2026-11-17 15:43:29 (live); 15:47:48 (test) |
| Recorded description | "Initial ANALOGYKB_gold schema" |
| First committed | `6e86e52`, 16:04:38, "Initial ANALOGYKB_gold workbench scaffold" |
| Later edited | Yes, once, in the rename commit `b9c7e33`: the header comment and the description text. No structural change. |

**Apparent purpose.** To establish a self-contained database for curating AnalogyKB into reviewed analogy questions. *Documented* in the file's header: "Append-only review history; immutable source payloads; versioned questions & releases."

**Tables introduced (13).**

| Table | Significant columns | Role |
|---|---|---|
| `schema_migrations` | `version`, `applied_at`, `description` | Records applied migrations |
| `import_batches` | file name, path, and fingerprint; `collection`; `importer_version`; row counters; `status` | One row per imported file |
| `import_errors` | `batch_id`, `line_number`, `error_kind`, `message` | Malformed input |
| `source_relation_groups` | `relation_label`, `wikidata_pid`, second relation and identifier, `record_schema`, `raw_payload`, `content_sha256` | One row per source line, original preserved |
| `relationship_assertions` | `subject_text`, `object_text`, `pivot_text`, `analogous_side`, `source_score`, `assertion_ordinal`, `assertion_sha256` | One row per extracted statement |
| `review_targets` | `target_kind`, `assertion_id`, `question_id`, `group_id` | Something reviewable |
| `review_events` | `target_id`, `previous_event_id`, agent kind, name, and version; `decision`; `reason`; `evidence` | One review decision |
| `review_status_current` | `target_id`, `latest_event_id`, `decision` | Latest decision per target |
| `api_calls` | model, prompt template and version, request and response documents, `request_hash`, `status`, token counts, cost estimate | Audit of model calls |
| `api_call_targets` | `api_call_id`, `target_id` | Link from calls to targets |
| `analogy_questions` | `stable_key`, `version`, `is_current`, `supersedes_id`, two assertion ids, pairs, `stem`, `options`, answer fields, `prompt`, `metadata` | Versioned multiple-choice items |
| `dataset_releases` | `release_id`, `selection_criteria`, `n_train`, `n_valid`, `export_path`, `export_sha256` | One exported dataset |
| `dataset_release_items` | `release_id`, `question_id`, `split` | Contents of a release |

**Relationships and constraints introduced.**

- 18 foreign keys, forming three chains: batch → group → assertion; target → event → current status; release → item → question. Questions point back to two assertions, and review targets point to an assertion, a question, or a group.
- Uniqueness rules that make re-import safe: one batch per file fingerprint, collection, and importer version; one group per content fingerprint; one assertion per assertion fingerprint.
- Uniqueness rules for question versioning: one row per stable key and version, and (through a partial index) one current row per stable key.
- A partial unique index on `api_calls.request_hash` for successful calls, which is the basis of response caching.
- 15 check constraints fixing permitted values: the four collection names, three record shapes, two sides, three target kinds, four agent kinds, four review decisions, five API statuses, exactly four options, answers A to D, and splits `train` or `valid`. One further check requires each review target to reference exactly one object matching its kind.
- 10 additional indexes for lookup, half of them on `relationship_assertions`.

One detail of construction: `review_targets` is created before `analogy_questions`, so its foreign key to questions is added by a separate statement at the end of the questions section and carries a hand-chosen name, `review_targets_question_fk`.

**Application capabilities supported.** Importing the four AnalogyKB files (`import`, `reconcile`); browsing and searching assertions (`stats`, `relations`, `sample`, `inspect`, `search`, `collection`, `export-records`); rule-based triage of assertions (`triage`); recording a review decision on an assertion (`review`) and viewing its history (`history`); a mock model review that makes no network call (`mock-review`); storing questions; exporting a release in `atp/0.3.0` form (`export-release`).

**Documented intentions.** From `docs/architecture.md`, written with this migration:

- "Original payloads are immutable JSONB; never silently rewritten."
- "Dedup via content/assertion SHA-256 while retaining import batch provenance."
- "Review history is append-only; reconsiderations add events, they do not overwrite."
- "Collection schemas differ: same-relation pairs, analogous pair-lists (`r1`/`r2`), analogous triples (pivot)."
- Coupling to the evaluation harness is "file-only".

The file labels the API tables "prepared; unused until OpenAI is authorized". The architecture document describes API review at this stage as "scaffold + mock … live OpenAI disabled".

### 4.2 `0002_phase2_semantic` — the model pipeline

| | |
|---|---|
| File | `migrations/0002_phase2_semantic.sql` |
| Applied | 2026-11-17 16:25:19 (live); 16:25:20 (test) |
| Recorded description | "Phase 2 semantic pilot / judgment / spend tables" |
| First committed | `27d8eb4`, 18:16:41, together with 0003 |
| Later edited | No (file last modified 16:20, before it was applied) |

**Apparent purpose.** To support turning assertions into questions with a language model, in controlled and costed pilot runs. *Documented* in `docs/phase2_semantic_review.md`: "Transform ANALOGYKB assertions into high-quality analogy-recognition training questions with auditable construction and independent validation stages."

**Tables introduced (4).**

| Table | Significant columns | Role |
|---|---|---|
| `pilot_runs` | `run_id`, `mode`, `seed`, `target_n`, model names and effort settings, `spend_cap_usd`, `spent_usd`, `status`, `selection_criteria` | One row per pipeline run |
| `analogy_candidates` | `candidate_key`, `broad_category`, `source_relation`, two assertion ids, two pairs, sampling seed and rank, `deterministic_flags`, `status`, `question_id` | Two assertions paired as a possible analogy |
| `semantic_judgments` | `candidate_id`, `question_id`, `stage`, `agent_kind`, `model`, `prompt_version`, `api_call_id`, `decision`, five assessment documents, `overall_reason`, `raw_structured` | One evaluation of a candidate |
| `spend_ledger` | `pilot_run_id`, `api_call_id`, `stage`, `model`, `cost_usd`, token counts | Cost of each call, per run |

**Existing tables modified.** None.

**Relationships and constraints introduced.**

- 9 foreign keys. They attach the new tables to three existing ones: candidates to `relationship_assertions` (twice) and to `analogy_questions`; judgments to `analogy_questions` and `api_calls`; the ledger to `api_calls`. Within the new tables, candidates and ledger rows belong to a run, and judgments belong to a candidate.
- Deleting a run deletes its candidates, judgments, and ledger rows. Deleting a question or an API call blanks the reference on a judgment rather than deleting the judgment.
- Unique run name; unique candidate key within a run.
- 9 check constraints: three run modes, six run statuses, three broad categories, nine candidate statuses, pairs of exactly two terms, five judgment stages (`relation_screen`, `construction`, `independent_validation`, `escalation`, `human`), four agent kinds, five judgment decisions.
- 4 additional indexes.

**Application capabilities supported.** Sampling candidates across three categories; estimating cost before a run (`pilot-estimate`); preparing and running a pilot in mock or live mode (`pilot-prepare`, `pilot-run`); a construction stage that writes the question; an independent validation stage that answers it unseen; escalation to a stronger model on disagreement; a spend cap checked around each call; resuming an interrupted run without paying again for completed calls.

**Documented intentions.** `docs/phase2_semantic_review.md` lists the stages as: deterministic triage, stratified sampling, construction, independent validation, escalation, and human review, with "`needs_human` status for unresolved cases". It names the four new tables "plus existing append-only `review_events` / `api_calls`". On spending: live runs "require `--approve-spend` and a positive cap", and "interrupted runs resume via request-hash cache".

### 4.3 `0003_phase3_precision` — stricter acceptance

| | |
|---|---|
| File | `migrations/0003_phase3_precision.sql` |
| Applied | 2026-11-17 18:15:04 (live); 18:15:05 (test) |
| Recorded description | "Phase 3 relational precision / lifecycle / gate fields" |
| First committed | `27d8eb4`, 18:16:41, "Add Phase 3 relational-precision review and gates (sem_v2)" |
| Later edited | No |

**Apparent purpose.** To make acceptance depend on an explicit comparison of the two relations and on fixed rules, instead of on the model's overall verdict alone, and to separate "accepted by the pipeline" from "approved for release". *Documented* in the commit message: "Strengthen construction/validation with per-pair relation characterizations, alignment/abstraction classes, deterministic acceptance gates, lifecycle statuses".

**Tables introduced (2).**

| Table | Columns | Role | Rows inserted by the migration |
|---|---|---|---|
| `policy_versions` | `version`, `description`, `created_at` | List of policy names | `sem_v1`, `sem_v2` |
| `rejection_codes` | `code`, `policy_version`, `description` | Reason codes per policy | 11 codes, all for `sem_v2` |

**Columns added to existing tables (13).**

| Table | New columns |
|---|---|
| `analogy_candidates` | `lifecycle_status` (required, default `candidate`), `policy_version`, `model_decision`, `gate_decision`, `reason_codes` |
| `semantic_judgments` | `policy_version`, `relation_ab`, `relation_cd`, `alignment`, `abstraction_class`, `model_decision`, `gate_decision`, `reason_codes` |

**Relationships and constraints changed.**

- One new foreign key: `rejection_codes.policy_version` → `policy_versions`.
- One new check: `lifecycle_status` limited to seven values (`candidate`, `automated_rejected`, `automated_accepted`, `human_review_required`, `human_approved`, `human_rejected`, `released_for_training`).
- One check replaced: the permitted judgment stages widened from five to seven, adding `gate` and `policy_reassess`.
- One new index, on `lifecycle_status`.
- The new `policy_version` columns on candidates and judgments were not given a foreign key to `policy_versions`.

**Application capabilities supported.** The `sem_v2` prompts, in which the model characterises each pair's relation separately and then their alignment; deterministic gates that can overrule a model's acceptance; reason codes; reassessing an earlier run under the new policy without new model calls (`reassess-pilot`); preparing a second pilot that excludes candidates already used.

**Documented intentions.** `docs/phase3_semantic_precision.md` gives the lifecycle as

> `candidate` → `automated_rejected` | `automated_accepted` | `human_review_required` → `human_approved` | `human_rejected` → `released_for_training`

and states: "Automated acceptance is **not** release for training." It describes the new field as "Separate from legacy pilot `status` (which preserves original pilot outcomes)", and the migration file carries the matching comment "Lifecycle is separate from legacy pilot status (preserved for history)."

**Effect on existing rows.** The migration did not fill in the new columns for judgments and candidates that already existed. The 103 `sem_v1` judgments have no `policy_version`. Earlier candidates received the default `lifecycle_status` of `candidate`; the reassessment then updated the ten accepted candidates of run 2.

### 4.4 `0004_phase4_fast` — timing and the fast pipeline

| | |
|---|---|
| File | `migrations/0004_phase4_fast.sql` |
| Applied | 2026-11-17 21:59:56 (live); 21:59:57 (test) |
| Recorded description | "Phase 4 timing / deadline / screen stage" |
| First committed | `f180f8c`, 22:01:12, "Implement sem_v3 staged fast pipeline with deadline and concurrency" |
| Later edited | No |

**Apparent purpose.** To measure how long each model request takes, and to support a shorter pipeline that screens candidates first, works on several at once, and stops at a deadline. *Documented* background: run 3 was stopped by hand because it was taking too long, and `docs/phase3_performance_diagnostic.md` found that true request duration had not been stored, that the pipeline handled "one candidate, one API call at a time", and that resuming was "unsafe without skip-completed".

**Tables introduced.** None.

**Columns added to existing tables (8).**

| Table | New columns |
|---|---|
| `api_calls` | `request_started_at`, `request_finished_at`, `duration_ms`, `reasoning_tokens`, `text_tokens`, `timed_out` (required, default false), `retry_backoff_ms` (required, default 0) |
| `analogy_candidates` | `elimination_stage` |

**Relationships and constraints changed.**

- No foreign keys or indexes added.
- Three checks replaced, each widened:
  - candidate `status`: adds `unfinished` (ten values);
  - run `status`: adds `paused_deadline` and `failed_deadline` (eight values);
  - judgment `stage`: adds `screen` (eight values).
- One row inserted: `sem_v3` in `policy_versions`. No `sem_v3` rows were added to `rejection_codes`.

**Application capabilities supported.** The `sem_v3` pipeline (`fast-pilot-estimate`, `fast-pilot-prepare`, `fast-pilot-run`): a short screening call, then construction, then validation; several candidates processed concurrently, each worker with its own database connection; a 300-second limit for a six-candidate run; a record of the stage at which each candidate was eliminated; and per-request latency reporting.

**Documented intentions.** `docs/phase4_fast_pipeline_plan.md`, section 8, proposed this migration before it was written. What was built matches the proposal with two differences. The proposed column `timeout` was created as `timed_out`. And the proposal's "Optional `pilot_stage_metrics` table for rollups" was not created. The plan also states what was to be left alone: "**Preserve:** all prior pilots, assertions, review_events, releases."

**Effect on existing rows.** The seven new `api_calls` columns are filled only for the 14 calls of run 4. The 97 earlier calls have no timing data.

## 5. Changes to the database made outside the migration files

The migration files are not the only things that have shaped the database.

### 5.1 The migration runner creates `schema_migrations` itself

Before running any file, `db/migrate.py` creates `schema_migrations` if it does not exist, giving `description` a default of an empty string. `0001_init.sql` also contains a definition of this table, without the default, but because the table already exists by then that definition is skipped. This is the single difference between the live schema and the SQL files read on their own:

| | `schema_migrations.description` |
|---|---|
| Live database | `text NOT NULL DEFAULT ''` |
| `0001_init.sql` | `TEXT NOT NULL` |

It has no practical effect. It was confirmed by replaying the migrations into an empty temporary database in both ways: through the runner, the result is identical to the live schema; from the SQL files alone, this one line differs.

### 5.2 Ownership and privileges come from the provisioning script

`scripts/pg_local.sh provision` creates the role and the two databases and grants the role rights on the `public` schema, including default rights on tables and sequences created later. This accounts for the ownership lines and the three privilege statements at the end of `current_database_schema.sql`. No migration file contains a grant.

### 5.3 The rename of 2026-11-18

The project was renamed from `ANALOGYKB_gold` to `analogy_gold`. *Documented* in commit `b9c7e33`: "Retarget the Python package, CLI, env prefix, local Postgres role/databases, and docs while preserving ANALOGYKB source importers, table contents, and review history."

Effects on the database:

- The database `analogykb_gold` became `analogy_gold`, the test database `analogykb_gold_test` became `analogy_gold_test`, and the role was renamed likewise.
- A full backup of each database was taken at 08:00:28 beforehand and is kept in `analogy_gold/backups_analogy_gold/`, with exact row counts recorded before and after. The counts are the same before the rename, after it, and today.
- The schema inside the pre-rename backup is identical to the current live schema.
- No table, column, constraint, or index was renamed. No table name contains the project name.
- *(Inferred.)* The rename was done in place rather than by restoring the backup into a new database. The database's activity counters still record inserts and deletions from 2026-11-17, which a restore would have reset.

Effects on the migration files: two lines of `0001_init.sql` were edited (the header comment, and the description text from "Initial ANALOGYKB_gold schema" to "Initial analogy_gold schema"). Since 0001 had already been applied, the database keeps the old text. A newly built database would record the new text. This is a difference in one stored value, not in structure.

One stored value still carries the old name: `dataset_releases.export_path`.

### 5.4 Reference rows inserted by migrations

Two migrations insert data as well as defining structure: 0003 inserts two policy names and eleven reason codes, and 0004 inserts a third policy name. These 14 rows are the entire content of `policy_versions` and `rejection_codes`.

## 6. How the architecture evolved

**It began as a curation workbench with the pipeline still to come.** The first migration laid down a complete path from source to release: import the files, keep the original lines, split them into assertions, review them, form questions, publish releases. The emphasis, stated in the file's first lines, was on not losing anything: original lines kept verbatim, review decisions only ever added, questions revised by adding versions. Tables for auditing model calls were included but marked as unused until API access was authorised. At this point the only reviewer was a set of fixed rules and a mock.

**Within the hour, the centre of activity moved from reviewing assertions to constructing questions.** The second migration added a different kind of object, the candidate: two assertions paired as a possible analogy. With it came runs, judgments, and a spending ledger. From here on, development concerned the model pipeline. The Phase 1 idea of reviewing individual assertions was not developed further: the 501 assertion review targets registered in the first few minutes are the only ones, and only one has a decision.

**Each later migration responded to the pilot run before it.** The sequence is documented in the phase documents:

1. The first live pilot (run 2) accepted 10 of 30 candidates. Review of those acceptances led to stricter criteria. Migration 0003 added fields for the model's separate account of each relation, for fixed gates that can overrule the model, and for reason codes. Reassessed under the new policy, the ten acceptances became four accepted, five rejected, and one referred for human review.
2. The second live pilot (run 3), under the stricter policy, ran for over three hours and was stopped by hand with 34 of 50 candidates processed. The diagnostic that followed found that request durations had not been recorded and that candidates were processed one at a time. Migration 0004 added the timing fields and the values needed for a screened, concurrent, time-limited pipeline.
3. The third live pilot (run 4) processed six candidates in 51 seconds.

**The pipeline tables grew by accretion, and earlier forms were kept.** Each phase added columns alongside the existing ones and left the old ones in place. The clearest case is candidate status: the Phase 2 `status` column was kept "for history" when Phase 3 added `lifecycle_status`, and both are still written. Similarly, the judgment table has five assessment columns from Phase 2, three relation columns from Phase 3, and for Phase 4 judgments relies on the catch-all `raw_structured` column, since the `sem_v3` output has a different shape. Rows written under one phase were not updated to the next phase's columns. As a result, how to read a pipeline row depends on which policy version produced it.

**The original tables were built on but not altered.** No migration after the first touches the source import, review, question, or release tables. The pipeline tables refer to them: candidates to assertions and questions, judgments to questions and API calls. The single change to a Phase 1 table is the timing columns added to `api_calls`.

**The parts furthest from the pipeline remain as first drafted.** *(Inferred from the data.)* Human review, question revision, group-level review, and research releases all have structures in the first migration and no real use yet. The later half of the lifecycle introduced in Phase 3 (`human_approved`, `human_rejected`, `released_for_training`) likewise has permitted values but no code that sets them. The path from an accepted candidate to a released dataset has been designed in outline and exercised only with two synthetic questions.

**The whole history is one day's work.** All four migrations, the import, and all four runs took place between 15:43 and 22:03 on 2026-11-17. The schema has not changed since, and no row now in the database was written after that. The one later write on record is a release entry that was created and deleted some time after the backup of 2026-11-18 08:00; it left no rows, only an id counter advanced by one.

## 7. Documented intentions and inferred conclusions

### 7.1 Documented

| Statement | Source |
|---|---|
| Source payloads are to be immutable; review history append-only; questions and releases versioned. | `0001_init.sql` header; `docs/architecture.md` |
| Repeated imports are detected by content fingerprints while batch provenance is kept. | `docs/architecture.md` |
| The three record shapes are handled as: pairs; pair lists with a side mark; triples with subject = X, object = Z, pivot = Y. | Comments in `0001_init.sql` |
| `review_status_current` is "derived; maintained by application upsert after each event". | Comment in `0001_init.sql` |
| The API audit tables were "prepared; unused until OpenAI is authorized". | Comment in `0001_init.sql` |
| The workbench is coupled to the evaluation harness by files only. | `docs/architecture.md` |
| Phase 2 was to produce training questions through auditable construction and independent validation, with human review for unresolved cases. | `docs/phase2_semantic_review.md` |
| Each row of `semantic_judgments` is one judgment event, append-only. | Comment in `0002_phase2_semantic.sql` |
| `lifecycle_status` is separate from the older `status`, which is kept for history. | Comment in `0003_phase3_precision.sql`; `docs/phase3_semantic_precision.md` |
| Automated acceptance is not release for training. | `docs/phase3_semantic_precision.md` |
| Run 3 was stopped by hand and its status "forced to `paused_cap`". | `docs/phase3_performance_diagnostic.md`; `pilot_runs.notes` |
| Migration 0004 was to add timing columns, `elimination_stage`, deadline statuses, the `screen` stage, and `sem_v3`, while preserving all earlier pilots, assertions, review events, and releases. An optional metrics table was contemplated. | `docs/phase4_fast_pipeline_plan.md` §8 |
| The rename was to preserve the importers, table contents, and review history. | Commit `b9c7e33` |

### 7.2 Inferred from code and data

| Conclusion | Basis |
|---|---|
| `api_call_targets` was meant to connect a model call to the items it reviewed. | Its two columns and their foreign keys. No document describes it and no code uses it. |
| `policy_versions` and `rejection_codes` were meant as reference lists, perhaps for later enforcement. | Their content. No column references them and no code reads them; the working list of codes is in `review/reason_codes.py`. |
| `review_targets` with kind `relation_group` was meant to allow review of a whole source line. | The permitted value and the `group_id` column. No function creates such a target. |
| `dataset_release_items.assertion_ab_id` and `assertion_cd_id` were meant to freeze a question's sources at release time. | The exporter copies them from the question. They have no foreign key, and the reason is not recorded. |
| The lifecycle states `human_approved`, `human_rejected`, and `released_for_training` anticipate steps not yet built. | The values are permitted and documented as a sequence, but no code sets them. |
| Phase 1 anticipated model review of individual assertions; later phases apply the model to candidate pairs instead. | The mock provider and the one `rel_v0` call concern an assertion; all 110 real calls concern candidates. |
| The `0001` definition of `schema_migrations` has never taken effect. | The runner creates the table first. |
| The rename was performed in place. | Activity counters from before the rename survive. |
| The "immutable" and "append-only" principles are upheld by the application, not by the database. | The schema contains no trigger, rule, or privilege restriction that prevents updating or deleting rows in `source_relation_groups` or `review_events`. The role that owns the tables has full rights on them. In the application, no code updates or deletes a review event, and no code updates a source row; the importer deletes a batch's source rows only when restarting an import that did not finish. |

## 8. What could not be determined

- **Whether `0001_init.sql` changed between being applied (15:43) and first committed (16:04).** Git has no record of that interval. The file as it now stands reproduces the live schema, which makes an unrecorded structural change unlikely but does not exclude one that was later reverted.
- **The Phase 2 state of the code.** Migration 0002 and the Phase 2 code were first committed together with Phase 3. The code that produced runs 1 and 2 is therefore not separately recoverable.
- **The code that was running when test records entered the live database** (21:59:59 to 22:00:20). It predates the commit that contains the fast pipeline.
- **Reasons that were not written down.** For example: why `policy_version` columns were not linked to `policy_versions`; why the optional metrics table was dropped from Phase 4; why `status` continued to be written after `lifecycle_status` was introduced, beyond the stated wish to preserve history.
- **Whether any migration was ever applied, undone by hand, and re-applied.** `schema_migrations` records only the applied time of each version. Nothing suggests this happened.
