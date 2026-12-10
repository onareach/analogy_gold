# analogy_gold: Architecture

State as of 2026-12-03, after the source-supplied classifications and relation annotations of the AEH benchmarks were added to the analogy repository. Documents of the earlier system, and the proposals the current schema was approved from, are in `history/`.

## 1. Purpose and stages

`analogy_gold` collects analogy material from many sources and prepares it for research. The work is divided into four stages:

| Stage | Purpose | State |
|---|---|---|
| 1. Import | Take in source material as it is, with a record of its origin. | Working. The AEH analogy benchmarks are imported. |
| 2. Normalize | Express the material in a common form. | Working. The common form is the analogy repository, and the AEH analogy benchmarks are normalized into it, with the classifications and relation annotations their sources supply. |
| 3. Optimize | Arrange it for research use. | Not designed. |
| 4. Export | Produce selected material for experiments. | Not designed. |

Each stage is designed from the material actually in hand, after the preceding stage has been reviewed. The requirements the whole design must meet are in `architecture_revision_guideline_revised_20261124.md`.

### 1.1 What the import layer and the normalized repository are each for (adopted and approved 2026-12-03)

- **The import layer is a permanent archive, and operationally a stage that material passes through.** Its principal purposes are faithful preservation of the original source material, provenance, verification, and later reprocessing.
- **The normalized repository is where research is done.**
- **So all source-supplied information of potential research or operational value is represented in the normalized repository, or made directly accessible through it and its views.** Nobody should have to remember that something significant exists in a particular imported record, work out which source-specific field holds it, and write a special query to retrieve it.
- **Where the significance or classification of source information is not yet fully understood, it is kept in a readily accessible provisional representation**, and described as provisional, rather than left concealed in the import layer.
- **This does not require every source field to be stored twice.** An ordinary view is enough where it gives reliable and convenient access.

In practice:

- When material is imported, every field it supplies, nested fields included, is accounted for in an audit before its normalization is regarded as complete. The audit says where each field is in the repository, or why it is left in the import layer. A field once regarded as incidental is not assumed to be without research value.
- The audit for the 19 benchmark files is `source_field_audit.md`.
- The audit is a standard step for every dataset acquired from now on (`importing.md`, section 2; `normalizing.md`, section 11; `source_field_audit.md`, section 9).
- **Present state.** For the 19 benchmark files the repository meets this principle. The five fields that could be reached only through the imported records are normalized or shown by a view, and the question views show each question's file and its position there (migration `0012`, 2026-12-03). What is left in the import layer, and why, is in `source_field_audit.md`, section 8.

## 2. What exists

**Database.** PostgreSQL 16, in a cluster kept inside the project (`data/pgdata`, address `127.0.0.1:55432`).

| Database | Use |
|---|---|
| `analogy_gold` | The working database. |
| `analogy_gold_test` | Used by the tests only. Same schema. |

Both are owned by the role `analogy_gold` and hold the same 22 tables and 20 views: the import tables, the analogy repository, and the table of migrations.

**Naming conventions.** They apply to everything in the database now and to all later database design.

| Object | Name | Example |
|---|---|---|
| Table | `tbl_<name>` | `tbl_import_file` |
| View | `vw_<name>` | `vw_import_files` |
| Primary key | `<table name without tbl_>_id` | `tbl_import_file.import_file_id` |
| Foreign key | The name of the primary key it refers to. | `tbl_import_record.import_file_id` |
| Foreign key with a role | That name, prefixed with the role. | `base_expression_id` and `target_expression_id`, both referring to `tbl_expression.expression_id` |

- No column is named plain `id`.
- A primary key of two or more columns, as in an associative table, is an accepted exception. It is not named after its table; its columns keep the names of the keys they refer to.
- An identifier that comes from outside and is not a key of ours has a name that says so: `tbl_import_record.original_record_id`.
- A view shows a key under the name it has in its table.
- `tbl_schema_migrations` keeps its key `version`, which was already descriptive.
- Constraints, indexes and sequences have the names PostgreSQL forms from their table and column. A constraint that spans several columns or states a rule has a name that begins with its table and says what it is for: `tbl_base_target_pairing_key`, `tbl_question_choice_question_base_fkey`, `tbl_provenance_source_has_record`.
- `tests/test_naming_conventions.py` checks these rules against the database, including tables and views added later. It accepts composite keys, and any other deliberate exception once it is recorded there, as `version` is.

**The import tables.** Source material as it was found.

| Table | Holds | Rows in `analogy_gold` |
|---|---|---|
| `tbl_import_source` | One row per acquisition of files from one place. | 6 |
| `tbl_import_dataset` | One row per named collection, with attribution. | 9 |
| `tbl_import_file` | One row per acquired file: its source, dataset, checksum and retained location. | 19 |
| `tbl_import_record` | One row per record of a file, stored whole under its original field names. | 10,219 |
| `tbl_schema_migrations` | The migrations that have been applied. | 8 |

The test database has the same tables and is kept empty between test runs.

```
tbl_import_source  ─┐
                    ├─<  tbl_import_file  ─<  tbl_import_record
tbl_import_dataset ─┘
```

| View | Shows |
|---|---|
| `vw_import_files` | One row per file, with its dataset, its source, and the number of records held for it. |
| `vw_import_records` | One row per record, with its file, dataset and source. |
| `vw_import_fields` | One row per outermost field of each file: its name, the kinds of value it holds, and how varied they are. For the source-field audit. It lists outermost fields only and says nothing of what lies inside a field that holds a list or an object. |

The views are ordinary SQL views over the four import tables. They store nothing and interpret nothing; they save writing the joins.

Every column and constraint is described in `import_data_dictionary.md`.

**The analogy repository.** Analogy material in a common form, whatever its source. It is in three parts. The supporting part and the source-information part each refer to the core; nothing in the core refers to either, so the core can be used, and could have been built, without them.

| Part | Table | One row is |
|---|---|---|
| Core | `tbl_expression` | One text that stands on one side of an analogy, stored once. |
| Core | `tbl_expression_term` | One term of an expression that its source supplies as separate terms. |
| Core | `tbl_base_target` | One pairing of two expressions, base then target. Not a claim. |
| Core | `tbl_provenance` | One origin: an imported record, a person, or a program. |
| Core | `tbl_provenance_derivation` | One earlier origin that an origin of ours drew on. |
| Core | `tbl_expression_provenance` | One expression acquired in its own right from one origin. |
| Core | `tbl_analogy_assertion` | One claim, by one origin, that a pairing is or is not analogous. |
| Core | `tbl_analogy_question` | One multiple-choice question, with its base. |
| Core | `tbl_question_choice` | One answer choice of one question, in its original position. |
| Supporting | `tbl_system_analogy` | One mapping between two systems, as one origin gives it. |
| Supporting | `tbl_system_correspondence` | One phenomenon of one system set beside one of the other. |
| Supporting | `tbl_system_analogy_question` | One question derived from one mapping. |
| Source information | `tbl_classification_scheme` | One way of classifying questions: one field of one dataset, or a scheme of ours. |
| Source information | `tbl_question_classification` | One label given to one question, under one scheme, by one origin. |
| Source information | `tbl_relation_label` | One label of one vocabulary of relations, with what its authors say of it and what in that is our reading. |
| Source information | `tbl_expression_relation` | One annotation: an origin says that terms of an expression stand in a labelled relation. It belongs to one place: the base of one question, one answer choice, or an expression by itself. |
| Source information | `tbl_expression_relation_term` | One term named by an annotation, in the annotation's order. |

```
tbl_expression ──< tbl_base_target ──< tbl_analogy_assertion >── tbl_provenance ── tbl_import_record
                         └──< tbl_question_choice >── tbl_analogy_question >──┘

tbl_system_analogy ──< tbl_system_correspondence
        └──< tbl_system_analogy_question >── tbl_analogy_question

tbl_classification_scheme ──< tbl_question_classification >── tbl_analogy_question
                                        └──────────────────>── tbl_provenance

tbl_relation_label ──< tbl_expression_relation ──< tbl_expression_relation_term
                            └─>── one of: tbl_analogy_question (its base), tbl_question_choice (its target), tbl_expression
```

Three principles hold throughout:

- **The imported record is never altered.** The repository refers to it through `tbl_provenance.import_record_id` and copies nothing back.
- **A pairing, a claim and a designation are three things.** A pairing is two expressions in order. An assertion is a claim by one origin about a pairing. A designation is the answer a question marks as correct. A benchmark's designations are not turned into assertions.
- **Identity is exact.** Two texts are the same expression only if they are identical character for character.

Two more hold for the source information:

- **What a source supplies and what we establish are separate rows.** A label or an annotation carries its origin. A classification of ours never replaces a source's; both stand, under the same scheme, each with its own origin.
- **A classification or a relation annotation is not an assertion.** Neither says that two expressions are analogous. Labels of different schemes or vocabularies are never treated as the same, and nothing relates one vocabulary to another.

Nine core views, four supporting views and four source-information views show the tables in the forms researchers read: `vw_provenance`, `vw_analogy_assertions`, `vw_analogy_question_choices`, `vw_analogy_questions`, `vw_base_targets`, `vw_analogy_directionality`, `vw_analogy_conflicts`, `vw_expression_provenance`, `vw_base_target_provenance`; `vw_system_analogies`, `vw_system_correspondences`, `vw_system_phenomena`, `vw_system_analogy_questions`; and `vw_classification_schemes`, `vw_question_classifications`, `vw_relation_labels`, `vw_expression_relations`. The question views themselves show each question's source classifications and relation annotations, so the ordinary views are enough to read them.

Every table, column, constraint and view is described in `analogy_data_dictionary.md`.

In `analogy_gold` the repository holds the nine AEH benchmarks: 9,723 questions with 163,351 answer choices, on 19,929 expressions and 161,276 pairings; 110 mappings between systems with 947 correspondences, from SCAN's two files; 7,638 classifications of questions under 8 schemes, all supplied by the sources; 1,492 relation annotations with 3,114 terms, all E-KAR's, under 28 relation labels; and no assertions. Since 2026-12-04 it also holds the 868 questions of E-KAR's training split, which brings it to 10,591 questions and 4,971 relation annotations (`normalizing.md`, section 14). The test database is kept empty between test runs.

**Retained source files.** The original files are kept unchanged under `data/raw/`, one sub-folder per source. They are the byte-for-byte reference; the database holds each record's content, not the file. The 19 files of the first imports are there, with the E-KAR paper, which documents E-KAR's relation labels. See `retained_source_files.md`.

**Code.** Python 3.11, package `analogy_gold`:

| Module | Purpose |
|---|---|
| `settings.py` | Reads the two database addresses from the environment or `.env`. Names the retained-files folder. |
| `db/connection.py` | Opens a PostgreSQL connection. Refuses any address that is not on this machine. |
| `db/migrate.py` | The migration runner. |
| `importing/` | The import procedure: configuration, readers, importer, and an independent verification. See `importing.md`. |
| `normalizing/` | The normalization procedure: a reader for each record layout, the normalizer, the linking of SCAN questions to mappings, the source-information configuration, and an independent verification. See `normalizing.md`. |
| `cli.py` | The `analogy-gold` command: `migrate`, `config-show`, `import`, `verify-imports`, `normalize` and `verify-normalization`. |

`config/source_information.toml` names the classification scheme of each classifying field and holds what E-KAR's authors document of their relation labels. `scripts/pg_local.sh` starts, stops and provisions the local PostgreSQL.

**Import procedure.** One procedure imports every file. A configuration file says which source and dataset each file belongs to, how it is written, and what size, checksum and number of records to expect. Every file is checked before anything is written, and a run is one transaction: it completes or changes nothing. Records are stored whole and are not interpreted. A separate command compares the database with the retained files. Details are in `importing.md`.

**Normalization procedure.** One procedure normalizes every imported file whose record layout it knows. It reads only the import tables, and has no dependence on AEH or on the retained files. Each question record becomes one question with its choices; SCAN's two mapping files become mappings between systems, each under its own origin; each SCAN question is linked to the one repackaged mapping its terms fit, and the link is marked as ours. The labels a source classifies its questions by, and its relation annotations, are then stored for every question, those normalized in earlier runs included, each under the origin of the question's own record and at the place it was given for. Texts are taken exactly as supplied, and no assertion is made. A run is one transaction, and a second run changes nothing. A separate command compares the analogy tables with the imported records. Details are in `normalizing.md`.

**Tests.** They run against `analogy_gold_test` and refuse any other database.

| Test file | Checks |
|---|---|
| `test_migrations.py` | The migration runner: on a new database, on one migrated before the tables were renamed, and on a current one. That the analogy migrations leave the import tables as they were, and that the core does not depend on the supporting part. |
| `test_import_schema.py` | The import tables accept and reject what the data dictionary says. |
| `test_import_readers.py` | The JSON Lines and CSV readers. |
| `test_import_procedure.py` | Imports, repeated imports, refused imports, and the verification. |
| `test_import_config.py` | The configuration file, and an import of the 19 retained files. |
| `test_import_views.py` | The two views of files and records: their columns, one row per file and per record, and the record counts. |
| `test_analogy_schema.py` | The nine core tables accept and refuse what the data dictionary says. |
| `test_analogy_views.py` | The nine core views: their columns, what one row stands for, and that no count is multiplied by a join. |
| `test_analogy_systems.py` | The three supporting tables and four supporting views. |
| `test_normalizing_layouts.py` | The reader for each record layout, and the rule that joins terms into a text. |
| `test_normalizing_procedure.py` | Normalization of small made-up files: repetition, refusal, the links, the verification, and the two commands. |
| `test_source_information.py` | The five source-information tables and five views; that an annotation belongs to one place, so that the same expression offered as two choices is annotated at each independently; that a term standing twice in its expression is shown at both positions; migration `0012` on a database that already holds questions; the normalization of this information for questions new and old, its repetition, and its verification; the configuration. |
| `test_normalizing_benchmarks.py` | The 19 retained files, imported and normalized, against the reconciled totals. |
| `test_naming_conventions.py` | The naming conventions, read from the database's own catalog, and the exceptions they allow. |

## 3. Migrations

- Each file in `migrations/` named `NNNN_description.sql` is one migration.
- The runner applies, in name order, every file whose name is not yet recorded in `tbl_schema_migrations`. It then records it. Running it again does nothing.
- It reads only the `migrations/` folder itself, not sub-folders.
- A migration is not edited once it has been applied.

| Migration | Does |
|---|---|
| `0005_import_tables.sql` | The baseline: creates the four import tables. |
| `0006_table_name_prefix.sql` | Renames the five tables, with their sequences, constraints and indexes, to begin with `tbl_`. Changes names only. |
| `0007_import_views.sql` | Creates `vw_import_files` and `vw_import_records`. |
| `0008_descriptive_key_names.sql` | Renames each primary key from `id` to `<table>_id` and each foreign key to match. Creates the two views again so that they show the same key names. Changes names only. |
| `0009_original_record_id.sql` | Renames `tbl_import_record.source_record_id`, and the same column of `vw_import_records`, to `original_record_id`. Changes names only. |
| `0010_analogy_core.sql` | Creates the core analogy repository: nine tables and nine views. Puts nothing in them and does not touch the import tables. |
| `0011_analogy_systems.sql` | Creates the supporting structures for analogous systems: three tables and four views. Refers to the core; the core does not refer to it. |
| `0012_source_information.sql` | Creates the structures for source-supplied classifications and relation annotations: five tables and five views. Creates four existing views again with further columns; every column they had keeps its name, meaning and values. Alters no existing table. |

In an empty database the eight together create the whole current schema. Normalization is not a migration: migrations establish structure, and `analogy-gold normalize` fills it.

**The bookkeeping table and the rename.** Until migration `0006` the bookkeeping table was named `schema_migrations`, and `0006` renames it with the others. The runner allows for this: it uses `tbl_schema_migrations` where that exists and the earlier name where it does not, and looks again after each migration. So a database migrated before the rename is carried across it, and a new database begins under the earlier name, as `0005` was written for, and is renamed by `0006` moments later. The tests cover both cases.

Migrations `0001` to `0004` built the earlier schema. They are kept unchanged in `migrations/archive/`, where the runner does not look, so they cannot be applied again. Numbering continues from `0005` so that no number is ever used twice.

## 4. The revision of 2026-11-25

The earlier application imported one source (ANALOGYKB) into tables designed for that source, and added triage, model-assisted review and release export. The revised architecture starts again from general-purpose import tables that take any source as it is.

| Step | How |
|---|---|
| Earlier state preserved | Git tag `pre-architecture-revision`. The database dump of 2026-11-18 in `backups_analogy_gold/` holds the earlier data. |
| Earlier code removed | Deleted from the working tree. It remains in Git history. |
| Earlier tables removed | Once, by `scripts/one_time/2026-11-25_drop_pre_revision_tables.sql`, in both databases. The script is kept as a record. It is not a migration and fails harmlessly if run again. |
| New schema established | Migration `0005`, applied by the runner to both databases. |

Nothing was carried over from the earlier tables.

The guideline names three earlier assets to be preserved. None is in the working application now. Each can be recovered:

| Asset | Where it is now |
|---|---|
| The 1,224,360 ANALOGYKB relational assertions | In the database dump of 2026-11-18. The original ANALOGYKB files are still in AEH, at `../data/raw/analogykb/`. |
| The model-assisted construction and validation pipeline | In Git, at the tag `pre-architecture-revision` (`src/analogy_gold/pipeline/` and `review/`). |
| The review history and versioning mechanisms | Table definitions in `migrations/archive/`; their contents in the dump; their code at the tag. |

## 5. Boundaries

- **AEH.** `analogy_gold` has its own Git repository and never imports AEH code or changes AEH's files. The benchmark files were copied from AEH's downloads, not moved.
- **Not in Git.** `.env`, the PostgreSQL cluster, database dumps, and everything under `data/raw/`, `data/pre_revision/`, `data/staging/` and `data/exports/`. The repository has no remote. Backup is described in `operations.md`.
- **Earlier output files.** The output files of the earlier application are in `data/pre_revision/`, apart from the active data. Nothing reads them. `data/staging/` and `data/exports/` are empty.

## 6. Not yet decided or built

- Importation of the NTS file, of AnalogyKB, and of AEH's prepared items. AnalogyKB is next.
- The export from AEH of the list of items it loads (`import_data_dictionary.md`, section 8).
- Whether, and with what origin, a benchmark's designated answers should ever be recorded as assertions. They are not.
- Whether the two forms of SCAN should be related to each other. They are stored side by side and not reconciled. Nor are SCAN's three classifications, which do not always agree (`source_field_audit.md`, section 6.5).
- What SAT's `prefix` notes mean (`ML`, `KS`, `PDT`), and any division of BATS's path into category and relation. Both are kept exactly as supplied.
- Any relation between vocabularies of relation labels, or between classification schemes. None is stored.
- How the views that show relation annotations should be arranged once there are very many annotations of expressions by themselves (`normalizing.md`, section 12).
- Stages 3 and 4.

## 7. Considerations recorded for later discussion

Nothing in this section is built or decided. It is kept here so that it is taken up when stages 3 and 4 are designed.

### 7.1 Two purposes of imported material (recorded 2026-11-25)

Material is imported for two principal purposes:

| Purpose | What it is | Why it is imported |
|---|---|---|
| Benchmark reference material | Existing analogy benchmarks, such as those AEH uses. | Mainly for duplication and overlap analysis. The exact questions, choices, supplied answers and dataset associations used in existing evaluations are to be preserved. |
| Analogy development material | Newly acquired or independently constructed material. | To be examined, vetted, corrected, expanded, and used in developing training and evaluation datasets. |

Points to carry forward:

- Both kinds need faithful importation. They may then be processed in substantially different ways.
- Importing an established benchmark does not endorse its intellectual validity.
- Any later examination or correction of benchmark material must not obscure what the existing evaluation actually measures.

Present inclination: keep the four common import tables for both kinds, and do not create separate import tables. The distinction may be better expressed in descriptive dataset information and in the later processing procedures.

On this account, at this stage, there are no additional tables, no mandatory classification, no review procedures and no export restrictions.

The 19 files now imported all come from benchmarks AEH uses, so they fall under the first purpose. The database does not record the distinction.
