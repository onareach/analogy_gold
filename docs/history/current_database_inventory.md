# analogy_gold: Current Database Inventory

> **Historical document.** It describes the database as it was on 2026-11-24. Those tables were removed in the architecture revision of 2026-11-25. See `README.md` in this folder. The current schema is described in `../import_data_dictionary.md`.

Prepared 2026-11-24 from a read-only examination of the live database, the application code, the migration files, the project's own documents, and the git history.

This document describes what exists. It does not propose changes. Companion files:

- `current_database_schema.sql`: the exact current schema definitions, without data.
- `database_migration_history.md`: how the schema came to be.

## How this inventory was produced

- **Database examined:** `analogy_gold`, PostgreSQL 16.9, in the project-local cluster at `analogy_gold/data/pgdata` (127.0.0.1, port 55432). Size on disk: 636 MB.
- **Method:** every query ran in a session forced to read-only mode. Nothing in the database, the code, the configuration, or the migration files was changed. Record counts are exact counts taken on 2026-11-24, not estimates.
- **Database is static:** the most recent row anywhere in the database was written on 2026-11-17 at 22:02:54 Pacific time. Every row was created on that one day, between 15:43 and 22:03.
- **A second database exists:** `analogy_gold_test`, used only by the automated tests. Its schema is identical to the live one. Its contents are erased and rebuilt by each test run, so it is not inventoried here.
- **Labels used below:** statements marked *(inferred)* are conclusions drawn from code or data patterns rather than from a record that states them directly. Section 9 lists what could not be established.

## 1. The database at a glance

The database has one schema (`public`) and 19 tables. It has no views, stored functions, triggers, or custom types, and no table or column carries a database comment. All rules are expressed as column constraints, described per table in Section 5.

| Group | Table | Rows | What the rows are | Kind of data |
|---|---|---:|---|---|
| Source import | `import_batches` | 4 | One row per imported AnalogyKB file | Substantive (provenance) |
| Source import | `import_errors` | 0 | Malformed input lines | Empty |
| Source import | `source_relation_groups` | 943 | One row per line of a source file, with the original line preserved | Substantive (original source) |
| Source import | `relationship_assertions` | 1,224,360 | One row per term pair or triple extracted from those lines | Substantive; 382,168 rows are stored incorrectly (Section 6.3) |
| Pipeline | `pilot_runs` | 4 | One row per pipeline run | 3 live pilot, 1 mock |
| Pipeline | `analogy_candidates` | 116 | Two assertions paired as a possible analogy | 86 live pilot, 30 mock |
| Pipeline | `semantic_judgments` | 234 | One row per model or rule evaluation of a candidate | 120 live pilot, 60 mock, 54 stray test rows |
| Questions | `analogy_questions` | 84 | A four-option multiple-choice analogy item | 34 live pilot, 30 mock, 18 stray test rows, 2 synthetic demo |
| Review | `review_targets` | 561 | A thing that can be reviewed | 501 assertions, 60 questions |
| Review | `review_events` | 61 | One recorded review decision | 30 live pilot, 31 mock |
| Review | `review_status_current` | 61 | The latest decision per target | Derived copy of `review_events` |
| API audit | `api_calls` | 111 | One row per call to a language model | 110 live pilot, 1 mock |
| API audit | `api_call_targets` | 0 | Link between API calls and review targets | Empty; never written |
| API audit | `spend_ledger` | 108 | Cost of each API call, per run | Live pilot |
| Releases | `dataset_releases` | 1 | One exported dataset | Synthetic demo |
| Releases | `dataset_release_items` | 2 | Questions included in a release | Synthetic demo |
| Lookup | `policy_versions` | 3 | Names of the three review policies | Reference data from migrations |
| Lookup | `rejection_codes` | 11 | Reason codes for one policy | Reference data from migrations |
| Bookkeeping | `schema_migrations` | 4 | Which migrations have been applied | Operational record |

"Live pilot" means the row came from a run that called a real language model. "Mock" means the row came from a run in which the model was replaced by a deterministic stand-in, so its content is placeholder text attached to real source assertions. "Stray test rows" are explained in Section 7.2.

## 2. Principal observations

These are the facts most likely to matter for the architectural reassessment. Each is documented in detail later.

1. **The source import is the only substantive holding.** 99.9% of the database by size is the AnalogyKB import (`relationship_assertions` 583 MB, `source_relation_groups` 38 MB). Everything else amounts to a few megabytes of pilot and development records.
2. **The figure 1,224,360 is correct as a row count, with a qualification.** 842,192 of those rows hold a correctly parsed term pair or triple. The other 382,168 rows (31.2%), all from one record shape in `Analogous_Relation_Wikidata.json`, were mis-parsed on import: the subject column holds both terms as a bracketed string and the object column holds a page-view number. The original lines are preserved intact in `source_relation_groups.raw_payload`. No candidate, question, or review record refers to any of the affected rows. See Section 6.3.
3. **The live schema matches the migrations.** Replaying the four migration files reproduces the live schema exactly, apart from one column default that the migration runner adds. See Section 8.
4. **No human review has been recorded.** The review tables were designed to hold human, model, and rule-based decisions. They contain 61 decisions, all written by the pipeline or the mock reviewer. Question versioning is likewise unexercised: all 84 questions are version 1.
5. **The pipeline has only been run as pilots.** Four runs, 116 candidates, 110 model calls, $2.28 total. The pipeline draws on 13 relation labels from the two `same_relation_*` collections; it has never read the `analogous_relation_*` collections.
6. **Test and debugging activity wrote into the live database on one occasion.** 18 questions and 54 judgments from test runs are present, and 6 candidates from the first mock run were overwritten. See Section 7.2.
7. **Several structures exist but are unused:** two empty tables, two lookup tables that no code reads, one review target kind, three lifecycle states, and two judgment stages. See Section 7.1.
8. **The one recorded release is synthetic.** `demo-synthetic-0.1.0` contains two hand-made questions with no link to any assertion.

## 3. Terminology

Terms are grouped by the part of the system they belong to.

### Source material

| Term | Meaning |
|---|---|
| **AnalogyKB** | A published knowledge base of analogies (Yuan et al.; repository `github.com/siyuyuan/analogykb`, commit `81d6db5`). It is distributed as four files, each with one JSON record per line. |
| **Collection** | One of those four files, named in the database as `same_relation_conceptnet`, `same_relation_wikidata`, `analogous_relation_conceptnet`, `analogous_relation_wikidata`. "Same relation" files list many term pairs under a single relation. "Analogous relation" files list pairs or triples under two relations judged analogous to each other, or under a derived relation. |
| **ConceptNet, Wikidata** | The two upstream knowledge graphs AnalogyKB was built from. ConceptNet terms are lowercase common-sense phrases (`daughter`, `son`). Wikidata terms are cased encyclopedic names (`Atdmt`, `HTTP cookie`). |
| **Relation group** | One line of a source file: a relation name plus its list of term pairs. Stored as one row in `source_relation_groups`. |
| **Assertion** | One statement extracted from a relation group: "subject stands in relation R to object". Stored as one row in `relationship_assertions`. Example: `daughter` / `Antonym` / `son`. |
| **Record schema** | The shape of a source line. There are three. `same_relation_pairs`: one relation, a list of pairs. `analogous_relation_pair_lists`: two relations, each with its own list of pairs. `analogous_relation_triples`: one derived relation, a list of three-term items. |
| **Pivot** | The middle term of a triple. `humans, run, a dog` under "same capability" means humans and a dog can both run; `run` is the pivot. Stored in `pivot_text`. |
| **Analogous side (`r1`, `r2`)** | In a pair-list record, which of the two relations a pair belongs to. |
| **Wikidata PID** | Wikidata's identifier for a property, such as `P31` for "instance of". Present only for Wikidata relations. |
| **Source score** | The number AnalogyKB attaches to each item. For ConceptNet it is an edge weight (for example 4.793). For Wikidata it is a page-view count (for example 219,898,304). The two are not comparable. |
| **Import batch** | One execution of the importer against one file. |
| **Content hash (`sha256`)** | A fingerprint computed from a record's content. The importer uses hashes to recognise a file, group, or assertion it has already loaded. |

### Analogy construction pipeline

| Term | Meaning |
|---|---|
| **Candidate** | Two assertions that share a relation label, paired as a possible analogy A : B :: C : D. The first assertion supplies A and B, the second C and D. |
| **Candidate key** | A 16-character identifier computed from the category, relation, and the two assertion ids. The same pairing always receives the same key. |
| **Broad category** | The pipeline's three-way grouping of relation labels: `encyclopedic` (capital, place of birth, shares border with, occupation), `lexical_semantic` (Synonym, Antonym, IsA, PartOf), `conceptual` (Causes, HasPrerequisite, HasSubevent, UsedFor, CapableOf). |
| **Pilot run** | One execution of the pipeline over a sample of candidates. `mock` runs use a deterministic stand-in for the model. `live` runs call the OpenAI API. `dry_estimate` is an allowed mode that has no rows. |
| **Stage** | A step in the pipeline. `construction`: a model writes the question and its distractors. `independent_validation`: a second model call answers and assesses the question without seeing the first call's reasoning. `escalation`: a stronger model resolves a disagreement. `screen`: a short preliminary check of whether the two pairs are compatible (third policy only). `policy_reassess`: an earlier run re-evaluated under a newer policy. |
| **Policy version, prompt version (`sem_v1`, `sem_v2`, `sem_v3`)** | Three successive generations of prompts and acceptance rules. `sem_v1`: construct, validate, escalate. `sem_v2`: adds explicit characterisation of each relation and deterministic gates. `sem_v3`: a shorter, concurrent "fast" variant with a screening stage and a time limit. |
| **Deterministic gate** | A fixed rule applied in code to the model's structured output, able to overrule the model's own "accepted". For example, a candidate is rejected if the two relations are characterised as different types. |
| **Model decision, gate decision** | What the model concluded, and what the gates concluded after examining the model's output. |
| **Reason code** | A short label for why a candidate was rejected or sent to a human, such as `RELATION_TYPE_MISMATCH` or `TRAINING_SHORTCUT`. |
| **Abstraction class** | The model's classification of how the two pairs resemble each other: `specific_relation_match`, `defensible_structural_abstraction`, `weak_broad_similarity`, `relation_mismatch`, or `uncertain`. |
| **Status, lifecycle status** | Two separate progress fields on a candidate. `status` is the original field from the first pipeline. `lifecycle_status` was added later with a different vocabulary (`candidate`, `automated_accepted`, `automated_rejected`, `human_review_required`, and three states not yet used). Both are still written. |
| **Elimination stage** | The stage at which a candidate left the pipeline (third policy only). |
| **Spend cap, spend ledger** | A dollar limit on a run, and the per-call record of cost counted against it. |
| **Request hash, cache** | A fingerprint of an API request. Before calling the model, the client looks for an earlier successful call with the same fingerprint and reuses its answer. |

### Questions, review, and release

| Term | Meaning |
|---|---|
| **Question** | A multiple-choice analogy item: stem A, B, C; four options; one correct answer. |
| **Stable key, version, current, supersedes** | The versioning scheme for questions. A question keeps one stable key for life. Revising it adds a new row with the next version number, marks it current, marks the old row not current, and records which row it replaces. |
| **Review target** | A registration of something reviewable: an assertion, a question, or a relation group. Reviews attach to targets rather than directly to the thing reviewed. |
| **Review event** | One decision about a target, by a named agent, with a reason. Events are only ever added, never edited ("append-only"). |
| **Current review status** | The most recent event for each target, kept in its own table for quick lookup. |
| **Agent kind** | Who made a decision: `human`, `openai`, `mock_openai`, or `deterministic_rule`. |
| **Triage rules** | Six fixed checks over assertions (for example, identical subject and object) that can flag an assertion for review. |
| **Release, split** | A named, frozen export of questions, divided into `train` and `valid` portions. |
| **`atp/0.3.0`** | The file format the exporter currently writes for the Analogy Evaluation Harness (AEH): two JSONL files and a manifest. |

## 4. Database relationships

### 4.1 Diagram

Each box is a table with its current row count. Each solid arrow is a foreign key: it points from the table that holds the reference to the table being referenced, and is labelled with the referencing column. Read an arrow as "each row here points to one row there". Dotted arrows are columns that carry the same kind of value but have no foreign key, so the database does not enforce them.

The groupings describe how the tables are used today. They are not part of the database itself, which has no schemas or naming prefixes that separate these groups.

```mermaid
flowchart LR
  subgraph SRC["Source import (AnalogyKB)"]
    import_batches["import_batches<br/>4 rows"]
    import_errors["import_errors<br/>0 rows"]
    source_relation_groups["source_relation_groups<br/>943 rows"]
    relationship_assertions["relationship_assertions<br/>1,224,360 rows"]
  end

  subgraph PIPE["Pipeline runs, candidates, judgments"]
    pilot_runs["pilot_runs<br/>4 rows"]
    analogy_candidates["analogy_candidates<br/>116 rows"]
    semantic_judgments["semantic_judgments<br/>234 rows"]
  end

  subgraph QST["Questions"]
    analogy_questions["analogy_questions<br/>84 rows"]
  end

  subgraph REV["Review history"]
    review_targets["review_targets<br/>561 rows"]
    review_events["review_events<br/>61 rows"]
    review_status_current["review_status_current<br/>61 rows"]
  end

  subgraph API["API audit and spending"]
    api_calls["api_calls<br/>111 rows"]
    api_call_targets["api_call_targets<br/>0 rows"]
    spend_ledger["spend_ledger<br/>108 rows"]
  end

  subgraph REL["Releases"]
    dataset_releases["dataset_releases<br/>1 row"]
    dataset_release_items["dataset_release_items<br/>2 rows"]
  end

  subgraph LKP["Policy lookup"]
    policy_versions["policy_versions<br/>3 rows"]
    rejection_codes["rejection_codes<br/>11 rows"]
  end

  subgraph BK["Migration bookkeeping"]
    schema_migrations["schema_migrations<br/>4 rows"]
  end

  import_errors -->|"batch_id"| import_batches
  source_relation_groups -->|"batch_id"| import_batches
  relationship_assertions -->|"group_id"| source_relation_groups
  relationship_assertions -->|"batch_id"| import_batches

  analogy_candidates -->|"pilot_run_id"| pilot_runs
  analogy_candidates -->|"assertion_ab_id, assertion_cd_id"| relationship_assertions
  analogy_candidates -->|"question_id"| analogy_questions
  semantic_judgments -->|"candidate_id"| analogy_candidates
  semantic_judgments -->|"question_id"| analogy_questions
  semantic_judgments -->|"api_call_id"| api_calls

  analogy_questions -->|"assertion_ab_id, assertion_cd_id"| relationship_assertions
  analogy_questions -->|"supersedes_id"| analogy_questions

  review_targets -->|"assertion_id"| relationship_assertions
  review_targets -->|"question_id"| analogy_questions
  review_targets -->|"group_id"| source_relation_groups
  review_events -->|"target_id"| review_targets
  review_events -->|"previous_event_id"| review_events
  review_status_current -->|"target_id"| review_targets
  review_status_current -->|"latest_event_id"| review_events

  api_call_targets -->|"api_call_id"| api_calls
  api_call_targets -->|"target_id"| review_targets
  spend_ledger -->|"pilot_run_id"| pilot_runs
  spend_ledger -->|"api_call_id"| api_calls

  dataset_release_items -->|"release_id"| dataset_releases
  dataset_release_items -->|"question_id"| analogy_questions
  rejection_codes -->|"policy_version"| policy_versions

  dataset_release_items -.->|"assertion_ab_id, assertion_cd_id (no FK)"| relationship_assertions
  analogy_candidates -.->|"policy_version (no FK)"| policy_versions
  semantic_judgments -.->|"policy_version (no FK)"| policy_versions
```

### 4.2 The same relationships as a list

There are 28 foreign keys. "On delete" states what the database does to the referencing row if the referenced row is deleted: *cascade* deletes it too, *set null* blanks the reference, *restrict* refuses the deletion.

| From (many) | Column | To (one) | Required? | On delete |
|---|---|---|---|---|
| `import_errors` | `batch_id` | `import_batches` | yes | cascade |
| `source_relation_groups` | `batch_id` | `import_batches` | yes | restrict |
| `relationship_assertions` | `group_id` | `source_relation_groups` | yes | cascade |
| `relationship_assertions` | `batch_id` | `import_batches` | yes | restrict |
| `analogy_candidates` | `pilot_run_id` | `pilot_runs` | no | cascade |
| `analogy_candidates` | `assertion_ab_id` | `relationship_assertions` | yes | restrict |
| `analogy_candidates` | `assertion_cd_id` | `relationship_assertions` | yes | restrict |
| `analogy_candidates` | `question_id` | `analogy_questions` | no | restrict |
| `semantic_judgments` | `candidate_id` | `analogy_candidates` | no | cascade |
| `semantic_judgments` | `question_id` | `analogy_questions` | no | set null |
| `semantic_judgments` | `api_call_id` | `api_calls` | no | set null |
| `analogy_questions` | `assertion_ab_id` | `relationship_assertions` | no | restrict |
| `analogy_questions` | `assertion_cd_id` | `relationship_assertions` | no | restrict |
| `analogy_questions` | `supersedes_id` | `analogy_questions` | no | restrict |
| `review_targets` | `assertion_id` | `relationship_assertions` | no | cascade |
| `review_targets` | `question_id` | `analogy_questions` | no | cascade |
| `review_targets` | `group_id` | `source_relation_groups` | no | cascade |
| `review_events` | `target_id` | `review_targets` | yes | cascade |
| `review_events` | `previous_event_id` | `review_events` | no | restrict |
| `review_status_current` | `target_id` | `review_targets` | yes (also the primary key) | cascade |
| `review_status_current` | `latest_event_id` | `review_events` | yes | restrict |
| `api_call_targets` | `api_call_id` | `api_calls` | yes | cascade |
| `api_call_targets` | `target_id` | `review_targets` | yes | cascade |
| `spend_ledger` | `pilot_run_id` | `pilot_runs` | no | cascade |
| `spend_ledger` | `api_call_id` | `api_calls` | no | set null |
| `dataset_release_items` | `release_id` | `dataset_releases` | yes | cascade |
| `dataset_release_items` | `question_id` | `analogy_questions` | yes | restrict |
| `rejection_codes` | `policy_version` | `policy_versions` | yes | restrict |

### 4.3 Links that exist in the data but are not enforced

- `dataset_release_items.assertion_ab_id` and `assertion_cd_id` are plain numbers with no foreign key.
- `policy_version` on `analogy_candidates` and `semantic_judgments`, and `prompt_version` on `semantic_judgments` and `api_calls`, hold values such as `sem_v2` as free text. Nothing ties them to `policy_versions`.
- `semantic_judgments.reason_codes` and `analogy_candidates.reason_codes` hold code names as free text. Nothing ties them to `rejection_codes`.
- An API call is connected to its pilot run only through `spend_ledger`. `api_calls` itself has no run column.
- `schema_migrations` is related to nothing.

## 5. Table-by-table inventory

Conventions: "required" means the column is declared NOT NULL; "optional" means it may be empty. `timestamptz` is a date and time with time zone. `jsonb` is a structured JSON document. `text[]` is a list of text values. Every `id` column is an automatically assigned whole number.

File paths under "Read and written by" are relative to `analogy_gold/src/analogy_gold/`.

---

### 5.1 Source import

#### `import_batches`

**Purpose.** A provenance record for each source file loaded: which file, from where, with what fingerprint, by which importer version, and with what result.

**Rows.** 4, one per AnalogyKB file. Substantive data.

| Column | Type | Description |
|---|---|---|
| `id` | bigint, required | Identifier. |
| `source_repo` | text, required | Web address of the upstream repository. All four rows: `https://github.com/siyuyuan/analogykb`. |
| `source_commit` | text, optional | Git commit of the upstream repository. All four rows: `81d6db5ab9ca…`. |
| `source_filename` | text, required | File name, for example `Same_Relation_Wikidata.json`. |
| `source_path` | text, required | Full path of the file on this computer at import time (under the parent project's `data/raw/analogykb/`). |
| `file_sha256` | text, required | Fingerprint of the file's bytes. |
| `collection` | text, required | Which of the four collections the file is. |
| `importer_version` | text, required | Version of the import code. All rows: `0.1.0`. |
| `started_at`, `finished_at` | timestamptz | When the import ran. `finished_at` is optional. |
| `status` | text, required | `running`, `succeeded`, `failed`, or `partial`. All rows: `succeeded`. |
| `rows_seen` | bigint, required | Number of **lines** read from the file (27, 813, 5, 98). |
| `rows_imported` | bigint, required | Number of **assertions** stored (75,019; 650,921; 11,829; 486,591). |
| `rows_duplicate` | bigint, required | Assertions skipped as already present. All rows: 0. |
| `rows_malformed` | bigint, required | Lines or items that could not be parsed. All rows: 0. |
| `error_summary` | text, optional | Failure message. Empty in all rows. |

**Keys and constraints.** Primary key `id`. Unique on (`file_sha256`, `collection`, `importer_version`), which is what prevents the same file being imported twice by the same importer version. `collection` must be one of the four AnalogyKB collection names. `status` must be one of the four values above.

**Relationships.** Parent of `source_relation_groups`, `relationship_assertions`, and `import_errors`.

**Read and written by.** Written by `importers/analogykb.py` (CLI `import`). Read by the same module's reconciliation report (CLI `reconcile`) and by `inspect_queries.py` (CLI `stats`).

**Notes.** `rows_seen` and `rows_imported` count different units (lines versus assertions), so they cannot be compared directly. `rows_malformed` is 0 even though one record shape was mis-parsed, because the mis-parse did not raise an error (Section 6.3).

#### `import_errors`

**Purpose.** A log of input that the importer could not parse, with the line number and an excerpt.

**Rows.** 0. No data.

| Column | Type | Description |
|---|---|---|
| `id` | bigint, required | Identifier. |
| `batch_id` | bigint, required | The import batch. |
| `line_number` | bigint, optional | Line in the source file. |
| `error_kind` | text, required | Category of problem. |
| `message` | text, required | Description. |
| `raw_excerpt` | text, optional | Fragment of the offending input. |
| `created_at` | timestamptz, required | When logged. |

**Keys and constraints.** Primary key `id`. Foreign key to `import_batches`.

**Read and written by.** Written by `importers/analogykb.py`. No application code reads it.

#### `source_relation_groups`

**Purpose.** One row per line of a source file. It holds the relation name or names from that line, and the complete original line as a JSON document. This is the table that preserves the source material as received.

**Rows.** 943 (27 + 813 + 5 + 98, matching the line counts of the four files). Substantive data.

| Column | Type | Description |
|---|---|---|
| `id` | bigint, required | Identifier. |
| `batch_id` | bigint, required | The import batch. |
| `collection` | text, required | Collection name, repeated from the batch. |
| `line_number` | bigint, required | Position of the line in its file, starting at 1. |
| `relation_label` | text, required | Relation name, for example `Antonym`, `instance of`, `same capability`. For a pair-list record, the first of the two relations. |
| `wikidata_pid` | text, optional | Wikidata property identifier of that relation. Present in 891 rows. |
| `relation_label_2` | text, optional | Second relation name. Present only in the 78 pair-list rows. |
| `wikidata_pid_2` | text, optional | Identifier of the second relation. Same 78 rows. |
| `record_schema` | text, required | Which of the three record shapes the line has. |
| `pair_count` | integer, required | Number of assertions extracted from the line. |
| `raw_payload` | jsonb, required | The entire original line, unaltered. |
| `content_sha256` | text, required | Fingerprint of the line's content. |
| `created_at` | timestamptz, required | When imported. |

**Keys and constraints.** Primary key `id`. Unique on (`batch_id`, `line_number`). Unique on `content_sha256`. `record_schema` must be one of `same_relation_pairs`, `analogous_relation_pair_lists`, `analogous_relation_triples`. Two additional indexes, on `collection` and on `relation_label`.

**Relationships.** Belongs to one batch. Parent of `relationship_assertions`. May be referenced by `review_targets.group_id` (never used).

**Read and written by.** Written by `importers/analogykb.py`. Read by the same module and by `inspect_queries.py` (CLI `stats`, `relations`, `inspect`).

**Notes.** `pair_count` agrees with the actual number of child assertions for all 943 rows.

#### `relationship_assertions`

**Purpose.** One row per individual statement extracted from a relation group: a subject term, an object term, and the relation between them. This is the table the pipeline samples from.

**Rows.** 1,224,360, numbered 1 to 1,224,360 with no gaps. Substantive data. 842,192 rows are correctly parsed; 382,168 are not (Section 6.3).

| Column | Type | Description |
|---|---|---|
| `id` | bigint, required | Identifier. |
| `group_id` | bigint, required | The relation group (source line) this came from. |
| `batch_id` | bigint, required | The import batch. Repeated from the group. |
| `collection` | text, required | Collection name. Repeated from the group. |
| `record_schema` | text, required | Record shape. Repeated from the group. |
| `relation_label` | text, required | Relation name. For pair-list records, the name of the relation on this row's side. |
| `wikidata_pid` | text, optional | Wikidata property identifier. |
| `subject_text` | text, required | First term. For triples, the first of the three terms. |
| `object_text` | text, required | Second term. For triples, the third of the three terms. |
| `pivot_text` | text, optional | Middle term of a triple. Empty for pairs. |
| `analogous_side` | text, optional | `r1` or `r2` for pair-list records. Empty otherwise. |
| `source_score` | double precision, optional | AnalogyKB's score for the item (ConceptNet weight or Wikidata page views). |
| `assertion_ordinal` | integer, required | Position of the item within its list, starting at 0. |
| `assertion_sha256` | text, required | Fingerprint of the row's content, including its position and its group. |
| `created_at` | timestamptz, required | When imported. |

**Keys and constraints.** Primary key `id`. Unique on `assertion_sha256`. `analogous_side` must be empty, `r1`, or `r2`. Five additional indexes: on `collection`, `group_id`, `relation_label`, `subject_text`, and `object_text`. There is no uniqueness rule on the statement itself (relation, subject, object), so the same statement can appear more than once.

**Relationships.** Belongs to one group and one batch. Referenced by `analogy_candidates` (twice), `analogy_questions` (twice), and `review_targets`.

**Read and written by.** Written only by `importers/analogykb.py`. Read by `pipeline/sampler.py` (candidate sampling), `triage/rules.py` (rule checks), `inspect_queries.py` (CLI `stats`, `relations`, `sample`, `inspect`, `search`, `collection`, `export-records`), and the importer's reconciliation report. No code updates a row after import. The importer deletes a batch's rows only when restarting an import that did not finish.

**Notes.** Contents by record shape:

| Collection | Record shape | Rows | Relation groups | Example (subject / relation / object) |
|---|---|---:|---:|---|
| `same_relation_conceptnet` | pairs | 75,019 | 27 | `daughter` / Antonym / `son` |
| `same_relation_wikidata` | pairs | 650,921 | 813 | `Atdmt` / instance of (P31) / `HTTP cookie` |
| `analogous_relation_conceptnet` | triples | 11,829 | 5 | `humans` / same capability, pivot `run` / `a dog` |
| `analogous_relation_wikidata` | pair lists | 382,168 | 78 | mis-parsed, see Section 6.3 |
| `analogous_relation_wikidata` | triples | 104,423 | 20 | `Health and Human Rights` / publish organization, pivot `Paul Farmer` / `Harvard University` |

There are 865 distinct relation labels. The table and its indexes occupy 583 MB, of which 280 MB is indexes; the index on `assertion_sha256` alone is 146 MB.

---

### 5.2 Pipeline runs, candidates, and judgments

#### `pilot_runs`

**Purpose.** One row per execution of the construction and validation pipeline, recording its settings, budget, spending, and outcome.

**Rows.** 4. Pilot data.

| Run | `run_id` | Mode | Policy | Candidates | Outcome | Spent |
|---|---|---|---|---:|---|---:|
| 1 | `pilot-20261117-s42-n30` | mock | `sem_v1` | 30 | completed | $0.00 |
| 2 | `pilot-20261117-s42-n30-live` | live | `sem_v1` | 30 | completed; 10 accepted, 20 rejected | $0.81 |
| 3 | `pilot-20261118-s20261118-n50-prep` | live | `sem_v2` | 50 | stopped by hand after 34 candidates; 15 accepted, 4 for human review, 15 rejected, 16 not processed | $1.43 |
| 4 | `fast-20261118-s20261118-n6-sem_v3` | live | `sem_v3` | 6 | completed; 4 accepted, 2 rejected at screening | $0.04 |

Runs 1 and 2 used the same 30 candidates.

| Column | Type | Description |
|---|---|---|
| `id` | bigint, required | Identifier. |
| `run_id` | text, required | Human-readable run name. |
| `mode` | text, required | `mock`, `live`, or `dry_estimate`. |
| `seed` | integer, required | Random seed used for sampling, so a sample can be reproduced. |
| `target_n` | integer, required | Number of candidates requested. |
| `primary_model` | text, required | Model for construction and validation. All rows: `gpt-6.1-sol`. |
| `escalation_model` | text, required | Model for escalation. All rows: `gpt-6.2-astra`. |
| `reasoning_effort`, `escalation_effort` | text, required | Reasoning-effort settings sent to the models (`high` or `medium`; `xhigh`). |
| `spend_cap_usd` | numeric(12,6), required | Dollar limit for the run. |
| `spent_usd` | numeric(12,6), required | Dollars spent. |
| `status` | text, required | `planned`, `running`, `paused_cap`, `paused_deadline`, `completed`, `failed`, `failed_deadline`, or `awaiting_approval`. |
| `selection_criteria` | jsonb, required | How the sample was drawn: size, seed, categories, runs or candidate keys excluded, and for run 4 the concurrency and deadline. |
| `cost_estimate_usd` | numeric(12,6), optional | Cost estimated before the run. |
| `notes` | text, optional | Free-text remarks. |
| `created_at`, `finished_at` | timestamptz | Start and end. `finished_at` is optional. |

**Keys and constraints.** Primary key `id`. Unique on `run_id`. `mode` and `status` restricted to the values listed.

**Relationships.** Parent of `analogy_candidates` and `spend_ledger`. Deleting a run deletes its candidates, their judgments, and its ledger rows.

**Read and written by.** Written by `pipeline/pilot.py` (CLI `pilot-prepare`, `pilot-run`) and `pipeline/fast_pilot.py` (CLI `fast-pilot-prepare`, `fast-pilot-run`). Read by those modules, `pipeline/reassess.py`, and `pipeline/sampler.py`.

**Notes.** Run 3 has status `paused_cap`, which by name means the spend cap was reached. Its `notes` field says otherwise: "Manually stopped … for investigation (runtime too long; not a spend-cap trip)". It had spent $1.43 of a $26.42 cap.

#### `analogy_candidates`

**Purpose.** A proposed analogy: two assertions with the same relation label, drawn by the sampler, together with the pipeline's progress and verdict on them.

**Rows.** 116 (30 + 30 + 50 + 6), covering 86 distinct pairings because runs 1 and 2 share their 30. They reference 171 distinct assertions. 86 rows are live pilot data; 30 are from the mock run, of which 6 were later overwritten (Section 7.2).

| Column | Type | Description |
|---|---|---|
| `id` | bigint, required | Identifier. |
| `pilot_run_id` | bigint, optional | The run. |
| `candidate_key` | text, required | Computed identifier of the pairing. |
| `broad_category` | text, required | `encyclopedic`, `lexical_semantic`, or `conceptual`. |
| `source_relation` | text, required | Relation label shared by the two assertions. Copied from them. |
| `collection` | text, required | Collection of the two assertions. Copied from them. |
| `assertion_ab_id` | bigint, required | Assertion supplying terms A and B. |
| `assertion_cd_id` | bigint, required | Assertion supplying terms C and D. |
| `pair_ab`, `pair_cd` | text[], required | The two terms of each assertion. Copied from them. |
| `sampling_seed` | integer, required | Seed used. |
| `sampling_rank` | integer, required | Position of the candidate in the sample. |
| `deterministic_flags` | jsonb, required | Warnings from pre-model checks. Non-empty in 4 rows (`type_cue_differs`). |
| `status` | text, required | Original progress field. Values present: `accepted` 58, `rejected` 37, `sampled` 16, `needs_human` 5. |
| `question_id` | bigint, optional | The question built from this candidate. Set in 64 rows. |
| `created_at` | timestamptz, required | When sampled. |
| `lifecycle_status` | text, required | Later progress field. Values present: `candidate` 60, `automated_accepted` 29, `automated_rejected` 22, `human_review_required` 5. |
| `policy_version` | text, optional | Policy under which the verdict was reached. Set in 56 rows. |
| `model_decision` | text, optional | The model's verdict. Set in 56 rows. |
| `gate_decision` | text, optional | The verdict after deterministic gates. Set in 56 rows. |
| `reason_codes` | text[], required | Reasons for rejection or referral. Non-empty in 27 rows. |
| `elimination_stage` | text, optional | Stage where the candidate left the pipeline. Set only by the `sem_v3` code. |

**Keys and constraints.** Primary key `id`. Unique on (`pilot_run_id`, `candidate_key`). `pair_ab` and `pair_cd` must each have exactly two elements. `broad_category`, `status` (10 allowed values), and `lifecycle_status` (7 allowed values) are restricted to fixed lists. Three additional indexes: on (`pilot_run_id`, `broad_category`), on `status`, and on `lifecycle_status`.

**Relationships.** Belongs to one run. Points to two assertions and, optionally, one question. Parent of `semantic_judgments`.

**Read and written by.** Rows created by `pipeline/pilot.py` and `pipeline/fast_pilot.py` from samples drawn by `pipeline/sampler.py`. Updated by `pipeline/pilot.py`, `pipeline/stages.py`, `pipeline/stages_v3.py`, `pipeline/fast_pilot.py`, and `pipeline/reassess.py`. Read by the same modules; the sampler reads it to exclude pairings already used.

**Notes.** For all 116 rows the copied terms, collection, and relation match the referenced assertions. `status` and `lifecycle_status` are maintained separately and do not always agree: in run 2, five candidates are `accepted` in `status` and `automated_rejected` in `lifecycle_status`, because the later reassessment updated only the lifecycle field. The 60 rows with `lifecycle_status = candidate` are those processed before the field existed and never reassessed, plus the 16 unprocessed rows of run 3.

#### `semantic_judgments`

**Purpose.** A record of every evaluation of a candidate: which stage, which agent and model, the verdict, and the full structured output. A candidate accumulates one row per stage it passes through.

**Rows.** 234. By origin:

| Origin | Rows | Stages |
|---|---:|---|
| Run 2, live `sem_v1` | 43 | 30 construction, 11 validation, 2 escalation |
| Run 2, reassessed under `sem_v2` by rule | 10 | 10 policy_reassess |
| Run 3, live `sem_v2` | 53 | 34 construction, 19 validation |
| Run 4, live `sem_v3` | 14 | 6 screen, 4 construction, 4 validation |
| Run 1, mock `sem_v1` | 60 | 30 construction, 30 validation |
| Stray test rows attached to run 1 candidates (Section 7.2) | 54 | 18 screen, 18 construction, 18 validation |

| Column | Type | Description |
|---|---|---|
| `id` | bigint, required | Identifier. |
| `candidate_id` | bigint, optional | The candidate judged. Set in all rows. |
| `question_id` | bigint, optional | The question judged, where one existed. Set in 94 rows. |
| `stage` | text, required | Pipeline stage. |
| `agent_kind` | text, required | `openai` 110, `mock_openai` 114, `deterministic_rule` 10, `human` 0. |
| `model` | text, optional | Model name. |
| `prompt_version` | text, required | `sem_v1`, `sem_v2`, or `sem_v3`. |
| `api_call_id` | bigint, optional | The API call that produced the judgment. Set in the 110 `openai` rows. |
| `decision` | text, required | `accepted` 183, `rejected` 35, `escalate` 10, `needs_review` 6. |
| `factual_validity` | jsonb, required | Assessment of whether the source statements are true. |
| `relational_consistency` | jsonb, required | Assessment of whether both pairs express the same relation. |
| `analogy_quality` | jsonb, required | Assessment of the analogy overall. |
| `answer_uniqueness` | jsonb, required | Assessment of whether exactly one option is defensible. |
| `training_suitability` | jsonb, required | Assessment of fitness as training material. |
| `overall_reason` | text, required | Summary explanation. |
| `raw_structured` | jsonb, required | The complete structured output of the model or rule. Populated in all rows. |
| `created_at` | timestamptz, required | When recorded. |
| `policy_version` | text, optional | Policy applied. Empty in the 103 `sem_v1` rows. |
| `relation_ab`, `relation_cd` | jsonb, required | The model's separate characterisation of each pair's relation (type, direction, roles, modality). |
| `alignment` | jsonb, required | The model's account of how the two relations correspond. |
| `abstraction_class` | text, optional | Classification of the resemblance. Set in 131 rows. |
| `model_decision`, `gate_decision` | text, optional | Verdict before and after the deterministic gates. Set in 131 rows. |
| `reason_codes` | text[], required | Reason codes. Non-empty in 29 rows. |

**Keys and constraints.** Primary key `id`. `stage` restricted to `relation_screen`, `screen`, `construction`, `independent_validation`, `escalation`, `human`, `gate`, `policy_reassess`. `agent_kind` and `decision` restricted to the values listed. One additional index, on (`candidate_id`, `stage`, `created_at`).

**Relationships.** Belongs to a candidate. Optionally points to a question and to an API call.

**Read and written by.** Written by one function, `insert_judgment` in `pipeline/stages.py`, which every pipeline variant calls. No application code reads this table; decisions are carried forward through `analogy_candidates` and in memory.

**Notes.** The assessment columns are filled unevenly because each policy asks the model for different things. The five `sem_v1` assessment columns are empty for `sem_v3` rows; `relation_ab`, `relation_cd`, and `alignment` are filled only for `sem_v2` (63 rows). `raw_structured` always holds the complete output, so the separate columns repeat parts of it. Stages `relation_screen`, `human`, and `gate` have no rows. Ten of the eleven reason codes appear in the data; `MULTIPLE_DEFENSIBLE_ANSWERS` does not. Identifiers 203 to 214 are absent, consistent with rows that were inserted and then rolled back or deleted.

---

### 5.3 Questions

#### `analogy_questions`

**Purpose.** The multiple-choice items: the two source pairs, the stem, four options, the correct answer, the rendered prompt text, and descriptive metadata. Designed so that a question can be revised without losing earlier versions.

**Rows.** 84, with identifiers between 1 and 90 (75 to 80 absent). By origin:

| Origin | Rows | Ids | `generator_version` |
|---|---:|---|---|
| Synthetic demo (`demo-001`, `demo-002`) | 2 | 1–2 | `0.1.0` |
| Run 1, mock | 30 | 3–32 | `sem/sem_v1` |
| Run 2, live | 11 | 33–43 | `sem/sem_v1` |
| Run 3, live | 19 | 44–62 | `sem/sem_v2` |
| Stray test runs (Section 7.2) | 18 | 63–74, 81–86 | `sem/sem_v3` |
| Run 4, live | 4 | 87–90 | `sem/sem_v3` |

| Column | Type | Description |
|---|---|---|
| `id` | bigint, required | Identifier of this version. |
| `stable_key` | text, required | Lasting name of the question across versions, for example `demo-001` or run name plus candidate key. |
| `version` | integer, required | Version number. All rows: 1. |
| `is_current` | boolean, required | Whether this is the version in force. All rows: true. |
| `supersedes_id` | bigint, optional | The version this one replaces. Empty in all rows. |
| `assertion_ab_id`, `assertion_cd_id` | bigint, optional | The two source assertions. Empty for the two demo questions. |
| `broad_category` | text, optional | Category, copied from the candidate. |
| `source_relation` | text, optional | Relation label, copied from the candidate. |
| `pair_ab`, `pair_cd` | text[], required | The four terms as two pairs. |
| `stem` | text[], required | The three terms shown: A, B, C. |
| `options` | text[], required | The four answer options. |
| `answer_index` | integer, required | Position of the correct option, 0 to 3. |
| `answer_letter` | char(1), required | The same as a letter, A to D. |
| `answer_text` | text, required | The text of the correct option. |
| `prompt` | text, required | The full question as presented, including instructions and lettered options. |
| `distractor_strategies` | jsonb, required | How each wrong option was chosen. Filled for all pipeline questions. |
| `generator_version` | text, required | What produced the question. |
| `seed` | integer, optional | Random seed. |
| `quality_flags` | jsonb, required | List of quality warnings. Empty in all rows. |
| `metadata` | jsonb, required | Further detail whose contents vary by policy: explanations of the answer and distractors, the source dataset name, and for `sem_v2` and `sem_v3` the gate outcome and relation characterisations. |
| `created_at` | timestamptz, required | When created. |

**Keys and constraints.** Primary key `id`. Unique on (`stable_key`, `version`). A unique partial index allows only one row per `stable_key` with `is_current` true. `pair_ab` and `pair_cd` must each have two elements; `options` must have exactly four; `answer_index` must be 0 to 3; `answer_letter` must be A to D.

**Relationships.** Optionally points to two assertions and to an earlier version of itself. Referenced by `analogy_candidates`, `semantic_judgments`, `review_targets`, and `dataset_release_items`.

**Read and written by.** Written by `questions/service.py` (`create_question`, `revise_question`), which the pipeline calls through `pipeline/stages.py` and `pipeline/stages_v3.py`. Read by `exporters/aeh.py` (CLI `export-release`), `questions/service.py`, and `inspect_queries.py`.

**Notes.**
- The versioning mechanism is implemented in `revise_question` but no code calls that function, and no question has been revised.
- 64 questions are linked from a candidate. The 20 that are not are the 2 demo questions, 12 stray test questions, and the 6 mock questions (ids 3–8) whose candidates were repointed (Section 7.2).
- A question is created when construction finishes, whatever the eventual verdict. The table therefore holds questions whose candidates were later rejected or referred. Among the 34 live questions, the candidates stand at: 23 `automated_accepted`, 5 `automated_rejected`, 5 `human_review_required`, 1 `candidate`. Whether a question is acceptable is recorded on the candidate and in the review tables, not on the question row.
- Question 38 belongs to a candidate the model declined to construct. Its four options are the placeholder strings `decision_error`, `decision_error2`, `decision_error3`, `decision_error4`.
- In 5 questions the correct answer is a reworded form of the source assertion's object term rather than the term itself.
- The exporter selects every row with `is_current` true. It does not consult candidate or review status.

---

### 5.4 Review history

The three tables work together. `review_targets` names the thing reviewed, `review_events` accumulates decisions about it, and `review_status_current` holds the latest decision.

#### `review_targets`

**Purpose.** Registers an assertion, a question, or a relation group as something that can receive review decisions. It lets one set of review tables serve several kinds of object.

**Rows.** 561: 501 assertion targets and 60 question targets. No relation-group targets.

| Column | Type | Description |
|---|---|---|
| `id` | bigint, required | Identifier. |
| `target_kind` | text, required | `relationship_assertion`, `analogy_question`, or `relation_group`. |
| `assertion_id` | bigint, optional | Set when the target is an assertion. |
| `question_id` | bigint, optional | Set when the target is a question. |
| `group_id` | bigint, optional | Set when the target is a relation group. Never set. |
| `created_at` | timestamptz, required | When registered. |

**Keys and constraints.** Primary key `id`. A check requires exactly one of the three reference columns to be filled, matching `target_kind`. There is no uniqueness rule preventing two targets for the same object; the code checks for an existing target before creating one.

**Relationships.** Points to one assertion, question, or group. Parent of `review_events`, `review_status_current`, and `api_call_targets`.

**Read and written by.** Written by `review/service.py` (`ensure_assertion_target`, `ensure_question_target`). Read by that module and by `triage/rules.py`. There is no function that creates a relation-group target.

**Notes.** The 501 assertion targets are assertions 1 to 500 and assertion 51,065, all in `same_relation_conceptnet`, all registered within two seconds at 15:47:54 on 2026-11-17. Only the target for assertion 51,065 has any review event. The other 500 have none. How those 500 came to be registered could not be established (Section 9).

#### `review_events`

**Purpose.** The permanent history of review decisions. Each row is one decision by one agent, with its reason and supporting evidence. Rows are added and never changed.

**Rows.** 61.

| Agent | Kind | Policy | Target | Rows | Decisions |
|---|---|---|---|---:|---|
| `mock-gpt` | mock_openai | `rel_v0` | assertion 51,065 (`wall street` / `manhattan`) | 1 | needs_review |
| `pilot_pipeline` | mock_openai | `sem_v1` | run 1 questions | 30 | 29 accepted, 1 needs_review |
| `pilot_pipeline` | openai | `sem_v1` | run 2 questions | 11 | 9 accepted, 1 flagged, 1 rejected |
| `pilot_pipeline` | openai | `sem_v2` | run 3 questions | 19 | 15 accepted, 4 needs_review |

| Column | Type | Description |
|---|---|---|
| `id` | bigint, required | Identifier. |
| `target_id` | bigint, required | The target decided upon. |
| `previous_event_id` | bigint, optional | The event this one follows for the same target. Empty in all rows. |
| `agent_kind` | text, required | `deterministic_rule`, `openai`, `human`, or `mock_openai`. |
| `agent_name` | text, required | Name of the reviewer or process. |
| `agent_version` | text, required | Version of the reviewer, prompt, or policy. |
| `decision` | text, required | `accepted`, `rejected`, `flagged`, or `needs_review`. |
| `reason` | text, required | Explanation. |
| `evidence` | jsonb, required | Supporting material. For pipeline events: the construction, validation, and gate outputs. |
| `created_at` | timestamptz, required | When decided. |

**Keys and constraints.** Primary key `id`. `agent_kind` and `decision` restricted to the values listed. One additional index, on (`target_id`, `created_at`).

**Read and written by.** Written by `record_decision` in `review/service.py`, called from `pipeline/pilot.py`, `triage/rules.py` (CLI `triage`), and the CLI commands `review` and `mock-review`. Read by `review/service.py` and `inspect_queries.py` (CLI `history`).

**Notes.** There are no `human` events and no `deterministic_rule` events. Every target has at most one event, so no decision has yet been followed by another and `previous_event_id` is unused. The `sem_v3` fast pipeline does not write review events, so run 4's four accepted questions have no review record. The 2026-11-17 reassessment of run 2 under `sem_v2` also wrote no review events; those targets still show their `sem_v1` decisions.

#### `review_status_current`

**Purpose.** A convenience table holding the most recent decision for each target, so the current state can be read without scanning the history.

**Rows.** 61, one per target that has an event. Derived data.

| Column | Type | Description |
|---|---|---|
| `target_id` | bigint, required | The target. Also the primary key. |
| `latest_event_id` | bigint, required | The most recent event. |
| `decision`, `agent_kind`, `agent_version`, `reason` | text, required | Copied from that event. |
| `updated_at` | timestamptz, required | When last refreshed. |

**Keys and constraints.** Primary key `target_id`, so at most one row per target.

**Read and written by.** Written by `record_decision` in `review/service.py` in the same transaction as the event. Read by `review/service.py`, `triage/rules.py`, and `inspect_queries.py`.

**Notes.** All 61 rows are exact copies of their latest event. Nothing in the database enforces that agreement; it depends on the one function that writes both.

---

### 5.5 API audit and spending

#### `api_calls`

**Purpose.** An audit record of every request to a language model: what was sent, what came back, how many tokens, the estimated cost, and how long it took. It also serves as a cache, so an identical request is not paid for twice.

**Rows.** 111: 110 calls to OpenAI and 1 mock call. All have status `succeeded`. Total estimated cost $2.283202.

| Prompt version | Template | Model | Calls | Cost |
|---|---|---|---:|---:|
| `rel_v0` | relationship | mock-gpt | 1 | $0.00 |
| `sem_v1` | construction | gpt-6.1-sol | 30 | $0.60 |
| `sem_v1` | independent_validation | gpt-6.1-sol | 11 | $0.12 |
| `sem_v1` | escalation | gpt-6.2-astra | 2 | $0.09 |
| `sem_v2` | construction | gpt-6.1-sol | 34 | $1.01 |
| `sem_v2` | independent_validation | gpt-6.1-sol | 19 | $0.42 |
| `sem_v3` | screen | gpt-6.1-sol | 6 | $0.01 |
| `sem_v3` | construction | gpt-6.1-sol | 4 | $0.02 |
| `sem_v3` | independent_validation | gpt-6.1-sol | 4 | $0.01 |

| Column | Type | Description |
|---|---|---|
| `id` | bigint, required | Identifier. |
| `provider` | text, required | `openai` or `mock`. |
| `model` | text, required | Model name. |
| `prompt_template` | text, required | Which prompt was used (stage name). |
| `prompt_version` | text, required | Prompt generation. |
| `request_params` | jsonb, required | Settings such as reasoning effort and output schema name. |
| `request_payload` | jsonb, required | The full request sent. |
| `response_payload` | jsonb, optional | The full response received. |
| `request_hash` | text, required | Fingerprint of the request, used for cache lookup. |
| `status` | text, required | `pending`, `succeeded`, `failed`, `cached`, or `skipped`. |
| `http_status` | integer, optional | HTTP response code. |
| `token_prompt`, `token_completion`, `token_total` | integer, optional | Token counts. |
| `cost_usd_estimate` | numeric(12,6), optional | Cost computed from token counts and a price table in the code. |
| `attempt` | integer, required | Attempt number. All rows: 1. |
| `error_message` | text, optional | Error text. Empty in all rows. |
| `created_at`, `finished_at` | timestamptz | When the record was written and completed. |
| `request_started_at`, `request_finished_at` | timestamptz, optional | When the network request began and ended. |
| `duration_ms` | integer, optional | Request duration in milliseconds. |
| `reasoning_tokens`, `text_tokens` | integer, optional | Breakdown of output tokens into reasoning and visible text. |
| `timed_out` | boolean, required | Whether the request exceeded its time limit. False in all rows. |
| `retry_backoff_ms` | integer, required | Time spent waiting between retries. |

**Keys and constraints.** Primary key `id`. `status` restricted to the five values listed. A unique partial index permits only one `succeeded` or `cached` row per `request_hash`; this is what the cache relies on.

**Relationships.** Referenced by `semantic_judgments`, `spend_ledger`, and `api_call_targets`.

**Read and written by.** Written by `review/client.py` (the client used by all pipeline variants) and `review/openai_provider.py` (the earlier assertion-review provider, used by CLI `mock-review`). Read by both for cache lookup, and by `pipeline/fast_pilot.py` for latency statistics.

**Notes.** The seven timing and token-breakdown columns from `request_started_at` onward are filled only for the 14 `sem_v3` calls, because they were added just before that run. No failed, retried, cached, or timed-out call has been recorded, so those paths are untested by real data. At 4 MB this is the largest table outside the source import, owing to the stored request and response documents.

#### `api_call_targets`

**Purpose.** Intended to link an API call to the review targets it concerned, so that one call covering several items could be traced to each.

**Rows.** 0. No data.

| Column | Type | Description |
|---|---|---|
| `api_call_id` | bigint, required | The API call. |
| `target_id` | bigint, required | The review target. |

**Keys and constraints.** Primary key (`api_call_id`, `target_id`). Foreign keys to both parents.

**Read and written by.** No application code reads or writes this table. It is mentioned only in the test set-up that empties tables.

#### `spend_ledger`

**Purpose.** A per-run account of what each model call cost, used to enforce a run's spend cap and to resume a run with the correct running total.

**Rows.** 108, all from live runs. Pilot data.

| Column | Type | Description |
|---|---|---|
| `id` | bigint, required | Identifier. |
| `pilot_run_id` | bigint, optional | The run charged. |
| `api_call_id` | bigint, optional | The API call. |
| `stage` | text, required | Pipeline stage: construction 68, independent_validation 34, screen 6. |
| `model` | text, required | Model name. |
| `cost_usd` | numeric(12,6), required | Cost. |
| `tokens_in`, `tokens_out` | integer, required | Token counts. |
| `note` | text, optional | Remark. Empty in all rows. |
| `created_at` | timestamptz, required | When recorded. |

**Keys and constraints.** Primary key `id`. One additional index, on (`pilot_run_id`, `created_at`).

**Read and written by.** Written by `pipeline/pilot.py` and `pipeline/fast_pilot.py`. Read by `pipeline/fast_pilot.py` (running total; latency report).

**Notes.** Every ledger row repeats the model, cost, and token counts of its `api_calls` row. Its distinct contribution is the link from a call to a run and stage. The two escalation calls of run 2 ($0.08732) are in `api_calls` and in `pilot_runs.spent_usd` but not in the ledger, so for run 2 the ledger totals $0.723364 against a recorded $0.810684.

---

### 5.6 Releases

#### `dataset_releases`

**Purpose.** A record of each dataset exported for use outside the workbench: its name, how its contents were selected, its size, and where the files were written.

**Rows.** 1: `demo-synthetic-0.1.0`, created 2026-11-17 15:47:58. Synthetic development data.

| Column | Type | Description |
|---|---|---|
| `id` | bigint, required | Identifier. |
| `release_id` | text, required | Release name. |
| `selection_criteria` | jsonb, required | How questions were chosen. `{}` in the one row. |
| `generator_version` | text, required | Version of the generator. `0.1.0`. |
| `review_policy_version` | text, required | Review policy in force. `0.1.0`. |
| `n_train`, `n_valid` | integer, required | Number of questions in each split. 1 and 1. |
| `export_path` | text, optional | Folder the files were written to. |
| `export_sha256` | text, optional | Fingerprint of the exported files. |
| `created_at` | timestamptz, required | When exported. |
| `notes` | text, optional | Remark. "AEH file-boundary export". |

**Keys and constraints.** Primary key `id`. Unique on `release_id`.

**Read and written by.** Written by `exporters/aeh.py` (CLI `export-release`). No application code reads it.

**Notes.** `export_path` still names the folder as it was before the project was renamed (`…/ANALOGYKB_gold/data/exports/…`); the files are now under `analogy_gold/data/exports/demo-synthetic-0.1.0/`. The id sequence for this table stands at 2 with one row present, so one other release row was created and removed. The backup taken on 2026-11-18 at 08:00 records the sequence at 1, so this happened after that backup. No row remains from it.

#### `dataset_release_items`

**Purpose.** The membership list of a release: which question versions it contains and in which split.

**Rows.** 2: `demo-001` in `train`, `demo-002` in `valid`. Synthetic development data.

| Column | Type | Description |
|---|---|---|
| `release_id` | bigint, required | The release. |
| `question_id` | bigint, required | The question version included. |
| `split` | text, required | `train` or `valid`. |
| `assertion_ab_id`, `assertion_cd_id` | bigint, optional | The question's source assertions, copied at release time. Empty in both rows. |

**Keys and constraints.** Primary key (`release_id`, `question_id`). `split` restricted to `train` or `valid`. The two assertion columns have no foreign key.

**Read and written by.** Written by `exporters/aeh.py`. No application code reads it.

---

### 5.7 Policy lookup

#### `policy_versions`

**Purpose.** A list of the review policy names with a description of each.

**Rows.** 3: `sem_v1`, `sem_v2`, `sem_v3`. Reference data inserted by migrations 0003 and 0004.

| Column | Type | Description |
|---|---|---|
| `version` | text, required | Policy name. Primary key. |
| `description` | text, required | One-line description. |
| `created_at` | timestamptz, required | When inserted. |

**Read and written by.** Written only by the migration files. No application code reads it.

#### `rejection_codes`

**Purpose.** A list of reason codes with descriptions, per policy.

**Rows.** 11, all for `sem_v2`. Reference data inserted by migration 0003.

| Column | Type | Description |
|---|---|---|
| `code` | text, required | Code name, for example `RELATION_TYPE_MISMATCH`. |
| `policy_version` | text, required | The policy the code belongs to. |
| `description` | text, required | Meaning of the code. |

**Keys and constraints.** Primary key (`code`, `policy_version`). Foreign key to `policy_versions`.

**Read and written by.** Written only by migration 0003. No application code reads it. The code's working list of reason codes is a separate copy in `review/reason_codes.py`, with the same eleven codes.

**Notes.** There are no rows for `sem_v3`, although `sem_v3` judgments use the same code names.

---

### 5.8 Migration bookkeeping

#### `schema_migrations`

**Purpose.** Records which migration files have been applied, so the migration runner does not apply one twice.

**Rows.** 4.

| `version` | `applied_at` (Pacific) | `description` |
|---|---|---|
| `0001_init` | 2026-11-17 15:43:29 | Initial ANALOGYKB_gold schema |
| `0002_phase2_semantic` | 2026-11-17 16:25:19 | Phase 2 semantic pilot / judgment / spend tables |
| `0003_phase3_precision` | 2026-11-17 18:15:04 | Phase 3 relational precision / lifecycle / gate fields |
| `0004_phase4_fast` | 2026-11-17 21:59:56 | Phase 4 timing / deadline / screen stage |

| Column | Type | Description |
|---|---|---|
| `version` | text, required | Migration file name without extension. Primary key. |
| `applied_at` | timestamptz, required | When applied. |
| `description` | text, required | Short description. |

**Read and written by.** Table created and read by `db/migrate.py` (CLI `migrate`). Each migration file inserts its own row.

## 6. How the AnalogyKB material is stored

### 6.1 The path from file to table

```mermaid
flowchart LR
  F["Four AnalogyKB files<br/>(data/raw/analogykb/, outside the database)"]
  B["import_batches<br/>one row per file"]
  G["source_relation_groups<br/>one row per line<br/>original line kept in raw_payload"]
  A["relationship_assertions<br/>one row per item in the line"]
  F --> B --> G --> A
```

The importer (`importers/analogykb.py`) reads each file line by line. For each line it stores one group row containing the unaltered line, then splits the line's list of items into one assertion row each. This happened once, on 2026-11-17 between 15:43:35 and 15:47:08, and the three tables have not been written since.

### 6.2 Original material and derived material

| Layer | Where | Nature |
|---|---|---|
| The files themselves | `data/raw/analogykb/` in the parent project, with a README and `PROVENANCE.json` | Original. Not in the database. The database records their names, paths, and fingerprints. |
| The lines of the files | `source_relation_groups.raw_payload` | Original, verbatim. About 37 MB as stored. |
| Relation names, identifiers, record shape, item count for each line | Other columns of `source_relation_groups` | Derived from `raw_payload` by the importer. |
| Individual statements | `relationship_assertions` | Derived from `raw_payload` by the importer. |
| Candidate pairings, questions | `analogy_candidates`, `analogy_questions` | Derived from `relationship_assertions` by the pipeline, with model-written additions. |

The assertion rows are a restructuring of the source, not an enrichment. The importer does not normalise case or spelling, resolve terms to identifiers, remove repeats, or merge the four collections. The only values it adds are the position number, the fingerprint, and the foreign keys.

### 6.3 A parsing error affecting 382,168 rows

The file `Analogous_Relation_Wikidata.json` contains two record shapes. In 78 of its 98 lines, each line gives two relations and a list of pairs for each. Within those lists, an item has the form

```
[["2007 Munich speech of Vladimir Putin", "Vladimir Putin"], 65032129]
```

that is, a nested pair followed by a page-view count. The importer reads these items with a routine written for the flat form used in `Same_Relation_Wikidata.json` (`["Atdmt", "HTTP cookie", 219898304]`). Applied to the nested form, it takes the inner pair as the subject and the page-view count as the object. The stored row is therefore:

| Column | Stored value | Value in the source |
|---|---|---|
| `subject_text` | `['2007 Munich speech of Vladimir Putin', 'Vladimir Putin']` | `2007 Munich speech of Vladimir Putin` |
| `object_text` | `65032129` | `Vladimir Putin` |
| `source_score` | empty | 65032129 |

This holds for every one of the 382,168 rows with `record_schema = 'analogous_relation_pair_lists'` (206,208 on side `r1`, 175,960 on side `r2`), and for no other rows. It is 31.2% of the table.

What is and is not affected:

- The original lines in `raw_payload` are intact and contain the correct terms.
- Relation labels, Wikidata identifiers, sides, and positions on these rows are correct.
- The import reported no malformed rows, because the routine returned a value rather than failing.
- No candidate, question, or review target refers to any affected row. The pipeline samples only from the two `same_relation_*` collections.
- The automated test for this record shape uses correctly nested test data but checks only that sides `r1` and `r2` are produced, not the term values.
- The project's existing import report (`docs/import_report.md`) does not mention it.

### 6.4 Repetition within the stored material

Three kinds of repetition are present. None causes inconsistency today; all were verified by comparison across the full table.

**Columns copied from parent to child.** Every assertion repeats its group's `collection`, `batch_id`, `record_schema`, `relation_label`, and `wikidata_pid`. All 1,224,360 rows agree with their group. Candidates and questions in turn copy the terms, relation, and collection from their assertions.

**The source held twice.** Each line is stored whole in `raw_payload` and again, item by item, as assertion rows. The item counts agree for all 943 groups.

**The same statement appearing in more than one row.** The 1,224,360 rows contain 1,069,712 distinct combinations of relation, subject, object, and pivot as stored. The repetition originates in the source files and is kept because each row's fingerprint includes its group and position:

- *Within `same_relation_wikidata`:* 650,921 rows hold 648,001 distinct statements. 2,889 statements occur more than once in the same group, up to 8 times (for example `Li` / said to be the same as / `Li`).
- *Within the pair lists:* AnalogyKB repeats a relation's full list of pairs in each line where that relation is paired with another. Reading `raw_payload` correctly, the 382,168 items contain 230,440 distinct statements.
- *Across collections:* 46,337 of those 230,440 pair-list statements also occur in `same_relation_wikidata`.

**Relation to the publisher's figures.** The AnalogyKB README states 1,032,040 term pairs in total and 563,024 for Wikidata same-relation data. The downloaded files contain 650,921 Wikidata same-relation items, and 104,423 triples that the publisher's total does not count. The project's earlier investigation (`docs/analogykb/analogykb_investigation.md` in the parent project) records these differences. The database's 1,224,360 is the number of list items in the files as downloaded. It is neither the publisher's figure nor a count of distinct statements.

### 6.5 How the pipeline uses these tables

1. **Sampling.** `pipeline/sampler.py` reads `relationship_assertions` only. It considers 13 relation labels from two collections: from `same_relation_wikidata`, `capital`, `place of birth`, `shares border with`, `occupation`; from `same_relation_conceptnet`, `Synonym`, `Antonym`, `IsA`, `PartOf`, `Causes`, `HasPrerequisite`, `HasSubevent`, `UsedFor`, `CapableOf`. For each label it draws up to 5,000 assertions whose terms are 2 to 40 characters long and whose subject contains no four-digit number, then pairs assertions that share a label.
2. **Candidates.** Each pairing becomes an `analogy_candidates` row holding the two assertion ids and a copy of their terms.
3. **Model stages.** Prompts are built from values copied onto the candidate: the four terms, the relation label, the broad category, and under `sem_v1` and `sem_v2` the collection name. The prompt-building code makes no reference to `source_score`, the Wikidata identifier, or other assertions from the same group.
4. **Questions.** A constructed question stores the same two assertion ids, so each question can be traced to its two source statements, and through them to the source line and file.
5. **Triage.** Separately, `triage/rules.py` can run fixed checks over assertions and record the results as review events. No such events exist in the database.

Never read by the pipeline: `source_relation_groups` (including `raw_payload`), `import_batches`, `pivot_text`, `analogous_side`, `source_score`, and all assertions in the two `analogous_relation_*` collections. AnalogyKB's own pairing of relations as analogous, which is the content of those two collections, plays no part in candidate construction; candidates are formed only from two pairs under one relation. In total, 171 of the 1,224,360 assertions have been used in a candidate.

### 6.6 How specific the organisation is to AnalogyKB

The following are facts about the current structure. They are stated to inform the reassessment and are not recommendations.

**Tied to AnalogyKB by a database constraint:**

- `import_batches.collection` accepts only the four AnalogyKB collection names. A batch for any other source would be rejected by the database.
- `source_relation_groups.record_schema` accepts only the three AnalogyKB record shapes.
- `relationship_assertions.analogous_side` accepts only `r1` or `r2`.

**Shaped around AnalogyKB by column design:**

- `wikidata_pid`, `wikidata_pid_2`, `relation_label_2`, `pivot_text`, and `analogous_side` each exist to hold a feature of an AnalogyKB record shape.
- `source_score` is a single numeric column whose meaning depends on the collection.
- A group is defined as "a line in a file", and an assertion's identity includes its line and position.
- There is no table that names a source. The source is identified only by the text columns `source_repo` and `source_commit` on each batch, and by the collection name.

**Tied to AnalogyKB in code rather than in the database:**

- The only importer is `importers/analogykb.py`, with the collection names, file names, and expected counts written into it.
- The sampler's list of usable collections and relation labels is written into `pipeline/sampler.py`.
- A question's `metadata.source_dataset` (`wikidata` or `conceptnet`) is worked out from the collection name.
- The CLI `import` command accepts an AnalogyKB directory.

**Not specific to AnalogyKB:**

- The general pattern of batch, group, and assertion, with fingerprints at each level.
- The columns `source_repo`, `source_commit`, `source_filename`, `source_path`, `file_sha256`, and `importer_version`, which are free text.
- `subject_text`, `object_text`, and `relation_label`, which are free text with no reference to an AnalogyKB vocabulary.
- `raw_payload`, which accepts any JSON document.
- Everything downstream of `relationship_assertions`. Candidates, questions, judgments, and reviews refer to assertions by id and carry no AnalogyKB-specific columns, apart from the copied `collection` text and the sampler's `broad_category` list.

Terms are stored as text only. The source files give Wikidata entities by label, without entity identifiers, so the database has no means of distinguishing two entities that share a name.

## 7. Intended purpose compared with actual use

### 7.1 Structures present but unused or partly used

"Intended" here is taken from the migration comments, `docs/schema.md`, `docs/architecture.md`, and the phase documents. "Actual" is what the data and code show.

| Structure | Intended | Actual |
|---|---|---|
| `import_errors` | Log of malformed input | Empty. The one known parsing fault was not detected as an error. |
| `api_call_targets` | Link API calls to review targets | Empty. No code writes or reads it. |
| `policy_versions`, `rejection_codes` | Reference lists for policies and reason codes | Populated by migrations only. No code reads them, no column references them, and `rejection_codes` covers only `sem_v2`. |
| `review_targets.group_id`, kind `relation_group` | Review of a whole relation group | Never used. No function creates such a target. |
| `review_events` with `agent_kind = human` | Human review decisions | None recorded. A CLI `review` command exists for entering a human decision on an assertion. There is no equivalent command for a question. |
| `review_events` with `agent_kind = deterministic_rule` | Triage rule outcomes | None recorded. |
| `review_events.previous_event_id` | Chain of successive decisions | Always empty; no target has two events. |
| `analogy_questions.version`, `is_current`, `supersedes_id` | Revision history | All questions are version 1. `revise_question` is never called. |
| `analogy_questions.quality_flags` | Quality warnings | Always empty. |
| `analogy_candidates.lifecycle_status` values `human_approved`, `human_rejected`, `released_for_training` | Later stages of a candidate's life | Never set. No code sets them. |
| `semantic_judgments.stage` values `relation_screen`, `human`, `gate` | Additional stages | No rows. |
| `pilot_runs.mode = dry_estimate`; statuses `planned`, `awaiting_approval`, `paused_deadline`, `failed`, `failed_deadline` | Other run modes and outcomes | No rows. |
| `api_calls` statuses `failed`, `cached`, `skipped`, `pending`; `attempt` above 1; `timed_out` | Failure, retry, and cache records | No rows. All 111 calls succeeded at the first attempt. |
| `dataset_releases`, `dataset_release_items` | Record of research datasets released to AEH | One synthetic two-question demonstration. |
| `spend_ledger` | Authoritative record of spending per run | Omits escalation calls; otherwise duplicates `api_calls`. |
| `analogy_candidates.status` | Candidate progress | Superseded in intent by `lifecycle_status` but still written; the two can disagree. |
| `pilot_runs.status = paused_cap` | Run halted by its spend cap | Used once, for a run halted by hand. |

Database statistics show several indexes that have never been used by a query since statistics were last reset, among them `analogy_candidates_status_idx`, `analogy_candidates_lifecycle_idx`, and `analogy_questions_current_idx`. The last of these still does its other job of enforcing one current version per question.

### 7.2 Test and debugging records in the live database

Between 21:59:59 and 22:00:20 on 2026-11-17, three runs named `test-fast-mock-s99-n6`, `test-fast-resume-s100`, and `dbg-fast` wrote to the live database. The first two names are those used by the automated tests in `tests/test_fast_pipeline.py`. The third does not appear in the code; a folder of that name exists under `data/staging/`. This was three seconds after migration 0004 was applied and about a minute before the `sem_v3` code was first committed.

What they left:

- **18 questions** (ids 63–74 and 81–86). Their text is the test fixture's (`Germany` / `Berlin`, `Japan` / `Tokyo`, `dog` / `animal`), but their `assertion_ab_id` and `assertion_cd_id` point at unrelated live assertions, because the same id numbers mean different rows in the test database. For example, a Germany/Berlin question points at assertion 25, which is `plant` / Antonym / `animal`.
- **54 judgments** (ids 167–202 and 215–232), marked `mock_openai` and `sem_v3`, attached to candidates 1 to 6 of the first mock run.
- **6 altered candidates.** Candidates 1 to 6 of run 1 had `status`, `lifecycle_status`, `policy_version`, `elimination_stage`, `gate_decision`, and `question_id` overwritten. They now point at the `dbg-fast` questions 81–86, and their original questions 3–8 are no longer linked from any candidate.
- **No run records.** `pilot_runs` has no row for any of the three names.

*(Inferred.)* The likely mechanism is that these runs were driven against the test database while their worker threads opened their own connections to the live one. The fast pipeline gives each worker its own connection, and the code as first committed chooses between the two database addresses by checking whether the driving connection's database name contains "test". The state of that code at the moment of the writes was not committed and cannot be recovered, so the exact cause is not established.

Only the first mock run's records and the 18 questions are affected. The three live runs and the source import are untouched.

### 7.3 The two demo questions

Questions 1 and 2 (`demo-001`: screw is to simple machine as tree is to plant; `demo-002`: public is to private as servant is to master) were created at 15:47:57 on 2026-11-17 and exported one second later as release `demo-synthetic-0.1.0`. They have no source assertions and no review record. The same term pairs occur in the parent project's earlier prototype training file (`data/analogy_train_proto/train.jsonl`). No code in the repository creates them, so how they were inserted is not established.

## 8. Actual schema compared with the migration files

To test whether the live schema is what the migration files define, the four files were replayed into an empty, temporary PostgreSQL 16.9 instance, which was deleted afterwards, and the result was compared with the live schema definition by definition.

| Comparison | Result |
|---|---|
| Live schema vs. migrations applied the way the application applies them (through `db/migrate.py`) | **Identical.** |
| Live schema vs. the four SQL files run on their own, in order | **One difference**, below. |
| Live schema vs. the test database `analogy_gold_test` | **Identical**, including ownership. |
| Live schema vs. the backup taken before the 2026-11-18 rename | **Identical.** |

**The one difference.** In the live database, `schema_migrations.description` is `text NOT NULL DEFAULT ''`. In `0001_init.sql` it is `text NOT NULL` with no default. The cause is that `db/migrate.py` creates `schema_migrations` itself, with the default, before running any file. When `0001_init.sql` then says `CREATE TABLE IF NOT EXISTS schema_migrations`, the table already exists and the file's definition is skipped. The difference has no practical effect, since every migration supplies a description.

**Things that are in the live schema but come from outside the migrations:**

- *Ownership and privileges.* Every object is owned by the role `analogy_gold`, and the schema carries grants and default privileges for that role. These come from `scripts/pg_local.sh provision`.
- *The database and role names.* Both were `analogykb_gold` until the rename on 2026-11-18. Migrations do not name the database.

**Differences in stored data, not schema:**

- The `schema_migrations` row for `0001_init` reads "Initial ANALOGYKB_gold schema". The file today would write "Initial analogy_gold schema". The file was edited during the rename, after it had been applied.
- `dataset_releases.export_path` holds the pre-rename folder name.

**Not checkable.** `0001_init.sql` was applied at 15:43 and first committed to git at 16:04. Git cannot show whether the file changed in those 21 minutes. The replay shows that the file as it stands reproduces the live schema, which makes an unrecorded structural change unlikely.

## 9. What could not be established

| Question | What is known | What is not |
|---|---|---|
| Why 500 assertion review targets exist with no event | They cover assertions 1–500, were created in under two seconds at 15:47:54, shortly after the import and before the first git commit. | What created them. The triage code as committed registers a target only when a rule fires, and then always records an event. An earlier, uncommitted version of the code or a manual step are both possible. |
| How the two demo questions and the demo release were created | Timestamps, content, and the exported files. | The command or script. Nothing in the repository inserts them. |
| The exact cause of the test writes in Section 7.2 | Timing, content, and the connection logic in the first committed version. | The code as it was when the writes happened. |
| Whether rows were deleted or rolled back | Gaps in ids (questions 75–80, judgments 203–214) and a release sequence one ahead of its row count. | Whether these were failed transactions or deliberate deletions, and what the rows contained. |
| Whether the 500 targets, the demo records, and the stray test records are wanted | — | This is a judgment for the project, not a fact in the database. |
| Whether `0001_init.sql` changed between being applied and being committed | The current file reproduces the live schema. | The file's content during those 21 minutes. |
| The developers' reasons for individual design choices | What the migration comments and phase documents say, summarised in `database_migration_history.md`. | Reasons not written down. Where this inventory explains a design choice from the code alone, it is marked as inferred. |

**Scope of the code reading.** Every module that touches the database was read in full. Seven modules that do not touch the database were not read line by line (`review/gates.py`, `review/prompts.py`, `review/prompts_v3.py`, `review/schemas.py`, `review/schemas_v3.py`, `review/pricing.py`, `review/credentials.py`); a search confirmed they contain no database access. Descriptions of what the gates and prompts do rest on the phase documents and on the stored model outputs.
